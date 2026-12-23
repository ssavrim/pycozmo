import pytest

from pycozmo.protocol_utils import BinaryReader


def test_read_farray_negative_length() -> None:
    reader = BinaryReader(b"\x01\x02")
    with pytest.raises(ValueError):
        reader.read_farray("B", -1)
    assert reader.tell() == 0
