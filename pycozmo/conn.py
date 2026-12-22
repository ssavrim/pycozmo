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
from .protocol_declaration import MAX_ENGINE_FRAME_PAYLOAD_SIZE, MAX_SEQ, OOB_SEQ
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
    RETRANSMIT_INTERVAL = 1 / 30
    ACK_TIMEOUT = 3 * RETRANSMIT_INTERVAL
    # Pause after an unexpected error so that a persistent failure does not spin the CPU.
    ERROR_BACKOFF = 0.1
    # A persistent failure is logged with its traceback on the first occurrence and then every this many times.
    ERROR_LOG_EVERY = 100

    # These unsent commands must not be replayed after a stop jumps the queue.
    MOTION_PACKETS = (
        protocol_encoder.DriveWheels, protocol_encoder.TurnInPlace, protocol_encoder.DriveArc,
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
        self._sequenced_at: deque[float] = deque()
        self.retry_after: float | None = None
        self.disconnected = False
        # Number of sequence numbers allocated since the last reset, saturated at the sequence space size.
        self.sequenced_packets = 0
        # First sequence number of the window that has not been handed to the socket yet. Every sequence number from
        # window.expected_seq up to, but excluding, this one has been sent at least once in this session. Only those
        # can be acknowledged.
        self.transmitted_seq = 0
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
        """ Stop the thread and wait for it to finish. """
        with self.ready:
            self.stop_flag = True
            self.ready.notify()
        self.join()

    def run(self) -> None:
        while not self.stop_flag:
            try:
                resend_pkts = self._resend_messages()
                new_pkts, last_ack = self._collect_messages(wait=not resend_pkts)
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

    def _collect_messages(self, *, wait: bool = True) -> tuple[list[tuple[int, Packet]], int]:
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
                    # Packets are checked in send(). Check again in case a packet was modified after it was queued.
                    if not self._is_serializable(pkt):
                        pass
                    else:
                        pkts.append((self._sequence(pkt), pkt))
                        if not self.server and isinstance(pkt, protocol_encoder.Disconnect):
                            # Do not send further commands after disconnect.
                            self.disconnected = True
                    # Also on failures: return regularly so that the lock is released and a stop can be registered.
                    if time.perf_counter() >= deadline:
                        break
                elif pkts or not wait:
                    break
                else:
                    remaining = self._remaining_wait(deadline)
                    if remaining <= 0:
                        break
                    self.ready.wait(remaining)
            if wait and self.disconnected and not pkts and not self.stop_flag:
                self.ready.wait(self._remaining_wait(deadline))
            return pkts, self.last_ack

    def _remaining_wait(self, deadline: float) -> float:
        if self.retry_after is not None:
            deadline = min(deadline, self.retry_after)
        return max(0.0, deadline - time.perf_counter())

    def _sequence(self, pkt: Packet) -> int:
        # Called with the send lock held. Start the timeout even before the first ACK.
        seq = self.window.put(pkt)
        self.sequenced_packets = min(self.sequenced_packets + 1, self.window.max_seq)
        # Sequencing approximates the first socket send in this iteration. Keep timestamps in window order.
        now = time.perf_counter()
        self._sequenced_at.append(now)
        if self.retry_after is None:
            self.retry_after = now + self.ACK_TIMEOUT
        self.outgoing_packets += 1
        return seq

    def _resend_messages(self) -> list[tuple[int, Packet]]:
        with self.lock:
            now = time.perf_counter()
            if self.retry_after is None or now < self.retry_after:
                return []
            self.retry_after = now + self.RETRANSMIT_INTERVAL
            return self.window.get()

    def _send_packets(self, pkts: list[tuple[int, Packet]], last_ack: int) -> None:
        to_frame: list[Packet] = []
        frame_len = 0
        first_seq = 0
        frame_seq = 0
        for seq, pkt in pkts:

            # First packet in a frame?
            if not to_frame:
                first_seq = seq

            # Add to current frame.
            pktlen = 4 + len(pkt)
            if frame_len + pktlen < MAX_ENGINE_FRAME_PAYLOAD_SIZE:
                # Add to current frame.
                frame_len += pktlen
                to_frame.append(pkt)
            else:
                # Send current frame. seq belongs to the packet that starts the next frame.
                if to_frame:
                    self._send_frame(to_frame, first_seq, frame_seq, last_ack)
                # Start new frame.
                to_frame = [pkt]
                frame_len = pktlen
                first_seq = seq
            frame_seq = seq

        if len(to_frame):
            # Send current frame.
            self._send_frame(to_frame, first_seq, frame_seq, last_ack)

    def _send_ping(self, pkt: Packet) -> None:
        self.sent_packets += 1
        raw_frame = Frame(protocol_declaration.FrameType.PING, OOB_SEQ, OOB_SEQ, self.last_ack, [pkt]).to_bytes()
        self._send_raw_frame(raw_frame)

    def _send_frame(self, pkts: list[Packet], first_seq: int, seq: int, ack: int) -> None:
        self.sent_packets += len(pkts)
        # A server emulates the robot, so it sends robot frames.
        frame_type = protocol_declaration.FrameType.ROBOT if self.server else protocol_declaration.FrameType.ENGINE
        raw_frame = self._build_frame(pkts, first_seq, seq, ack, frame_type)
        # Hold the lock so that an acknowledgement is never checked between the transmission and its recording.
        with self.lock:
            if self._send_raw_frame(raw_frame):
                self._record_transmission(pkts, first_seq)

    def _record_transmission(self, pkts: list[Packet], first_seq: int) -> None:
        # Called with the send lock held, after the frame has been handed to the socket. Only packets that are still
        # waiting for an acknowledgement in this session count, and only contiguously: a sequence number that failed
        # to be sent stays unacknowledgeable, and so do the ones after it, until a resend succeeds.
        for i, pkt in enumerate(pkts):
            seq = (first_seq + i) % self.window.max_seq
            if seq != self.transmitted_seq:
                continue
            if self.window.is_out_of_order(seq) or self.window.window[seq % self.window.size] is not pkt:
                # Acknowledged meanwhile, or sent from a window that has been reset since.
                break
            self.transmitted_seq = (seq + 1) % self.window.max_seq

    @staticmethod
    def _build_frame(pkts: list[Packet], first_seq: int, seq: int, ack: int,
                     frame_type: protocol_declaration.FrameType = protocol_declaration.FrameType.ENGINE) -> bytes:
        # Errors propagate to run(), which logs them.
        return Frame(frame_type, first_seq, seq, ack, pkts).to_bytes()

    def _send_raw_frame(self, raw_frame: bytes) -> bool:
        """ Hand a frame to the socket. Return whether it was accepted. """
        if self.receiver_address is None:
            # Server without a connected client.
            return False
        try:
            self.sock.sendto(raw_frame, self.receiver_address)
            self.sent_frames += 1
            self.sent_bytes += len(raw_frame)
        except OSError:
            self.discarded_frames += 1
            return False
        return True

    def send(self, data: Packet) -> None:
        """ Queue a packet for sending. """
        # Reject a packet that cannot be serialized in the calling thread, without the send lock. Otherwise a backlog
        # of such packets could be checked one by one with the lock held, delaying a stop.
        if not self._is_serializable(data):
            return
        if not self.server and isinstance(data, protocol_encoder.Ping):
            # Send pings right away, even when the send window is full. The robot drops the connection when it accepts
            # no packets for 5 seconds, and pings count.
            if not self.disconnected:
                self.outgoing_packets += 1
                self._send_ping(data)
            return
        with self.ready:
            if isinstance(data, protocol_encoder.StopAllMotors) and not self.server:
                self.queue = deque(pkt for pkt in self.queue if not isinstance(pkt, self.MOTION_PACKETS))
                self.pending_stop = data
            else:
                self.queue.append(data)
            self.ready.notify()

    # Outcomes of the check of a peer acknowledgement.
    ACK_APPLY = "apply"
    ACK_IGNORE = "ignore"
    ACK_REJECT = "reject"

    def _classify_ack(self, seq: int) -> str:
        # Called with the send lock held.
        if seq == OOB_SEQ:
            # Nothing acknowledged.
            return self.ACK_IGNORE
        if not 0 <= seq < self.window.max_seq:
            return self.ACK_REJECT
        max_seq = self.window.max_seq
        distance = (seq - self.window.expected_seq) % max_seq
        if distance < (self.transmitted_seq - self.window.expected_seq) % max_seq:
            # A packet that has been sent and is waiting for an acknowledgement.
            return self.ACK_APPLY
        if seq == 0:
            # The robot acknowledges 0 before it has received anything (see docs/protocol.md). It must not retire
            # sequence number 0 before that packet has been sent.
            return self.ACK_IGNORE
        if distance < (self.window.next_seq - self.window.expected_seq) % max_seq:
            # Allocated, but never handed to the socket: the peer cannot have received it.
            return self.ACK_REJECT
        if self.sequenced_packets >= max_seq:
            # After a wrap, every sequence number outside the window was sent and acknowledged before.
            return self.ACK_IGNORE
        # Without a wrap, the sequence numbers below the window were sent and acknowledged; the ones at or after
        # next_seq were never allocated.
        return self.ACK_IGNORE if seq < self.window.expected_seq else self.ACK_REJECT

    def is_plausible_ack(self, seq: int) -> bool:
        """
        Check whether a peer acknowledgement can refer to a packet sent in this session.

        Accepts OOB_SEQ (nothing acknowledged), 0, the value the robot acknowledges before it has received anything
        (see docs/protocol.md), sequence numbers that have been handed to the socket, and, once acknowledged, older
        ones. Rejects sequence numbers that have not been sent since the last reset.
        """
        with self.lock:
            return self._classify_ack(seq) != self.ACK_REJECT

    def accept_ack(self, seq: int) -> bool:
        """
        Check and apply a peer acknowledgement atomically.

        Returns False, without any change, if the acknowledgement is not plausible (see is_plausible_ack()).
        Otherwise retires the acknowledged packets that have been sent and returns True.
        """
        with self.ready:
            outcome = self._classify_ack(seq)
            if outcome == self.ACK_APPLY:
                self._apply_ack(seq)
            return outcome != self.ACK_REJECT

    def _apply_ack(self, seq: int) -> None:
        # Called with the send lock held, for a sequence number that has been sent.
        previous = self.window.expected_seq
        self.window.acknowledge(seq)
        if self.window.expected_seq != previous:
            retired = (self.window.expected_seq - previous) % self.window.max_seq
            for _ in range(min(retired, len(self._sequenced_at))):
                self._sequenced_at.popleft()
            if self._sequenced_at:
                # The previous deadline is either the last retry plus one interval or an older packet's
                # timeout. The latter cannot exceed the new oldest packet's timeout.
                timeout = self._sequenced_at[0] + self.ACK_TIMEOUT
                self.retry_after = timeout if self.retry_after is None else max(self.retry_after, timeout)
            else:
                self.retry_after = None
            self.ready.notify()

    def set_last_ack(self, last_ack: int) -> None:
        """ Set the peer sequence number that outgoing frames acknowledge. """
        with self.lock:
            self.last_ack = last_ack

    def ack(self, seq: int, last_ack: int) -> None:
        """
        Apply a peer acknowledgement and set the peer sequence number that outgoing frames acknowledge.

        Only packets that have been sent are retired.
        """
        with self.ready:
            if self._classify_ack(seq) == self.ACK_APPLY:
                self._apply_ack(seq)
            self.last_ack = last_ack

    def reset(self) -> None:
        """ Reset the send window and acknowledgements, e.g. on a new connection. """
        with self.ready:
            self.window.reset()
            self._sequenced_at.clear()
            self.queue.clear()
            self.pending_stop = None
            self.disconnected = False
            self.sequenced_packets = 0
            self.transmitted_seq = 0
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

    # Frame types that only the engine sends. The robot answers pings with a Ping packet inside a ROBOT frame.
    ENGINE_FRAME_TYPES = (
        protocol_declaration.FrameType.ENGINE,
        protocol_declaration.FrameType.ENGINE_ACT,
        protocol_declaration.FrameType.PING,
    )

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
        # Session number, changed whenever a client session opens or closes. Packets are tagged with it so that a
        # packet accepted in one session is not dispatched in another one.
        self.session = 0
        # Session in which the frame being handled was accepted.
        self.frame_session = 0
        # Last peer sequence number delivered in order since the last reset, if any.
        self.in_order_seq: int | None = None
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
        """ Stop the thread and wait for it to finish. """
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
        """ Handle a reset frame, which starts a new connection on server connections. """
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
        """ Handle a FIN frame, which ends the connection on server connections. """
        if not self.server:
            logger_protocol.debug("Got unexpected FIN.")
            return
        logger_protocol.debug("Got FIN.")
        self.disconnect()

    def disconnect(self) -> None:
        """ End the connection on server connections. """
        if not self.server:
            logger_protocol.debug("Got unexpected disconnect.")
            return
        self.sender_address = None
        self.reset()
        self.send_thread.reset()
        pkt = protocol_encoder.Disconnect()
        self.deliver(pkt)

    def open_session(self) -> None:
        """ Start accepting frames in a new client session. """
        self.session += 1
        self.session_open = True

    def close_session(self) -> None:
        """ Stop accepting frames. Packets accepted in the closed session are no longer current. """
        self.session_open = False
        self.session += 1

    def is_current_session(self, session: int) -> bool:
        """ Check whether packets accepted in a session may still be dispatched. """
        return self.server or (self.session_open and session == self.session)

    def accepts_frame(self, frame: Frame) -> bool:
        """ Check whether a frame from the expected address may be processed, regardless of its acknowledgement. """
        if not self.server:
            if not self.session_open:
                logger_protocol.debug("Ignoring a {} frame outside of a session.".format(frame.type))
                return False
            if frame.type in self.ENGINE_FRAME_TYPES:
                logger_protocol.debug("Ignoring a {} frame, which only the engine sends.".format(frame.type))
                return False
        return True

    def handle_frame(self, frame: Frame) -> None:
        """ Handle a received frame, acknowledging it and processing its packets. """
        # Read the session before checking that it is open, so that a session change during handling is detected.
        self.frame_session = self.session
        if not self.accepts_frame(frame):
            self.discarded_frames += 1
            return
        # Check and apply the acknowledgement atomically, so that it can only retire packets that have been sent.
        if not self.send_thread.accept_ack(frame.ack):
            logger_protocol.debug("Ignoring a {} frame that acknowledges unsent sequence number {}.".format(
                frame.type, frame.ack))
            self.discarded_frames += 1
            return
        self.received_frames += 1
        for pkt in frame.pkts:
            if isinstance(pkt, protocol_encoder.Disconnect):
                self.disconnect()
                return
            self.handle_pkt(pkt)
        self.deliver_sequence()
        last_ack = self.cumulative_ack(frame.seq)
        if last_ack is not None:
            self.send_thread.set_last_ack(last_ack)

    def cumulative_ack(self, seq: int) -> int | None:
        """
        Return the peer sequence number to acknowledge after a frame that ends with seq, or None to keep the
        previous one.

        This is the last sequence number delivered in order. Normally it is seq itself. After a lost frame or a packet
        that could not be decoded, it stays before the gap, so that the peer resends the missing packet, and a resent
        older frame does not move it back. A frame without sequenced packets (seq is OOB_SEQ) is acknowledged with seq,
        as before.
        """
        if not self.window.is_valid_seq(seq):
            return seq
        return self.in_order_seq

    def handle_pkt(self, pkt: Packet) -> None:
        """ Deliver an out-of-band packet, or put a packet in the receive window. """
        self.received_packets += 1
        if pkt.is_oob():
            # Deliver out-of-band packets immediately.
            self.deliver(pkt)
        else:
            self.window.put(pkt.seq, pkt)

    def deliver_sequence(self) -> None:
        """ Deliver the packets that are next in sequence from the receive window. """
        while True:
            pkt = self.window.get()
            if pkt is None:
                break
            self.in_order_seq = (self.window.expected_seq - 1) % self.window.max_seq
            self.deliver(pkt)

    def deliver(self, pkt: Packet) -> None:
        """ Deliver a packet to the connection. """
        self.delivered_packets += 1
        self.delivery_handler(pkt)

    def reset(self) -> None:
        """ Reset the receive window and statistics. """
        self.window.reset()
        self.in_order_seq = None
        self.received_bytes = 0
        self.discarded_frames = 0
        self.received_frames = 0
        self.received_packets = 0
        self.delivered_packets = 0


class _SessionPacket:
    """ Event queue key of a received packet, tagged with the receive session in which it was accepted. """

    __slots__ = ("session",)

    def __init__(self, session: int) -> None:
        self.session = session


class Connection(Thread, event.Dispatcher):
    """ Cozmo protocol low-level connection implementing bot client and server sides. """

    IDLE = 1
    CONNECTING = 2
    CONNECTED = 3

    # Longest time to wait for an event before checking whether to send a ping.
    RUN_INTERVAL = 0.1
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
        """ Stop the connection and its threads, and close the socket. """
        logger.debug("Stopping...")
        self.stop_flag = True
        self.join()
        self.send_thread.stop()
        self.recv_thread.stop()
        self.sock.close()
        self.del_all_handlers()

    def _on_packet(self, pkt: Packet) -> None:
        # Called by the receive thread.
        self.queue.put((_SessionPacket(self.recv_thread.frame_session), [pkt], {}))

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

            if isinstance(evt, _SessionPacket):
                if not self.recv_thread.is_current_session(evt.session):
                    # Accepted before the session closed: e.g. a Connect must not turn an idle connection on again.
                    logger_protocol.debug("Dropping a {} packet from a closed session.".format(type(args[0]).__name__))
                    continue
                evt = event.EvtPacketReceived

            if evt:
                try:
                    self.dispatch(evt, *args, **kwargs)
                except Exception as e:
                    logger.error("Failed to process event {}. {}".format(evt, e))

    def connect(self) -> None:
        """ Connect to the robot. Connect is dispatched when the robot accepts the connection. """
        if self.server:
            raise exception.InvalidOperation("connect() not available on server connections.")

        logger_protocol.debug("Connecting...")
        self.state = self.CONNECTING

        # Packets of a previous session must not be dispatched in the new one.
        self.recv_thread.close_session()
        self.send_thread.reset()
        self.recv_thread.open_session()

        frame = Frame(protocol_declaration.FrameType.RESET, 0, 0, OOB_SEQ, [])
        raw_frame = frame.to_bytes()
        try:
            self.sock.sendto(raw_frame, self.robot_addr)
        except OSError:
            pass

    def send(self, pkt: Packet) -> None:
        """ Send a packet. """
        self.send_thread.send(pkt)
        if not self.packet_type_filter.filter(pkt.type.value) and not self.packet_id_filter.filter(pkt.id):
            logger_protocol.debug("Sent %s", pkt)

    def post_event(self, evt: Any, *args: Any, **kwargs: Any) -> None:
        """ Queue an event for dispatching from the connection thread. """
        self.queue.put((evt, args, kwargs))

    def disconnect(self) -> None:
        """ Disconnect from the robot. """
        if self.server:
            raise exception.InvalidOperation("disconnect() not available on server connections.")
        logger_protocol.debug("Disconnecting...")
        if self.state != self.CONNECTED:
            return
        pkt = protocol_encoder.Disconnect()
        self.send(pkt)
        self.state = self.IDLE
        self.recv_thread.close_session()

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
            self.recv_thread.close_session()
        logger_protocol.debug("Disconnected.")

    def _on_ping(self, cli: Any, pkt: protocol_encoder.Ping) -> None:
        if self.server:
            self.send(pkt)
        else:
            # TODO: Calculate round-trip time
            pass

    def log_stats(self) -> None:
        """ Log send and receive statistics. """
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
