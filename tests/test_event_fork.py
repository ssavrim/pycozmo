import pytest

from pycozmo import event
from pycozmo import exception


class EvtTest(event.Event):
    """ Test event. """


def test_wait_for_timeout_removes_its_handler() -> None:
    d = event.Dispatcher()
    with pytest.raises(exception.Timeout):
        d.wait_for(EvtTest, timeout=0.01)
    # The handler does not stay registered.
    assert d.dispatch_handlers[EvtTest] == []


def test_wait_for_timeout_keeps_other_handlers() -> None:
    d = event.Dispatcher()
    names: list[str] = []
    d.add_handler(EvtTest, lambda: names.append("a"))
    with pytest.raises(exception.Timeout):
        d.wait_for(EvtTest, timeout=0.01)
    d.dispatch(EvtTest)
    assert names == ["a"]
