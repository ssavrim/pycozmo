"""Offline checks for the stop command at the client and frame boundaries."""

from unittest.mock import Mock
from typing import Any

import pytest

from pycozmo import Client, protocol_encoder as packets
from pycozmo import conn
from pycozmo.frame import Frame
from pycozmo.protocol_base import Packet


@pytest.fixture
def link() -> Any:
    client = Client(auto_initialize=False, enable_animations=False)
    sender = client.conn.send_thread
    wire = Mock()
    sender.sock = wire
    receiver_send = Mock()
    delivered: list[Packet] = []
    receiver = conn.ReceiveThread(Mock(), receiver_send, None, delivered.append)

    def transfer(batch: Any) -> None:
        sender._send_packets(*batch)
        for call in wire.sendto.call_args_list:
            receiver.handle_frame(Frame.from_bytes(call.args[0]))
        wire.reset_mock()

    try:
        yield client, sender, delivered, transfer
    finally:
        client.conn.sock.close()


def test_stop_uses_reserved_slot_and_removes_unsent_motion(link: Any) -> None:
    client, sender, delivered, transfer = link
    for _ in range(sender.window.size):
        client.conn.send(packets.SetRobotVolume(7))
    client.conn.send(packets.DriveWheels())
    client.conn.send(packets.ExecutePath())

    # Data reaches the receiver, but no acknowledgements return to the sender.
    transfer(sender._collect_messages())
    in_flight = len(sender.window.get())

    client.stop_all_motors()
    transfer(sender._collect_messages())
    assert isinstance(delivered[-1], packets.StopAllMotors)
    assert in_flight == sender.window.size - 1
    assert len(delivered) == sender.window.size
    assert sender.window.is_full()

    sender.ack(sender.window.next_seq - 1, 0)
    transfer(sender._collect_messages())
    assert isinstance(delivered[-1], packets.SetRobotVolume)
    assert not any(isinstance(pkt, (packets.DriveWheels, packets.ExecutePath)) for pkt in delivered)


def test_second_stop_waits_for_space_in_a_fully_occupied_window(link: Any) -> None:
    client, sender, delivered, transfer = link
    for _ in range(sender.window.size - 1):
        client.conn.send(packets.SetRobotVolume(7))
    transfer(sender._collect_messages())
    client.stop_all_motors()
    transfer(sender._collect_messages())
    assert sender.window.is_full()
    assert sum(isinstance(pkt, packets.StopAllMotors) for pkt in delivered) == 1

    client.stop_all_motors()
    transfer(sender._collect_messages())
    assert sum(isinstance(pkt, packets.StopAllMotors) for pkt in delivered) == 1

    sender.ack(0, 0)
    transfer(sender._collect_messages())
    assert sum(isinstance(pkt, packets.StopAllMotors) for pkt in delivered) == 2


def test_stop_retransmits_without_any_ack(link: Any, monkeypatch: Any) -> None:
    client, sender, delivered, transfer = link
    real_clock = conn.time.perf_counter  # type: ignore[attr-defined]
    offset = 0.0
    monkeypatch.setattr(conn.time, "perf_counter", lambda: real_clock() + offset)  # type: ignore[attr-defined]
    client.stop_all_motors()
    batch, _ = sender._collect_messages()
    assert isinstance(batch[0][1], packets.StopAllMotors)
    # Drop the entire first datagram and never deliver an ACK.
    assert sender._resend_messages() == []
    offset += sender.ACK_TIMEOUT + 0.001
    transfer((sender._resend_messages(), 0))
    assert len(delivered) == 1
    assert isinstance(delivered[0], packets.StopAllMotors)

    sender.ack(batch[0][0], 0)
    offset += sender.ACK_TIMEOUT + 0.001
    assert sender._resend_messages() == []


def test_reset_drops_unsent_commands_and_pending_stop(link: Any) -> None:
    client, sender, delivered, transfer = link
    client.conn.send(packets.DriveWheels())
    client.stop_all_motors()
    client.conn.send(packets.SetRobotVolume(7))
    sender.reset()
    client.conn.send(packets.SetRobotVolume(9))
    transfer(sender._collect_messages())
    assert len(delivered) == 1
    assert isinstance(delivered[0], packets.SetRobotVolume)
    assert delivered[0].level == 9


def test_split_frames_carry_the_sequence_numbers_of_their_own_packets(link: Any) -> None:
    client, sender, delivered, transfer = link
    # Three large packets do not fit in one frame, so the batch is split.
    for _ in range(3):
        client.conn.send(packets.OutputAudio(samples=bytes(744)))
    client.conn.send(packets.SetRobotVolume(7))

    while sender.queue:
        # Frame.from_bytes() rejects a frame whose last sequence number does not match its packets.
        transfer(sender._collect_messages())

    assert [type(pkt) for pkt in delivered] == [packets.OutputAudio] * 3 + [packets.SetRobotVolume]
