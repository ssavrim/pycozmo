"""

Behavior base class.

"""

from dataclasses import dataclass
from threading import Event, RLock, Thread, current_thread
from typing import Any
import math

from ... import anim_encoder
from ... import client
from ... import event
from ...logger import logger


__all__ = [
    "BehaviorContext",
    "Behavior",
    "ThreadedBehavior",
    "WHEEL_FREE_TYPES",
]


@dataclass(frozen=True)
class BehaviorContext:
    """ State that decides whether behaviors can run. Times are from time.monotonic(). """

    #: Current time.
    now: float
    #: Time the activity that chooses the behavior started.
    activity_start_time: float = -math.inf
    #: Time the robot last drove off its charger.
    drive_off_charger_time: float = -math.inf


#: Keyframe types of the animations that behaviors play: everything but the wheels. Behaviors drive with the motion
#: commands of Client, which are limited, and not with animations. An allowlist also excludes recorded-heading turns
#: and future motion track types.
WHEEL_FREE_TYPES = (
    anim_encoder.AnimHeadAngle, anim_encoder.AnimLiftHeight, anim_encoder.AnimBackpackLights,
    anim_encoder.AnimFaceAnimation, anim_encoder.AnimProceduralFace, anim_encoder.AnimRobotAudio,
    anim_encoder.AnimEvent,
)


class Behavior(event.Dispatcher):
    """ Behavior representation class. """

    #: Reaction triggers that are disabled while the behavior runs.
    disabled_reaction_triggers: frozenset[str] = frozenset()
    #: Whether the behavior drives the wheels. The brain only runs these when its motion is enabled.
    drives: bool = False
    #: Longest time in seconds that the brain lets the behavior run. None for behaviors that wait for the robot to be
    #: put down or taken off the charger and do not drive.
    max_runtime: float | None = 20.0

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__()
        self.cli = cli
        self.conf = conf

    def get_id(self) -> str:
        """ Return the behavior ID. """
        return str(self.conf["behaviorID"])

    def wants_to_run(self, context: BehaviorContext) -> bool:
        """ Return whether the behavior can run now. Behaviors that are not implemented never run. """
        if type(self).activate is Behavior.activate:
            return False
        # Run strategies, e.g. ObstacleDetected, are not implemented.
        if "wantsToRunStrategyConfig" in self.conf:
            return False
        recent = self.conf.get("requiredRecentSwitchToParent_sec")
        if recent is not None and context.now - context.activity_start_time > float(recent):
            return False
        recent = self.conf.get("requiredRecentDriveOffCharger_sec")
        if recent is not None and context.now - context.drive_off_charger_time > float(recent):
            return False
        return True

    def activate(self) -> None:
        """ Start the behavior. Behaviors trigger EvtBehaviorDone when done. """
        logger.warning("Behavior '{}' not implemented.".format(self.get_id()))
        self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)

    def deactivate(self) -> None:
        """ Stop the behavior. """
        pass


class ThreadedBehavior(Behavior):
    """
    Behavior that runs in a thread of its own.

    Subclasses implement _run(), which returns when the behavior is done or when stop_event is set. EvtBehaviorDone is
    triggered when it returns by itself, also after an error.
    """

    #: Seconds to wait for an animation.
    ANIM_TIMEOUT = 10.0
    #: Seconds to wait for the thread when the behavior is deactivated.
    JOIN_TIMEOUT = 2.0
    #: Seconds that the lease of a drive exceeds its duration.
    LEASE_MARGIN = 0.5

    def __init__(self, cli: client.Client, conf: Any) -> None:
        super().__init__(cli, conf)
        self.stop_event = Event()
        # Keeps deactivate() from running between the stop check and the start of an animation.
        self.lock = RLock()
        self.anim_done = Event()
        self.thread: Thread | None = None
        self.add_handler(event.EvtAnimationCompleted, self._on_animation_completed)

    def activate(self) -> None:
        """ Start the behavior thread. """
        self.stop_event.clear()
        self.anim_done.clear()
        self.thread = Thread(daemon=True, name="{}Thread".format(type(self).__name__), target=self._thread_run)
        self.thread.start()

    def deactivate(self) -> None:
        """ Stop the behavior thread, its animation and, if it drives, the motors. """
        with self.lock:
            self.stop_event.set()
            # Stop waiting for an animation.
            self.anim_done.set()
            if self.drives:
                self.cli.stop_all_motors()
            self.cli.cancel_anim()
        thread = self.thread
        self.thread = None
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self.JOIN_TIMEOUT)
            # The thread may have sent something between the check of stop_event and the stop above.
            if self.drives:
                self.cli.stop_all_motors()
            self.cli.cancel_anim()

    def _on_animation_completed(self, cli: Any) -> None:
        self.anim_done.set()

    def _play(self, anim_trigger: str) -> None:
        """ Play an animation trigger, without its wheel keyframes, and wait for it to complete. """
        with self.lock:
            if self.stop_event.is_set():
                return
            self.anim_done.clear()
            played = self.cli.play_anim_group(anim_trigger, allowed_types=WHEEL_FREE_TYPES)
        if played is not None:
            self.anim_done.wait(self.ANIM_TIMEOUT)

    def _can_drive(self) -> bool:
        """ Whether the wheels may move: not stopping, not held, no cliff or known table edge, and a fresh state. """
        if self.stop_event.is_set():
            return False
        reason = self.cli._wheel_motion_error()
        if reason is not None:
            logger.warning("Behavior {} does not drive: {}".format(self.get_id(), reason))
            return False
        return True

    def _drive(self, distance_mm: float, speed_mmps: float) -> None:
        """ Drive straight for a distance (negative to drive backwards), until done or until stop_event is set. """
        if not self._can_drive():
            return
        speed = speed_mmps if distance_mm >= 0.0 else -speed_mmps
        duration = abs(distance_mm) / speed_mmps
        # The lease stops the wheels even if this thread does not.
        self.cli.drive_wheels(speed, speed, lease=duration + self.LEASE_MARGIN)
        self.stop_event.wait(duration)
        self.cli.stop_all_motors()

    def _turn(self, angle_rad: float) -> None:
        """ Start to turn in place by an angle. """
        if self._can_drive():
            self.cli.turn_in_place(angle_rad)

    def _run(self) -> None:
        """ Body of the behavior. """
        raise NotImplementedError

    def _thread_run(self) -> None:
        try:
            self._run()
        except Exception:
            logger.exception("Behavior {} failed.".format(self.get_id()))
        if not self.stop_event.is_set():
            self.cli.conn.post_event(event.EvtBehaviorDone, self.cli)
