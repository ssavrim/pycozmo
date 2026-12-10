"""

Cozmo protocol low-level client and server connection.

"""

import select
import socket
import time
from collections import deque
from queue import Queue, Empty
from threading import Condition, Thread, Lock
from collections.abc import Callable
from typing import Any

from .logger import logger, logger_protocol
from .frame import Frame
from .protocol_ast import PacketType
from .protocol_base import Packet
from .protocol_utils import BinaryWriter
from .protocol_declaration import MAX_FRAME_PAYLOAD_SIZE, MAX_SEQ, OOB_SEQ
from .window import ReceiveWindow, SendWindow
from . import protocol_encoder
from . import event
from . import filter
from . import protocol_declaration
from . import exception


__all__ = [
    "ROBOT_ADDR",

    "ReceiveThread",
    "SendThread",
    "Connection",
]


#: Default robot address (IP, port).
ROBOT_ADDR = ("172.31.1.1", 5551)
#: Default server address (IP, port).
SERVER_ADDR = ("127.0.0.1", 5551)


class SendThread(Thread):
    """ Cozmo protocol connection send thread. """

    COLLECT_INTERVAL = 1/30 / 3
    ACK_TIMEOUT = 3 * 1/30
    # Pause after an unexpected error so that a persistent failure does not spin the CPU.
    ERROR_BACKOFF = 0.1
    # A persistent failure is logged with its traceback on the first occurrence and then every this many times.
    ERROR_LOG_EVERY = 100

    # These unsent commands must not be replayed after a stop jumps the queue.
    MOTION_PACKETS = (
        protocol_encoder.DriveWheels, protocol_encoder.TurnInPlace, protocol_encoder.TurnInPlaceAtSpeed,
        protocol_encoder.TurnInPlaceAtAngularSpeed, protocol_encoder.TurnToRecordedHeading,
        protocol_encoder.MoveLift, protocol_encoder.MoveHead, protocol_encoder.SetLiftHeight,
        protocol_encoder.SetHeadAngle, protocol_encoder.AnimBody, protocol_encoder.AnimHead,
        protocol_encoder.AnimLift, protocol_encoder.AppendPathSegLine, protocol_encoder.AppendPathSegArc,
        protocol_encoder.AppendPathSegPointTurn, protocol_encoder.TrimPath, protocol_encoder.ExecutePath,
        protocol_encoder.DockWithObject, protocol_encoder.GoalPose,
    )

    def __init__(self,
                 sock: socket.socket,
                 receiver_address: tuple[str, int] | None) -> None:
        super().__init__(daemon=True, name=SendThread.__name__)
        self.sock = sock
        self.lock = Lock()
        self.ready = Condition(self.lock)
        self.receiver_address = receiver_address
        self.server = receiver_address is None
        self.window = SendWindow(16, size=62, max_seq=MAX_SEQ)
        self.stop_flag = False
        self.queue: deque[Packet] = deque()
        self.pending_stop: protocol_encoder.StopAllMotors | None = None
        self.last_ack = 0
        self.retry_after: float | None = None
        self.disconnected = False
        # Number of sequence numbers allocated since the last reset, saturated at the sequence space size.
        self.sequenced_packets = 0
        # Number of unexpected errors in the send loop.
        self.errors = 0
        # Number of packets dropped because they could not be serialized.
        self.dropped_packets = 0
        # Number of packets received from the application layer.
        self.outgoing_packets = 0
        # Number of packets sent (includes resends).
        self.sent_packets = 0
        # Number of frames sent.
        self.sent_frames = 0
        # Number of discarded frames (e.g. socket buffer overruns).
        self.discarded_frames = 0
        # Number of bytes sent.
        self.sent_bytes = 0

    def stop(self) -> None:
        with self.ready:
            self.stop_flag = True
            self.ready.notify()
        self.join()

    def run(self) -> None:
        while not self.stop_flag:
            try:
                resend_pkts = self._resend_messages()
                new_pkts, last_ack = self._collect_messages()
                self._send_packets(resend_pkts + new_pkts, last_ack)
            except Exception:
                self._on_error()

    def _on_error(self) -> None:
        self.errors += 1
        if self.errors == 1 or self.errors % self.ERROR_LOG_EVERY == 0:
            logger.exception("Send thread failure ({} so far).".format(self.errors))
        else:
            logger.error("Send thread failure ({} so far).".format(self.errors))
        with self.ready:
            if not self.stop_flag:
                self.ready.wait(self.ERROR_BACKOFF)

    def _is_serializable(self, pkt: Packet) -> bool:
        # Called with the send lock held. A packet that cannot be serialized must never get a sequence number:
        # it would be resent forever and block every later packet, including a stop.
        try:
            Frame._encode_packet(pkt, BinaryWriter())
        except Exception:
            self.dropped_packets += 1
            logger.exception("Dropping a {} packet that cannot be serialized.".format(type(pkt).__name__))
            return False
        return True

    def _collect_messages(self) -> tuple[list[tuple[int, Packet]], int]:
        pkts: list[tuple[int, Packet]] = []
        deadline = time.perf_counter() + self.COLLECT_INTERVAL
        with self.ready:
            while not self.stop_flag and not self.disconnected:
                if self.pending_stop is not None and not self.window.is_full():
                    stop = self.pending_stop
                    pkts.append((self._sequence(stop), stop))
                    self.pending_stop = None
                    break  # Send this batch now rather than waiting for ordinary traffic.

                in_flight = (self.window.next_seq - self.window.expected_seq) % self.window.max_seq
                ordinary_limit = self.window.size - (0 if self.server else 1)
                if self.queue and in_flight < ordinary_limit:
                    pkt = self.queue.popleft()
                    if not self._is_serializable(pkt):
                        continue
                    if not self.server and isinstance(pkt, protocol_encoder.Ping):
                        self.outgoing_packets += 1
                        self._send_ping(pkt)
                    else:
                        pkts.append((self._sequence(pkt), pkt))
                        if not self.server and isinstance(pkt, protocol_encoder.Disconnect):
                            # Do not send further commands after disconnect.
                            self.disconnected = True
                    if time.perf_counter() >= deadline:
                        break
                elif pkts:
                    break
                else:
                    remaining = deadline - time.perf_counter()
                    if remaining <= 0:
                        break
                    self.ready.wait(remaining)
            if self.disconnected and not pkts and not self.stop_flag:
                self.ready.wait(max(0.0, deadline - time.perf_counter()))
            return pkts, self.last_ack

    def _sequence(self, pkt: Packet) -> int:
        # Called with the send lock held. Start the timeout even before the first ACK.
        seq = self.window.put(pkt)
        self.sequenced_packets = min(self.sequenced_packets + 1, self.window.max_seq)
        if self.retry_after is None:
            self.retry_after = time.perf_counter() + self.ACK_TIMEOUT
        self.outgoing_packets += 1
        return seq

    def _resend_messages(self) -> list[tuple[int, Packet]]:
        with self.lock:
            now = time.perf_counter()
            if self.retry_after is None or now < self.retry_after:
                return []
            self.retry_after = now + self.ACK_TIMEOUT
            return self.window.get()

    def _send_packets(self, pkts: list[tuple[int, Packet]], last_ack: int) -> None:
        to_frame: list[Packet] = []
        frame_len = 0
        first_seq = 0
        last_seq = 0
        for seq, pkt in pkts:

            # First packet in a frame?
            if not to_frame:
                first_seq = seq

            # Add to current frame.
            pktlen = 4 + len(pkt)
            if frame_len + pktlen < MAX_FRAME_PAYLOAD_SIZE:
                # Add to current frame.
                frame_len += pktlen
                to_frame.append(pkt)
            else:
                # Send current frame. It ends with the previous packet, not with this one.
                self._send_frame(to_frame, first_seq, last_seq, last_ack)
                # Start new frame.
                to_frame = [pkt]
                frame_len = pktlen
                first_seq = seq
            last_seq = seq

        if len(to_frame):
            # Send current frame.
            self._send_frame(to_frame, first_seq, last_seq, last_ack)

    def _send_ping(self, pkt: Packet) -> None:
        self.sent_packets += 1
        raw_frame = Frame(protocol_declaration.FrameType.PING, OOB_SEQ, OOB_SEQ, self.last_ack, [pkt]).to_bytes()
        self._send_raw_frame(raw_frame)

    def _send_frame(self, pkts: list[Packet], first_seq: int, seq: int, ack: int) -> None:
        self.sent_packets += len(pkts)
        # A server emulates the robot, so it sends robot frames.
        frame_type = protocol_declaration.FrameType.ROBOT if self.server else protocol_declaration.FrameType.ENGINE
        raw_frame = self._build_frame(pkts, first_seq, seq, ack, frame_type)
        self._send_raw_frame(raw_frame)

    @staticmethod
    def _build_frame(pkts: list[Packet], first_seq: int, seq: int, ack: int,
                     frame_type: protocol_declaration.FrameType = protocol_declaration.FrameType.ENGINE) -> bytes:
        # Errors propagate to run(), which logs them.
        return Frame(frame_type, first_seq, seq, ack, pkts).to_bytes()

    def _send_raw_frame(self, raw_frame: bytes) -> None:
        if self.receiver_address is None:
            # Server without a connected client.
            return
        try:
            self.sock.sendto(raw_frame, self.receiver_address)
            self.sent_frames += 1
            self.sent_bytes += len(raw_frame)
        except OSError:
            self.discarded_frames += 1

    def send(self, data: Packet) -> None:
        with self.ready:
            if isinstance(data, protocol_encoder.StopAllMotors) and not self.server:
                self.queue = deque(pkt for pkt in self.queue if not isinstance(pkt, self.MOTION_PACKETS))
                self.pending_stop = data
            else:
                self.queue.append(data)
            self.ready.notify()

    def is_plausible_ack(self, seq: int) -> bool:
        """
        Check whether a peer acknowledgement can refer to a packet sent in this session.

        Accepts OOB_SEQ (nothing acknowledged) and 0, the value the robot acknowledges before it has received
        anything (see docs/protocol.md). Rejects sequence numbers that have never been allocated since the last
        reset. Once the sequence space has wrapped, every valid sequence number is accepted.
        """
        if seq == OOB_SEQ or seq == 0:
            return True
        if not 0 <= seq < self.window.max_seq:
            return False
        with self.lock:
            if self.sequenced_packets >= self.window.max_seq:
                return True
            # Without a wrap, the allocated sequence numbers are exactly 0 .. next_seq - 1.
            return seq < self.window.next_seq

    def ack(self, seq: int, last_ack: int) -> None:
        with self.ready:
            previous = self.window.expected_seq
            self.window.acknowledge(seq)
            self.last_ack = last_ack
            if self.window.expected_seq != previous:
                self.retry_after = (
                    None if self.window.expected_seq == self.window.next_seq
                    else time.perf_counter() + self.ACK_TIMEOUT
                )
                self.ready.notify()

    def reset(self) -> None:
        with self.ready:
            self.window.reset()
            self.queue.clear()
            self.pending_stop = None
            self.disconnected = False
            self.sequenced_packets = 0
            self.last_ack = 0
            self.retry_after = None
            if self.server:
                self.receiver_address = None
            self.ready.notify()
        self.outgoing_packets = 0
        self.sent_packets = 0
        self.sent_frames = 0
        self.discarded_frames = 0
        self.sent_bytes = 0
        self.dropped_packets = 0


class ReceiveThread(Thread):
    """
    Cozmo protocol connection receive thread.

    The protocol has no authentication. On the client side, frames are only accepted from the robot address, while a
    session is open (between Connection.connect() and Connection.disconnect()), in the robot direction, and when
    their acknowledgement refers to a packet that was actually sent.
    """

    # Frame types that only the engine sends.
    ENGINE_FRAME_TYPES = (protocol_declaration.FrameType.ENGINE, protocol_declaration.FrameType.ENGINE_ACT)

    def __init__(self,
                 sock: socket.socket,
                 send_thread: SendThread,
                 sender_address: tuple[str, int] | None,
                 delivery_handler: Callable[[Packet], None],
                 buffer_size: int = 2048) -> None:
        super().__init__(daemon=True, name=ReceiveThread.__name__)
        self.sock = sock
        self.sender_address = sender_address
        self.server = sender_address is None
        self.window = ReceiveWindow(16, size=62, max_seq=MAX_SEQ)
        self.buffer_size = buffer_size
        self.stop_flag = False
        self.delivery_handler = delivery_handler
        self.send_thread = send_thread
        # Whether frames are accepted. Clients open the session in Connection.connect(). Servers accept frames from
        # the address of the last reset.
        self.session_open = self.server
        # Received bytes.
        self.received_bytes = 0
        # Number of discarded frames (e.g. unexpected source, decode failures, etc.).
        self.discarded_frames = 0
        # Number of received frames.
        self.received_frames = 0
        # Number of received packets (including duplicates, out-of-order, etc.).
        self.received_packets = 0
        # Number of packets, delivered to the application layer.
        self.delivered_packets = 0

    def stop(self) -> None:
        self.stop_flag = True
        self.join()

    def run(self) -> None:
        while not self.stop_flag:
            try:
                ready = select.select((self.sock,), (), (), 0.5)
                if not ready[0]:
                    continue

                raw_frame, address = self.sock.recvfrom(self.buffer_size)
                self.received_bytes += len(raw_frame)
            except Exception as e:
                self.discarded_frames += 1
                logger_protocol.error("Failed to receive frame. {}".format(e))
                continue

            try:
                frame = Frame.from_bytes(raw_frame)
            except Exception as e:
                self.discarded_frames += 1
                logger_protocol.error("Failed to decode frame. {}".format(e))
                continue

            try:
                if frame.type == protocol_declaration.FrameType.RESET:
                    self.handle_reset(address)
                elif self.sender_address:
                    if self.sender_address != address:
                        logger_protocol.debug("Received a UDP datagram from unexpected address {}.".format(address))
                    elif frame.type == protocol_declaration.FrameType.FIN:
                        self.handle_fin()
                    else:
                        self.handle_frame(frame)
                else:
                    logger_protocol.debug("Got unexpected {} from {}".format(frame.type, address))
            except Exception as e:
                logger_protocol.error("Failed to handle frame. {}".format(e))
                continue

    def handle_reset(self, address: tuple[str, int]) -> None:
        if not self.server:
            logger_protocol.debug("Got unexpected reset from {}.".format(address))
            return
        logger_protocol.debug("Got reset from {}.".format(address))
        self.sender_address = address
        self.reset()
        self.send_thread.reset()
        self.send_thread.receiver_address = address
        pkt = protocol_encoder.Connect()
        self.send_thread.send(pkt)
        self.deliver(pkt)

    def handle_fin(self) -> None:
        if not self.server:
            logger_protocol.debug("Got unexpected FIN.")
            return
        logger_protocol.debug("Got FIN.")
        self.disconnect()

    def disconnect(self) -> None:
        if not self.server:
            logger_protocol.debug("Got unexpected disconnect.")
            return
        self.sender_address = None
        self.reset()
        self.send_thread.reset()
        pkt = protocol_encoder.Disconnect()
        self.deliver(pkt)

    def accepts_frame(self, frame: Frame) -> bool:
        """ Check whether a frame from the expected address may be processed at all. """
        if not self.server:
            if not self.session_open:
                logger_protocol.debug("Ignoring a {} frame outside of a session.".format(frame.type))
                return False
            if frame.type in self.ENGINE_FRAME_TYPES:
                logger_protocol.debug("Ignoring a {} frame, which only the engine sends.".format(frame.type))
                return False
        if not self.send_thread.is_plausible_ack(frame.ack):
            logger_protocol.debug("Ignoring a {} frame that acknowledges unsent sequence number {}.".format(
                frame.type, frame.ack))
            return False
        return True

    def handle_frame(self, frame: Frame) -> None:
        if not self.accepts_frame(frame):
            self.discarded_frames += 1
            return
        self.received_frames += 1
        self.send_thread.ack(frame.ack, frame.seq)
        for pkt in frame.pkts:
            if isinstance(pkt, protocol_encoder.Disconnect):
                self.disconnect()
                return
            self.handle_pkt(pkt)
        self.deliver_sequence()

    def handle_pkt(self, pkt: Packet) -> None:
        self.received_packets += 1
        if pkt.is_oob():
            # Deliver out-of-band packets immediately.
            self.deliver(pkt)
        else:
            self.window.put(pkt.seq, pkt)

    def deliver_sequence(self) -> None:
        while True:
            pkt = self.window.get()
            if pkt is None:
                break
            self.deliver(pkt)

    def deliver(self, pkt: Packet) -> None:
        self.delivered_packets += 1
        self.delivery_handler(pkt)

    def reset(self) -> None:
        self.window.reset()
        self.received_bytes = 0
        self.discarded_frames = 0
        self.received_frames = 0
        self.received_packets = 0
        self.delivered_packets = 0


class Connection(Thread, event.Dispatcher):
    """ Cozmo protocol low-level connection implementing bot client and server sides. """

    IDLE = 1
    CONNECTING = 2
    CONNECTED = 3

    RUN_INTERVAL = 0.01
    PING_INTERVAL = 0.5
    STATS_INTERVAL = 60.0

    def __init__(self,
                 robot_addr: tuple[str, int] | None = None,
                 protocol_log_messages: list[str] | None = None,
                 server: bool = False) -> None:
        super().__init__(daemon=True, name=Connection.__name__)
        # Thread is an old-style class and does not propagate initialization.
        event.Dispatcher.__init__(self)
        self.robot_addr = robot_addr or (SERVER_ADDR if server else ROBOT_ADDR)
        self.server = server
        # Event queue.
        self.queue: Queue[tuple[Any, Any, dict[str, Any]]] = Queue()
        # Filters
        self.packet_type_filter = filter.Filter()
        self.packet_type_filter.deny_ids({PacketType.PING.value})
        self.packet_id_filter = filter.Filter()
        if protocol_log_messages:
            for i in protocol_log_messages:
                self.packet_id_filter.deny_ids(protocol_encoder.PACKETS_BY_GROUP[i])
        self.state = self.IDLE
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if server:
            self.sock.bind(self.robot_addr)
        self.sock.setblocking(False)
        self.send_thread = SendThread(self.sock, None if server else self.robot_addr)
        self.recv_thread = ReceiveThread(
            self.sock, self.send_thread, None if server else self.robot_addr, self._on_packet)
        self.stop_flag = False
        self.send_last = 0.0
        self.ping_last = 0.0
        self.stats_last = 0.0
        self.ping_counter = 0

    def start(self) -> None:
        logger.debug("Starting...")
        self.add_handler(event.EvtPacketReceived, self._on_packet_received)
        self.add_handler(protocol_encoder.Connect, self._on_connect)
        self.add_handler(protocol_encoder.Disconnect, self._on_disconnect)
        self.add_handler(protocol_encoder.Ping, self._on_ping)
        self.recv_thread.start()
        self.send_thread.start()
        super().start()

    def stop(self) -> None:
        logger.debug("Stopping...")
        self.stop_flag = True
        self.join()
        self.send_thread.stop()
        self.recv_thread.stop()
        self.sock.close()
        self.del_all_handlers()

    def _on_packet(self, pkt: Packet) -> None:
        self.queue.put((event.EvtPacketReceived, [pkt], {}))

    def run(self) -> None:
        while not self.stop_flag:
            try:
                evt, args, kwargs = self.queue.get(timeout=self.RUN_INTERVAL)
            except Empty:
                evt, args, kwargs = None, [], {}
            except Exception as e:
                logger.error("Failed to get from event queue. {}".format(e))
                continue

            if not self.server and self.state == self.CONNECTED:
                now = time.perf_counter()
                if now - self.ping_last > self.PING_INTERVAL:
                    self._send_ping()
                    self.ping_last = now
                if now - self.stats_last > self.STATS_INTERVAL:
                    self.log_stats()
                    self.stats_last = now

            if evt:
                try:
                    self.dispatch(evt, *args, **kwargs)
                except Exception as e:
                    logger.error("Failed to process event {}. {}".format(evt, e))

    def connect(self) -> None:
        if self.server:
            raise exception.InvalidOperation("connect() not available on server connections.")

        logger_protocol.debug("Connecting...")
        self.state = self.CONNECTING

        self.send_thread.reset()
        self.recv_thread.session_open = True

        frame = Frame(protocol_declaration.FrameType.RESET, 0, 0, OOB_SEQ, [])
        raw_frame = frame.to_bytes()
        try:
            self.sock.sendto(raw_frame, self.robot_addr)
        except OSError:
            pass

    def send(self, pkt: Packet) -> None:
        self.send_last = time.perf_counter()
        self.send_thread.send(pkt)
        if not self.packet_type_filter.filter(pkt.type.value) and not self.packet_id_filter.filter(pkt.id):
            logger_protocol.debug("Sent %s", pkt)

    def post_event(self, evt: Any, *args: Any, **kwargs: Any) -> None:
        self.queue.put((evt, args, kwargs))

    def disconnect(self) -> None:
        if self.server:
            raise exception.InvalidOperation("disconnect() not available on server connections.")
        logger_protocol.debug("Disconnecting...")
        if self.state != self.CONNECTED:
            return
        pkt = protocol_encoder.Disconnect()
        self.send(pkt)
        self.state = self.IDLE
        self.recv_thread.session_open = False

    def _send_ping(self) -> None:
        pkt = protocol_encoder.Ping(time.perf_counter(), self.ping_counter, 0)
        self.send(pkt)
        self.ping_counter += 1

    def _on_packet_received(self, pkt: Packet) -> None:
        if not self.packet_type_filter.filter(pkt.type.value) and not self.packet_id_filter.filter(pkt.id):
            logger_protocol.debug("Got  %s", pkt)
        self.dispatch(pkt.__class__, self, pkt)

    def _on_connect(self, cli: Any, pkt: protocol_encoder.Connect) -> None:
        del cli, pkt
        self.state = self.CONNECTED
        self.ping_counter = 0
        logger_protocol.debug("Connected.")

    def _on_disconnect(self, cli: Any, pkt: protocol_encoder.Disconnect) -> None:
        del cli, pkt
        self.state = self.IDLE
        if not self.server:
            self.recv_thread.session_open = False
        logger_protocol.debug("Disconnected.")

    def _on_ping(self, cli: Any, pkt: protocol_encoder.Ping) -> None:
        if self.server:
            self.send(pkt)
        else:
            # TODO: Calculate round-trip time
            pass

    def log_stats(self) -> None:
        logger_protocol.info("Recv: {}B, {}F (disc.), {}F, {}P, {}P ({:.02f}%); "
                             "Sent: {}P, {}P ({:.02f}%), {}F, {}F (disc.), {}B;".format(
                                self.recv_thread.received_bytes,
                                self.recv_thread.discarded_frames,
                                self.recv_thread.received_frames,
                                self.recv_thread.received_packets,
                                self.recv_thread.delivered_packets,
                                self.recv_thread.delivered_packets / (self.recv_thread.received_packets or 1) * 100.0,
                                self.send_thread.outgoing_packets,
                                self.send_thread.sent_packets,
                                self.send_thread.outgoing_packets / (self.send_thread.sent_packets or 1) * 100.0,
                                self.send_thread.sent_frames,
                                self.send_thread.discarded_frames,
                                self.send_thread.sent_bytes))
