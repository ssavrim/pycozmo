import math
import time

import pytest

from pycozmo import event
from pycozmo import robot
from pycozmo.behavior import BehaviorPounceOnMotion
from pycozmo.motion_detector import Motion

from tests.behavior.fakes import FakeClient


def motion_at(x: float, y: float) -> Motion:
    return Motion(area=0.05, centroid=(x, y), box=(int(x) - 10, int(y) - 10, int(x) + 10, int(y) + 10))


class TestPounceOnMotion:

    def setup_method(self) -> None:
        self.cli = FakeClient()
        conf = {
            "behaviorClass": "PounceOnMotion",
            "behaviorID": "Test",
            "maxNoGroundMotionBeforeBored_running_Sec": 0.5,
            "backUpDistance": -50.0,
            "timeBeforeRotate_Sec": 100.0,
            "oddsOfPouncingOnTurn": 0.0,
        }
        self.behavior = BehaviorPounceOnMotion(self.cli, conf)  # type: ignore[arg-type]
        self.cli.behavior = self.behavior

    def teardown_method(self) -> None:
        self.behavior.deactivate()

    def run_with_motion(self, motion: Motion) -> None:
        self.behavior.activate()
        # Wait for the robot to look down.
        time.sleep(0.4)
        self.behavior.dispatch(event.EvtMotionDetected, self.cli, motion)
        assert self.cli.conn.done.wait(5.0)

    def test_bored(self) -> None:
        self.behavior.activate()
        assert self.cli.conn.done.wait(5.0)
        assert self.cli.anims == ["PounceInitial", "PounceGetOut"]

    def test_pounce_miss(self) -> None:
        self.run_with_motion(motion_at(160, 200))
        assert self.cli.anims == ["PounceInitial", "PouncePounce", "PounceFail", "PounceGetOut"]
        # Backs up at 50 mm/s, then stops.
        assert self.cli.drives == [-50.0]
        assert self.cli.stops >= 1

    def test_pounce_catch(self) -> None:
        # The lift stays up, on a finger.
        self.cli.lift_position = robot.LiftPosition(height=robot.MAX_LIFT_HEIGHT)
        self.run_with_motion(motion_at(160, 200))
        assert "PounceSuccess" in self.cli.anims

    def test_turn_toward_motion(self) -> None:
        self.run_with_motion(motion_at(20, 200))
        assert "PouncePounce" not in self.cli.anims
        assert len(self.cli.turns) == 1
        # Motion at the left of the image: turn left by about 26 degrees.
        assert math.degrees(self.cli.turns[0]) == pytest.approx(25.8, abs=0.5)

    def test_deactivate_is_quick(self) -> None:
        self.behavior.activate()
        start = time.monotonic()
        self.behavior.deactivate()
        assert time.monotonic() - start < 1.0

    def test_far_motion_is_ignored(self) -> None:
        self.run_with_motion(motion_at(160, 30))
        assert "PouncePounce" not in self.cli.anims
        assert self.cli.turns == []

    def test_does_not_drive_in_an_unsafe_state(self) -> None:
        self.cli.motion_error = "The robot detects a cliff."
        self.run_with_motion(motion_at(160, 200))
        assert "PouncePounce" in self.cli.anims
        assert self.cli.drives == []

    def test_deactivate_interrupts_a_drive(self) -> None:
        self.behavior.back_up_distance = -5000.0
        self.behavior.activate()
        time.sleep(0.4)
        self.behavior.dispatch(event.EvtMotionDetected, self.cli, motion_at(160, 200))
        deadline = time.monotonic() + 5.0
        while not self.cli.drives and time.monotonic() < deadline:
            time.sleep(0.01)
        assert self.cli.drives
        start = time.monotonic()
        self.behavior.deactivate()
        assert time.monotonic() - start < 1.0
        assert self.cli.stops >= 1
