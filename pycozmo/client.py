"""

Cozmo protocol client and high-level API.

"""

from contextlib import nullcontext
from threading import Event, Lock, RLock, Timer, current_thread
from typing import TYPE_CHECKING, Any
import json
import math
import struct
import time
import io

import numpy as np
from PIL import Image

from .logger import logger, logger_robot, logger_animation
from . import protocol_encoder
from . import protocol_utils
from . import event
from . import camera
from . import vision
from . import objects
from . import util
from . import robot
from . import exception
from . import filter
from . import protocol_declaration
from . import conn
from . import lights
from . import image_encoder
from . import anim
from . import anim_encoder
from . import sensors
from . import anim_audio
from . import wwise_audio
from . import audio
from . import anim_controller
from . import robot_debug
from . import edges
from .audiokinetic import hierarchy
from .audiokinetic import resolver

if TYPE_CHECKING:
    from .behavior import Behavior


__all__ = [
    "Client",
    "CUBE_GAMMA",
]


#: Gamma of the cube LEDs, as set by the original application.
CUBE_GAMMA = 0x80

_STATE_MAX_AGE = 0.5
# How long a movement that needs a fresh state waits for the next report, e.g. right after connecting.
_STATE_WAIT_SECONDS = 1.0
_MOTION_POLL_INTERVAL = 0.05
_MAX_MOTION_SECONDS = 10.0
_MAX_PATH_DISTANCE_MM = 300.0
# A 300 mm line and a half turn take about 11.5 seconds at the path segment settings.
_MAX_PATH_SECONDS = 20.0
_MAX_WHEEL_ACCEL = robot.MAX_WHEEL_SPEED.mmps  # Allow reaching top speed in one second.
_MAX_TURN_SPEED = 2.0 * robot.MAX_WHEEL_SPEED.mmps / robot.TRACK_WIDTH.mm
_MAX_JOINT_RATE = 10.0  # Matches the default speed and acceleration of the position commands.
_ANIMATION_ACTIONS = (
    protocol_encoder.AnimHead, protocol_encoder.AnimLift, protocol_encoder.AnimBody,
    protocol_encoder.RecordHeading, protocol_encoder.TurnToRecordedHeading,
    protocol_encoder.AnimBackpackLights, protocol_encoder.AnimEvent,
)


def _finite(*values: float) -> None:
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Motion values must be finite.")


def _bounded_duration(duration: float, limit: float = _MAX_MOTION_SECONDS) -> float:
    if not math.isfinite(duration) or duration < 0:
        raise ValueError("Duration must be finite and non-negative.")
    return min(duration, limit)


def _limit_rate(value: float, limit: float) -> float:
    return max(-limit, min(limit, value))


class Client(event.Dispatcher):
    """ Cozmo protocol client and high-level API class. """

    def __init__(self,
                 robot_addr: tuple[str, int] | None = None,
                 protocol_log_messages: list[str] | None = None,
                 auto_initialize: bool = True,
                 enable_animations: bool = True,
                 enable_procedural_face: bool = True) -> None:
        super().__init__()
        # Whether to automatically initialize the robot when connection is established.
        self.auto_initialize = bool(auto_initialize)
        self._robot_found = Event()
        self._robot_ready = Event()

        self.conn = conn.Connection(robot_addr, protocol_log_messages)
        self.conn.add_child_dispatcher(self)
        self.anim_controller = anim_controller.AnimationController(self)
        self.anim_controller.enable_animations(auto_initialize and enable_animations)
        self.anim_controller.enable_procedural_face(auto_initialize and enable_animations and enable_procedural_face)

        self.serial_number_head: int | None = None
        self.robot_fw_sig: dict[str, Any] | None = None
        self.serial_number: int | None = None
        self.body_hw_version: int | None = None
        self.body_color: protocol_encoder.BodyColor | None = None
        # Camera parameters.
        self.camera_config: camera.CameraConfig | None = None
        self.vision = vision.Vision(self)
        # Saved object IDs.
        self.saved_objects: list[int] = []
        # Robot state
        # Heading in X-Y plane.
        self.pose_frame_id = 0
        self.pose = util.Pose(0.0, 0.0, 0.0, angle_z=util.Angle(radians=0.0), origin_id=1)
        self.pose_pitch = util.Angle(radians=0.0)
        self.head_angle = util.Angle(radians=robot.MIN_HEAD_ANGLE.radians)
        self.left_wheel_speed = util.Speed(mmps=0.0)
        self.right_wheel_speed = util.Speed(mmps=0.0)
        self.lift_position = robot.LiftPosition(height=robot.MIN_LIFT_HEIGHT)
        self.battery_voltage = 0.0
        self.accel = util.Vector3(0.0, 0.0, 0.0)
        self.gyro = util.Vector3(0.0, 0.0, 0.0)
        self.robot_status = 0
        self._state_lock = RLock()
        self._state_received_at: float | None = None
        self._state_current = False
        self._state_event = Event()
        self._table_memory = edges.TableMemory()
        self._motor_lock = RLock()
        self._wheels_driving = False
        self._wheel_timer: Timer | None = None
        self._path_lock = Lock()
        self._path_cancelled = Event()
        self._next_path_event_id = 1
        self.robot_orientation = robot.RobotOrientation.ON_THREADS
        self.tap_detector = sensors.TapDetector()
        self.robot_picked_up = False
        self.robot_moving = False
        self.robot_on_charger = False
        self.robot_charging = False
        # Raw cliff sensor readings. Cozmo has one cliff sensor, at index 0.
        self.cliff_data_raw: tuple[int, ...] = (0, 0, 0, 0)
        # Whether the head and lift motors are enabled. The robot disables them when they are forced out of position.
        self.head_motor_enabled = True
        self.lift_motor_enabled = True
        # Animation state
        self.num_anim_bytes_played = 0
        self.num_audio_frames_played = 0
        self.enabled_anim_tracks = 0
        self.tag = 0
        self.client_drop_count = 0
        # Camera state
        self.last_image_timestamp: int | None = None
        # Since when the camera streams (time.monotonic) and in which color mode, if it does.
        self._camera_streaming: tuple[float, bool] | None = None
        # Object state
        self.available_objects: dict[int, objects.Object] = dict()
        self.connected_objects: dict[int, dict[str, Any]] = dict()
        self._cube_light_lock = Lock()
        self._cube_gamma: dict[int, int] = dict()
        # Filters
        self.packet_type_filter = filter.Filter()
        self.packet_type_filter.deny_ids({protocol_declaration.PacketType.PING.value})
        self.packet_id_filter = filter.Filter()
        self._reset_partial_state()
        # Animations
        self._clip_metadata: dict[str, anim_encoder.ClipMetadata] = {}
        self._clips: dict[str, anim_encoder.AnimClip] = {}
        self._ppclips: dict[str, anim.PreprocessedClip] = {}
        self._next_anim_id = 1
        self._current_anim_id: int | None = None
        self.animation_groups: dict[str, anim.AnimationGroup] = {}
        self._anim_cooldowns: dict[str, float] = {}   # clip name -> end of cooldown (time.monotonic)
        # Mixes animation sound. Created by load_anims(), if Cozmo's sound resources are available. Set it to None to
        # play animations without sound.
        self.anim_audio_mixer: anim_audio.AnimAudioMixer | wwise_audio.AnimAudioRenderer | None = None

    def start(self) -> None:
        """ Start the connection and animation threads. """
        logger.debug("Starting client...")
        self.add_handler(protocol_encoder.HardwareInfo, self._on_hardware_info)
        self.add_handler(protocol_encoder.FirmwareSignature, self._on_firmware_signature)
        self.add_handler(protocol_encoder.BodyInfo, self._on_body_info)
        self.add_handler(protocol_encoder.ImageChunk, self._on_image_chunk)
        self.add_handler(protocol_encoder.RobotState, self._on_robot_state)
        self.add_handler(protocol_encoder.AnimationState, self._on_animation_state)
        self.add_handler(protocol_encoder.ObjectAvailable, self._on_object_available)
        self.add_handler(protocol_encoder.ObjectConnectionState, self._on_object_connection_state)
        self.add_handler(protocol_encoder.DebugData, self._on_debug_data)
        self.add_handler(protocol_encoder.AnimationEvent, self._on_animation_event)
        self.add_handler(protocol_encoder.NvStorageOpResult, self._on_nv_storage_op_result)
        self.add_handler(protocol_encoder.MotorAutoEnabled, self._on_motor_auto_enabled)
        self.add_handler(event.EvtRobotPickedUpChange, self._on_robot_picked_up)
        self.add_handler(event.EvtRobotWheelsMovingChange, self._on_robot_moving)
        self.add_handler(event.EvtRobotOnChargerChange, self._on_robot_on_charger)
        self.add_handler(event.EvtRobotChargingChange, self._on_robot_charging)
        self.conn.start()

    def stop(self) -> None:
        """ Stop the connection and animation threads. """
        logger.debug("Stopping client...")
        self._end_motion_session()
        self.vision.stop()
        self.conn.stop()
        self.anim_controller.stop()
        self.del_all_handlers()

    def connect(self) -> None:
        """ Start connecting to the robot. Use wait_for_robot() to wait for the connection. """
        logger.debug("Connecting...")
        self._robot_found.clear()
        self._robot_ready.clear()
        with self._state_lock:
            self._state_current = False
            self._table_memory = edges.TableMemory()
        self.conn.connect()

    def disconnect(self) -> None:
        """ Disconnect from the robot. """
        logger.debug("Disconnecting...")
        self._robot_found.clear()
        self._robot_ready.clear()
        self._end_motion_session()
        self.conn.disconnect()

    def _end_motion_session(self) -> None:
        with self._state_lock:
            self._state_current = False
        self.anim_controller.cancel_wheel_animation()
        with self._motor_lock:
            if self._wheels_driving or self._path_lock.locked():
                self.stop_all_motors()

    def _enable_robot(self) -> None:
        # Enable
        pkt = protocol_encoder.Enable()
        self.conn.send(pkt)
        self.conn.send(pkt)  # This repetition seems to trigger BodyInfo

    def _initialize_robot(self) -> None:
        # Get camera configuration
        pkt: protocol_encoder.Packet = protocol_encoder.NvStorageOp(
            tag=protocol_encoder.NvEntryTag.NVEntry_CameraCalib, length=1, op=protocol_encoder.NvOperation.NVOP_READ)
        self.conn.send(pkt)
        # Set world frame origin to (0,0,0), frame ID to 0, and origin ID to 1.
        pkt = protocol_encoder.SetOrigin()
        self.conn.send(pkt)
        # Set timestamp to 0. Also enables RobotState and ObjectAvailable events. Requires Enable (0x25).
        pkt = protocol_encoder.SyncTime()
        self.conn.send(pkt)

        # TODO: Proper waiting for motor calibration to complete.
        time.sleep(0.5)

        self.anim_controller.start()

        self._robot_ready.set()
        self.dispatch(event.EvtRobotReady, self)

    def _on_hardware_info(self, cli: Any, pkt: protocol_encoder.HardwareInfo) -> None:
        del cli
        self.serial_number_head = pkt.serial_number_head

    def _on_firmware_signature(self, cli: Any, pkt: protocol_encoder.FirmwareSignature) -> None:
        del cli
        fw_sig = json.loads(pkt.signature)
        self.robot_fw_sig = fw_sig
        logger.info("Firmware version %s.", fw_sig["version"])
        if fw_sig.get("build") == "FACTORY":
            logger.warning("Factory/recovery firmware detected. Functionality is degraded.")
        elif fw_sig["version"] < protocol_declaration.FIRMWARE_VERSION:
            logger.warning(
                "Old firmware detected. PyCozmo works best with v{}. Functionality may be degraded.".format(
                    protocol_declaration.FIRMWARE_VERSION))
        self._enable_robot()

    def _on_body_info(self, cli: Any, pkt: protocol_encoder.BodyInfo) -> None:
        del cli
        self.serial_number = pkt.serial_number
        self.body_hw_version = pkt.body_hw_version
        self.body_color = pkt.body_color
        logger.info("Body S/N 0x%08x, HW version %i, color %i.",
                    pkt.serial_number, pkt.body_hw_version, pkt.body_color.value)
        if self.auto_initialize:
            self._initialize_robot()
        self._robot_found.set()
        self.dispatch(event.EvtRobotFound, self)

    def wait_for_robot(self, timeout: float = 5.0) -> None:
        """Wait for initialization, including events that arrived before this call.

        With automatic initialization disabled, wait for body information instead.
        The timeout applies to the complete wait.
        """
        ready = self._robot_ready if self.auto_initialize else self._robot_found
        if not ready.wait(timeout):
            message = "Failed to initialize Cozmo." if self.auto_initialize else "Failed to connect to Cozmo."
            raise exception.ConnectionTimeout(message)

    def _reset_partial_state(self) -> None:
        self._partial_image_timestamp: int | None = None
        self._partial_data: np.ndarray | None = None
        self._partial_image_id: int | None = None
        self._partial_invalid = False
        self._partial_size = 0
        self._partial_image_encoding: protocol_encoder.ImageEncoding | None = None
        self._partial_image_resolution: protocol_encoder.ImageResolution | None = None
        self._last_chunk_id = -1

    def _on_image_chunk(self, cli: Any, pkt: protocol_encoder.ImageChunk) -> None:
        del cli
        if self._partial_image_id is not None and pkt.chunk_id == 0:
            if not self._partial_invalid:
                logger.debug("Lost final chunk of image - discarding.")
            self._partial_image_id = None

        if self._partial_image_id is None:
            if pkt.chunk_id != 0:
                if not self._partial_invalid:
                    logger.debug("Received chunk of broken image.")
                self._partial_invalid = True
                return
            # Discard any previous in-progress image
            self._reset_partial_state()
            self._partial_image_id = pkt.image_id
            self._partial_image_encoding = protocol_encoder.ImageEncoding(pkt.image_encoding)
            self._partial_image_resolution = protocol_encoder.ImageResolution(pkt.image_resolution)

            image_resolution = protocol_encoder.ImageResolution(pkt.image_resolution)
            width, height = camera.RESOLUTIONS[image_resolution]
            max_size = width * height * 3  # 3 bytes per pixel (RGB)
            self._partial_data = np.empty(max_size, dtype=np.uint8)

        if pkt.chunk_id != (self._last_chunk_id + 1) or pkt.image_id != self._partial_image_id:
            logger.debug("Image missing chunks - discarding (last_chunk_id=%d partial_image_id=%s).",
                         self._last_chunk_id, self._partial_image_id)
            self._reset_partial_state()
            self._partial_invalid = True
            return

        if self._partial_data is None:
            # No image in progress.
            return
        offset = self._partial_size
        self._partial_data[offset:offset + len(pkt.data)] = np.frombuffer(bytes(pkt.data), dtype=np.uint8)
        self._partial_size += len(pkt.data)
        self._last_chunk_id = pkt.chunk_id
        # The first chunks of an image carry a frame timestamp of 0. Keep the one from the last chunk.
        self._partial_image_timestamp = pkt.frame_timestamp

        if pkt.chunk_id == pkt.image_chunk_count - 1:
            self._process_completed_image()
            self._reset_partial_state()

    def _process_completed_image(self) -> None:
        if self._partial_data is None or self._partial_image_resolution is None:
            # No image in progress.
            return
        data = self._partial_data[0:self._partial_size]

        # The first byte of the image is whether or not it is in color
        is_color_image = data[0] != 0

        if self._partial_image_encoding == protocol_encoder.ImageEncoding.JPEGMinimizedGray:
            width, height = camera.RESOLUTIONS[self._partial_image_resolution]

            if is_color_image:
                # Color images are half width
                width = width // 2
                data = camera.minicolor_to_jpeg(data, width, height)
            else:
                data = camera.minigray_to_jpeg(data, width, height)

        image = Image.open(io.BytesIO(data.tobytes())).convert('RGB')

        # Color images need to be resized to the proper resolution
        if is_color_image:
            size = camera.RESOLUTIONS[self._partial_image_resolution]
            image = image.resize(size)

        self.last_image_timestamp = self._partial_image_timestamp
        self.dispatch(event.EvtNewRawCameraImage, self, image)

    def _on_robot_state(self, cli: Any, pkt: protocol_encoder.RobotState) -> None:
        del cli
        received_at = time.monotonic()
        values = (pkt.pose_x, pkt.pose_y, pkt.pose_z, pkt.pose_angle_rad, pkt.pose_pitch_rad,
                  pkt.lwheel_speed_mmps, pkt.rwheel_speed_mmps, pkt.head_angle_rad, pkt.lift_angle_rad,
                  pkt.accel_x, pkt.accel_y, pkt.accel_z, pkt.gyro_x, pkt.gyro_y, pkt.gyro_z, pkt.battery_voltage)
        if not all(math.isfinite(value) for value in values):
            return
        with self._state_lock:
            self.pose_frame_id = pkt.pose_frame_id
            self.pose = util.Pose(pkt.pose_x, pkt.pose_y, pkt.pose_z,
                                  angle_z=util.Angle(radians=pkt.pose_angle_rad), origin_id=pkt.pose_origin_id)
            self.pose_pitch = util.Angle(radians=pkt.pose_pitch_rad)
            self.head_angle = util.Angle(radians=pkt.head_angle_rad)
            self.left_wheel_speed = util.Speed(mmps=pkt.lwheel_speed_mmps)
            self.right_wheel_speed = util.Speed(mmps=pkt.rwheel_speed_mmps)
            self.lift_position = robot.LiftPosition(angle=util.Angle(radians=pkt.lift_angle_rad))
            self.battery_voltage = pkt.battery_voltage
            self.accel = util.Vector3(pkt.accel_x, pkt.accel_y, pkt.accel_z)
            self.gyro = util.Vector3(pkt.gyro_x, pkt.gyro_y, pkt.gyro_z)
            self.cliff_data_raw = tuple(pkt.cliff_data_raw)
            old_status = self.robot_status
            self.robot_status = pkt.status
            self._table_memory.observe(pkt.pose_x, pkt.pose_y, pkt.pose_angle_rad, pkt.pose_origin_id,
                                       pkt.status, received_at)
            self._state_received_at = received_at
            self._state_current = True
            self._state_event.set()
        self.dispatch(event.EvtRobotStateUpdated, self)
        # Dispatch status flag change events.
        for flag, evt in event.STATUS_EVENTS.items():
            if (old_status & flag) != (pkt.status & flag):
                state = (pkt.status & flag) != 0
                logger.debug("%s: %i", robot.RobotStatusFlagNames[flag], state)
                self.dispatch(evt, self, state)
        # Orientation, from gravity in the body frame (the pose angle is a heading).
        robot_orientation = sensors.detect_orientation(
            (pkt.accel_x, pkt.accel_y, pkt.accel_z), pkt.head_angle_rad, pkt.pose_pitch_rad,
            previous=self.robot_orientation)
        if self.robot_orientation != robot_orientation:
            self.robot_orientation = robot_orientation
            self.dispatch(event.EvtRobotOrientationChange, self, robot_orientation)
        # Taps, only while the robot is still.
        flags = pkt.status
        still = (flags & (robot.RobotStatusFlag.LIFT_IN_POS | robot.RobotStatusFlag.HEAD_IN_POS)
                 == robot.RobotStatusFlag.LIFT_IN_POS | robot.RobotStatusFlag.HEAD_IN_POS
                 and not flags & (robot.RobotStatusFlag.IS_PICKED_UP | robot.RobotStatusFlag.IS_FALLING
                                  | robot.RobotStatusFlag.IS_ANIMATING | robot.RobotStatusFlag.ARE_WHEELS_MOVING)
                 and abs(pkt.lwheel_speed_mmps) + abs(pkt.rwheel_speed_mmps) < 1.0
                 and robot_orientation == robot.RobotOrientation.ON_THREADS)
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

    def _on_robot_picked_up(self, cli: Any, state: bool) -> None:
        del cli
        if state:
            self.robot_picked_up = True
        else:
            # Robot put down - reset world frame origin.
            self.robot_picked_up = False
            pkt = protocol_encoder.SetOrigin(
                pose_frame_id=self.pose_frame_id + 1, pose_origin_id=self.pose.origin_id + 1)
            self.conn.send(pkt)

    def _on_robot_moving(self, cli: Any, state: bool) -> None:
        self.robot_moving = state

    def _on_robot_on_charger(self, cli: Any, state: bool) -> None:
        del cli
        self.robot_on_charger = state

    def _on_robot_charging(self, cli: Any, state: bool) -> None:
        del cli
        self.robot_charging = state

    def _on_motor_auto_enabled(self, cli: Any, pkt: protocol_encoder.MotorAutoEnabled) -> None:
        del cli
        if pkt.motor_id == protocol_encoder.MotorID.MOTOR_HEAD:
            self.head_motor_enabled = pkt.enabled
            self.dispatch(event.EvtHeadMotorEnabledChange, self, pkt.enabled)
        elif pkt.motor_id == protocol_encoder.MotorID.MOTOR_LIFT:
            self.lift_motor_enabled = pkt.enabled
            self.dispatch(event.EvtLiftMotorEnabledChange, self, pkt.enabled)

    def _on_animation_state(self, cli: Any, pkt: protocol_encoder.AnimationState) -> None:
        del cli
        self.num_anim_bytes_played = pkt.num_anim_bytes_played
        self.num_audio_frames_played = pkt.num_audio_frames_played
        self.enabled_anim_tracks = pkt.enabled_anim_tracks
        self.tag = pkt.tag
        self.client_drop_count = pkt.client_drop_count

    def _on_animation_event(self, cli: Any, pkt: protocol_encoder.AnimationEvent) -> None:
        del cli
        # Ignore events of an animation other than the current one.
        if self._current_anim_id is not None and pkt.anim_id != self._current_anim_id:
            logger.debug("Ignoring %s of animation %d.", pkt.event_id.name, pkt.anim_id)
            return
        self.dispatch(event.EvtAnimationEvent, self, pkt.event_id, pkt.timestamp)

    def _on_object_available(self, cli: Any, pkt: protocol_encoder.ObjectAvailable) -> None:
        del cli
        factory_id = pkt.factory_id
        object_type = protocol_encoder.ObjectType(pkt.object_type)
        obj = objects.Object(factory_id=factory_id, object_type=object_type)
        if factory_id not in self.available_objects:
            self.available_objects[factory_id] = obj
            logger.debug("Object of type %s with S/N 0x%08x available.", str(obj.object_type), obj.factory_id)

    def _on_object_connection_state(self, cli: Any, pkt: protocol_encoder.ObjectConnectionState) -> None:
        del cli
        # A cube that connects again may have lost its gamma.
        with self._cube_light_lock:
            self._cube_gamma.pop(pkt.object_id, None)
        if pkt.connected:
            # Connected
            self.connected_objects[pkt.object_id] = {
                "factory_id": pkt.factory_id,
                "object_type": pkt.object_type,
            }
        else:
            # Disconnected
            current = self.connected_objects.get(pkt.object_id)
            if current and (pkt.factory_id == 0 or current["factory_id"] == pkt.factory_id):
                del self.connected_objects[pkt.object_id]

    def set_object_connection(self, factory_id: int, slot: int = 1) -> None:
        """Connect a discovered cube or charging platform to one of the robot's 4 object slots (0-3).

        A factory ID of 0 disconnects the object in the slot. The default slot 1 is the byte that the former
        ``connect=True`` argument sent. Completion is asynchronous; listen for ObjectConnectionState and use its
        object_id when addressing the cube.
        """
        if isinstance(slot, bool) or not isinstance(slot, int) or not 0 <= slot <= 3:  # type: ignore[redundant-expr]
            raise ValueError("slot must be an integer in 0..3")
        self.conn.send(protocol_encoder.ObjectConnect(factory_id=factory_id, object_id=slot))

    def set_cube_lights(self, object_id: int, states: Any, *, rotation_period_frames: int = 0,
                        gamma: int | None = CUBE_GAMMA) -> None:
        """Set four cube lights by connected object ID.

        Calls to this method serialize selection and light packets. Direct sends
        of CubeId or CubeLights must also be coordinated by the application.

        The gamma of the cube LEDs is sent before the first lights of a cube (and again after the cube connects
        again), as the original application does; without it, white shows as yellow and red. Pass None to not send it.
        """
        select = protocol_encoder.CubeId(object_id=object_id, rotation_period_frames=rotation_period_frames)
        command = protocol_encoder.CubeLights(states=states)
        with self._cube_light_lock:
            if gamma is not None and self._cube_gamma.get(object_id) != gamma:
                self.conn.send(protocol_encoder.SetCubeGamma(gamma=gamma))
                self._cube_gamma[object_id] = gamma
            self.conn.send(select)
            self.conn.send(command)

    def set_object_accel_stream(self, object_id: int, enable: bool = True) -> None:
        """Enable or disable ObjectAccel packets for a connected object ID."""
        self.conn.send(protocol_encoder.StreamObjectAccel(object_id=object_id, enable=enable))

    def _on_debug_data(self, cli: Any, pkt: protocol_encoder.DebugData) -> None:
        del cli
        msg = robot_debug.get_debug_message(pkt.name_id, pkt.format_id, pkt.args)
        logger_robot.log(robot_debug.get_log_level(pkt.level), msg)

    def _on_nv_storage_op_result(self, cli: Any, pkt: protocol_encoder.NvStorageOpResult) -> None:
        logger.debug("NV storage operation result: {}".format(pkt))
        if pkt.op == protocol_encoder.NvOperation.NVOP_READ:
            if pkt.result == protocol_encoder.NvResult.NV_OKAY:
                if pkt.tag == protocol_encoder.NvEntryTag.NVEntry_CameraCalib and len(pkt.data) == 56:
                    self.camera_config = camera.CameraConfig.from_calibration(bytes(pkt.data))
                    # Get saved cube IDs
                    req = protocol_encoder.NvStorageOp(
                        tag=protocol_encoder.NvEntryTag.NVEntry_SavedCubeIDs, length=28,
                        op=protocol_encoder.NvOperation.NVOP_READ)
                    self.conn.send(req)
                elif pkt.tag == protocol_encoder.NvEntryTag.NVEntry_SavedCubeIDs and len(pkt.data) == 28:
                    values = protocol_utils.BinaryReader(bytes(pkt.data)).read_farray("L", 7)
                    self.saved_objects = [value for value in values[-3:] if value]
                    logger.debug("Saved cube IDs: {}".format(
                        ", ".join("0x{:08x}".format(i) for i in self.saved_objects)))
                    # Remove handler.
                    self.del_handler(protocol_encoder.NvStorageOpResult, self._on_nv_storage_op_result)

    def set_head_angle(self, angle: float, accel: float = 10.0, max_speed: float = 10.0,
                       duration: float = 0.0) -> None:
        """ Move the head to an angle in radians, with acceleration and maximum speed in rad/s^2 and rad/s. """
        _finite(angle, accel, max_speed)
        angle = max(robot.MIN_HEAD_ANGLE.radians, min(robot.MAX_HEAD_ANGLE.radians, angle))
        pkt = protocol_encoder.SetHeadAngle(angle_rad=angle, accel_rad_per_sec2=_limit_rate(accel, _MAX_JOINT_RATE),
                                            max_speed_rad_per_sec=_limit_rate(max_speed, _MAX_JOINT_RATE),
                                            duration_sec=_bounded_duration(duration))
        self.conn.send(pkt)

    def move_head(self, speed: float) -> None:
        """ Move the head at a speed in rad/s. Negative values move it down. """
        _finite(speed)
        pkt = protocol_encoder.MoveHead(speed_rad_per_sec=_limit_rate(speed, _MAX_JOINT_RATE))
        self.conn.send(pkt)

    def set_lift_height(self, height: float, accel: float = 10.0, max_speed: float = 10.0,
                        duration: float = 0.0) -> None:
        """ Move the lift to a height in mm, with acceleration and maximum speed in rad/s^2 and rad/s. """
        _finite(height, accel, max_speed)
        height = max(robot.MIN_LIFT_HEIGHT.mm, min(robot.MAX_LIFT_HEIGHT.mm, height))
        pkt = protocol_encoder.SetLiftHeight(height_mm=height, accel_rad_per_sec2=_limit_rate(accel, _MAX_JOINT_RATE),
                                             max_speed_rad_per_sec=_limit_rate(max_speed, _MAX_JOINT_RATE),
                                             duration_sec=_bounded_duration(duration))
        self.conn.send(pkt)

    def calibrate_motors(self, head: bool = True, lift: bool = True) -> None:
        """ Calibrate the head and lift motors. """
        pkt = protocol_encoder.StartMotorCalibration(head=head, lift=lift)
        self.conn.send(pkt)

    def move_lift(self, speed: float) -> None:
        """ Move the lift at a speed in rad/s. Negative values move it down. """
        _finite(speed)
        pkt = protocol_encoder.MoveLift(speed_rad_per_sec=_limit_rate(speed, _MAX_JOINT_RATE))
        self.conn.send(pkt)

    def drive_wheels(self, lwheel_speed: float, rwheel_speed: float,
                     lwheel_acc: float = 0.0, rwheel_acc: float = 0.0,
                     duration: float | None = None, *, lease: float | None = None) -> None:
        """
        Drive the wheels, at speeds clamped to robot.MAX_WHEEL_SPEED.

        With a duration, capped at 10 seconds, block and then stop the motors, also when interrupted. Without one,
        return immediately: the wheels run until stop_all_motors() or disconnect(). A lease (in seconds, capped at 10)
        makes the client stop the motors unless another wheel command replaces this one before it expires.
        Neither protects against the death or suspension of the whole process.
        """
        _finite(lwheel_speed, rwheel_speed, lwheel_acc, rwheel_acc)
        pkt = protocol_encoder.DriveWheels(
            lwheel_speed_mmps=_limit_rate(lwheel_speed, robot.MAX_WHEEL_SPEED.mmps),
            rwheel_speed_mmps=_limit_rate(rwheel_speed, robot.MAX_WHEEL_SPEED.mmps),
            lwheel_accel_mmps2=_limit_rate(lwheel_acc, _MAX_WHEEL_ACCEL),
            rwheel_accel_mmps2=_limit_rate(rwheel_acc, _MAX_WHEEL_ACCEL))
        if duration is not None and lease is not None:
            raise ValueError("Use either a duration or a lease.")
        seconds = _bounded_duration(duration) if duration is not None else None
        if lease is not None:
            lease = _bounded_duration(lease)
        if duration is not None and seconds != duration:
            logger.warning("Wheel drive duration of %g seconds was capped at %g seconds.", duration, seconds)
        self._send_wheel_command(pkt, seconds, lease, moving=bool(lwheel_speed or rwheel_speed))

    def drive_straight(self, distance_mm: float, speed_mmps: float) -> None:
        """
        Drive straight for a distance (negative to drive backwards) and stop. Blocks until done.

        Like drive_wheels(), the speed is clamped to robot.MAX_WHEEL_SPEED and the drive lasts at most 10 seconds.
        """
        _finite(distance_mm, speed_mmps)
        if speed_mmps <= 0.0:
            raise ValueError("Speed must be positive.")
        speed = speed_mmps if distance_mm >= 0.0 else -speed_mmps
        self.drive_wheels(speed, speed, duration=abs(distance_mm) / speed_mmps)

    def drive_arc(self, speed_mmps: float, radius_mm: int, accel_mmps2: float = 0.0,
                  duration: float | None = None, *, lease: float | None = None) -> None:
        """
        Drive along an arc with the given turning radius (positive to turn left, negative to turn right).
        Use robot.RADIUS_STRAIGHT to drive straight. If duration is given, stop after it.

        As with drive_wheels(), the speed is clamped to robot.MAX_WHEEL_SPEED, a duration is capped at 10 seconds and
        a lease (in seconds, capped at 10) stops the motors unless another wheel command replaces this one.
        """
        if radius_mm == robot.RADIUS_TURN_IN_PLACE:
            raise ValueError("Use turn_in_place_at_speed() to turn in place.")
        _finite(speed_mmps, accel_mmps2)
        if duration is not None and lease is not None:
            raise ValueError("Use either a duration or a lease.")
        seconds = _bounded_duration(duration) if duration is not None else None
        if lease is not None:
            lease = _bounded_duration(lease)
        pkt = protocol_encoder.DriveArc(speed=_limit_rate(speed_mmps, robot.MAX_WHEEL_SPEED.mmps),
                                        accel=_limit_rate(accel_mmps2, _MAX_WHEEL_ACCEL), radius_mm=radius_mm)
        self._send_wheel_command(pkt, seconds, lease, moving=bool(speed_mmps))

    def turn_in_place_at_speed(self, speed_rad_per_sec: float, accel_rad_per_sec2: float = 50.0,
                               duration: float | None = None, *, lease: float | None = None) -> None:
        """
        Turn in place at a speed (positive to turn left, negative to turn right), up to robot.MAX_TURN_SPEED.
        If duration is given, stop after it.

        Speed and acceleration are clamped like those of turn_in_place_at_angular_speed(); a duration is capped at
        10 seconds and a lease (in seconds, capped at 10) stops the motors unless another wheel command replaces this
        one.
        """
        _finite(speed_rad_per_sec, accel_rad_per_sec2)
        if duration is not None and lease is not None:
            raise ValueError("Use either a duration or a lease.")
        seconds = _bounded_duration(duration) if duration is not None else None
        if lease is not None:
            lease = _bounded_duration(lease)
        pkt = protocol_encoder.DriveArc(speed=_limit_rate(speed_rad_per_sec, _MAX_TURN_SPEED),
                                        accel=_limit_rate(accel_rad_per_sec2, _MAX_TURN_SPEED),
                                        radius_mm=robot.RADIUS_TURN_IN_PLACE)
        self._send_wheel_command(pkt, seconds, lease, moving=bool(speed_rad_per_sec))

    def turn_in_place(self, angle_rad: float, speed_rad_per_sec: float = math.radians(100.0),
                      accel_rad_per_sec2: float = 50.0, angle_tolerance_rad: float = math.radians(2.0),
                      is_absolute: bool = False) -> None:
        """
        Turn in place by an angle (positive to turn left), or to an absolute heading.
        The speed is limited to robot.MAX_TURN_SPEED.

        Speed and acceleration are clamped like those of turn_in_place_at_angular_speed().
        """
        _finite(angle_rad, speed_rad_per_sec, accel_rad_per_sec2, angle_tolerance_rad)
        pkt = protocol_encoder.TurnInPlace(angle_rad=angle_rad,
                                           speed_rad_per_sec=_limit_rate(speed_rad_per_sec, _MAX_TURN_SPEED),
                                           accel_rad_per_sec2=_limit_rate(accel_rad_per_sec2, _MAX_TURN_SPEED),
                                           angle_tolerance_rad=angle_tolerance_rad, is_absolute=is_absolute)
        self._send_wheel_command(pkt, None, None, moving=True)

    def turn_in_place_at_angular_speed(self, speed: util.Angle, accel: float = 10.0, *,
                                       lease: float | None = None) -> None:
        """
        Turn on the spot at an angular speed per second (positive: counterclockwise) until stop_all_motors().

        A lease (in seconds, capped at 10) makes the client stop the motors unless another wheel command replaces
        this one before it expires.

        The firmware drives the treads: wheel speeds computed from the width of the robot turn it less than half as far.
        """
        _finite(speed.radians, accel)
        if lease is not None:
            lease = _bounded_duration(lease)
        pkt = protocol_encoder.TurnInPlaceAtAngularSpeed(
            speed_rad_per_sec=_limit_rate(speed.radians, _MAX_TURN_SPEED),
            accel_rad_per_sec2=_limit_rate(accel, _MAX_TURN_SPEED))
        self._send_wheel_command(pkt, None, lease, moving=bool(speed.radians))

    def _send_wheel_command(self, pkt: protocol_encoder.Packet, duration: float | None, lease: float | None, *,
                            moving: bool) -> None:
        expiry = duration if duration is not None else lease if moving else None
        timer: Timer | None = None
        if expiry is not None:
            timer = Timer(expiry, lambda: self._stop_wheel_command(timer))
            timer.daemon = True
        with self._motor_lock:
            self._release_wheel_timer()
            self._wheel_timer = timer
            self._wheels_driving = moving
            try:
                self.conn.send(pkt)
                if timer is not None:
                    timer.start()
            except BaseException:
                self.stop_all_motors()
                raise
        if duration is not None:
            try:
                time.sleep(duration)
            finally:
                self._stop_wheel_command(timer)

    def _stop_wheel_command(self, timer: Timer | None) -> None:
        """Stop the motors, unless a newer command has replaced the one that this timer belongs to."""
        with self._motor_lock:
            if self._wheel_timer is timer:
                self.stop_all_motors()

    def _release_wheel_timer(self) -> None:
        if self._wheel_timer is not None:
            self._wheel_timer.cancel()
            self._wheel_timer = None

    def _end_wheel_command(self) -> None:
        self._release_wheel_timer()
        self._wheels_driving = False
        self._path_cancelled.set()

    def _stop_wheels(self) -> None:
        """Stop the wheels, leaving head and lift movements running."""
        with self._motor_lock:
            self._end_wheel_command()
            self.conn.send(protocol_encoder.DriveWheels())

    def enable_stop_on_cliff(self, enable: bool = True) -> None:
        """ Enable or disable stopping the wheels when a cliff is detected. """
        pkt = protocol_encoder.EnableStopOnCliff(enable=enable)
        self.conn.send(pkt)

    def stop_all_motors(self) -> None:
        """ Stop all motors. """
        with self._motor_lock:
            self._end_wheel_command()
            self.conn.send(protocol_encoder.StopAllMotors())

    def go_to_pose(self, pose: util.Pose, relative_to_robot: bool = False, *,
                   timeout: float = _MAX_PATH_SECONDS) -> None:
        """Move up to 300 mm with fresh robot state and a timeout of at most 20 seconds.

        Wait up to a second for a fresh state first.

        Raise InvalidOperation if the path is cancelled or interrupted, or Timeout if it takes too long.
        """
        timeout = _bounded_duration(timeout, _MAX_PATH_SECONDS)
        _finite(*pose.position.x_y_z, *pose.rotation.q0_q1_q2_q3)
        if not self._path_lock.acquire(blocking=False):
            raise exception.InvalidOperation("A path is already in progress.")
        try:
            self._await_fresh_state()
            self._go_to_pose(pose, relative_to_robot, timeout)
        finally:
            self._path_lock.release()

    def _go_to_pose(self, pose: util.Pose, relative_to_robot: bool, timeout: float) -> None:
        with self._state_lock:
            current = self.pose
            if relative_to_robot:
                pose = current.define_pose_relative_this(pose)
            _finite(*pose.position.x_y_z)
            x, y = current.position.x, current.position.y
            dx, dy = pose.position.x - x, pose.position.y - y
            distance = math.hypot(dx, dy)
            if distance > _MAX_PATH_DISTANCE_MM:
                raise ValueError(f"Path exceeds {_MAX_PATH_DISTANCE_MM:g} mm.")
            reason = self._wheel_motion_error()
            if reason:
                raise exception.InvalidOperation(reason)
            # Cover the line with overlapping footprint margins, including the final turn.
            steps = max(1, math.ceil(distance / 10.0))
            clearance = edges.SWEEP_MM + edges.TURN_MARGIN_MM + distance / (2 * steps)
            now = time.monotonic()
            for step in range(steps + 1):
                if self._table_memory.edge_distance(x + dx * step / steps, y + dy * step / steps,
                                                    current.origin_id, now) < clearance:
                    raise exception.InvalidOperation("The path passes too close to a known edge.")

        try:
            heading = pose.rotation.angle_z.radians
            _finite(heading)
            line = protocol_encoder.AppendPathSegLine(from_x=x, from_y=y, to_x=pose.position.x, to_y=pose.position.y,
                                                      speed_mmps=100.0, accel_mmps2=20.0, decel_mmps2=20.0)
            turn = protocol_encoder.AppendPathSegPointTurn(x=pose.position.x, y=pose.position.y, angle_rad=heading,
                                                           angle_tolerance_rad=0.01, speed_mmps=40.0,
                                                           accel_mmps2=20.0, decel_mmps2=20.0)
            line.to_bytes()
            turn.to_bytes()
        except OverflowError as exc:
            raise ValueError("Pose is outside the protocol's numeric range.") from exc

        done = Event()
        result = protocol_encoder.PathEventType.PATH_STARTED
        path_id = self._next_path_event_id
        self._next_path_event_id = path_id % 65535 + 1

        def finish_path(_: Any, pkt: protocol_encoder.PathFollowingEvent) -> None:
            nonlocal result
            if (not done.is_set() and pkt.event_id == path_id
                    and pkt.event_type != protocol_encoder.PathEventType.PATH_STARTED):
                result = pkt.event_type
                done.set()

        handler = self.add_handler(protocol_encoder.PathFollowingEvent, finish_path)
        started = False
        completed = False
        try:
            with self._motor_lock:
                reason = self._wheel_motion_error(current.origin_id)
                if reason:
                    raise exception.InvalidOperation(reason)
                if self._wheels_driving:
                    self.stop_all_motors()
                self._path_cancelled.clear()
                started = True
                self.conn.send(protocol_encoder.ClearPath())
                self.conn.send(line)
                self.conn.send(turn)
                self.conn.send(protocol_encoder.ExecutePath(event_id=path_id))
            deadline = time.monotonic() + timeout
            while not done.is_set() and not self._path_cancelled.is_set():
                reason = self._wheel_motion_error(current.origin_id)
                if reason:
                    raise exception.InvalidOperation(reason)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise exception.Timeout("Timed out waiting for the path to finish.")
                done.wait(min(remaining, _MOTION_POLL_INTERVAL))
            if self._path_cancelled.is_set():
                raise exception.InvalidOperation("The path was cancelled.")
            if result != protocol_encoder.PathEventType.PATH_COMPLETED:
                raise exception.InvalidOperation(f"The path ended with {result.name}.")
            completed = True
        finally:
            self.del_handler(protocol_encoder.PathFollowingEvent, handler)
            if started and not completed:
                try:
                    self.stop_all_motors()
                finally:
                    self.conn.send(protocol_encoder.ClearPath())

    def set_backpack_lights(self,
                            left_light: protocol_encoder.LightState,
                            front_light: protocol_encoder.LightState,
                            center_light: protocol_encoder.LightState,
                            rear_light: protocol_encoder.LightState,
                            right_light: protocol_encoder.LightState) -> None:
        """ Set the five backpack lights. """
        pkt: protocol_encoder.Packet = protocol_encoder.LightStateCenter(states=(front_light, center_light, rear_light))
        self.conn.send(pkt)
        pkt = protocol_encoder.LightStateSide(states=(left_light, right_light))
        self.conn.send(pkt)

    def set_center_backpack_lights(self, light: protocol_encoder.LightState) -> None:
        """ Set the three center backpack lights to the same state and turn the side lights off. """
        self.set_backpack_lights(lights.off_light, light, light, light, lights.off_light)

    def set_all_backpack_lights(self, light: protocol_encoder.LightState) -> None:
        """ Set the five backpack lights. The left and right LEDs are red only: they stay off for white and grey. """
        side = lights.side_light(light)
        self.set_backpack_lights(side, light, light, light, side)

    def set_backpack_lights_off(self) -> None:
        """ Turn all backpack lights off. """
        self.set_backpack_lights(lights.off_light, lights.off_light, lights.off_light,
                                 lights.off_light, lights.off_light)

    def set_head_light(self, enable: bool) -> None:
        """ Turn the IR head light on or off. """
        pkt = protocol_encoder.SetHeadLight(enable=enable)
        self.conn.send(pkt)

    def enable_camera(self, enable: bool = True, color: bool = False) -> None:
        """ Enable or disable camera image streaming in color or grayscale. """
        image_send_mode = protocol_encoder.ImageSendMode.Stream if enable else protocol_encoder.ImageSendMode.Off
        pkt: protocol_encoder.Packet = protocol_encoder.EnableCamera(image_send_mode=image_send_mode)
        self.conn.send(pkt)
        pkt = protocol_encoder.EnableColorImages(enable=color)
        self.conn.send(pkt)
        if not enable:
            self._camera_streaming = None
        elif self._camera_streaming is None or self._camera_streaming[1] != color:
            self._camera_streaming = (time.monotonic(), color)

    def camera_settle_remaining(self, color: bool = False) -> float | None:
        """
        Seconds before the images of the camera are clean (camera.SETTLE_TIME after it starts), or None when it does
        not stream in this color mode.
        """
        if self._camera_streaming is None or self._camera_streaming[1] != color:
            return None
        return max(0.0, self._camera_streaming[0] + camera.SETTLE_TIME - time.monotonic())

    def clear_screen(self) -> None:
        """ Clear the screen and resume procedural face, if enabled. """
        self.anim_controller.clear_screen()

    def display_image(self, im: Image.Image, duration: float | None = None) -> None:
        """
        Display a 128x32 binary image on the robot screen.

        Procedural face, if enabled, is paused while the image is shown. If duration is given, the image is shown
        for duration seconds and the screen is cleared. Otherwise, the image is shown until clear_screen() is called
        or another image is displayed.
        """
        encoder = image_encoder.ImageEncoder(im)
        buf = bytes(encoder.encode())
        pkt = protocol_encoder.DisplayImage(image=buf)
        self.anim_controller.display_image(pkt)
        if duration is not None:
            time.sleep(duration)
            self.clear_screen()

    def _load_clips(self, fspec: str) -> None:

        start_time = time.perf_counter()

        if fspec.endswith(".bin"):
            clips = anim_encoder.AnimClips.from_fb_file(fspec)
        elif fspec.endswith(".json"):
            clips = anim_encoder.AnimClips.from_json_file(fspec)
        else:
            raise ValueError("Unsupported animation file format.")
        for clip in clips.clips:
            self._clips[clip.name] = clip

        logger.debug("Loaded {} in {:.02f} s.".format(fspec, time.perf_counter() - start_time))

    def play_anim_ppclip(self, ppclip: anim.PreprocessedClip,
                         audio_pkts: list[protocol_encoder.OutputAudio] | None = None, *,
                         supervised: bool = False) -> None:
        """
        Play a prepared clip of up to 30 seconds, including any supplied wheel keyframes.

        A clip that moves the wheels raises InvalidOperation without a fresh, safe robot state (waiting up to a
        second for one), and is cancelled when the state stops being safe or the calling thread exits.

        With supervised=True those checks are skipped, for movements that need an unsafe state, such as turning
        the robot back on its tracks. The caller must then watch the robot and call cancel_anim() or
        stop_all_motors() itself. The length limit, the playback timeout and the final wheel stop still apply.

        audio_pkts are the sound, one packet per animation frame from the start of the clip. The animation is extended
        until the sound ends. A sound longer than the length limit is cut.
        """
        audio_pkts = audio_pkts or []
        # Send frames to the animation controller, one per 1/30 s. Keyframes whose trigger
        # times fall in the same frame share it: a frame per keyframe stretched the animation
        # and put silent frames between consecutive audio frames (choppy sound).
        frames: dict[int, list[Any]] = {}
        if not all(isinstance(at, int) for at in ppclip.keyframes):
            raise ValueError("Animation keyframe times must be integer milliseconds.")
        times = sorted(ppclip.keyframes)
        # The sound starts at the start of the clip, which can come before its first keyframe.
        start = times[0] if times and not audio_pkts else 0
        max_seconds = anim_controller.AnimationController.MAX_ANIMATION_SECONDS
        if times and times[-1] - start >= max_seconds * 1000:
            raise ValueError(f"Animation exceeds {max_seconds:g} seconds.")
        for at in times:
            index = round((at - start) * robot.FRAME_RATE / 1000)
            frame = frames.setdefault(index, [None, None, {}])
            for action in ppclip.keyframes[at]:
                if isinstance(action, protocol_encoder.OutputAudio):
                    frame[0] = action
                elif isinstance(action, protocol_encoder.DisplayImage):
                    frame[1] = action
                elif isinstance(action, _ANIMATION_ACTIONS):
                    # The robot takes one keyframe of each kind per frame: the latest wins.
                    frame[2].pop(type(action), None)
                    frame[2][type(action)] = action
                else:
                    raise ValueError("Unsupported packet in animation: {}.".format(type(action).__name__))
        num_frames = max(frames) + 1 if frames else 0
        if num_frames + 2 > min(max_seconds * robot.FRAME_RATE, anim_controller.AnimationQueue.MAXLEN):
            raise ValueError(f"Animation exceeds the {max_seconds:g}-second playback limit.")

        # Let the last keyframes and the sound finish before ending the animation: the end of the clip can come after
        # its last keyframe starts (e.g. a final TurnToRecordedHeading).
        tail_ms = getattr(ppclip, "duration_ms", 0) - (times[-1] if times else 0)
        tail_frames = 0
        elapsed_ms = 33
        while elapsed_ms < tail_ms:
            tail_frames += 1
            elapsed_ms += 33
        if num_frames + tail_frames + 2 > min(max_seconds * robot.FRAME_RATE, anim_controller.AnimationQueue.MAXLEN):
            raise ValueError(f"Animation exceeds the {max_seconds:g}-second playback limit.")
        max_frames = int(min(max_seconds * robot.FRAME_RATE, anim_controller.AnimationQueue.MAXLEN)) - 2
        audio_pkts = audio_pkts[:max_frames]
        tail_frames = max(tail_frames, len(audio_pkts) - num_frames)

        moves_wheels = False
        playback_frames = num_frames + tail_frames + 2
        for index, (_, _, actions) in frames.items():
            for action in actions.values():
                if isinstance(action, (protocol_encoder.AnimHead, protocol_encoder.AnimLift)):
                    end_time = index / robot.FRAME_RATE + action.duration_ms / 1000
                    if end_time > max_seconds:
                        raise ValueError(f"Animation exceeds {max_seconds:g} seconds.")
                    # The robot can still be executing the joint move after its keyframe has streamed.
                    playback_frames = max(playback_frames, math.ceil(end_time * robot.FRAME_RATE) + 1)
                if isinstance(action, protocol_encoder.TurnToRecordedHeading) or (
                        isinstance(action, protocol_encoder.AnimBody) and action.speed != 0):
                    moves_wheels = True

        # Older frame sinks can still accept individual frames. The built-in controller holds
        # its stream lock across cancellation and the complete submission.
        submission = getattr(self.anim_controller, "animation_submission", None)
        if moves_wheels and not supervised and submission is not None:
            # Before taking the stream lock: the thread that processes reports also takes it.
            self._await_fresh_state()
        with submission(moves_wheels, playback_frames, supervised) if submission is not None else nullcontext():
            self.cancel_anim()
            start_pkt = protocol_encoder.StartAnimation(anim_id=self._next_anim_id)
            self.anim_controller.play_anim_frame(None, None, (start_pkt,))
            for index in range(num_frames):
                audio_pkt, image_pkt, pkts = frames.get(index, (None, None, {}))
                audio_pkt = audio_pkt or Client._get_audio_pkt(audio_pkts, index)
                self.anim_controller.play_anim_frame(audio_pkt, image_pkt, list(pkts.values()))
            for index in range(num_frames, num_frames + tail_frames):
                self.anim_controller.play_anim_frame(Client._get_audio_pkt(audio_pkts, index), None, None)
            end_packets: list[protocol_encoder.Packet] = []
            if moves_wheels:
                end_packets.append(protocol_encoder.AnimBody(speed=0, radius_mm=anim.BODY_STRAIGHT_RADIUS_MM))
            end_packets.append(protocol_encoder.EndAnimation())
            self.anim_controller.play_anim_frame(None, None, end_packets)
            self._current_anim_id = self._next_anim_id
            self._next_anim_id = self._next_anim_id % 255 + 1

    def play_anim(self, name: str, *, allowed_types: Any = None) -> None:
        """Play an original clip, optionally filtering to specified keyframe types."""
        if not self._clip_metadata:
            raise ValueError("Animations not loaded.")
        elif name not in self._clip_metadata:
            raise ValueError("Unknown clip name.")

        if name not in self._clips:
            self._load_clips(self._clip_metadata[name].fspec)
        if allowed_types is not None:
            ppclip = anim.PreprocessedClip.from_anim_clip(self._clips[name], allowed_types=allowed_types)
        else:
            if name not in self._ppclips:
                self._ppclips[name] = anim.PreprocessedClip.from_anim_clip(self._clips[name])
            ppclip = self._ppclips[name]
        # As for the other tracks, the sound only plays when it is not filtered out.
        with_audio = allowed_types is None or anim_encoder.AnimRobotAudio in tuple(allowed_types)
        self.play_anim_ppclip(ppclip, self._mix_anim_audio(self._clips[name]) if with_audio else None)

    @staticmethod
    def _get_audio_pkt(audio_pkts: list[protocol_encoder.OutputAudio],
                       frame: int) -> protocol_encoder.OutputAudio | None:
        return audio_pkts[frame] if frame < len(audio_pkts) else None

    def _mix_anim_audio(self, clip: anim_encoder.AnimClip) -> list[protocol_encoder.OutputAudio]:
        """ Mix the sound of an animation clip. Each play picks its sounds at random, like Cozmo does. """
        if not self.anim_audio_mixer:
            return []
        track = self.anim_audio_mixer.mix(clip)
        return audio.encode_pcm(track) if track.any() else []

    def cancel_anim(self) -> None:
        """ Cancel the animation that is playing. """
        self.anim_controller.cancel_anim()

    def play_anim_group(self, anim_group_name: str, *, allowed_types: Any = None) -> str | None:
        """
        Play an animation of a group, optionally filtering to specified keyframe types.

        Returns the name of the clip that plays, or None when the group is unknown or none of its clips can play now.
        """
        logger_animation.info("Playing animation group {}".format(anim_group_name))
        animation_group = self.animation_groups.get(anim_group_name)
        if not animation_group:
            logger_animation.error("Failed to find animation group {}.".format(anim_group_name))
            return None
        member = animation_group.choose_member(cooldowns=self._anim_cooldowns,
                                               head_angle_rad=self.head_angle.radians)
        if member is None:
            logger_animation.error("No animation of group {} can be played.".format(anim_group_name))
            return None
        logger_animation.info("Playing animation {}".format(member.name))
        self.play_anim(member.name, allowed_types=allowed_types)
        return str(member.name)

    def load_anims(self, anim_dir: str | None = None) -> None:
        """Load animation clips; optionally provide a directory of extracted assets.

        Animation groups are loaded only for the standard asset installation.
        """
        standard_assets = anim_dir is None
        if standard_assets:
            util.check_assets()
            anim_dir = str(util.get_cozmo_anim_dir())
        metadata = anim_encoder.get_clip_metadata(str(anim_dir))
        groups = anim.load_animation_groups(str(util.get_cozmo_asset_dir())) if standard_assets else {}
        self._clip_metadata = metadata
        self._clips = {}
        self._ppclips = {}
        self.animation_groups = groups
        if standard_assets:
            self._load_anim_audio()

    def _load_anim_audio(self) -> None:
        """
        Create the mixer of animation sound, if Cozmo's sound resources are available.

        AnimAudioRenderer applies the settings of the sound banks. If it can't load them, AnimAudioMixer, which ignores
        these settings, replaces it.
        """
        self.anim_audio_mixer = None
        sound_dir = util.get_cozmo_sound_dir()
        if not sound_dir.is_dir():
            logger_animation.warning("Sound resources not found in {}. Animations play without sound.".format(
                sound_dir))
            return
        try:
            renderer = wwise_audio.AnimAudioRenderer.from_audio_dir(sound_dir)
            if not any(isinstance(obj, hierarchy.Event) for obj in renderer.resolver.hierarchy.objects.values()):
                raise exception.ResourcesNotFound("no sound events")
            self.anim_audio_mixer = renderer
            return
        except (exception.PyCozmoException, struct.error, OSError, ValueError) as e:
            logger_animation.warning("Failed to load the settings of the sound banks in {}: {!r}. Animations play "
                                     "with basic sound.".format(sound_dir, e))
        try:
            self.anim_audio_mixer = anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
        except (exception.PyCozmoException, AssertionError, struct.error, OSError, ValueError) as e:
            # The sound bank reader asserts on unexpected values. Animations still play.
            logger_animation.warning("Failed to load the sound resources in {}: {!r}. Animations play without "
                                     "sound.".format(sound_dir, e))

    def get_anim_names(self) -> set[str]:
        """ Return the names of the loaded animations. """
        return set(self._clip_metadata.keys())

    @property
    def anim_names(self) -> set[str]:
        """ Names of the loaded animations. """
        return self.get_anim_names()

    def set_volume(self, level: int) -> None:
        """ Set audio output volume to a level in the range 0-65535. """
        pkt = protocol_encoder.SetRobotVolume(level=level)
        self.conn.send(pkt)

    def play_audio(self, fspec: str) -> None:
        """ Play a 16-bit WAV file. """
        pkts = audio.load_wav(fspec)
        self.anim_controller.play_audio(pkts)

    def play_wem(self, fspec: str) -> None:
        """ Decode and play a WWise WEM file, see ``audio.load_wem()``. """
        self.anim_controller.play_audio(audio.load_wem(fspec))

    def say_text(self, text: str, *, voice: str = "en", words_per_minute: int = 175,
                 executable: str = "espeak-ng") -> None:
        """Speak text using a separately installed eSpeak NG executable."""
        packets = audio.synthesize_speech(text, voice=voice, words_per_minute=words_per_minute,
                                          executable=executable)
        self.anim_controller.play_audio(packets)

    def activate_behavior(self, behavior: "Behavior") -> None:
        """ Activate a behavior and dispatch events to it. """
        self.add_child_dispatcher(behavior)
        behavior.activate()

    def deactivate_behavior(self, behavior: "Behavior") -> None:
        """ Deactivate a behavior and stop dispatching events to it. """
        self.del_child_dispatcher(behavior)
        behavior.deactivate()

    def enable_animations(self, enabled: bool = True) -> None:
        """ Enable or disable sending animation frames to the robot. """
        self.anim_controller.enable_animations(enabled)

    def enable_procedural_face(self, enabled: bool = True) -> None:
        """ Enable or disable the procedural face, shown when no animation is playing. """
        self.anim_controller.enable_procedural_face(enabled)
