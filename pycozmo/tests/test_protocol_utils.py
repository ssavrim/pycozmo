"""BinaryReader bounds checks."""

import pytest

from pycozmo.protocol_utils import BinaryReader


def test_seek_set_rejects_offsets_outside_the_buffer():
    reader = BinaryReader(b"\x01\x02\x03")
    reader.seek_set(3)
    assert reader.tell() == 3
    for offset in (-1, 4):
        with pytest.raises(ValueError):
            reader.seek_set(offset)
    assert reader.tell() == 3


def test_seek_cur_rejects_offsets_outside_the_buffer():
    reader = BinaryReader(b"\x01\x02\x03", 1)
    with pytest.raises(ValueError):
        reader.seek_cur(-2)
    with pytest.raises(ValueError):
        reader.seek_cur(3)
    reader.seek_cur(2)
    assert reader.tell() == 3


def test_negative_array_length_raises_value_error():
    reader = BinaryReader(b"\x01\x02")
    with pytest.raises(ValueError):
        reader.read_farray("B", -1)
    assert reader.tell() == 0
