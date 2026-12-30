from collections.abc import Iterator
import time

import pytest

from pycozmo import event
from pycozmo.fork_brain.behavior import BehaviorPounceOnMotion

from tests.fork_brain.behavior.fakes import FakeClient
from tests.fork_brain.behavior.test_pounce_on_motion import motion_at


CONF = {
    "behaviorClass": "PounceOnMotion",
    "behaviorID": "Test",
    "maxNoGroundMotionBeforeBored_running_Sec": 0.5,
    "backUpDistance": -50.0,
    "timeBeforeRotate_Sec": 100.0,
    "oddsOfPouncingOnTurn": 0.0,
}


@pytest.fixture
def pounce() -> Iterator[tuple[BehaviorPounceOnMotion, FakeClient]]:
    cli = FakeClient()
    behavior = BehaviorPounceOnMotion(cli, CONF)  # type: ignore[arg-type]
    cli.behavior = behavior
    yield behavior, cli
    behavior.deactivate()


def test_does_not_drive_in_an_unsafe_state(pounce: tuple[BehaviorPounceOnMotion, FakeClient]) -> None:
    behavior, cli = pounce
    cli.motion_error = "The robot detects a cliff."
    behavior.activate()
    # Wait for the robot to look down.
    time.sleep(0.4)
    behavior.dispatch(event.EvtMotionDetected, cli, motion_at(160, 200))
    assert cli.conn.done.wait(5.0)
    assert "PouncePounce" in cli.anims
    assert cli.drives == []


def test_deactivate_interrupts_a_drive(pounce: tuple[BehaviorPounceOnMotion, FakeClient]) -> None:
    behavior, cli = pounce
    behavior.back_up_distance = -5000.0
    behavior.activate()
    time.sleep(0.4)
    behavior.dispatch(event.EvtMotionDetected, cli, motion_at(160, 200))
    deadline = time.monotonic() + 5.0
    while not cli.drives and time.monotonic() < deadline:
        time.sleep(0.01)
    assert cli.drives
    start = time.monotonic()
    behavior.deactivate()
    assert time.monotonic() - start < 1.0
    assert cli.stops >= 1
