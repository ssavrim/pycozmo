from pycozmo.fork_brain.behavior import BehaviorDriveOffCharger

from tests.fork_brain.behavior.test_drive_off_charger import ChargerClient


def test_unsafe_state() -> None:
    cli = ChargerClient()
    cli.motion_error = "Robot state is missing or stale."
    behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
    behavior.activate()
    assert cli.conn.done.wait(5.0)
    assert cli.commands == []
