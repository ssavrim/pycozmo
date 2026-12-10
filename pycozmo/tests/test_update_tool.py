"""
Offline checks of the firmware update tool, with a fake robot.

No robot is contacted and the .safe files are synthetic.
"""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from pycozmo import event, protocol_encoder


HEADER = {"version": 2381, "wifiSig": "a" * 40, "rtipSig": "b" * 40, "bodySig": "c" * 40}


@pytest.fixture
def tool(monkeypatch):
    path = Path(__file__).resolve().parents[2] / "tools" / "pycozmo_update.py"
    spec = importlib.util.spec_from_file_location("update_tool", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.time, "sleep", Mock())
    # Never reach a real robot.
    monkeypatch.setattr(module.pycozmo, "connect", MagicMock())
    for name in ("INIT_TIMEOUT", "ACK_TIMEOUT", "COMPLETE_TIMEOUT"):
        monkeypatch.setattr(module, name, 0.05, raising=False)
    return module


def safe_bytes(chunks=6, header=HEADER):
    """ A synthetic .safe file of the given number of 1024-byte chunks, header included. """
    raw = header if isinstance(header, bytes) else json.dumps(header).encode()
    return raw.ljust(1024, b"\0") + b"\x5a" * (1024 * (chunks - 1))


class FakeRobot(event.Dispatcher):
    """
    Confirms chunk 0, then every second chunk, then completion, like the real robot is documented to.

    ``replies`` overrides the results (status, chunk ID) sent in response to a chunk ID.
    """

    def __init__(self, replies=None):
        super().__init__()
        self.replies = replies or {}
        self.sent = []
        self.data = b""
        self.conn = SimpleNamespace(send=self.send)

    def send(self, pkt):
        self.sent.append(pkt.chunk_id)
        if pkt.chunk_id != 0xFFFF:
            self.data += pkt.data
        if pkt.chunk_id in self.replies:
            replies = self.replies[pkt.chunk_id]
        elif pkt.chunk_id == 0xFFFF:
            replies = [(10, self.sent[-2])]
        elif pkt.chunk_id % 2 == 0:
            replies = [(0, pkt.chunk_id)]
        else:
            replies = []
        for status, chunk_id in replies:
            self.dispatch(protocol_encoder.FirmwareUpdateResult, None,
                          SimpleNamespace(status=status, chunk_id=chunk_id, byte_count=0))


def run_update(tool, tmp_path, robot, data):
    path = tmp_path / "cozmo.safe"
    path.write_bytes(data)
    tool.safe_file = str(path)
    tool.update(robot)


@pytest.mark.parametrize("data", [
    safe_bytes(2),
    safe_bytes(5),
    safe_bytes(6),
    safe_bytes(7),
    safe_bytes(5) + b"tail",
    safe_bytes(6) + b"tail",
])
def test_successful_update(tool, tmp_path, data):
    robot = FakeRobot()
    run_update(tool, tmp_path, robot, data)
    chunks = (len(data) + 1023) // 1024
    assert robot.sent == list(range(chunks)) + [0xFFFF]


def test_every_chunk_confirmed(tool, tmp_path):
    robot = FakeRobot({i: [(0, i)] for i in range(7)})
    run_update(tool, tmp_path, robot, safe_bytes(7))
    assert robot.sent[-1] == 0xFFFF


def test_late_confirmation_before_completion(tool, tmp_path):
    robot = FakeRobot({0xFFFF: [(0, 5), (10, 5)], 4: [(0, 3)]})
    run_update(tool, tmp_path, robot, safe_bytes(6))


@pytest.mark.parametrize("replies,message,last_sent", [
    # No answer to the first chunk, or in the middle of the transfer.
    ({0: []}, "Timed out", 0),
    ({4: []}, "Timed out", 4),
    # Confirmation of a chunk not sent yet, or confirmed already.
    ({0: [(0, 1)]}, "Unexpected acknowledgement", 0),
    ({2: [(0, 9)]}, "Unexpected acknowledgement", 2),
    ({4: [(0, 2)]}, "Unexpected acknowledgement", 4),
    ({2: [(0, 2), (0, 2)]}, "Unexpected acknowledgement", 2),
    # Error status, or completion before the end of the transfer.
    ({2: [(3, 2)]}, "status 3", 2),
    ({2: [(10, 2)]}, "status 10", 2),
    # Completion missing or for another chunk.
    ({0xFFFF: []}, "Timed out", 0xFFFF),
    ({0xFFFF: [(10, 2)]}, "Unexpected completion", 0xFFFF),
    ({0xFFFF: [(10, 0xFFFF)]}, "Unexpected completion", 0xFFFF),
    # Only a late confirmation of the previous batch (chunks 1 and 2) for chunks 3 and 4.
    ({2: [(0, 1)], 4: [(0, 2)]}, "Timed out", 4),
    # Completion received before the end of the transfer was sent, with a trailing single chunk (7).
    ({7: [(10, 7)], 0xFFFF: []}, "before the end", 0xFFFF),
])
def test_failed_update(tool, tmp_path, replies, message, last_sent):
    robot = FakeRobot(replies)
    with pytest.raises(tool.UpdateError, match=message):
        run_update(tool, tmp_path, robot, safe_bytes(8))
    # Nothing more is sent after the failure.
    assert robot.sent[-1] == last_sent


def test_late_confirmation_then_current_one(tool, tmp_path):
    robot = FakeRobot({2: [(0, 1)], 4: [(0, 2), (0, 4)]})
    run_update(tool, tmp_path, robot, safe_bytes(8))
    assert robot.sent[-1] == 0xFFFF


@pytest.mark.parametrize("first_replies", [{}, {2: [(3, 2)]}])
def test_second_attempt_on_same_client(tool, tmp_path, first_replies):
    robot = FakeRobot(first_replies)
    if first_replies:
        with pytest.raises(tool.UpdateError):
            run_update(tool, tmp_path, robot, safe_bytes())
    else:
        run_update(tool, tmp_path, robot, safe_bytes())
    assert not robot.dispatch_handlers[protocol_encoder.FirmwareUpdateResult]
    robot.replies = {}
    robot.sent.clear()
    run_update(tool, tmp_path, robot, safe_bytes())
    assert robot.sent[-1] == 0xFFFF


def test_confirmed_image_is_the_one_sent(tool, tmp_path, monkeypatch):
    path = tmp_path / "cozmo.safe"
    confirmed = safe_bytes(6)
    path.write_bytes(confirmed)
    monkeypatch.setattr("sys.argv", ["pycozmo_update.py", str(path)])

    def replace_file_then_confirm(_):
        path.write_bytes(safe_bytes(4, header=dict(HEADER, version=9999)))
        return "yes"

    monkeypatch.setattr("builtins.input", replace_file_then_confirm)
    robot = FakeRobot()
    tool.pycozmo.connect.return_value.__enter__.return_value = robot
    tool.main()
    assert robot.data == confirmed


@pytest.mark.parametrize("data,code", [
    (b"", 2),
    (safe_bytes(1), 2),                                             # header without firmware
    (safe_bytes(header=b"not json"), 1),
    (safe_bytes(header=b"\xff\xfe"), 1),
    (safe_bytes(header=["version", "wifiSig", "rtipSig", "bodySig"]), 2),
    (safe_bytes(header={k: v for k, v in HEADER.items() if k != "bodySig"}), 2),
    (safe_bytes(header=dict(HEADER, version="2381")), 2),
    (safe_bytes(header=dict(HEADER, version=True)), 2),
    (safe_bytes(header=dict(HEADER, version=-1)), 2),
    (safe_bytes(header=dict(HEADER, wifiSig=None)), 2),
    (safe_bytes(header=dict(HEADER, rtipSig="")), 2),
    (safe_bytes(header=dict(HEADER, bodySig="z" * 40)), 2),
])
def test_invalid_files(tool, tmp_path, data, code):
    path = tmp_path / "cozmo.safe"
    path.write_bytes(data)
    with pytest.raises(SystemExit) as e:
        tool.verify_safe(str(path), False)
    assert e.value.code == code


def test_oversized_file(tool, tmp_path, monkeypatch):
    monkeypatch.setattr(tool, "MAX_SAFE_SIZE", 4096, raising=False)
    path = tmp_path / "cozmo.safe"
    path.write_bytes(safe_bytes(4))
    tool.verify_safe(str(path), False)
    path.write_bytes(safe_bytes(4) + b"x")
    with pytest.raises(SystemExit) as e:
        tool.verify_safe(str(path), False)
    assert e.value.code == 2


def test_size_limit_fits_chunk_ids(tool):
    assert tool.MAX_SAFE_SIZE <= tool.END_CHUNK_ID * tool.CHUNK_SIZE


def run_main(tool, tmp_path, monkeypatch, answer):
    path = tmp_path / "cozmo.safe"
    path.write_bytes(safe_bytes())
    monkeypatch.setattr("sys.argv", ["pycozmo_update.py", str(path)])
    monkeypatch.setattr("builtins.input", Mock(**answer))
    update = Mock()
    monkeypatch.setattr(tool, "update", update)
    tool.main()
    return update


@pytest.mark.parametrize("answer", [
    {"side_effect": EOFError},
    {"side_effect": KeyboardInterrupt},
    {"return_value": ""},
    {"return_value": "y"},
    {"return_value": "no"},
])
def test_update_needs_confirmation(tool, tmp_path, monkeypatch, answer):
    with pytest.raises(SystemExit) as e:
        run_main(tool, tmp_path, monkeypatch, answer)
    assert e.value.code == 4
    tool.pycozmo.connect.assert_not_called()


def test_confirmed_update(tool, tmp_path, monkeypatch):
    update = run_main(tool, tmp_path, monkeypatch, {"return_value": "yes"})
    tool.pycozmo.connect.assert_called_once()
    update.assert_called_once()


def test_signature_dump_needs_no_confirmation(tool, tmp_path, monkeypatch, capsys):
    path = tmp_path / "cozmo.safe"
    path.write_bytes(safe_bytes())
    monkeypatch.setattr("sys.argv", ["pycozmo_update.py", "-s", str(path)])
    with pytest.raises(SystemExit) as e:
        tool.main()
    assert e.value.code == 0
    assert json.loads(capsys.readouterr().out) == HEADER
    tool.pycozmo.connect.assert_not_called()
