"""Offline checks of the send-loop error handling and of which received frames the transport accepts."""

import logging
import time
from unittest.mock import Mock

import pytest

from pycozmo import conn
from pycozmo import protocol_encoder as packets
from pycozmo.frame import Frame
from pycozmo.protocol_base import Packet
from pycozmo.protocol_declaration import FrameType, OOB_SEQ


class Unserializable(packets.SetRobotVolume):
    """ A packet whose encoding fails, standing in for any serialization bug. """

    def to_writer(self, writer):
        raise ValueError("cannot encode")


@pytest.fixture
def client():
    connection = conn.Connection()
    delivered: list[Packet] = []
    connection.recv_thread.delivery_handler = delivered.append
    connection.sock.close()
    wire = Mock()
    connection.sock = wire
    connection.send_thread.sock = wire
    yield connection, delivered


def robot_state():
    return packets.RobotState(cliff_data_raw=(0, 0, 0, 0))


def robot_frame(pkts, ack=OOB_SEQ, first_seq=0, frame_type=FrameType.ROBOT):
    reliable = sum(not pkt.is_oob() for pkt in pkts)
    if reliable:
        seq = first_seq + reliable - 1
    else:
        first_seq = seq = OOB_SEQ
    return Frame.from_bytes(Frame(frame_type, first_seq, seq, ack, pkts).to_bytes())


def sent_frames(wire):
    return [Frame.from_bytes(call.args[0]) for call in wire.sendto.call_args_list]


# Send thread (P1-4).

def test_send_loop_logs_failures_and_backs_off(caplog, monkeypatch):
    sender = conn.SendThread(Mock(), ("127.0.0.1", 9))
    calls = []

    def fail():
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


def test_send_loop_survives_a_failure_and_keeps_sending(monkeypatch):
    wire = Mock()
    sender = conn.SendThread(wire, ("127.0.0.1", 9))
    real_resend = sender._resend_messages
    failures = [RuntimeError("boom")]

    def resend_once_failing():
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


def test_unserializable_packet_is_dropped_without_a_sequence_number(client, caplog):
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


def test_stop_still_jumps_the_queue(client):
    connection, _ = client
    sender = connection.send_thread
    connection.send(packets.DriveWheels())
    connection.send(packets.SetRobotVolume(2))
    connection.send(packets.StopAllMotors())
    pkts, _ = sender._collect_messages()
    assert isinstance(pkts[0][1], packets.StopAllMotors)


def test_server_sends_robot_frames():
    wire = Mock()
    sender = conn.SendThread(wire, None)
    sender.receiver_address = ("127.0.0.1", 9)
    sender.send(packets.Connect())
    sender._send_packets(*sender._collect_messages())
    assert sent_frames(wire)[0].type == FrameType.ROBOT


def test_client_sends_engine_frames(client):
    connection, _ = client
    connection.send(packets.SetRobotVolume(2))
    connection.send_thread._send_packets(*connection.send_thread._collect_messages())
    assert sent_frames(connection.sock)[0].type == FrameType.ENGINE


# Receive thread (P1-5).

def test_frames_are_ignored_before_connect(client):
    connection, delivered = client
    receiver = connection.recv_thread
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    receiver.handle_frame(robot_frame([robot_state()]))
    assert delivered == []
    assert receiver.discarded_frames == 2

    connection.connect()
    receiver.handle_frame(robot_frame([packets.Connect()], ack=0))
    assert [type(pkt) for pkt in delivered] == [packets.Connect]


def test_frames_are_ignored_after_disconnect(client):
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
def test_client_ignores_engine_direction_frames(client, frame_type):
    connection, delivered = client
    connection.connect()
    if frame_type == FrameType.ENGINE_ACT:
        frame = robot_frame([packets.SetRobotVolume(1)], frame_type=frame_type)
    else:
        frame = robot_frame([packets.Connect(), robot_state()], frame_type=frame_type)
    connection.recv_thread.handle_frame(frame)
    assert delivered == []
    assert connection.recv_thread.discarded_frames == 1


def test_server_accepts_engine_frames():
    delivered: list[Packet] = []
    receiver = conn.ReceiveThread(Mock(), conn.SendThread(Mock(), None), None, delivered.append)
    receiver.handle_frame(robot_frame([packets.SetRobotVolume(1)], frame_type=FrameType.ENGINE))
    assert [type(pkt) for pkt in delivered] == [packets.SetRobotVolume]


def test_ack_of_a_never_sent_sequence_number_is_rejected(client):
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


def test_initial_and_out_of_band_acks_are_accepted(client):
    connection, delivered = client
    connection.connect()
    # docs/protocol.md: the robot answers a reset with ack 0 before it has received any packet.
    connection.recv_thread.handle_frame(robot_frame([packets.Connect()], ack=0))
    connection.recv_thread.handle_frame(robot_frame([robot_state()], ack=OOB_SEQ))
    assert [type(pkt) for pkt in delivered] == [packets.Connect, packets.RobotState]


def test_plausible_ack_after_the_sequence_space_wraps():
    sender = conn.SendThread(Mock(), ("127.0.0.1", 9))
    assert not sender.is_plausible_ack(500)
    sender.sequenced_packets = sender.window.max_seq
    assert sender.is_plausible_ack(500)
    assert not sender.is_plausible_ack(sender.window.max_seq)
