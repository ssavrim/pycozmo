"""

Brain class - high level behavior and emotion engine.

"""

import dataclasses
from threading import RLock, Thread
from queue import Queue, Empty
from typing import Any
import os
import time

from PIL import Image

from ..logger import logger, logger_reaction, logger_behavior
from .. import client
from .. import event
from . import emotions
from .. import json_loader
from .. import motion_detector
from . import needs
from .. import vision
from . import behavior
from . import activity
from .. import cube_lights
from .. import markers as marker_lib
from .. import protocol_encoder
from .. import util
from .. import robot


__all__ = [
    "Brain"
]


#: Seconds without a marker of an object before it is seen again (and ObjectPositionUpdated is posted again).
OBJECT_SEEN_TIMEOUT = 5.0
#: Seconds between two CubeMoved reactions: a cube that moves sends many packets.
CUBE_MOVED_INTERVAL = 2.0
#: Behavior that pounces on motion.
POUNCE_BEHAVIOR_ID = "PounceOnMotion_Socialize"
#: Seconds after a behavior ends before pouncing on motion again.
POUNCE_COOLDOWN = 30.0
#: Smallest fraction of the image that has to move to pounce on it.
POUNCE_MIN_AREA = 0.01
#: Seconds between turns toward motion at the edges of the camera image.
TURN_INTERVAL = 3.0
#: A safety reaction can interrupt ordinary reactions; falling and pickup supersede a cliff.
SAFETY_PRIORITY = {"CliffDetected": 1, "RobotPickedUp": 2, "RobotFalling": 3}


class Brain:
    """ Cozmo robot brain class. """

    def __init__(self, cli: client.Client, freeplay: bool = False, markers: bool = False,
                 motion: bool = False) -> None:
        """
        ``freeplay`` lets the brain choose and run behaviors by itself, from the freeplay activities, when no reaction
        is running. It is off by default: the brain then only reacts.

        ``markers`` makes the brain look for markers (the cubes and the charger) in the images of the camera, which
        turns the camera on and costs a thread of its own. It needs the marker library of the prepared resources
        (docs/specs/markers.md); without it, a warning is logged and the markers are not used. It is off by default.

        ``motion`` lets the brain drive: off the charger at start, toward motion that the camera sees and to pounce on
        it, which turns the camera on. It is off by default: the brain then never moves the wheels. The behaviors that
        drive use the motion limits of Client and stop on cliffs, known table edges and pickup.

        The cubes that connect play the light animation of the trigger ``Connected`` and can play the others with
        ``play_cube_animation``.
        """
        super().__init__()

        self.cli = cli
        self.freeplay = freeplay
        self.motion = motion
        self._lock = RLock()
        self.stop_flag = False
        self.reaction_queue: Queue[str] = Queue()
        self.behavior: behavior.Behavior | None = None
        self.running_reaction: str | None = None
        self.behavior_chooser: activity.BehaviorChooser | None = None
        self._behavior_started_at: float | None = None
        self.behavior_end_time = 0.0
        self.last_turn_time = 0.0

        # TODO: Load configuration. See cozmo_resources/config/features.json

        util.check_assets()

        start_time = time.perf_counter()
        resource_dir = str(util.get_cozmo_asset_dir())
        self.activities = activity.load_activities(resource_dir)
        self.behaviors = behavior.load_behaviors(resource_dir, self.cli)
        self.emotion_types = emotions.load_emotion_types(resource_dir)
        self.emotion_events = emotions.load_emotion_events(resource_dir)
        self.mood = emotions.Mood(self.emotion_types, self.emotion_events)
        self.needs = needs.NeedsModel(needs.load_needs_config(resource_dir))
        self.context = activity.SelectionContext(
            needs=self.needs, mood=self.mood, runnable=self.is_behavior_runnable,
            running=self.is_behavior_running, running_reaction=lambda: self.running_reaction,
            can_interrupt=self.can_interrupt_reaction)
        self.reaction_manager = behavior.ReactionTriggerManager(
            behavior.load_reaction_triggers(resource_dir), self.context)
        self.cli.load_anims()
        self.cube_lights = cube_lights.CubeLightManager(
            self.cli, cube_lights.load_cube_light_animations(resource_dir),
            cube_lights.load_cube_animation_triggers(resource_dir))
        self.cube_lights.attach()
        # Markers: the watcher that looks for them (if enabled), those of the last image and when each object was seen.
        self.marker_watcher: marker_lib.MarkerWatcher | None = None
        self.visible_markers: list[marker_lib.Marker] = []
        self._object_seen: dict[str, float] = {}
        self._cube_moved_time: float | None = None
        if markers:
            self._init_markers(resource_dir)
        self.vision_config: dict[str, Any] = json_loader.load_json_file(
            os.path.join(resource_dir, "cozmo_resources", "config", "engine", "vision_config.json")) if motion else {}
        logger.info("Loaded resources in {:.02f} s.".format(time.perf_counter() - start_time))

        self.cli.add_handler(event.EvtBehaviorDone, self.on_behavior_done)
        self.cli.add_handler(event.EvtCliffDetectedChange, self.on_cliff_detected)
        self.cli.add_handler(event.EvtRobotOrientationChange, self.on_robot_orientation_change)
        self.cli.add_handler(event.EvtRobotPickedUpChange, self.on_robot_picked_up_change)
        self.cli.add_handler(event.EvtRobotFallingChange, self.on_robot_falling_change)
        self.cli.add_handler(event.EvtRobotOnChargerChange, self.on_robot_on_charger_change)
        self.cli.add_handler(protocol_encoder.ObjectMoved, self.on_object_moved)
        if motion:
            self.cli.add_handler(event.EvtMotionDetected, self.on_motion_detected)
            self.cli.add_handler(event.EvtPeripheralMotion, self.on_peripheral_motion)
        # TODO: ...

        self.reaction_thread = Thread(daemon=True, name="ReactionThread", target=self.reaction_thread_run)
        self.heartbeat_thread = Thread(daemon=True, name="HeartbeatThread", target=self.heartbeat_thread_run)

        # Current activity
        self.activity = self.activities["Freeplay"]
        # Container of the freeplay activities, that chooses the behaviors.
        self.freeplay_activity = self.activities.get("StrictPriorityFreeplay")

    def start(self) -> None:
        """ Start the brain threads. """
        # Request firmware cliff protection before any background behavior starts.
        self.cli.enable_stop_on_cliff(True)
        # Connect to robot
        self.reaction_thread.start()
        self.heartbeat_thread.start()
        if self.marker_watcher is not None:
            self.cli.enable_camera(True)
            self.marker_watcher.start()
        if self.motion:
            if self.cli.is_on_charger:
                self.activate_behavior("DriveOffCharger")
            if self.vision_config.get("InitialVisionModes", {}).get("DetectingMotion"):
                detector = motion_detector.MotionDetector.from_config(self.vision_config.get("MotionDetector", {}))
                self.cli.vision.enable_motion_detection(detector=detector)
                self.cli.enable_camera(True)

    def stop(self) -> None:
        """ Stop the brain, its behavior and the motors. """
        # Disconnect from robot
        self.stop_flag = True
        self._halt_behavior()
        if self.motion:
            self.cli.vision.stop()
        if self.heartbeat_thread.is_alive():
            self.heartbeat_thread.join()
        if self.reaction_thread.is_alive():
            self.reaction_thread.join()
        if self.marker_watcher is not None:
            self.marker_watcher.stop()
        self.cube_lights.stop()

    def on_behavior_done(self, cli: client.Client) -> None:
        """ Deactivate the behavior that has completed. """
        if self.behavior:
            logger_reaction.info("Done.")
            self.deactivate_behavior()

    def on_cliff_detected(self, cli: client.Client, state: bool) -> None:
        """ React to a cliff. """
        if state and not self.stop_flag:
            self._halt_behavior()
            self.post_reaction("CliffDetected")

    def on_robot_orientation_change(self, cli: client.Client, orientation: robot.RobotOrientation) -> None:
        """ React to an orientation change. Disabled for now. """
        # TODO: Enable once the ReactToRobotOnBack, ReactToRobotOnSide, ReactToRobotOnFace and ReactToReturnedToTreads
        #  behaviors are implemented.
        # if orientation == robot.RobotOrientation.ON_THREADS:
        #     self.post_reaction("ReturnedToTreads")
        # elif orientation == robot.RobotOrientation.ON_BACK:
        #     self.post_reaction("RobotOnBack")
        # elif orientation == robot.RobotOrientation.ON_FACE:
        #     self.post_reaction("RobotOnFace")
        # elif orientation == robot.RobotOrientation.ON_LEFT_SIDE or \
        #         orientation == robot.RobotOrientation.ON_RIGHT_SIDE:
        #     self.post_reaction("RobotOnSide")
        pass

    def on_robot_picked_up_change(self, cli: client.Client, state: bool) -> None:
        """ React to being picked up. """
        if state and not self.stop_flag:
            self._halt_behavior()
            self.post_reaction("RobotPickedUp")

    def on_robot_falling_change(self, cli: client.Client, state: bool) -> None:
        """ React to falling. """
        if state and not self.stop_flag:
            self._halt_behavior()
            self.post_reaction("RobotFalling")

    def _halt_behavior(self) -> None:
        """ Request a stop before waiting for arbitration, and cancel queued animation tracks. """
        self.cli.stop_all_motors()
        with self._lock:
            try:
                self.deactivate_behavior()
            finally:
                try:
                    self.cli.cancel_anim()
                finally:
                    self.cli.stop_all_motors()

    def can_interrupt_reaction(self, trigger: str, running_trigger: str) -> bool:
        return SAFETY_PRIORITY.get(trigger, 0) > SAFETY_PRIORITY.get(running_trigger, 0)

    def _current_safety_reaction(self) -> str | None:
        """ Revalidate queued safety events against the latest reported posture. """
        flags = self.cli.robot_status
        if flags & robot.RobotStatusFlag.IS_FALLING:
            return "RobotFalling"
        if flags & robot.RobotStatusFlag.IS_PICKED_UP:
            return "RobotPickedUp"
        if flags & robot.RobotStatusFlag.CLIFF_DETECTED:
            return "CliffDetected"
        return None

    def on_robot_on_charger_change(self, cli: client.Client, state: bool) -> None:
        """ React to being placed on the charger. """
        if state:
            self.post_reaction("PlacedOnCharger")

    def can_move(self) -> bool:
        """ Whether the brain may drive now: motion is enabled, and the robot is idle, not held, not at a cliff. """
        return (self.motion and not self.stop_flag and self.behavior is None and not self.cli.is_on_charger
                and self._current_safety_reaction() is None)

    def on_motion_detected(self, cli: client.Client, motion: motion_detector.Motion) -> None:
        """ Pounce on motion when idle. """
        with self._lock:
            if (motion.area >= POUNCE_MIN_AREA and self.can_move()
                    and time.monotonic() - self.behavior_end_time > POUNCE_COOLDOWN):
                self.activate_behavior(POUNCE_BEHAVIOR_ID)

    def on_peripheral_motion(self, cli: client.Client, motion: motion_detector.PeripheralMotion) -> None:
        """ Turn toward motion at the edges of the camera image when idle. """
        with self._lock:
            now = time.monotonic()
            if (not self.can_move() or now - self.last_turn_time < TURN_INTERVAL
                    or cli._wheel_motion_error() is not None):
                return
            self.last_turn_time = now
            turn_angle, head_angle = vision.get_image_point_angles(cli, *motion.centroid)
            logger_reaction.info("Turning toward motion at the {} edge.".format(motion.region))
            cli.turn_in_place(turn_angle)
            cli.set_head_angle(cli.head_angle.radians + head_angle)

    def on_camera_image(self, cli: client.Client, new_im: Image.Image) -> None:
        """ Process images, coming from the robot camera. """
        if self.marker_watcher is not None:
            self.marker_watcher.submit(new_im)
        # TODO: See cozmo_resources/config/engine/vision_config.json
        # TODO: face detection
        # self.process_reaction_trigger("FacePositionUpdate")?
        # TODO: pet detection
        # self.process_reaction_trigger("PetInitialDetection")
        # TODO: laser detection
        # TODO: facial expression estimation
        # TODO: smile amount detection
        # TODO: blink amount detection
        # TODO: gaze detection?
        # TODO: image quality check
        pass

    def _init_markers(self, resource_dir: str) -> None:
        """ Load the marker library and set up the watcher; without the library, the markers are not used. """
        try:
            library = marker_lib.load_marker_library(resource_dir)
        except FileNotFoundError:
            logger.warning("No marker library in the resources: the markers are not used. "
                           "See docs/specs/markers.md to prepare it.")
            return
        self.marker_watcher = marker_lib.MarkerWatcher(marker_lib.MarkerDetector(library), self.on_markers)
        self.cli.add_handler(event.EvtNewRawCameraImage, self.on_camera_image)

    def on_markers(self, found: list[marker_lib.Marker]) -> None:
        """
        The markers of an image. A cube or the charger that was not seen for OBJECT_SEEN_TIMEOUT seconds posts
        ObjectPositionUpdated, the trigger that makes the robot acknowledge an object.
        """
        self.visible_markers = list(found)
        now = time.monotonic()
        new_object = False
        for marker in found:
            cube = marker_lib.cube_marker(marker.type)
            if cube is not None:
                key = "LIGHTCUBE{}".format(cube[0])
            elif marker.type == marker_lib.MarkerType.CHARGER:
                key = "CHARGER"
            else:
                continue
            last = self._object_seen.get(key)
            self._object_seen[key] = now
            if last is None or now - last > OBJECT_SEEN_TIMEOUT:
                logger_reaction.debug("Saw {}".format(key))
                new_object = True
        if new_object:
            self.post_reaction("ObjectPositionUpdated")

    def on_object_moved(self, cli: client.Client, pkt: protocol_encoder.ObjectMoved) -> None:
        """ A cube that moves posts CubeMoved, at most once per CUBE_MOVED_INTERVAL seconds. """
        now = time.monotonic()
        if self._cube_moved_time is None or now - self._cube_moved_time >= CUBE_MOVED_INTERVAL:
            self._cube_moved_time = now
            self.post_reaction("CubeMoved")

    def play_cube_animation(self, name: str, object_id: int | None = None) -> int:
        """
        Play a light animation, by the name of its trigger (``Flash``, ``Dance_01``...) or of the animation, on a
        connected cube or on all of them. Returns the number of cubes it plays on.
        """
        return self.cube_lights.play(name, object_id)

    def post_reaction(self, reaction_trigger: str) -> None:
        """ Post a reaction trigger to the reaction trigger queue. """
        if self.stop_flag:
            return
        logger_reaction.debug("Posting {}".format(reaction_trigger))
        self.reaction_queue.put(reaction_trigger)

    def reaction_thread_run(self) -> None:
        """ Reaction thread loop. Reaction trigger queue processing. """
        while not self.stop_flag:
            try:
                reaction_trigger = self.reaction_queue.get(timeout=0.05)
            except Empty:
                continue
            except Exception as e:
                logger.error("Failed to get from reaction trigger queue. {}".format(e))
                continue

            try:
                logger_reaction.info("Processing {}".format(reaction_trigger))
                self.process_emotion_event(reaction_trigger)
                self.process_reaction(reaction_trigger)
            except Exception as e:
                logger.error("Failed to dispatch reaction trigger '{}'. {}".format(reaction_trigger, e))
                continue

    def process_emotion_event(self, reaction_trigger: str) -> None:
        """ Process emotion events by applying affectors to emotion types. """
        if not self.mood.apply_event(reaction_trigger):
            logger_reaction.warning("Failed to find emotion event for {}.".format(reaction_trigger))

    def process_reaction(self, reaction_trigger: str) -> None:
        """ Tell the reaction trigger manager about a trigger and run the reaction that fires. """
        with self._lock:
            if self.stop_flag:
                return
            self.reaction_manager.notify(reaction_trigger)
            self.check_reactions()

    def check_reactions(self) -> str | None:
        """ Run the highest-priority safety reaction, otherwise the last ordinary reaction. """
        with self._lock:
            if self.stop_flag:
                return None
            fired = self.reaction_manager.check(self.context)
            current_safety = self._current_safety_reaction()
            disabled = self.behavior.disabled_reaction_triggers if self.behavior is not None else frozenset()
            # A running behavior never disables a safety reaction.
            fired = [entry for entry in fired if entry.name in SAFETY_PRIORITY or entry.name not in disabled]
            fired = [entry for entry in fired
                     if (entry.name not in SAFETY_PRIORITY and current_safety is None)
                     or entry.name == current_safety]
            if not fired:
                return None
            # TODO: Handle should_resume_last.
            entry = max(reversed(fired), key=lambda entry: SAFETY_PRIORITY.get(entry.name, 0))
            logger_reaction.info("Reaction {} -> {}".format(entry.name, entry.behavior_id))
            self.activate_behavior(entry.behavior_id, reaction_trigger=entry.name)
            return entry.behavior_id

    def is_behavior_running(self, behavior_id: str) -> bool:
        return self.behavior is not None and self.behavior.get_id() == behavior_id

    def is_behavior_runnable(self, behavior_id: str) -> bool:
        """ Whether a behavior can run: it exists and, to drive off the charger, the robot is on it. """
        candidate = self.behaviors.get(behavior_id)
        if candidate is None or (candidate.drives and not self.motion):
            return False
        if behavior_id == "DriveOffCharger":
            return bool(self.cli.robot_status & robot.RobotStatusFlag.IS_ON_CHARGER)
        return True

    def is_behavior_implemented(self, behavior_id: str) -> bool:
        """ Whether a behavior does something: the freeplay only chooses these, reactions run anyway. """
        candidate = self.behaviors.get(behavior_id)
        return candidate is not None and type(candidate) is not behavior.Behavior

    def choose_behavior(self) -> str | None:
        """ Choose and run the next behavior of the freeplay, when nothing runs. Returns its identifier. """
        with self._lock:
            if (self.stop_flag or self._current_safety_reaction() is not None
                    or self.behavior is not None or self.freeplay_activity is None):
                return None
            context = dataclasses.replace(
                self.context, runnable=lambda b: self.is_behavior_implemented(b) and self.is_behavior_runnable(b))
            behavior_id = self.freeplay_activity.choose(context, self.activities)
            if behavior_id is None:
                return None
            sub_activity = self.activities.get(getattr(self.freeplay_activity, "current", None) or "")
            chooser = sub_activity.get_chooser() if sub_activity is not None else None
            logger_behavior.info("Freeplay chose {}".format(behavior_id))
            self.activate_behavior(behavior_id, chooser=chooser)
            return behavior_id

    def activate_behavior(
            self, behavior_id: str, reaction_trigger: str | None = None,
            chooser: activity.BehaviorChooser | None = None) -> None:
        with self._lock:
            if self.stop_flag:
                return
            current_safety = self._current_safety_reaction()
            if ((current_safety is not None and reaction_trigger != current_safety)
                    or (reaction_trigger in SAFETY_PRIORITY and reaction_trigger != current_safety)):
                return
            new_behavior = self.behaviors.get(behavior_id)
            if new_behavior and new_behavior.drives and not self.motion:
                logger_behavior.info("{} is not activated: the motion of the brain is off.".format(behavior_id))
            elif new_behavior:
                self.deactivate_behavior()
                logger_behavior.info("Activating {}".format(behavior_id))
                self.behavior = new_behavior
                self.running_reaction = reaction_trigger
                self.behavior_chooser = chooser
                self._behavior_started_at = self.context.clock()
                if chooser is not None:
                    chooser.started(behavior_id)
                try:
                    self.cli.activate_behavior(self.behavior)  # type: ignore[arg-type]
                except Exception:
                    self._halt_behavior()
                    raise
            else:
                logger_reaction.error("Failed to find behavior {}.".format(behavior_id))

    def deactivate_behavior(self) -> None:
        with self._lock:
            if self.behavior:
                behavior_id = self.behavior.get_id()
                logger_behavior.info("Deactivating {}".format(behavior_id))
                old_behavior = self.behavior
                chooser = self.behavior_chooser
                self.behavior = None
                self.running_reaction = None
                self.behavior_chooser = None
                self._behavior_started_at = None
                self.behavior_end_time = time.monotonic()
                try:
                    self.cli.deactivate_behavior(old_behavior)  # type: ignore[arg-type]
                finally:
                    if chooser is not None:
                        chooser.stopped(behavior_id)

    def check_behavior_timeout(self) -> None:
        """ Stop a behavior that has not completed within the runtime limit. """
        with self._lock:
            max_runtime = self.behavior.max_runtime if self.behavior is not None else None
            if (self._behavior_started_at is not None and max_runtime is not None
                    and self.context.clock() - self._behavior_started_at >= max_runtime):
                logger_behavior.warning("Behavior timed out.")
                self._halt_behavior()

    def heartbeat_thread_run(self) -> None:
        """ Heartbeat thread loop. """

        # Raise head.
        angle = (robot.MAX_HEAD_ANGLE.radians - robot.MIN_HEAD_ANGLE.radians) / 2.0
        self.cli.set_head_angle(angle)

        cnt = 1
        timer = util.FPSTimer(robot.FRAME_RATE)
        while not self.stop_flag:

            self.check_behavior_timeout()
            self.cube_lights.update()
            # TODO: Timers

            if cnt % robot.FRAME_RATE == 0:
                self.tick()

            if cnt % (30 * 60) == 0:
                self.post_reaction("Hiccup")

            cnt += 1
            timer.sleep()

    def tick(self) -> None:
        """ Once per second: update the needs, check the reactions that depend on the state, and choose a behavior. """
        try:
            self.update_emotion_types()
            self.needs.update()
            self.check_reactions()
            if self.freeplay:
                self.choose_behavior()
        except Exception as e:
            logger.error("Failed to tick the brain. {}".format(e))

    def update_emotion_types(self) -> None:
        """ Update emotion types from their decay functions. """
        for emotion_type in self.emotion_types.values():
            emotion_type.update()
