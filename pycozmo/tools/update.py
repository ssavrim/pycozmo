"""

Cozmo robot over-the-air (OTA) firmware update application.

The .safe file is checked for a plausible size and header only: its signatures and contents are NOT verified.

"""

import sys
import io
import json
import math
import hashlib
import queue
import re
import time
import argparse
from typing import Any, BinaryIO, Optional

import pycozmo


CHUNK_SIZE = 1024
#: Size of the JSON header at the start of a .safe file.
HEADER_SIZE = 1024
#: Chunk ID of the packet that ends the transfer; data chunks must use lower IDs.
END_CHUNK_ID = 0xFFFF
#: Upper bound of the size of a .safe file.
MAX_SAFE_SIZE = 16 * 1024 * 1024

STATUS_OK = 0
STATUS_COMPLETE = 10

#: Timeouts in seconds, waiting for FirmwareUpdateResult.
INIT_TIMEOUT = 30.0
ACK_TIMEOUT = 10.0
COMPLETE_TIMEOUT = 10.0

safe_file = ""
verbose = False
#: File name and contents checked by verify_safe(), so that what was confirmed is what gets sent.
verified_safe: Optional[tuple[str, bytes]] = None

chunk_id = 0


class UpdateError(Exception):
    """ Update exception. """
    pass


class HeaderError(UpdateError):
    """ The .safe file has a readable header or size that is not acceptable. """
    pass


def check_ack(status: int, ack_id: int, acked_id: int, sent_id: int) -> None:
    """ Check that a result acknowledges a chunk that was sent and not yet acknowledged. """

    if status != STATUS_OK:
        raise UpdateError("Update failed with status {}.".format(status))
    if not acked_id < ack_id <= sent_id:
        raise UpdateError("Unexpected acknowledgement of chunk {} (expected {} to {}).".format(
            ack_id, acked_id + 1, sent_id))


class Results:
    """ The FirmwareUpdateResult packets of one transfer. """

    def __init__(self) -> None:
        #: Received (status, chunk_id, received after the end of transfer was sent), not yet checked.
        self.queue: "queue.Queue[tuple[int, int, bool]]" = queue.Queue()
        #: Set when the end of transfer is sent.
        self.finalizing = False
        #: Last chunk ID acknowledged, -1 if none.
        self.acked_id = -1

    def on_result(self, _: Any, pkt: pycozmo.protocol_encoder.FirmwareUpdateResult) -> None:
        """ FirmwareUpdateResult packet handler. """

        if verbose:
            print("Progress: {} bytes / {} chunks; status {}".format(pkt.byte_count, pkt.chunk_id, pkt.status))

        self.queue.put((pkt.status, pkt.chunk_id, self.finalizing))

    def next(self, timeout: float) -> tuple[int, int, bool]:
        """ Return the next result. Fail if none arrives in time. """

        try:
            return self.queue.get(timeout=max(timeout, 0.0))
        except queue.Empty:
            raise UpdateError("Timed out waiting for the robot to confirm the transfer.") from None

    def acknowledge(self, status: int, ack_id: int, sent_id: int) -> None:
        check_ack(status, ack_id, self.acked_id, sent_id)
        self.acked_id = ack_id

    def wait_for_ack(self, timeout: float, first_id: int, sent_id: int) -> None:
        """
        Wait for the acknowledgement of one of the chunks ``first_id`` to ``sent_id``, and check all those received.

        Late acknowledgements of earlier chunks are accepted, but neither end the wait nor extend it.
        """

        deadline = time.monotonic() + timeout
        while self.acked_id < first_id or not self.queue.empty():
            status, ack_id, _ = self.next(deadline - time.monotonic())
            self.acknowledge(status, ack_id, sent_id)

    def wait_for_completion(self, timeout: float, sent_id: int) -> None:
        """ Wait for the completion status, which may follow late chunk acknowledgements. """

        deadline = time.monotonic() + timeout
        while True:
            status, ack_id, finalizing = self.next(deadline - time.monotonic())
            if status == STATUS_COMPLETE:
                if not finalizing:
                    raise UpdateError("Unexpected completion before the end of the transfer.")
                if ack_id != sent_id:
                    raise UpdateError("Unexpected completion for chunk {} (expected {}).".format(ack_id, sent_id))
                return
            self.acknowledge(status, ack_id, sent_id)


def send_chunk(cli: pycozmo.client.Client, f: BinaryIO) -> bool:
    """ Read and send a chunk. Return True when there is nothing left to send. """

    global chunk_id

    chunk = f.read(CHUNK_SIZE)
    if chunk:
        if len(chunk) < CHUNK_SIZE:
            # Pad last chunk.
            chunk = chunk.ljust(CHUNK_SIZE, b"\0")
            res = True
        else:
            res = False

        if chunk_id >= END_CHUNK_ID:
            raise UpdateError("Firmware is too large for the transfer protocol.")
        pkt = pycozmo.protocol_encoder.FirmwareUpdate(chunk_id=chunk_id, data=chunk)
        cli.conn.send(pkt)

        chunk_id += 1
    else:
        # Reached end of file.
        res = True

    return res


def transfer(cli: pycozmo.client.Client, data: bytes) -> None:
    """ Send the firmware image, checking every confirmation of the robot. """

    global chunk_id

    chunk_id = 0
    results = Results()

    # Register for FirmwareUpdateResult packets, for the duration of this transfer.
    handler = cli.add_handler(pycozmo.protocol_encoder.FirmwareUpdateResult, results.on_result)
    try:
        total_chunks = math.ceil(len(data) / CHUNK_SIZE)
        if verbose:
            print("Safe size: {} bytes / {} chunks".format(len(data), total_chunks))

        f = io.BytesIO(data)

        print("Initiating update...")
        send_chunk(cli, f)
        results.wait_for_ack(INIT_TIMEOUT, 0, 0)

        print("Transferring firmware...")
        done = False
        while not done:
            if verbose:
                print("Sending chunk {}/{}...".format(chunk_id+1, total_chunks))
            # For some reason the robot sends FirmwareUpdateResult only every 2 chunks.
            first_id = chunk_id
            send_chunk(cli, f)
            done = send_chunk(cli, f)
            # A trailing single chunk may not be confirmed on its own; completion is still required below.
            if chunk_id - first_id == 2:
                results.wait_for_ack(ACK_TIMEOUT, first_id, chunk_id - 1)

        # Finalize update
        print("Finalizing update...")
        pkt = pycozmo.protocol_encoder.FirmwareUpdate(chunk_id=END_CHUNK_ID, data=b"\0" * CHUNK_SIZE)
        results.finalizing = True
        cli.conn.send(pkt)
        results.wait_for_completion(COMPLETE_TIMEOUT, chunk_id - 1)
    finally:
        cli.del_handler(pycozmo.protocol_encoder.FirmwareUpdateResult, handler)


def update(cli: pycozmo.client.Client) -> None:
    """ Perform robot OTA firmware update. """

    if verified_safe is not None and verified_safe[0] == safe_file:
        data = verified_safe[1]
    else:
        data, _ = read_safe(safe_file)

    transfer(cli, data)

    time.sleep(15.0)

    print("Done.")


def read_safe(fspec: str) -> tuple[bytes, dict[str, Any]]:
    """
    Read a .safe file and check its size and header.

    :return: the file contents and the decoded header.
    :raises HeaderError: if the size or the header fields are not acceptable.
    :raises UpdateError: if the file or its header cannot be read.
    """

    try:
        with open(fspec, "rb") as f:
            data = f.read(MAX_SAFE_SIZE + 1)
    except OSError as e:
        raise UpdateError(str(e)) from e
    if len(data) > MAX_SAFE_SIZE:
        raise HeaderError("File is larger than {} bytes.".format(MAX_SAFE_SIZE))
    if len(data) <= HEADER_SIZE:
        raise HeaderError("File is too short ({} bytes) to contain a header and firmware.".format(len(data)))

    try:
        header = json.loads(data[:HEADER_SIZE].decode("utf-8").rstrip("\0"))
    except (ValueError, RecursionError) as e:
        raise UpdateError(str(e)) from e

    if not isinstance(header, dict):
        raise HeaderError("The header is not a JSON object.")
    version = header.get("version")
    if type(version) is not int or version <= 0:
        raise HeaderError("The header field 'version' must be a positive integer.")
    for k in ("wifiSig", "rtipSig", "bodySig"):
        value = header.get(k)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", value):
            raise HeaderError("The header field '{}' must be 40 hexadecimal digits.".format(k))

    return data, header


def verify_safe(fspec: str, signature: bool) -> None:
    """ Perform .safe file sanity check. The checked contents are kept for update(). """

    global verified_safe

    verified_safe = None
    try:
        data, header = read_safe(fspec)
    except HeaderError as e:
        print("ERROR: Invalid .safe file. {}".format(e))
        sys.exit(2)
    except UpdateError as e:
        print("ERROR: Failed to read signature from .safe file. {}".format(e))
        sys.exit(1)

    if signature:
        print(json.dumps(header, indent=4, separators=(",", ": ")))
        sys.exit(0)
    else:
        verified_safe = (fspec, data)
        print("Firmware version {}, {} bytes, SHA-256 {}".format(
            header["version"], len(data), hashlib.sha256(data).hexdigest()))


def confirm() -> bool:
    """ Ask for explicit confirmation. Anything but "yes", including end of input, is a refusal. """

    print("WARNING: This replaces the robot firmware. The signatures and contents of the file are not verified;\n"
          "a wrong or interrupted update may leave the robot unusable. Keep the robot charged.")
    try:
        answer = input("Type 'yes' to update the robot: ")
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer.strip().lower() == "yes"


def parse_args() -> argparse.Namespace:
    """ Parse command-line arguments. """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true", help="verbose")
    parser.add_argument("-s", "--signature", action="store_true", help="Dump .safe signature and exit")
    parser.add_argument("safe_file", help=".safe file specification")
    args = parser.parse_args()
    return args


def main() -> None:
    global safe_file
    global verbose

    # Parse command-line.
    args = parse_args()

    safe_file = args.safe_file
    verbose = args.verbose

    # Verify .safe file.
    verify_safe(safe_file, args.signature)

    if not confirm():
        print("Update cancelled.")
        sys.exit(4)

    # Update robot.
    try:
        with pycozmo.connect(protocol_log_level="INFO", robot_log_level="DEBUG", auto_initialize=False) as cli:
            update(cli)
    except Exception as e:
        print("ERROR: {}".format(e))
        sys.exit(3)


if __name__ == '__main__':
    main()
