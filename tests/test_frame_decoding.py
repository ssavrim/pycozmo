"""Frame decoding with inconsistent packet lengths and undecodable packets."""

import struct
from typing import Any

import pytest

from pycozmo import protocol_encoder as packets
from pycozmo.frame import Frame
from pycozmo.protocol_base import Packet, UnknownEvent
from pycozmo.protocol_declaration import FRAME_ID, MAX_SEQ, OOB_SEQ, FrameType, PacketType


def header(frame_type=FrameType.ROBOT, first_seq=OOB_SEQ, seq=OOB_SEQ, ack=7):
    return FRAME_ID + struct.pack(
        "<BHHH", frame_type.value, (first_seq + 1) % 0x10000, (seq + 1) % 0x10000, (ack + 1) % 0x10000)


def packet(pkt_type: PacketType, body: bytes, pkt_len: int | None = None) -> bytes:
    return struct.pack("<BH", pkt_type.value, len(body) if pkt_len is None else pkt_len) + body


def event(pkt: Any, pkt_len: int | None = None) -> bytes:
    body = bytes([pkt.id]) + pkt.to_bytes()
    return packet(PacketType.EVENT, body, pkt_len)


def decode(raw: bytes) -> Any:
    """ Decode a frame; typed Any so that tests can read packet-specific fields. """
    return Frame.from_bytes(raw)


def test_packet_is_not_decoded_beyond_its_length():
    state = packets.AnimationState(num_anim_bytes_played=0x05010203)
    available: Any = packets.ObjectAvailable(factory_id=0x11223344)
    full = event(state)
    # The declared length is one byte short: the packet must not borrow the first byte of the next packet.
    raw = header() + packet(PacketType.EVENT, full[3:-1]) + event(available)
    frame = decode(raw)
    assert [type(pkt) for pkt in frame.pkts] == [packets.ObjectAvailable]
    assert frame.pkts[0].factory_id == 0x11223344
    assert frame.ack == 7


def test_longer_packet_from_another_protocol_version_is_tolerated():
    available: Any = packets.ObjectAvailable(factory_id=0x11223344)
    body = bytes([available.id]) + available.to_bytes() + b"\xaa\xbb"
    raw = header() + packet(PacketType.EVENT, body) + event(packets.AnimationState())
    frame = decode(raw)
    assert [type(pkt) for pkt in frame.pkts] == [packets.ObjectAvailable, packets.AnimationState]
    assert frame.pkts[0].factory_id == 0x11223344


def test_packet_length_beyond_the_frame_is_rejected():
    raw = header() + event(packets.ObjectAvailable(), pkt_len=200)
    with pytest.raises(ValueError):
        Frame.from_bytes(raw)


def test_truncated_packet_header_is_rejected():
    raw = header() + event(packets.ObjectAvailable()) + b"\x05\x01"
    with pytest.raises(ValueError):
        Frame.from_bytes(raw)


def test_empty_event_is_skipped_and_the_rest_of_the_frame_kept():
    # An event with length 0 has no room for its ID. It used to raise struct.error and drop the whole frame.
    raw = header() + packet(PacketType.EVENT, b"") + event(packets.ObjectAvailable(factory_id=5))
    frame = decode(raw)
    assert [type(pkt) for pkt in frame.pkts] == [packets.ObjectAvailable]
    assert frame.ack == 7


def test_unknown_event_keeps_its_bytes():
    # 0xcc and 0xdf are not declared packet IDs.
    raw = header() + packet(PacketType.EVENT, b"\xcc\xaa") + packet(PacketType.EVENT, b"\xdf")
    frame = decode(raw)
    assert [type(pkt) for pkt in frame.pkts] == [UnknownEvent, UnknownEvent]
    assert (frame.pkts[0].id, frame.pkts[0].data) == (0xcc, b"\xaa")
    assert (frame.pkts[1].id, frame.pkts[1].data) == (0xdf, b"")


def test_undecodable_in_sequence_packet_leaves_its_sequence_number_missing():
    volume: Any = packets.SetRobotVolume(level=3)
    short = packet(PacketType.COMMAND, bytes([volume.id]) + volume.to_bytes()[:1])
    good = packet(PacketType.COMMAND, bytes([volume.id]) + volume.to_bytes())
    raw = header(FrameType.ENGINE, first_seq=10, seq=12) + short + good + short
    frame = decode(raw)
    # No placeholder fills sequence number 10 or 12: the receiver must wait for a valid retransmission.
    assert [type(pkt) for pkt in frame.pkts] == [packets.SetRobotVolume]
    assert frame.pkts[0].seq == 11
    assert frame.ack == 7


def test_undecodable_single_engine_command_is_left_missing():
    volume: Any = packets.SetRobotVolume(level=3)
    raw = header(FrameType.ENGINE_ACT, first_seq=4, seq=4) + bytes([volume.id]) + volume.to_bytes()[:1]
    frame = decode(raw)
    assert frame.pkts == []
    assert (frame.seq, frame.ack) == (4, 7)


def test_sequence_numbers_wrap():
    pkts: list[Packet] = [packets.SetRobotVolume(level=1), packets.SetRobotVolume(level=2)]
    frame = Frame.from_bytes(Frame(FrameType.ENGINE, MAX_SEQ - 2, MAX_SEQ - 1, 0, pkts).to_bytes())
    assert [pkt.seq for pkt in frame.pkts] == [MAX_SEQ - 2, MAX_SEQ - 1]
    # The frame after the wrap is numbered from 0.
    frame = Frame.from_bytes(Frame(FrameType.ENGINE, MAX_SEQ - 1, 0, 0, pkts).to_bytes())
    assert [pkt.seq for pkt in frame.pkts] == [MAX_SEQ - 1, 0]


def test_inconsistent_last_sequence_number_is_rejected():
    pkts: list[Packet] = [packets.SetRobotVolume(level=1)]
    with pytest.raises(ValueError):
        Frame.from_bytes(Frame(FrameType.ENGINE, 5, 9, 0, pkts).to_bytes())


def test_reset_frame_with_payload_is_rejected():
    with pytest.raises(ValueError):
        Frame.from_bytes(header(FrameType.RESET) + b"\x00")
