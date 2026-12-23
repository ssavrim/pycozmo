import threading

import pytest

from pycozmo.behavior import BehaviorDriveOffCharger

from tests.behavior.fakes import FakeClient


class ChargerClient(FakeClient):
    """ Leaves the charger after driving for a while. """

    def __init__(self) -> None:
        super().__init__()
        self.robot_on_charger = True
        self.commands: list[str] = []
        self.leases: list[float] = []

    def drive_wheels(self, left: float, right: float, *, lease: float | None = None) -> None:
        assert lease is not None
        self.commands.append("drive")
        self.leases.append(lease)
        threading.Timer(0.2, self.leave_charger).start()

    def leave_charger(self) -> None:
        self.robot_on_charger = False

    def stop_all_motors(self) -> None:
        self.commands.append("stop")


class TestDriveOffCharger:

    def test_drive_off(self) -> None:
        cli = ChargerClient()
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test", "extraDistanceToDrive_mm": 45.0})  # type: ignore[arg-type]
        behavior.activate()
        assert cli.conn.done.wait(5.0)
        assert not cli.robot_on_charger
        # Off the charger, then 40 + 45 mm at 60 mm/s.
        assert cli.commands == ["drive", "stop", "drive", "stop"]
        assert cli.leases[1] == pytest.approx(85.0 / 60.0 + behavior.LEASE_MARGIN)

    def test_not_on_charger(self) -> None:
        cli = ChargerClient()
        cli.robot_on_charger = False
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.activate()
        assert cli.conn.done.wait(5.0)
        assert cli.commands == []

    def test_unsafe_state(self) -> None:
        cli = ChargerClient()
        cli.motion_error = "Robot state is missing or stale."
        behavior = BehaviorDriveOffCharger(cli, {"behaviorID": "Test"})  # type: ignore[arg-type]
        behavior.activate()
        assert cli.conn.done.wait(5.0)
        assert cli.commands == []
