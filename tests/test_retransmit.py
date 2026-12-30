"""Offline send-window timing with a simulated clock and socket."""

from unittest.mock import Mock
from typing import Any

import pytest

from pycozmo import conn, protocol_declaration as protocol, protocol_encoder as packets


@pytest.fixture
def link(monkeypatch: Any, request: Any) -> Any:
    clock = Mock(return_value=0.0)
    monkeypatch.setattr(conn.time, "perf_counter", clock)  # type: ignore[attr-defined]
    sender = conn.SendThread(Mock(), getattr(request, "param", ("localhost", 9)))
    monkeypatch.setattr(sender.ready, "wait", Mock(side_effect=AssertionError("unexpected wait")))
    return sender, clock


def transmit(sender: Any, *commands: Any) -> Any:
    for command in commands:
        sender.send(command)
    batch, ack = sender._collect_messages()
    sender._send_packets(batch, ack)
    return batch


def test_stop_priority_and_repeated_loss(link: Any) -> None:
    sender, clock = link
    first = transmit(sender, packets.SetRobotVolume(1))
    sender.send(packets.DriveWheels())
    stop = packets.StopAllMotors()
    assert transmit(sender, stop) == [(1, stop)]
    assert not sender.queue
    deadline = 0.100
    for _ in range(3):
        clock.return_value = deadline - 0.001
        assert sender._resend_messages() == []
        clock.return_value = deadline
        assert sender._resend_messages() == first + [(1, stop)]
        deadline += 1 / 30


def test_early_ack_cancels_timer(link: Any) -> None:
    sender, clock = link
    transmit(sender, packets.SetRobotVolume(1))
    clock.return_value = 0.099
    sender.ack(0, 0)
    assert sender.retry_after is None
    clock.return_value = 10
    assert sender._resend_messages() == []


def test_partial_ack_preserves_retry_spacing(link: Any) -> None:
    sender, clock = link
    batch = transmit(sender, packets.SetRobotVolume(1), packets.SetRobotVolume(2))
    clock.return_value = 0.100
    assert sender._resend_messages() == batch
    clock.return_value += 1 / 30
    assert sender._resend_messages() == batch
    clock.return_value = 0.140
    sender.ack(0, 0)
    clock.return_value = 0.166
    assert sender._resend_messages() == []
    clock.return_value = 0.167
    assert sender._resend_messages() == batch[1:]


@pytest.mark.parametrize("start", [0, protocol.MAX_SEQ - 1])
def test_partial_ack_uses_new_oldest_timestamp(link: Any, start: Any) -> None:
    sender, clock = link
    sender.window.next_seq = sender.window.expected_seq = sender.transmitted_seq = start
    sender.sequenced_packets = start
    transmit(sender, packets.SetRobotVolume(1))
    clock.return_value = 0.090
    second = transmit(sender, packets.SetRobotVolume(2))
    clock.return_value = 0.095
    sender.ack(start, 0)
    clock.return_value = 0.189
    assert sender._resend_messages() == []
    clock.return_value = 0.191
    assert sender._resend_messages() == second


def test_stall_skips_missed_retries_and_reset_clears_timing(link: Any) -> None:
    sender, clock = link
    batch = transmit(sender, packets.StopAllMotors())
    clock.return_value = 10
    assert sender._resend_messages() == batch
    assert sender._resend_messages() == []
    assert sender.retry_after == pytest.approx(10 + 1 / 30)
    sender.reset()
    assert sender.retry_after is None
    assert not sender._sequenced_at
    clock.return_value = 11
    assert sender._resend_messages() == []


@pytest.mark.parametrize("command", [packets.StopAllMotors, packets.Disconnect])
def test_idle_wait_ends_at_retry_deadline(link: Any, command: Any) -> None:
    sender, clock = link
    batch = transmit(sender, command())
    clock.return_value = 0.098
    sender.ready.wait.side_effect = lambda timeout: setattr(clock, "return_value", 0.100)
    assert sender._collect_messages() == ([], 0)
    assert sender._resend_messages() == batch
    assert sender._collect_messages(wait=False) == ([], 0)
    sender.ready.wait.assert_called_once_with(pytest.approx(0.002))


def test_frame_limits_by_direction(link: Any) -> None:
    sender, _ = link
    receiver = conn.ReceiveThread(Mock(), sender, None, Mock())
    assert receiver.buffer_size >= 1414
    assert protocol.MAX_FRAME_SIZE == 1051
    assert protocol.MAX_FRAME_PAYLOAD_SIZE == 1037

    # 748 + 47 * 6 + 7 reaches the exclusive payload limit exactly.
    commands = [packets.OutputAudio(samples=bytes(744)), *[packets.SetRobotVolume(1) for _ in range(47)],
                packets.ExecutePath()]
    assert sum(4 + len(pkt) for pkt in commands) == 1037
    sender._send_packets(list(enumerate(commands)), 0)
    frames = sender.sock.sendto.call_args_list
    assert len(frames) == 2
    assert all(len(call.args[0]) < 1051 for call in frames)


def test_full_ack_after_retry_clears_batch(link: Any) -> None:
    sender, clock = link
    batch = transmit(sender, *(packets.SetRobotVolume(i) for i in range(3)))
    clock.return_value = 0.100
    assert sender._resend_messages() == batch
    sender.ack(2, 0)
    assert not sender.window.get()
    assert not sender._sequenced_at
    assert sender.retry_after is None
    clock.return_value = 1.0
    assert sender._resend_messages() == []


def test_stop_does_not_delay_pending_retry(link: Any) -> None:
    sender, clock = link
    first = transmit(sender, packets.SetRobotVolume(1))
    clock.return_value = 0.050
    sender.send(packets.DriveWheels())
    stop = packets.StopAllMotors()
    assert transmit(sender, stop) == [(1, stop)]
    assert not sender.queue
    assert sender.retry_after == 0.100
    clock.return_value = 0.100
    assert sender._resend_messages() == first + [(1, stop)]


def test_retry_iteration_includes_new_stop(link: Any) -> None:
    sender, clock = link
    first = transmit(sender, packets.SetRobotVolume(1))
    clock.return_value = 0.100
    stop = packets.StopAllMotors()
    sender.send(stop)
    retries = sender._resend_messages()
    new, ack = sender._collect_messages(wait=False)
    assert retries + new == first + [(1, stop)]
    sender._send_packets(retries + new, ack)
    assert sender.sock.sendto.call_count == 2


@pytest.mark.parametrize("link", [None], indirect=True)
def test_server_retries_without_receiver_address(link: Any) -> None:
    sender, clock = link
    command = packets.SetRobotVolume(1)
    batch = transmit(sender, command)
    assert batch == [(0, command)]
    for deadline in (0.100, 0.100 + 1 / 30):
        clock.return_value = deadline - 0.001
        assert sender._resend_messages() == []
        clock.return_value = deadline
        assert sender._resend_messages() == batch
        sender._send_packets(batch, 0)
    sender.sock.sendto.assert_not_called()


def test_ack_tolerates_missing_timing_state(link: Any) -> None:
    sender, clock = link
    transmit(sender, packets.SetRobotVolume(1))
    clock.return_value = 0.050
    transmit(sender, packets.SetRobotVolume(2), packets.SetRobotVolume(3))
    sender.retry_after = None
    sender.ack(0, 0)
    assert sender.retry_after == pytest.approx(0.150)
    sender._sequenced_at.pop()
    sender.ack(2, 0)
    assert not sender.window.get()
    assert not sender._sequenced_at
    assert sender.retry_after is None
