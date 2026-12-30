"""Offline checks of the send-loop error handling and of which received frames the transport accepts."""

import logging
import struct
import time
from unittest.mock import Mock
from typing import Any

import pytest

from pycozmo import conn, event
from pycozmo import protocol_encoder as packets
from pycozmo.frame import Frame
from pycozmo.protocol_base import Packet
from pycozmo.protocol_declaration import FRAME_ID, FrameType, OOB_SEQ, PacketType


class Unserializable(packets.SetRobotVolume):
    """ A packet whose encoding fails, standing in for any serialization bug. """

    def to_writer(self, writer: Any) -> None:
        raise ValueError("cannot encode")


@pytest.fixture
def client() -> Any:
    connection = conn.Connection()
    delivered: list[Packet] = []
    connection.recv_thread.delivery_handler = delivered.append
    connection.sock.close()
    wire = Mock()
    connection.sock = wire
    connection.send_thread.sock = wire
    yield connection, delivered


def robot_state() -> Any:
    return packets.RobotState(cliff_data_raw=(0, 0, 0, 0))


def robot_frame(pkts: Any, ack: Any = OOB_SEQ, first_seq: Any = 0, frame_type: Any = FrameType.ROBOT) -> Any:
    reliable = sum(not pkt.is_oob() for pkt in pkts)
    if reliable:
        seq = first_seq + reliable - 1
    else:
        first_seq = seq = OOB_SEQ
    return Frame.from_bytes(Frame(frame_type, first_seq, seq, ack, pkts).to_bytes())


def sent_frames(wire: Any) -> Any:
    return [Frame.from_bytes(call.args[0]) for call in wire.sendto.call_args_list]


# Send thread (P1-4).

def test_send_loop_logs_failures_and_backs_off(caplog: Any, monkeypatch: Any) -> None:
    sender = conn.SendThread(Mock(), ("127.0.0.1", 9))
    calls = []

    def fail() -> None:
        calls.append(time.perf_counter())
        raise RuntimeError("boom")

    monkeypatch.setattr(sender, "_resend_messages", fail)
    with caplog.at_level(logging.ERROR, logger="pycozmo.general"):
        sender.start()
        time.sleep(0.35)
        sender.stop()
    assert sender.errors == len(calls)
    # Without a pause the loop would spin thousands of times.
    assert 1 <= len(calls) <= 0.35 / sender.ERROR_BACKOFF + 2
    assert any("Send thread failure" in r.getMessage() and r.exc_info for r in caplog.records)


def test_send_loop_survives_a_failure_and_keeps_sending(monkeypatch: Any) -> Any:
    wire = Mock()
    sender = conn.SendThread(wire, ("127.0.0.1", 9))
    real_resend = sender._resend_messages
    failures = [RuntimeError("boom")]

    def resend_once_failing() -> Any:
        if failures:
            raise failures.pop()
        return real_resend()

    monkeypatch.setattr(sender, "_resend_messages", resend_once_failing)
    sender.start()
    try:
        sender.send(packets.SetRobotVolume(3))
        deadline = time.perf_counter() + 2.0
        while not wire.sendto.called and time.perf_counter() < deadline:
            time.sleep(0.01)
    finally:
        sender.stop()
    assert sender.errors == 1
    assert isinstance(sent_frames(wire)[0].pkts[0], packets.SetRobotVolume)


def test_unserializable_packet_is_dropped_without_a_sequence_number(client: Any, caplog: Any) -> None:
    connection, _ = client
    sender = connection.send_thread
    with caplog.at_level(logging.ERROR, logger="pycozmo.general"):
        connection.send(Unserializable(1))
        connection.send(packets.SetRobotVolume(2))
        pkts, last_ack = sender._collect_messages()
    assert [type(pkt) for _, pkt in pkts] == [packets.SetRobotVolume]
    assert pkts[0][0] == 0
    assert sender.dropped_packets == 1
    assert "Unserializable" in caplog.text
    sender._send_packets(pkts, last_ack)
    assert [type(pkt) for pkt in sent_frames(connection.sock)[0].pkts] == [packets.SetRobotVolume]


def test_stop_still_jumps_the_queue(client: Any) -> None:
    connection, _ = client
    sender = connection.send_thread
    connection.send(packets.DriveWheels())
    connection.send(packets.SetRobotVolume(2))
    connection.send(packets.StopAllMotors())
    pkts, _ = sender._collect_messages()
    assert isinstance(pkts[0][1], packets.StopAllMotors)


def test_server_sends_robot_frames() -> None:
    wire = Mock()
    sender = conn.SendThread(wire, None)
    sender.receiver_address = ("127.0.0.1", 9)
    sender.send(packets.Connect())
    sender._send_packets(*sender._collect_messages())
    assert sent_frames(wire)[0].type == FrameType.ROBOT


def test_client_sends_engine_frames(client: Any) -> None:
    connection, _ = client
    connection.send(packets.SetRobotVolume(2))
    connection.send_thread._send_packets(*connection.send_thread._collect_messages())
    assert sent_frames(connection.sock)[0].type == FrameType.ENGINE


# Receive thread (P1-5).

def test_frames_are_ignored_before_connect(client: Any) -> None:
    connection, delivered = client
    receiver = connection.recv_thread
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    receiver.handle_frame(robot_frame([robot_state()]))
    assert delivered == []
    assert receiver.discarded_frames == 2

    connection.connect()
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    assert [type(pkt) for pkt in delivered] == [packets.Connect]


def test_frames_are_ignored_after_disconnect(client: Any) -> None:
    connection, delivered = client
    receiver = connection.recv_thread
    connection.connect()
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    connection.state = connection.CONNECTED
    connection.disconnect()
    receiver.handle_frame(robot_frame([robot_state()]))
    receiver.handle_frame(robot_frame([packets.Connect()], first_seq=1))
    assert [type(pkt) for pkt in delivered] == [packets.Connect]


@pytest.mark.parametrize("frame_type", [FrameType.ENGINE, FrameType.ENGINE_ACT])
def test_client_ignores_engine_direction_frames(client: Any, frame_type: Any) -> None:
    connection, delivered = client
    connection.connect()
    if frame_type == FrameType.ENGINE_ACT:
        frame = robot_frame([packets.SetRobotVolume(1)], frame_type=frame_type)
    else:
        frame = robot_frame([packets.Connect(), robot_state()], frame_type=frame_type)
    connection.recv_thread.handle_frame(frame)
    assert delivered == []
    assert connection.recv_thread.discarded_frames == 1


def test_server_accepts_engine_frames() -> None:
    delivered: list[Packet] = []
    receiver = conn.ReceiveThread(Mock(), conn.SendThread(Mock(), None), None, delivered.append)
    receiver.handle_frame(robot_frame([packets.SetRobotVolume(1)], frame_type=FrameType.ENGINE))
    assert [type(pkt) for pkt in delivered] == [packets.SetRobotVolume]


def test_ack_of_a_never_sent_sequence_number_is_rejected(client: Any) -> None:
    connection, delivered = client
    sender = connection.send_thread
    connection.connect()
    connection.send(packets.SetRobotVolume(1))
    sender._send_packets(*sender._collect_messages())
    connection.send(packets.StopAllMotors())
    sender._send_packets(*sender._collect_messages())
    assert sender.window.next_seq == 2

    # Sequence numbers 2 and beyond were never sent: the frame, including its RobotState, is dropped.
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=2))
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=1000))
    assert delivered == []
    assert sender.window.expected_seq == 0
    assert len(sender.window.get()) == 2

    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=1))
    assert [type(pkt) for pkt in delivered] == [packets.RobotState]
    assert sender.window.get() == []


def test_initial_and_out_of_band_acks_are_accepted(client: Any) -> None:
    connection, delivered = client
    connection.connect()
    # docs/protocol.md: the robot answers a reset with ack 0 before it has received any packet.
    connection.recv_thread.handle_frame(robot_frame([packets.Connect()], ack=0))
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=OOB_SEQ))
    assert [type(pkt) for pkt in delivered] == [packets.Connect, packets.RobotState]


def test_plausible_ack_after_the_sequence_space_wraps() -> None:
    sender = conn.SendThread(Mock(), ("127.0.0.1", 9))
    assert not sender.is_plausible_ack(500)
    sender.sequenced_packets = sender.window.max_seq
    assert sender.is_plausible_ack(500)
    assert not sender.is_plausible_ack(sender.window.max_seq)


def test_ack_cannot_retire_a_stop_before_it_is_sent(client: Any) -> None:
    connection, delivered = client
    sender = connection.send_thread
    connection.connect()
    connection.send(packets.SetRobotVolume(1))
    sender._send_packets(*sender._collect_messages())
    connection.send(packets.StopAllMotors())
    batch = sender._collect_messages()
    assert sender.window.next_seq == 2

    # The stop has a sequence number but has not been handed to the socket: an ACK for it is forged.
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=1))
    assert delivered == []
    assert [seq for seq, _ in sender.window.get()] == [0, 1]
    # An ACK of what was sent is applied, and the stop stays in the window.
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=0))
    assert [seq for seq, _ in sender.window.get()] == [1]

    sender._send_packets(*batch)
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=1))
    assert sender.window.get() == []
    assert len(delivered) == 2


def test_ack_cannot_retire_a_stop_whose_transmission_failed(client: Any) -> None:
    connection, _ = client
    sender = connection.send_thread
    connection.connect()
    connection.sock.sendto.side_effect = OSError("no buffer space")
    connection.send(packets.StopAllMotors())
    sender._send_packets(*sender._collect_messages())
    assert sender.discarded_frames == 1

    # Acknowledging 0 before it was sent is the initial robot ACK: the frame is accepted, the stop is kept.
    assert sender.accept_ack(0)
    assert len(sender.window.get()) == 1
    assert not sender.accept_ack(1)
    # Also through the backward-compatible API.
    sender.ack(0, 0)
    assert len(sender.window.get()) == 1

    # The resend reaches the socket; only then can the ACK retire the stop.
    connection.sock.sendto.side_effect = None
    sender._send_packets(sender.window.get(), sender.last_ack)
    assert sender.accept_ack(0)
    assert sender.window.get() == []


def test_initial_ack_zero_does_not_retire_the_first_queued_command(client: Any) -> None:
    connection, delivered = client
    sender = connection.send_thread
    connection.connect()
    connection.send(packets.StopAllMotors())
    batch = sender._collect_messages()
    assert batch[0][0][0] == 0

    # The robot's Connect acknowledges 0 before it has received anything: accepted, but nothing is retired.
    connection.recv_thread.handle_frame(robot_frame([packets.Connect()], ack=0))
    assert [type(pkt) for pkt in delivered] == [packets.Connect]
    assert len(sender.window.get()) == 1

    sender._send_packets(*batch)
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=0))
    assert sender.window.get() == []


def test_frame_built_before_a_reset_is_not_acknowledgeable(client: Any) -> None:
    connection, _ = client
    sender = connection.send_thread
    connection.connect()
    connection.send(packets.SetRobotVolume(1))
    batch = sender._collect_messages()
    connection.connect()
    sender._send_packets(*batch)
    assert sender.transmitted_seq == 0


def test_client_ignores_standalone_ping_frames(client: Any) -> None:
    connection, delivered = client
    connection.connect()
    ping = packets.Ping(1.0, 1, 0)
    raw = Frame(FrameType.PING, OOB_SEQ, OOB_SEQ, 0, [ping]).to_bytes()
    connection.recv_thread.handle_frame(Frame.from_bytes(raw))
    assert delivered == []
    assert connection.recv_thread.discarded_frames == 1

    # The robot answers pings with a Ping packet inside a ROBOT frame.
    connection.recv_thread.handle_frame(robot_frame([ping], ack=0))
    assert [type(pkt) for pkt in delivered] == [packets.Ping]


def test_server_accepts_standalone_ping_frames() -> None:
    delivered: list[Packet] = []
    receiver = conn.ReceiveThread(Mock(), conn.SendThread(Mock(), None), None, delivered.append)
    ping = packets.Ping(1.0, 1, 0)
    receiver.handle_frame(Frame.from_bytes(Frame(FrameType.PING, OOB_SEQ, OOB_SEQ, 0, [ping]).to_bytes()))
    assert [type(pkt) for pkt in delivered] == [packets.Ping]


class _Stop:
    """ Event that ends a manual run of the connection loop. """


def run_queued_events(connection: Any) -> None:
    """ Process the event queue of a connection in the calling thread, until it is empty. """
    connection.add_handler(_Stop, lambda *args: setattr(connection, "stop_flag", True))
    connection.post_event(_Stop)
    connection.run()
    connection.stop_flag = False


@pytest.fixture
def dispatching_client() -> Any:
    """ A client whose received packets go through the event queue, as in a started connection. """
    connection = conn.Connection()
    connection.sock.close()
    wire = Mock()
    connection.sock = wire
    connection.send_thread.sock = wire
    connection.add_handler(event.EvtPacketReceived, connection._on_packet_received)
    connection.add_handler(packets.Connect, connection._on_connect)
    connection.add_handler(packets.Disconnect, connection._on_disconnect)
    dispatched: list[Packet] = []
    connection.add_handler(packets.Connect, lambda cli, pkt: dispatched.append(pkt))
    connection.add_handler(packets.RobotState, lambda cli, pkt: dispatched.append(pkt))
    yield connection, dispatched


def test_packets_queued_before_disconnect_are_not_dispatched(dispatching_client: Any) -> None:
    connection, dispatched = dispatching_client
    connection.connect()
    connection.recv_thread.handle_frame(robot_frame([packets.Connect()], ack=0))
    run_queued_events(connection)
    assert connection.state == connection.CONNECTED

    # Accepted while connected, but still queued when the application disconnects.
    connection.recv_thread.handle_frame(robot_frame([robot_state(), packets.Connect()], first_seq=1))
    assert connection.queue.qsize() == 2
    connection.disconnect()
    run_queued_events(connection)
    assert [type(pkt) for pkt in dispatched] == [packets.Connect]
    assert connection.state == connection.IDLE


def test_packets_of_a_previous_session_are_not_dispatched_in_a_new_one(dispatching_client: Any) -> None:
    connection, dispatched = dispatching_client
    connection.connect()
    connection.recv_thread.handle_frame(robot_frame([packets.Connect()], ack=0))
    connection.connect()
    run_queued_events(connection)
    assert dispatched == []
    assert connection.state == connection.CONNECTING


def volume_command(level: Any, valid: Any = True) -> Any:
    volume = packets.SetRobotVolume(level)
    assert volume.id is not None
    body = bytes([volume.id])
    payload = volume.to_bytes()
    body += payload if valid else payload[:1]
    return struct.pack("<BH", PacketType.COMMAND.value, len(body)) + body


def raw_robot_frame(first_seq: Any, seq: Any, ack: Any, *pkts: Any) -> Any:
    return FRAME_ID + struct.pack(
        "<BHHH", FrameType.ROBOT.value, first_seq + 1, seq + 1, (ack + 1) % 0x10000) + b"".join(pkts)


def test_malformed_reliable_packet_is_not_acknowledged_and_its_resend_is_delivered(client: Any) -> None:
    connection, delivered = client
    sender = connection.send_thread
    receiver = connection.recv_thread
    connection.connect()
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    assert sender.last_ack == 0
    connection.send(packets.SetRobotVolume(1))
    sender._send_packets(*sender._collect_messages())

    # Sequence number 1 is malformed. The frame's own ACK still applies.
    receiver.handle_frame(Frame.from_bytes(raw_robot_frame(1, 2, 0, volume_command(1, valid=False), volume_command(2))))
    assert [type(pkt) for pkt in delivered] == [packets.Connect]
    assert sender.window.get() == []
    assert sender.last_ack == 0

    # A later frame does not acknowledge across the gap either.
    receiver.handle_frame(Frame.from_bytes(raw_robot_frame(3, 3, 0, volume_command(3))))
    assert sender.last_ack == 0

    # The peer resends sequence number 1; it fills the gap and everything is delivered in order.
    receiver.handle_frame(Frame.from_bytes(raw_robot_frame(1, 1, 0, volume_command(1))))
    assert [getattr(pkt, "level", None) for pkt in delivered] == [None, 1, 2, 3]
    assert sender.last_ack == 3


def test_ack_of_a_frame_without_sequenced_packets_is_kept(client: Any) -> None:
    connection, _ = client
    connection.connect()
    connection.recv_thread.handle_frame(robot_frame([robot_state()]))
    assert connection.send_thread.last_ack == OOB_SEQ


def test_rejected_packet_does_not_get_queued(client: Any, caplog: Any) -> None:
    connection, _ = client
    sender = connection.send_thread
    with caplog.at_level(logging.ERROR, logger="pycozmo.general"):
        connection.send(Unserializable(1))
    assert not sender.queue
    assert sender.dropped_packets == 1
    assert "Unserializable" in caplog.text


def test_unserializable_backlog_does_not_hold_the_lock_past_the_deadline(client: Any, monkeypatch: Any) -> Any:
    connection, _ = client
    sender = connection.send_thread
    # Packets that became unserializable after they were queued.
    sender.queue.extend(Unserializable(1) for _ in range(100))
    clock = [0.0]

    def tick() -> Any:
        clock[0] += sender.COLLECT_INTERVAL / 4
        return clock[0]

    monkeypatch.setattr(conn.time, "perf_counter", tick)  # type: ignore[attr-defined]
    monkeypatch.setattr(conn.logger, "exception", lambda *args, **kwargs: None)  # type: ignore[attr-defined]
    pkts, _ = sender._collect_messages()
    assert pkts == []
    # The collection returned (releasing the lock) long before the backlog was drained.
    assert len(sender.queue) > 90
