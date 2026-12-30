"""

Behavior.wants_to_run(), upstream's, with its tests from upstream's tests/test_activity.py, which the fork removes:
they check the internals of upstream's activity module, which the fork rewrites.

"""

import pytest

from pycozmo.fork_brain import behavior

from tests.fork_brain.behavior.fakes import FakeClient


class FakeBehavior(behavior.Behavior):
    """ An implemented behavior that does nothing. """

    def activate(self) -> None:
        pass


class TestBehaviorWantsToRun:

    def test_not_implemented(self) -> None:
        cli = FakeClient()
        assert not behavior.Behavior(cli, {"behaviorID": "Test"}).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]
        assert FakeBehavior(cli, {"behaviorID": "Test"}).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]

    def test_unimplemented_strategy(self) -> None:
        conf = {"behaviorID": "Test", "wantsToRunStrategyConfig": {"strategyType": "ObstacleDetected"}}
        assert not FakeBehavior(FakeClient(), conf).wants_to_run(behavior.BehaviorContext(0.0))  # type: ignore[arg-type]

    @pytest.mark.parametrize("key,field", [
        ("requiredRecentSwitchToParent_sec", "activity_start_time"),
        ("requiredRecentDriveOffCharger_sec", "drive_off_charger_time"),
    ])
    def test_required_recent(self, key: str, field: str) -> None:
        b = FakeBehavior(FakeClient(), {"behaviorID": "Test", key: 1.0})  # type: ignore[arg-type]
        assert not b.wants_to_run(behavior.BehaviorContext(10.0))
        assert b.wants_to_run(behavior.BehaviorContext(10.0, **{field: 9.0}))
        assert not b.wants_to_run(behavior.BehaviorContext(10.0, **{field: 8.5}))

    def test_drive_off_charger(self) -> None:
        cli = FakeClient()
        b = behavior.BehaviorDriveOffCharger(cli, {"behaviorID": "DriveOffCharger"})  # type: ignore[arg-type]
        assert not b.wants_to_run(behavior.BehaviorContext(0.0))
        cli.is_on_charger = True
        assert b.wants_to_run(behavior.BehaviorContext(0.0))
