"""

Robot state checks of the fork's Client: freshness of the state, known table edges, orientation upside down, taps and
battery percentage.

"""

from threading import Event, RLock, current_thread
from typing import Any
import math
import time

from .. import client_upstream
from .. import edges
from .. import event
from .. import protocol_encoder
from .. import robot
from .. import sensors


__all__ = [
    "RobotStateMixin",
]


_STATE_MAX_AGE = 0.5
# How long a movement that needs a fresh state waits for the next report, e.g. right after connecting.
_STATE_WAIT_SECONDS = 1.0
# An inverted robot: gravity points up in the body frame. Upstream's orientation keeps the previous value then.
_UPSIDE_DOWN_LIMIT = -0.7


class RobotStateMixin(client_upstream.Client):
    """ Freshness and safety of the robot state, for the motion safety layer, and the fork's sensor readings. """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._state_lock = RLock()
        self._state_received_at: float | None = None
        self._state_current = False
        self._state_event = Event()
        self._table_memory = edges.TableMemory()
        self.tap_detector = sensors.TapDetector()
        super().__init__(*args, **kwargs)

    def connect(self) -> None:
        """ Start connecting to the robot. Use wait_for_robot() to wait for the connection. """
        with self._state_lock:
            self._state_current = False
            self._table_memory = edges.TableMemory()
        super().connect()

    def _on_robot_state(self, cli: Any, pkt: protocol_encoder.RobotState) -> None:
        received_at = time.monotonic()
        values = (pkt.pose_x, pkt.pose_y, pkt.pose_z, pkt.pose_angle_rad, pkt.pose_pitch_rad,
                  pkt.lwheel_speed_mmps, pkt.rwheel_speed_mmps, pkt.head_angle_rad, pkt.lift_angle_rad,
                  pkt.accel_x, pkt.accel_y, pkt.accel_z, pkt.gyro_x, pkt.gyro_y, pkt.gyro_z, pkt.battery_voltage)
        if not all(math.isfinite(value) for value in values):
            # Keep the previous state, which gets stale.
            return
        with self._state_lock:
            self._table_memory.observe(pkt.pose_x, pkt.pose_y, pkt.pose_angle_rad, pkt.pose_origin_id,
                                       pkt.status, received_at)
            self._state_received_at = received_at
            self._state_current = True
            self._state_event.set()
        # Upstream's client stores the state and dispatches the events, including the orientation.
        super()._on_robot_state(cli, pkt)
        self._update_upside_down()
        self._update_taps(pkt, received_at)

    def _update_upside_down(self) -> None:
        body = robot.get_body_accel(self.accel, self.head_angle)
        g = max(math.sqrt(body.x ** 2 + body.y ** 2 + body.z ** 2), 1.0)
        if body.z / g < _UPSIDE_DOWN_LIMIT and self.robot_orientation != robot.RobotOrientation.UPSIDE_DOWN:
            self.robot_orientation = robot.RobotOrientation.UPSIDE_DOWN
            self.dispatch(event.EvtRobotOrientationChange, self, self.robot_orientation)

    def _update_taps(self, pkt: protocol_encoder.RobotState, received_at: float) -> None:
        # Taps, only while the robot is still.
        flags = pkt.status
        still = (flags & (robot.RobotStatusFlag.LIFT_IN_POS | robot.RobotStatusFlag.HEAD_IN_POS)
                 == robot.RobotStatusFlag.LIFT_IN_POS | robot.RobotStatusFlag.HEAD_IN_POS
                 and not flags & (robot.RobotStatusFlag.IS_PICKED_UP | robot.RobotStatusFlag.IS_FALLING
                                  | robot.RobotStatusFlag.IS_ANIMATING | robot.RobotStatusFlag.ARE_WHEELS_MOVING)
                 and abs(pkt.lwheel_speed_mmps) + abs(pkt.rwheel_speed_mmps) < 1.0
                 and self.robot_orientation == robot.RobotOrientation.ON_THREADS)
        if self.tap_detector.update(received_at, (pkt.accel_x, pkt.accel_y, pkt.accel_z),
                                    (pkt.gyro_x, pkt.gyro_y, pkt.gyro_z), still):
            self.dispatch(event.EvtRobotTapped, self)

    def state_age(self) -> float:
        """Seconds since the last valid RobotState, or infinity until the first valid report."""
        with self._state_lock:
            return math.inf if self._state_received_at is None else time.monotonic() - self._state_received_at

    def _await_fresh_state(self) -> None:
        """Wait briefly for a fresh state: wait_for_robot() can return before the first report is processed."""
        if current_thread() is self.conn:
            # Reports are processed by this thread: none can arrive while it waits.
            return
        with self._state_lock:
            if self._state_current and self.state_age() < _STATE_MAX_AGE:
                return
            self._state_event.clear()
        self._state_event.wait(_STATE_WAIT_SECONDS)

    def _wheel_motion_error(self, origin_id: int | None = None) -> str | None:
        """Check whether an unattended wheel movement can continue from the current pose."""
        with self._state_lock:
            if not self._state_current or self.state_age() >= _STATE_MAX_AGE:
                return "Robot state is missing or stale."
            flags = self.robot_status
            if flags & (robot.RobotStatusFlag.IS_PICKED_UP | robot.RobotStatusFlag.IS_FALLING):
                return "The robot is picked up or falling."
            if flags & robot.RobotStatusFlag.CLIFF_DETECTED:
                return "The robot detects a cliff."
            if origin_id is not None and self.pose.origin_id != origin_id:
                return "The robot pose origin changed during the movement."
            if not self._table_memory.can_turn(self.pose.position.x, self.pose.position.y,
                                               self.pose.origin_id, time.monotonic()):
                return "A known edge is within reach of the robot."
        return None

    @property
    def battery_percent(self) -> int | None:
        """ Indicative charge in %, from the battery voltage; None on the charger or if unknown. """
        if self.robot_status & robot.RobotStatusFlag.IS_ON_CHARGER:
            return None
        return sensors.estimate_battery_percent(self.battery_voltage)
