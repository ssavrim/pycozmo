
import os
import tempfile
import unittest
from queue import Queue
from threading import Event, RLock, Thread
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import Mock, patch

import numpy as np

from pycozmo import anim, anim_encoder, event, markers, protocol_encoder, robot, util
from pycozmo.fork_brain import activity, behavior
from pycozmo.fork_brain.brain import POUNCE_BEHAVIOR_ID, POUNCE_COOLDOWN, Brain
from pycozmo.fork_brain.emotions import DecayGraph, EmotionType, Mood, Node
from pycozmo.motion_detector import Motion, PeripheralMotion
from tests.fork_brain.test_mood_needs import Clock


#: Default time limit of the behaviors.
TIMEOUT = 20.0


class FakeClient:
    def __init__(self) -> None:
        self.robot_status = 0
        self.activated: list[str] = []
        self.deactivated: list[str] = []
        self.stop_all_motors = Mock()
        self.cancel_anim = Mock()
        self.conn = Mock()
        self.is_on_charger = False
        self.motion_error: str | None = None
        self.head_angle = util.Angle(radians=0.0)
        self.camera_config = None
        self.turn_in_place = Mock()
        self.set_head_angle = Mock()

    def enable_stop_on_cliff(self, enable: bool = True) -> None:
        self.conn.send(protocol_encoder.EnableStopOnCliff(enable=enable))

    def _wheel_motion_error(self) -> str | None:
        return self.motion_error

    def activate_behavior(self, b: Any) -> None:
        self.activated.append(b.get_id())

    def deactivate_behavior(self, b: Any) -> None:
        self.deactivated.append(b.get_id())


class DispatchingFakeClient(FakeClient, event.Dispatcher):
    """ Offline client with the real dispatcher and behavior activation lifecycle. """

    def __init__(self) -> None:
        FakeClient.__init__(self)
        event.Dispatcher.__init__(self)
        self.play_anim_group = Mock(return_value=None)

    def activate_behavior(self, b: Any) -> None:
        super().activate_behavior(b)
        self.add_child_dispatcher(b)
        b.activate()

    def deactivate_behavior(self, b: Any) -> None:
        super().deactivate_behavior(b)
        self.del_child_dispatcher(b)
        b.deactivate()


class Implemented(behavior.Behavior):
    """ A behavior that is not the placeholder class. """


def make_behavior(cls: Any, behavior_id: str) -> behavior.Behavior:
    behavior_object: behavior.Behavior = cls(FakeClient(), {"behaviorID": behavior_id})
    return behavior_object


def make_brain(triggers: list[dict[str, Any]], behavior_ids: list[str], freeplay: bool = False,
               motion: bool = False) -> Brain:
    """ A brain without the resources, the threads and the robot. """
    brain = object.__new__(Brain)
    brain.cli = FakeClient()    # type: ignore[assignment]
    brain.freeplay = freeplay
    brain.motion = motion
    brain.behavior_end_time = -1000.0
    brain.last_turn_time = -1000.0
    brain.stop_flag = False
    brain._lock = RLock()
    clock = Clock()
    graph = DecayGraph([Node(0.0, 0.0), Node(30.0, 1.0)])
    brain.emotion_types = {"Confident": EmotionType("Confident", graph, graph, clock=clock)}
    brain.mood = Mood(brain.emotion_types, {}, clock=clock)
    brain.needs = None      # type: ignore[assignment]
    brain.behaviors = {b: make_behavior(Implemented, b) for b in behavior_ids}
    brain.behavior = None
    brain.running_reaction = None
    brain.behavior_chooser = None
    brain._behavior_started_at = None
    brain.activities = {}
    brain.freeplay_activity = None
    brain.context = activity.SelectionContext(
        clock=clock, mood=brain.mood, runnable=brain.is_behavior_runnable,
        running=brain.is_behavior_running, running_reaction=lambda: brain.running_reaction,
        can_interrupt=brain.can_interrupt_reaction)
    brain.reaction_manager = behavior.ReactionTriggerManager(
        [behavior.ReactionTrigger.from_json(t) for t in triggers], brain.context)
    brain.reaction_queue = Queue()
    brain.marker_watcher = None
    brain.visible_markers = []
    brain._object_seen = {}
    brain._cube_moved_time = None
    return brain


def marker(marker_type: markers.MarkerType) -> markers.Marker:
    return markers.Marker(marker_type, np.zeros((4, 2), dtype=np.float32), 0.0, 10)


def posted(brain: Brain) -> list[str]:
    result = []
    while not brain.reaction_queue.empty():
        result.append(brain.reaction_queue.get())
    return result


class FakeCubeLights:
    def __init__(self) -> None:
        self.played: list[tuple[str, int | None]] = []

    def play(self, name: str, object_id: int | None = None) -> int:
        self.played.append((name, object_id))
        return 1


FRUSTRATION: list[dict[str, Any]] = [
    dict(reactionTrigger="Frustration", behaviorID="Minor",
         frustrationParams=dict(maxConfidence=-0.6, cooldownTime_s=60.0)),
    dict(reactionTrigger="Frustration", behaviorID="Major",
         frustrationParams=dict(maxConfidence=-0.9, cooldownTime_s=60.0)),
]


class TestBrain(unittest.TestCase):

    def test_frustration_reaction_follows_the_confidence(self):
        brain = make_brain(FRUSTRATION, ["Minor", "Major"])
        self.assertIsNone(brain.check_reactions())
        brain.emotion_types["Confident"].set(-0.7)
        self.assertEqual(brain.check_reactions(), "Minor")
        self.assertEqual(brain.running_reaction, "Frustration")
        brain.emotion_types["Confident"].set(-0.95)
        self.assertIsNone(brain.check_reactions())          # no new frustration while one runs
        brain.on_behavior_done(brain.cli)
        self.assertEqual(brain.check_reactions(), "Major")
        self.assertEqual(brain.cli.activated, ["Minor", "Major"])        # type: ignore[attr-defined]

    def test_reaction_with_an_unimplemented_behavior_still_fires(self):
        brain = make_brain(FRUSTRATION, [])
        brain.behaviors = {b: make_behavior(behavior.Behavior, b) for b in ("Minor", "Major")}
        brain.emotion_types["Confident"].set(-0.7)
        self.assertEqual(brain.check_reactions(), "Minor")

    def test_reaction_to_a_posted_trigger(self):
        triggers = [dict(reactionTrigger="RobotPickedUp", behaviorID="Pickup"),
                    dict(reactionTrigger="CliffDetected", behaviorID="Cliff")]
        brain = make_brain(triggers, ["Pickup", "Cliff"])
        brain.cli.robot_status = robot.RobotStatusFlag.IS_PICKED_UP
        brain.process_reaction("RobotPickedUp")
        self.assertEqual(brain.behavior.get_id(), "Pickup")      # type: ignore[union-attr]
        self.assertEqual(brain.running_reaction, "RobotPickedUp")
        # A cliff notification does not supersede pickup, and is revalidated when used later.
        brain.process_reaction("CliffDetected")
        self.assertEqual(brain.behavior.get_id(), "Pickup")      # type: ignore[union-attr]
        # Once the reaction is done, the trigger that was latched is used.
        brain.on_behavior_done(brain.cli)
        self.assertIsNone(brain.behavior)
        self.assertIsNone(brain.running_reaction)
        brain.cli.robot_status = robot.RobotStatusFlag.CLIFF_DETECTED
        self.assertEqual(brain.check_reactions(), "Cliff")

    def test_runnable(self):
        brain = make_brain([], ["Real"])
        brain.behaviors["Placeholder"] = make_behavior(behavior.Behavior, "Placeholder")
        brain.behaviors["DriveOffCharger"] = make_behavior(Implemented, "DriveOffCharger")
        self.assertTrue(brain.is_behavior_runnable("Real"))
        self.assertTrue(brain.is_behavior_runnable("Placeholder"))      # a reaction runs anyway
        self.assertTrue(brain.is_behavior_implemented("Real"))
        self.assertFalse(brain.is_behavior_implemented("Placeholder"))
        self.assertFalse(brain.is_behavior_implemented("Unknown"))
        self.assertFalse(brain.is_behavior_runnable("Unknown"))
        self.assertFalse(brain.is_behavior_runnable("DriveOffCharger"))
        brain.cli.robot_status = robot.RobotStatusFlag.IS_ON_CHARGER
        self.assertTrue(brain.is_behavior_runnable("DriveOffCharger"))

    def test_freeplay_choice_and_chooser_notifications(self):
        brain = make_brain([], ["A", "B"], freeplay=True)
        chooser = activity.BehaviorChooser("StrictPriority", ["A", "B"])
        sub = SimpleNamespace(get_chooser=lambda: chooser)
        brain.activities = {"Sub": sub}      # type: ignore[dict-item]
        brain.freeplay_activity = SimpleNamespace(      # type: ignore[assignment]
            current="Sub", choose=lambda context, activities: chooser.choose(context))
        self.assertEqual(brain.choose_behavior(), "A")
        self.assertEqual(brain.running_reaction, None)
        self.assertTrue(brain.is_behavior_running("A"))
        # Nothing is chosen while a behavior runs.
        self.assertIsNone(brain.choose_behavior())
        brain.on_behavior_done(brain.cli)
        self.assertIsNone(brain.behavior)
        self.assertFalse(chooser._states["A"].running)
        self.assertIsNotNone(chooser._states["A"].last_stop)

    def test_freeplay_skips_unimplemented_behaviors(self):
        brain = make_brain([], ["A", "B"], freeplay=True)
        brain.behaviors["A"] = make_behavior(behavior.Behavior, "A")
        chooser = activity.BehaviorChooser("StrictPriority", ["A", "B"])
        brain.activities = {"Sub": SimpleNamespace(get_chooser=lambda: chooser)}      # type: ignore[dict-item]
        brain.freeplay_activity = SimpleNamespace(      # type: ignore[assignment]
            current="Sub", choose=lambda context, activities: chooser.choose(context))
        self.assertEqual(brain.choose_behavior(), "B")

    def test_a_reaction_interrupts_a_freeplay_behavior(self):
        triggers = [dict(reactionTrigger="RobotPickedUp", behaviorID="Pickup")]
        brain = make_brain(triggers, ["A", "Pickup"], freeplay=True)
        brain.activate_behavior("A")
        brain.cli.robot_status = robot.RobotStatusFlag.IS_PICKED_UP
        brain.process_reaction("RobotPickedUp")
        self.assertEqual(brain.behavior.get_id(), "Pickup")      # type: ignore[union-attr]
        self.assertEqual(brain.cli.deactivated, ["A"])           # type: ignore[attr-defined]


class TestBrainSafety(unittest.TestCase):

    def test_cliff_requests_a_stop_before_waiting_for_the_behavior_lock(self):
        brain = make_brain([], [])
        stop_requested = Event()
        brain.cli.stop_all_motors.side_effect = stop_requested.set  # type: ignore[attr-defined]
        worker = Thread(target=brain.on_cliff_detected, args=(brain.cli, True), daemon=True)
        try:
            with brain._lock:
                worker.start()
                self.assertTrue(stop_requested.wait(1.0))
        finally:
            worker.join(timeout=1.0)
        self.assertFalse(worker.is_alive())

    def test_cancellation_failure_still_requests_a_final_motor_stop(self):
        brain = make_brain([], [])
        calls = Mock()
        calls.attach_mock(cast(Mock, brain.cli.stop_all_motors), "stop")
        calls.attach_mock(cast(Mock, brain.cli.cancel_anim), "cancel")
        brain.cli.cancel_anim.side_effect = RuntimeError("cancel failed")  # type: ignore[attr-defined]
        with self.assertRaises(RuntimeError):
            brain.on_cliff_detected(brain.cli, True)
        self.assertEqual([call[0] for call in calls.mock_calls], ["stop", "cancel", "stop"])

    def test_safety_events_stop_before_reaction_processing_even_when_stationary(self):
        for handler in ("on_cliff_detected", "on_robot_picked_up_change", "on_robot_falling_change"):
            with self.subTest(handler=handler):
                brain = make_brain([], ["A"])
                brain.activate_behavior("A")
                getattr(brain, handler)(brain.cli, True)
                brain.cli.stop_all_motors.assert_called()  # type: ignore[attr-defined]
                brain.cli.cancel_anim.assert_called()      # type: ignore[attr-defined]
                self.assertIsNone(brain.behavior)
                self.assertEqual(len(posted(brain)), 1)

    def test_cliff_wins_over_simultaneous_minor_reaction_and_interrupts_one(self):
        triggers = [dict(reactionTrigger="CliffDetected", behaviorID="Cliff"),
                    dict(reactionTrigger="CubeMoved", behaviorID="Minor")]
        brain = make_brain(triggers, ["Cliff", "Minor"])
        brain.process_reaction("CubeMoved")
        brain.cli.robot_status = robot.RobotStatusFlag.CLIFF_DETECTED
        brain.reaction_manager.notify("CliffDetected")
        brain.reaction_manager.notify("CubeMoved")
        self.assertEqual(brain.check_reactions(), "Cliff")
        self.assertEqual(brain.cli.deactivated, ["Minor"])  # type: ignore[attr-defined]

    def test_stale_cliff_cannot_run_after_pickup_or_after_cliff_clears(self):
        triggers = [dict(reactionTrigger="CliffDetected", behaviorID="Cliff"),
                    dict(reactionTrigger="RobotPickedUp", behaviorID="Pickup")]
        for flags, expected in ((robot.RobotStatusFlag.IS_PICKED_UP, "Pickup"), (0, None)):
            brain = make_brain(triggers, ["Cliff", "Pickup"])
            brain.cli.robot_status = flags
            brain.reaction_manager.notify("CliffDetected")
            brain.reaction_manager.notify("RobotPickedUp")
            self.assertEqual(brain.check_reactions(), expected)

    def test_falling_supersedes_pickup_and_cliff(self):
        triggers = [dict(reactionTrigger=t, behaviorID=t)
                    for t in ("CliffDetected", "RobotPickedUp", "RobotFalling")]
        brain = make_brain(triggers, [t["behaviorID"] for t in triggers])
        brain.cli.robot_status = (robot.RobotStatusFlag.IS_FALLING | robot.RobotStatusFlag.IS_PICKED_UP
                                  | robot.RobotStatusFlag.CLIFF_DETECTED)
        for trigger in triggers:
            brain.reaction_manager.notify(trigger["reactionTrigger"])
        self.assertEqual(brain.check_reactions(), "RobotFalling")

    def test_unsafe_state_inhibits_ordinary_activation_and_freeplay(self):
        brain = make_brain([], ["A"], freeplay=True)
        brain.freeplay_activity = Mock()
        brain.cli.robot_status = robot.RobotStatusFlag.CLIFF_DETECTED
        self.assertIsNone(brain.choose_behavior())
        brain.activate_behavior("A")
        self.assertIsNone(brain.behavior)

    def test_behavior_timeout_stops_a_behavior_that_never_completes(self):
        brain = make_brain([], ["A"])
        brain.activate_behavior("A")
        brain.context.clock.now = TIMEOUT - 0.1  # type: ignore[attr-defined]
        brain.check_behavior_timeout()
        self.assertIsNotNone(brain.behavior)
        brain.context.clock.now = TIMEOUT  # type: ignore[attr-defined]
        brain.check_behavior_timeout()
        self.assertIsNone(brain.behavior)
        brain.cli.stop_all_motors.assert_called()  # type: ignore[attr-defined]
        brain.cli.cancel_anim.assert_called()  # type: ignore[attr-defined]

    def test_stop_cancels_behavior_and_prevents_later_activation(self):
        brain = make_brain([], ["A"])
        brain.heartbeat_thread = Mock(is_alive=Mock(return_value=False))
        brain.reaction_thread = Mock(is_alive=Mock(return_value=False))
        brain.cube_lights = Mock()
        brain.activate_behavior("A")
        brain.stop()
        brain.cli.stop_all_motors.assert_called()  # type: ignore[attr-defined]
        brain.cli.cancel_anim.assert_called()  # type: ignore[attr-defined]
        brain.activate_behavior("A")
        brain.process_reaction("RobotPickedUp")
        brain.on_cliff_detected(brain.cli, True)
        self.assertIsNone(brain.behavior)
        self.assertEqual(posted(brain), [])

    def test_start_requests_firmware_cliff_stop_before_starting_threads(self):
        brain = make_brain([], [])
        calls = Mock()
        calls.attach_mock(cast(Mock, brain.cli.conn), "conn")
        brain.reaction_thread = calls.reaction_thread
        brain.heartbeat_thread = calls.heartbeat_thread
        brain.start()
        self.assertEqual(calls.mock_calls[0][0], "conn.send")
        packet = calls.mock_calls[0].args[0]
        self.assertIsInstance(packet, protocol_encoder.EnableStopOnCliff)
        self.assertTrue(packet.enable)

    def test_activation_failure_stops_and_clears_the_behavior(self):
        brain = make_brain([], ["A"])
        with patch.object(brain.cli, "activate_behavior", side_effect=RuntimeError("partial start")):
            with self.assertRaises(RuntimeError):
                brain.activate_behavior("A")
        self.assertIsNone(brain.behavior)
        brain.cli.stop_all_motors.assert_called()  # type: ignore[attr-defined]


class TestBehaviorAnimationSafety(unittest.TestCase):

    def test_empty_or_unavailable_animation_completes_without_waiting(self):
        for triggers in ([], ["Unknown"]):
            with self.subTest(triggers=triggers):
                brain = make_brain([], [])
                cli = DispatchingFakeClient()
                brain.cli = cli  # type: ignore[assignment]
                cli.add_handler(event.EvtBehaviorDone, brain.on_behavior_done)
                brain.behaviors = {
                    "A": behavior.BehaviorPlayAnim(cast(Any, cli), {"behaviorID": "A", "animTriggers": triggers}),
                    "Cliff": behavior.BehaviorReactToCliff(cast(Any, cli), {"behaviorID": "Cliff"})}
                brain.activate_behavior("A")
                self.assertIsNone(brain.behavior)
                self.assertEqual(cli.deactivated, ["A"])
                self.assertEqual(cli.dispatch_children, [])

                # The next safety reaction must not receive a late completion from A.
                cli.robot_status = robot.RobotStatusFlag.CLIFF_DETECTED
                cli.play_anim_group.return_value = "cliff-clip"
                brain.activate_behavior("Cliff", reaction_trigger="CliffDetected")
                self.assertIs(brain.behavior, brain.behaviors["Cliff"])
                self.assertEqual(brain.running_reaction, "CliffDetected")
                self.assertEqual(cli.dispatch_children, [brain.behaviors["Cliff"]])
                cli.conn.post_event.assert_not_called()

    def test_behavior_animation_filters_out_wheels_and_heading_turns(self):
        cli = Mock()
        candidate = behavior.BehaviorReactToCliff(cli, {"behaviorID": "Cliff"})
        candidate.activate()
        allowed_types = cli.play_anim_group.call_args.kwargs["allowed_types"]
        clip = anim_encoder.AnimClip("synthetic", [
            anim_encoder.AnimBodyMotion(speed=50, radius_mm=32767, duration_ms=100),
            anim_encoder.AnimTurnToRecordedHeading(),
            anim_encoder.AnimHeadAngle(angle_deg=10, duration_ms=100)])
        preprocessed = anim.PreprocessedClip.from_anim_clip(clip, allowed_types=allowed_types)
        packets = [packet for packets in preprocessed.keyframes.values() for packet in packets]
        self.assertTrue(any(isinstance(packet, protocol_encoder.AnimHead) for packet in packets))
        self.assertFalse(any(isinstance(packet, (protocol_encoder.AnimBody, protocol_encoder.TurnToRecordedHeading))
                             for packet in packets))


class Driving(behavior.Behavior):
    """ A behavior that drives. """
    drives = True


class TestMotion(unittest.TestCase):
    """ The brain drives only when its motion is enabled and the robot is safe. """

    MOTION = Motion(area=0.05, centroid=(160.0, 200.0), box=(150, 190, 170, 210))

    def make(self, motion: bool, freeplay: bool = False) -> Brain:
        brain = make_brain([], [], freeplay=freeplay, motion=motion)
        brain.behaviors = {POUNCE_BEHAVIOR_ID: make_behavior(Driving, POUNCE_BEHAVIOR_ID)}
        return brain

    def test_no_motion_by_default(self) -> None:
        brain = self.make(motion=False)
        brain.on_motion_detected(brain.cli, self.MOTION)
        brain.activate_behavior(POUNCE_BEHAVIOR_ID)
        self.assertIsNone(brain.behavior)
        self.assertFalse(brain.is_behavior_runnable(POUNCE_BEHAVIOR_ID))

    def test_pounces_when_enabled_then_cools_down(self) -> None:
        brain = self.make(motion=True)
        brain.on_motion_detected(brain.cli, self.MOTION)
        self.assertIsNotNone(brain.behavior)
        brain.on_behavior_done(brain.cli)
        brain.on_motion_detected(brain.cli, self.MOTION)
        self.assertIsNone(brain.behavior)
        brain.behavior_end_time -= POUNCE_COOLDOWN + 1.0
        brain.on_motion_detected(brain.cli, self.MOTION)
        self.assertIsNotNone(brain.behavior)

    def test_does_not_pounce_when_held_or_on_the_charger(self) -> None:
        brain = self.make(motion=True)
        brain.cli.robot_status = robot.RobotStatusFlag.IS_PICKED_UP
        brain.on_motion_detected(brain.cli, self.MOTION)
        self.assertIsNone(brain.behavior)
        brain.cli.robot_status = 0
        brain.cli.is_on_charger = True
        brain.on_motion_detected(brain.cli, self.MOTION)
        self.assertIsNone(brain.behavior)

    def test_turns_toward_peripheral_motion_only_when_safe(self) -> None:
        brain = self.make(motion=True)
        peripheral = PeripheralMotion(region="left", centroid=(20.0, 120.0))
        brain.cli.motion_error = "A known edge is within reach of the robot."      # type: ignore[attr-defined]
        brain.on_peripheral_motion(brain.cli, peripheral)
        brain.cli.turn_in_place.assert_not_called()                                 # type: ignore[attr-defined]
        brain.cli.motion_error = None                                               # type: ignore[attr-defined]
        brain.on_peripheral_motion(brain.cli, peripheral)
        brain.cli.turn_in_place.assert_called_once()                                # type: ignore[attr-defined]


class TestDisabledReactionTriggers(unittest.TestCase):

    def test_running_behavior_disables_ordinary_reactions_only(self) -> None:
        triggers = [dict(reactionTrigger=t, behaviorID=t) for t in ("Hiccup", "RobotFalling")]
        brain = make_brain(triggers, ["Hiccup", "RobotFalling"])
        charger = make_behavior(behavior.BehaviorReactToOnCharger, "ReactToOnCharger")
        brain.behaviors["ReactToOnCharger"] = charger
        brain.activate_behavior("ReactToOnCharger")
        brain.reaction_manager.notify("Hiccup")
        self.assertIsNone(brain.check_reactions())
        self.assertIs(brain.behavior, charger)
        # The behavior lists RobotFalling too, but a safety reaction always runs.
        brain.cli.robot_status = robot.RobotStatusFlag.IS_FALLING
        brain.reaction_manager.notify("RobotFalling")
        self.assertEqual(brain.check_reactions(), "RobotFalling")

    def test_waiting_behaviors_have_no_time_limit(self) -> None:
        brain = make_brain([], [])
        brain.behaviors["ReactToOnCharger"] = make_behavior(behavior.BehaviorReactToOnCharger, "ReactToOnCharger")
        brain.activate_behavior("ReactToOnCharger")
        brain.context.clock.now = 10000.0       # type: ignore[attr-defined]
        brain.check_behavior_timeout()
        self.assertIsNotNone(brain.behavior)


class TestCubesAndMarkers(unittest.TestCase):

    def test_a_cube_seen_posts_object_position_updated_once(self):
        brain = make_brain([], [])
        brain.on_markers([marker(markers.MarkerType.LIGHTCUBEI_FRONT)])
        self.assertEqual(posted(brain), ["ObjectPositionUpdated"])
        self.assertEqual(len(brain.visible_markers), 1)
        brain.on_markers([marker(markers.MarkerType.LIGHTCUBEI_TOP)])          # same cube, other face
        self.assertEqual(posted(brain), [])
        brain.on_markers([marker(markers.MarkerType.LIGHTCUBEJ_FRONT)])        # another cube
        self.assertEqual(posted(brain), ["ObjectPositionUpdated"])

    def test_a_cube_seen_again_after_the_timeout(self):
        brain = make_brain([], [])
        brain.on_markers([marker(markers.MarkerType.LIGHTCUBEK_BACK)])
        posted(brain)
        brain._object_seen["LIGHTCUBE3"] -= 10.0
        brain.on_markers([marker(markers.MarkerType.LIGHTCUBEK_BACK)])
        self.assertEqual(posted(brain), ["ObjectPositionUpdated"])

    def test_charger_counts_other_markers_do_not(self):
        brain = make_brain([], [])
        brain.on_markers([marker(markers.MarkerType.ARROW), marker(markers.MarkerType.STAR5)])
        self.assertEqual(posted(brain), [])
        brain.on_markers([marker(markers.MarkerType.CHARGER)])
        self.assertEqual(posted(brain), ["ObjectPositionUpdated"])
        brain.on_markers([])
        self.assertEqual(brain.visible_markers, [])

    def test_a_moving_cube_posts_cube_moved_at_a_limited_rate(self):
        brain = make_brain([], [])
        brain.on_object_moved(brain.cli, None)      # type: ignore[arg-type]
        brain.on_object_moved(brain.cli, None)      # type: ignore[arg-type]
        self.assertEqual(posted(brain), ["CubeMoved"])
        brain._cube_moved_time -= 3.0               # type: ignore[operator]
        brain.on_object_moved(brain.cli, None)      # type: ignore[arg-type]
        self.assertEqual(posted(brain), ["CubeMoved"])

    def test_play_cube_animation(self):
        brain = make_brain([], [])
        brain.cube_lights = FakeCubeLights()        # type: ignore[assignment]
        self.assertEqual(brain.play_cube_animation("Flash", 2), 1)
        self.assertEqual(brain.cube_lights.played, [("Flash", 2)])       # type: ignore[attr-defined]

    def test_camera_images_go_to_the_watcher(self):
        brain = make_brain([], [])
        brain.on_camera_image(brain.cli, "image")   # type: ignore[arg-type]
        submitted: list[object] = []
        brain.marker_watcher = SimpleNamespace(submit=submitted.append)       # type: ignore[assignment]
        brain.on_camera_image(brain.cli, "image")   # type: ignore[arg-type]
        self.assertEqual(submitted, ["image"])

    def test_missing_library_disables_the_markers(self):
        brain = make_brain([], [])
        handlers: list[object] = []
        brain.cli.add_handler = lambda cls, handler: handlers.append(cls)     # type: ignore[assignment, method-assign, misc]
        with tempfile.TemporaryDirectory() as root:
            brain._init_markers(root)
        self.assertIsNone(brain.marker_watcher)
        self.assertEqual(handlers, [])

    def test_library_enables_the_markers(self):
        from tests.test_markers import make_library
        brain = make_brain([], [])
        handlers: list[object] = []
        brain.cli.add_handler = lambda cls, handler: handlers.append(cls)     # type: ignore[assignment, method-assign, misc]
        with tempfile.TemporaryDirectory() as root:
            filename = os.path.join(root, markers.LIBRARY_FILENAME)
            os.makedirs(os.path.dirname(filename))
            make_library().save(filename)
            brain._init_markers(root)
        self.assertIsNotNone(brain.marker_watcher)
        self.assertEqual(len(handlers), 1)
