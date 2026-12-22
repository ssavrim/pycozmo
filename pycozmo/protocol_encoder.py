"""

Cozmo protocol packet encoder classes, based on protocol version 2381.

Generated from protocol_declaration.py by protocol_generator.py .

Do not modify.

"""

import enum
from collections.abc import Sequence
from typing import Self

from .protocol_ast import PacketType
from .protocol_base import Struct, Packet as Packet
from .protocol_utils import \
    validate_float, validate_bool, validate_integer, validate_object, \
    validate_farray, validate_varray, validate_string, \
    get_varray_size, get_string_size, get_object_farray_size, \
    BinaryReader, BinaryWriter


class BodyColor(enum.Enum):
    """ Robot body color. """
    UNKNOWN = -1
    WHITE_v10 = 0
    RESERVED = 1
    # White.
    WHITE_v15 = 2
    # Collectors edition, liquid metal.
    CE_LM_v15 = 3
    # Limited edition, blue.
    LE_BL_v16 = 4
    # White, HW v1.7.
    WHITE_v17 = 5


class NvEntryTag(enum.Enum):
    """ Non-volatile storage entry. """
    NVEntry_Invalid = 0xffffffff
    NVEntry_GameSkillLevels = 0x180000
    NVEntry_OnboardingData = 0x181000
    NVEntry_GameUnlocks = 0x182000
    NVEntry_FaceEnrollData = 0x183000
    NVEntry_FaceAlbumData = 0x184000
    NVEntry_NurtureGameData = 0x194000
    NVEntry_InventoryData = 0x195000
    NVEntry_LabAssignments = 0x196000
    NVEntry_SavedCubeIDs = 0x197000
    NVEntry_NEXT_SLOT = 0x198000
    NVEntry_FACTORY_RESERVED1 = 0x1c0000
    NVEntry_FACTORY_RESERVED2 = 0x1de000
    NVEntry_BirthCertificate = 0x80000000
    NVEntry_CameraCalib = 0x80000001
    NVEntry_ToolCodeInfo = 0x80000002
    NVEntry_CalibPose = 0x80000003
    NVEntry_CalibMetaInfo = 0x80000004
    NVEntry_ObservedCubePose = 0x80000005
    NVEntry_IMUInfo = 0x80000006
    NVEntry_CliffValOnDrop = 0x80000007
    NVEntry_CliffValOnGround = 0x80000008
    NVEntry_PlaypenTestResults = 0x80000010
    NVEntry_FactoryLock = 0x80000011
    NVEntry_VersionMagic = 0x80000012
    NVEntry_CalibImage1 = 0x80010000
    NVEntry_CalibImage2 = 0x80020000
    NVEntry_CalibImage3 = 0x80030000
    NVEntry_CalibImage4 = 0x80040000
    NVEntry_CalibImage5 = 0x80050000
    NVEntry_CalibImage6 = 0x80060000
    NVEntry_ToolCodeImageLeft = 0x80100000
    NVEntry_ToolCodeImageRight = 0x80110000
    NVEntry_PrePlaypenResults = 0xc0000000
    NVEntry_PrePlaypenCentroids = 0xc0000001
    NVEntry_IMUAverages = 0xc0000004
    NVEntry_FactoryBaseTag = 0xde000
    NVEntry_FactoryBaseTagWithBCOffset = 0xde030


class NvOperation(enum.Enum):
    """ Non-volatile storage operation. """
    NVOP_READ = 0
    NVOP_WRITE = 1
    NVOP_ERASE = 2
    NVOP_WIPEALL = 3


class NvResult(enum.Enum):
    """ Non-volatile storage operation result. """
    NV_OKAY = 0
    NV_SCHEDULED = 1
    NV_NO_DO = 2
    NV_MORE = 3
    NV_UNKNOWN_4 = 4
    NV_UNKNOWN_5 = 5
    NV_UNKNOWN_6 = 6
    NV_UNKNOWN_7 = 7
    NV_UNKNOWN_8 = 8
    NV_NOT_FOUND = -1
    NV_NO_ROOM = -2
    NV_ERROR = -3
    NV_TIMEOUT = -4
    NV_BUSY = -5
    NV_BAD_ARGS = -6
    NV_NO_MEM = -7
    NV_LOOP = -8
    NV_CORRUPT = -9


class AnimEventType(enum.Enum):
    """ AnimEventType enumeration. """
    DEVICE_AUDIO_TRIGGER = 0
    ENERGY_DRAINCUBE_END = 1
    TAPPED_BLOCK = 2


class UpAxis(enum.Enum):
    """ Object axis that points up. """
    XNegative = 0
    XPositive = 1
    YNegative = 2
    YPositive = 3
    ZNegative = 4
    ZPositive = 5
    NumAxes = 6
    UnknownAxis = 7


class ObjectType(enum.Enum):
    """ Object type. """
    InvalidObject = -1
    UnknownObject = 0
    Block_LIGHTCUBE1 = 1
    Block_LIGHTCUBE2 = 2
    Block_LIGHTCUBE3 = 3
    Block_LIGHTCUBE_GHOST = 4
    FlatMat_GEARS_4x4 = 5
    FlatMat_LETTERS_4x4 = 6
    FlatMat_ANKI_LOGO_8BIT = 7
    FlatMat_LAVA_PLAYTEST = 8
    Platform_LARGE = 9
    Bridge_LONG = 10
    Bridge_SHORT = 11
    Ramp_Basic = 12
    Charger_Basic = 13
    ProxObstacle = 14
    CliffDetection = 15
    CollisionObstacle = 16
    CustomType00 = 17
    CustomType01 = 18
    CustomType02 = 19
    CustomType03 = 20
    CustomType04 = 21
    CustomType05 = 22
    CustomType06 = 23
    CustomType07 = 24
    CustomType08 = 25
    CustomType09 = 26
    CustomType10 = 27
    CustomType11 = 28
    CustomType12 = 29
    CustomType13 = 30
    CustomType14 = 31
    CustomType15 = 32
    CustomType16 = 33
    CustomType17 = 34
    CustomType18 = 35
    CustomType19 = 36
    CustomFixedObstacle = 37


class ImageEncoding(enum.Enum):
    """ Camera image encoding. """
    NoneImageEncoding = 0
    RawGray = 1
    RawRGB = 2
    YUYV = 3
    BAYER = 4
    JPEGGray = 5
    JPEGColor = 6
    JPEGColorHalfWidth = 7
    # JPEG without headers. The first byte is non-zero for color images.
    JPEGMinimizedGray = 8
    JPEGMinimizedColor = 9


class ImageResolution(enum.Enum):
    """ Camera image resolution. """
    # 16x16
    VerificationSnapshot = 0
    # 40x30
    QQQQVGA = 1
    # 80x60
    QQQVGA = 2
    # 160x120
    QQVGA = 3
    # 320x240
    QVGA = 4
    # 400x296
    CVGA = 5
    # 640x480
    VGA = 6
    # 800x600
    SVGA = 7
    # 1024x768
    XGA = 8
    # 1280x960
    SXGA = 9
    # 1600x1200
    UXGA = 10
    # 2048x1536
    QXGA = 11
    # 3200x2400
    QUXGA = 12
    ImageResolutionCount = 13
    ImageResolutionNone = 14


class ImageSendMode(enum.Enum):
    """ Camera image send mode. """
    # Do not send images.
    Off = 0
    # Send images continuously.
    Stream = 1
    # Send a single image.
    SingleShot = 2


class MotorID(enum.Enum):
    """ Motor. """
    MOTOR_LEFT_WHEEL = 0
    MOTOR_RIGHT_WHEEL = 1
    MOTOR_LIFT = 2
    MOTOR_HEAD = 3


class DockAction(enum.Enum):
    """ DockAction enumeration. """
    DA_PICKUP_LOW = 0
    DA_PICKUP_HIGH = 1
    DA_PLACE_HIGH = 2
    DA_PLACE_LOW = 3
    DA_PLACE_LOW_BLIND = 4
    DA_ROLL_LOW = 5
    DA_DEEP_ROLL_LOW = 6
    DA_POST_DOCK_ROLL = 7
    DA_FACE_PLANT = 8
    DA_POP_A_WHEELIE = 9
    DA_ALIGN = 10
    DA_ALIGN_SPECIAL = 11
    DA_RAMP_ASCEND = 12
    DA_RAMP_DESCEND = 13
    DA_CROSS_BRIDGE = 14


class DockingMethod(enum.Enum):
    """ DockingMethod enumeration. """
    BLIND_DOCKING = 0
    TRACKER_DOCKING = 1
    HYBRID_DOCKING = 2
    EVEN_BLINDER_DOCKING = 3


class DockingResult(enum.Enum):
    """ DockingResult enumeration. """
    DOCK_UNKNOWN = 0
    DOCK_INTERRUPTED = 1
    DOCK_SUCCESS = 2
    DOCK_SUCCESS_RETRY = 3
    DOCK_SUCCESS_HANNS_MANEUVER = 4
    DOCK_FAILURE = 5
    DOCK_FAILURE_TOO_LONG_WITHOUT_BLOCKPOSE = 6
    DOCK_FAILURE_TOO_HIGH = 7
    DOCK_FAILURE_RETRY = 8


class CarryState(enum.Enum):
    """ CarryState enumeration. """
    CARRY_NONE = 0
    CARRY_1_BLOCK = 1
    CARRY_2_BLOCK = 2


class PathEventType(enum.Enum):
    """ Path following event. """
    PATH_STARTED = 0
    PATH_INTERRUPTED = 1
    PATH_COMPLETED = 2


class LightState(Struct):
    """ LED pattern. Colors have 5 bits each of red, green and blue, and an IR bit. """

    __slots__ = (
        "_on_color",  # uint16
        "_off_color",  # uint16
        "_on_frames",  # uint8
        "_off_frames",  # uint8
        "_transition_on_frames",  # uint8
        "_transition_off_frames",  # uint8
        "_offset",  # int16
    )

    _on_color: int
    _off_color: int
    _on_frames: int
    _off_frames: int
    _transition_on_frames: int
    _transition_off_frames: int
    _offset: int

    def __init__(self,
                 on_color: int = 0,
                 off_color: int = 0,
                 on_frames: int = 0,
                 off_frames: int = 0,
                 transition_on_frames: int = 0,
                 transition_off_frames: int = 0,
                 offset: int = 0) -> None:
        # Color while on.
        self.on_color = on_color
        # Color while off.
        self.off_color = off_color
        # Number of frames to stay on.
        self.on_frames = on_frames
        # Number of frames to stay off.
        self.off_frames = off_frames
        # Number of frames to fade from off to on.
        self.transition_on_frames = transition_on_frames
        # Number of frames to fade from on to off.
        self.transition_off_frames = transition_off_frames
        # Phase offset in frames.
        self.offset = offset

    @property
    def on_color(self) -> int:
        """ uint16: Color while on. """
        return self._on_color

    @on_color.setter
    def on_color(self, value: int) -> None:
        self._on_color = validate_integer("on_color", value, 0, 65535)

    @property
    def off_color(self) -> int:
        """ uint16: Color while off. """
        return self._off_color

    @off_color.setter
    def off_color(self, value: int) -> None:
        self._off_color = validate_integer("off_color", value, 0, 65535)

    @property
    def on_frames(self) -> int:
        """ uint8: Number of frames to stay on. """
        return self._on_frames

    @on_frames.setter
    def on_frames(self, value: int) -> None:
        self._on_frames = validate_integer("on_frames", value, 0, 255)

    @property
    def off_frames(self) -> int:
        """ uint8: Number of frames to stay off. """
        return self._off_frames

    @off_frames.setter
    def off_frames(self, value: int) -> None:
        self._off_frames = validate_integer("off_frames", value, 0, 255)

    @property
    def transition_on_frames(self) -> int:
        """ uint8: Number of frames to fade from off to on. """
        return self._transition_on_frames

    @transition_on_frames.setter
    def transition_on_frames(self, value: int) -> None:
        self._transition_on_frames = validate_integer("transition_on_frames", value, 0, 255)

    @property
    def transition_off_frames(self) -> int:
        """ uint8: Number of frames to fade from on to off. """
        return self._transition_off_frames

    @transition_off_frames.setter
    def transition_off_frames(self, value: int) -> None:
        self._transition_off_frames = validate_integer("transition_off_frames", value, 0, 255)

    @property
    def offset(self) -> int:
        """ int16: Phase offset in frames. """
        return self._offset

    @offset.setter
    def offset(self, value: int) -> None:
        self._offset = validate_integer("offset", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            1 + \
            1 + \
            1 + \
            1 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "on_color={on_color}, " \
               "off_color={off_color}, " \
               "on_frames={on_frames}, " \
               "off_frames={off_frames}, " \
               "transition_on_frames={transition_on_frames}, " \
               "transition_off_frames={transition_off_frames}, " \
               "offset={offset})".format(
                type=type(self).__name__,
                on_color=self._on_color,
                off_color=self._off_color,
                on_frames=self._on_frames,
                off_frames=self._off_frames,
                transition_on_frames=self._transition_on_frames,
                transition_off_frames=self._transition_off_frames,
                offset=self._offset)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._on_color, "H")
        writer.write(self._off_color, "H")
        writer.write(self._on_frames, "B")
        writer.write(self._off_frames, "B")
        writer.write(self._transition_on_frames, "B")
        writer.write(self._transition_off_frames, "B")
        writer.write(self._offset, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        on_color = reader.read("H")
        off_color = reader.read("H")
        on_frames = reader.read("B")
        off_frames = reader.read("B")
        transition_on_frames = reader.read("B")
        transition_off_frames = reader.read("B")
        offset = reader.read("h")
        return cls(
            on_color=on_color,
            off_color=off_color,
            on_frames=on_frames,
            off_frames=off_frames,
            transition_on_frames=transition_on_frames,
            transition_off_frames=transition_off_frames,
            offset=offset)


class PathSegmentSpeed(Struct):
    """ Path segment speed. """

    __slots__ = (
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        # Speed in millimeters per second.
        self.speed_mmps = speed_mmps
        # Acceleration in millimeters per second squared.
        self.accel_mmps2 = accel_mmps2
        # Deceleration in millimeters per second squared.
        self.decel_mmps2 = decel_mmps2

    @property
    def speed_mmps(self) -> float:
        """ float: Speed in millimeters per second. """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float: Acceleration in millimeters per second squared. """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float: Deceleration in millimeters per second squared. """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class Connect(Packet):
    """ Connect packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.CONNECT, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class Disconnect(Packet):
    """ Disconnect packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.DISCONNECT, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class Ping(Packet):
    """ Ping packet. """

    __slots__ = (
        "_time_sent_ms",  # double
        "_counter",  # uint32
        "_last",  # uint32
        "_unknown",  # uint8
    )

    _time_sent_ms: float
    _counter: int
    _last: int
    _unknown: int

    def __init__(self,
                 time_sent_ms: float = 0.0,
                 counter: int = 0,
                 last: int = 0,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.PING, packet_id=None)
        self.time_sent_ms = time_sent_ms
        self.counter = counter
        self.last = last
        self.unknown = unknown

    @property
    def time_sent_ms(self) -> float:
        """ double """
        return self._time_sent_ms

    @time_sent_ms.setter
    def time_sent_ms(self, value: float) -> None:
        self._time_sent_ms = validate_float("time_sent_ms", value)

    @property
    def counter(self) -> int:
        """ uint32 """
        return self._counter

    @counter.setter
    def counter(self, value: int) -> None:
        self._counter = validate_integer("counter", value, 0, 4294967295)

    @property
    def last(self) -> int:
        """ uint32 """
        return self._last

    @last.setter
    def last(self, value: int) -> None:
        self._last = validate_integer("last", value, 0, 4294967295)

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            8 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "time_sent_ms={time_sent_ms}, " \
               "counter={counter}, " \
               "last={last}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                time_sent_ms=self._time_sent_ms,
                counter=self._counter,
                last=self._last,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._time_sent_ms, "d")
        writer.write(self._counter, "L")
        writer.write(self._last, "L")
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        time_sent_ms = reader.read("d")
        counter = reader.read("L")
        last = reader.read("L")
        unknown = reader.read("B")
        return cls(
            time_sent_ms=time_sent_ms,
            counter=counter,
            last=last,
            unknown=unknown)


class Keyframe(Packet):
    """ Keyframe packet. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.KEYFRAME, packet_id=None)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class LightStateCenter(Packet):
    """ Set the center backpack lights. """

    __slots__ = (
        "_states",  # LightState[3]
        "_unknown",  # uint8
    )

    _states: Sequence[LightState]
    _unknown: int

    def __init__(self,
                 states: Sequence[LightState] = (),
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x03)
        # Top, middle, and bottom light state.
        self.states = states
        self.unknown = unknown

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[3]: Top, middle, and bottom light state. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 3, lambda name, value_inner: validate_object(name, value_inner, LightState))

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 3) + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                states=self._states,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 3)
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 3)
        unknown = reader.read("B")
        return cls(
            states=states,
            unknown=unknown)


class CubeLights(Packet):
    """ Set the lights of the cube selected with CubeId. """

    __slots__ = (
        "_states",  # LightState[4]
    )

    _states: Sequence[LightState]

    def __init__(self,
                 states: Sequence[LightState] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x04)
        # One state per LED.
        self.states = states

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[4]: One state per LED. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 4, lambda name, value_inner: validate_object(name, value_inner, LightState))

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 4)

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states})".format(
                type=type(self).__name__,
                states=self._states)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 4)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 4)
        return cls(
            states=states)


class ObjectConnect(Packet):
    """ Connect an object, such as a cube, to a radio slot, or disconnect it. """

    __slots__ = (
        "_factory_id",  # uint32
        "_object_id",  # uint8
    )

    _factory_id: int
    _object_id: int

    def __init__(self,
                 factory_id: int = 0,
                 object_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x05)
        # Factory ID, or 0 to disconnect the slot.
        self.factory_id = factory_id
        # Connection slot 0-3.
        self.object_id = object_id

    @property
    def factory_id(self) -> int:
        """ uint32: Factory ID, or 0 to disconnect the slot. """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint8: Connection slot 0-3. """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "factory_id={factory_id}, " \
               "object_id={object_id})".format(
                type=type(self).__name__,
                factory_id=self._factory_id,
                object_id=self._object_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._factory_id, "L")
        writer.write(self._object_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        factory_id = reader.read("L")
        object_id = reader.read("B")
        return cls(
            factory_id=factory_id,
            object_id=object_id)


class StreamObjectAccel(Packet):
    """ Enable or disable ObjectAccel events from an object. """

    __slots__ = (
        "_object_id",  # uint32
        "_enable",  # bool
    )

    _object_id: int
    _enable: bool

    def __init__(self,
                 object_id: int = 0,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x08)
        self.object_id = object_id
        self.enable = enable

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "enable={enable})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        enable = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            enable=enable)


class SetAccessoryDiscovery(Packet):
    """ Enable or disable ObjectAvailable events from objects that are not connected. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0a)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class SetHeadLight(Packet):
    """ Turn the IR head light on or off. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0b)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class SetCubeGamma(Packet):
    """ Command 0x0c. """

    __slots__ = (
        "_gamma",  # uint8
    )

    _gamma: int

    def __init__(self,
                 gamma: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0c)
        # Gamma of the cube LEDs; the original application sets 0x80.
        self.gamma = gamma

    @property
    def gamma(self) -> int:
        """ uint8: Gamma of the cube LEDs; the original application sets 0x80. """
        return self._gamma

    @gamma.setter
    def gamma(self, value: int) -> None:
        self._gamma = validate_integer("gamma", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "gamma={gamma})".format(
                type=type(self).__name__,
                gamma=self._gamma)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._gamma, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        gamma = reader.read("B")
        return cls(
            gamma=gamma)


class CubeId(Packet):
    """ Select the cube for the next CubeLights command. """

    __slots__ = (
        "_object_id",  # uint32
        "_rotation_period_frames",  # uint8
    )

    _object_id: int
    _rotation_period_frames: int

    def __init__(self,
                 object_id: int = 0,
                 rotation_period_frames: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x10)
        self.object_id = object_id
        self.rotation_period_frames = rotation_period_frames

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def rotation_period_frames(self) -> int:
        """ uint8 """
        return self._rotation_period_frames

    @rotation_period_frames.setter
    def rotation_period_frames(self, value: int) -> None:
        self._rotation_period_frames = validate_integer("rotation_period_frames", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "rotation_period_frames={rotation_period_frames})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                rotation_period_frames=self._rotation_period_frames)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._rotation_period_frames, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        rotation_period_frames = reader.read("B")
        return cls(
            object_id=object_id,
            rotation_period_frames=rotation_period_frames)


class LightStateSide(Packet):
    """ Set the side backpack lights. """

    __slots__ = (
        "_states",  # LightState[2]
        "_unknown",  # uint8
    )

    _states: Sequence[LightState]
    _unknown: int

    def __init__(self,
                 states: Sequence[LightState] = (),
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x11)
        # Left and right light state.
        self.states = states
        self.unknown = unknown

    @property
    def states(self) -> Sequence[LightState]:
        """ LightState[2]: Left and right light state. """
        return self._states

    @states.setter
    def states(self, value: Sequence[LightState]) -> None:
        self._states = validate_farray(
            "states", value, 2, lambda name, value_inner: validate_object(name, value_inner, LightState))

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    def __len__(self) -> int:
        return \
            get_object_farray_size(self._states, 2) + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "states={states}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                states=self._states,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_object_farray(self._states, 2)
        writer.write(self._unknown, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        states = reader.read_object_farray(LightState.from_reader, 2)
        unknown = reader.read("B")
        return cls(
            states=states,
            unknown=unknown)


class Enable(Packet):
    """ Power on the body. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x25)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class DriveWheels(Packet):
    """ Drive the left and right wheels at the given speeds. """

    __slots__ = (
        "_lwheel_speed_mmps",  # float
        "_rwheel_speed_mmps",  # float
        "_lwheel_accel_mmps2",  # float
        "_rwheel_accel_mmps2",  # float
    )

    _lwheel_speed_mmps: float
    _rwheel_speed_mmps: float
    _lwheel_accel_mmps2: float
    _rwheel_accel_mmps2: float

    def __init__(self,
                 lwheel_speed_mmps: float = 0.0,
                 rwheel_speed_mmps: float = 0.0,
                 lwheel_accel_mmps2: float = 0.0,
                 rwheel_accel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x32)
        self.lwheel_speed_mmps = lwheel_speed_mmps
        self.rwheel_speed_mmps = rwheel_speed_mmps
        self.lwheel_accel_mmps2 = lwheel_accel_mmps2
        self.rwheel_accel_mmps2 = rwheel_accel_mmps2

    @property
    def lwheel_speed_mmps(self) -> float:
        """ float """
        return self._lwheel_speed_mmps

    @lwheel_speed_mmps.setter
    def lwheel_speed_mmps(self, value: float) -> None:
        self._lwheel_speed_mmps = validate_float("lwheel_speed_mmps", value)

    @property
    def rwheel_speed_mmps(self) -> float:
        """ float """
        return self._rwheel_speed_mmps

    @rwheel_speed_mmps.setter
    def rwheel_speed_mmps(self, value: float) -> None:
        self._rwheel_speed_mmps = validate_float("rwheel_speed_mmps", value)

    @property
    def lwheel_accel_mmps2(self) -> float:
        """ float """
        return self._lwheel_accel_mmps2

    @lwheel_accel_mmps2.setter
    def lwheel_accel_mmps2(self, value: float) -> None:
        self._lwheel_accel_mmps2 = validate_float("lwheel_accel_mmps2", value)

    @property
    def rwheel_accel_mmps2(self) -> float:
        """ float """
        return self._rwheel_accel_mmps2

    @rwheel_accel_mmps2.setter
    def rwheel_accel_mmps2(self, value: float) -> None:
        self._rwheel_accel_mmps2 = validate_float("rwheel_accel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "lwheel_speed_mmps={lwheel_speed_mmps}, " \
               "rwheel_speed_mmps={rwheel_speed_mmps}, " \
               "lwheel_accel_mmps2={lwheel_accel_mmps2}, " \
               "rwheel_accel_mmps2={rwheel_accel_mmps2})".format(
                type=type(self).__name__,
                lwheel_speed_mmps=self._lwheel_speed_mmps,
                rwheel_speed_mmps=self._rwheel_speed_mmps,
                lwheel_accel_mmps2=self._lwheel_accel_mmps2,
                rwheel_accel_mmps2=self._rwheel_accel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._lwheel_speed_mmps, "f")
        writer.write(self._rwheel_speed_mmps, "f")
        writer.write(self._lwheel_accel_mmps2, "f")
        writer.write(self._rwheel_accel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        lwheel_speed_mmps = reader.read("f")
        rwheel_speed_mmps = reader.read("f")
        lwheel_accel_mmps2 = reader.read("f")
        rwheel_accel_mmps2 = reader.read("f")
        return cls(
            lwheel_speed_mmps=lwheel_speed_mmps,
            rwheel_speed_mmps=rwheel_speed_mmps,
            lwheel_accel_mmps2=lwheel_accel_mmps2,
            rwheel_accel_mmps2=rwheel_accel_mmps2)


class DriveArc(Packet):
    """ Drive along an arc, or turn in place. """

    __slots__ = (
        "_speed",  # float
        "_accel",  # float
        "_radius_mm",  # int16
    )

    _speed: float
    _accel: float
    _radius_mm: int

    def __init__(self,
                 speed: float = 0.0,
                 accel: float = 0.0,
                 radius_mm: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x33)
        # Speed in mm/s, or rad/s when turning in place.
        self.speed = speed
        # Acceleration in mm/s^2, or rad/s^2 when turning in place.
        self.accel = accel
        # Positive turns left. See robot.RADIUS_STRAIGHT and robot.RADIUS_TURN_IN_PLACE.
        self.radius_mm = radius_mm

    @property
    def speed(self) -> float:
        """ float: Speed in mm/s, or rad/s when turning in place. """
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        self._speed = validate_float("speed", value)

    @property
    def accel(self) -> float:
        """ float: Acceleration in mm/s^2, or rad/s^2 when turning in place. """
        return self._accel

    @accel.setter
    def accel(self, value: float) -> None:
        self._accel = validate_float("accel", value)

    @property
    def radius_mm(self) -> int:
        """ int16: Positive turns left. See robot.RADIUS_STRAIGHT and robot.RADIUS_TURN_IN_PLACE. """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: int) -> None:
        self._radius_mm = validate_integer("radius_mm", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "speed={speed}, " \
               "accel={accel}, " \
               "radius_mm={radius_mm})".format(
                type=type(self).__name__,
                speed=self._speed,
                accel=self._accel,
                radius_mm=self._radius_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed, "f")
        writer.write(self._accel, "f")
        writer.write(self._radius_mm, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed = reader.read("f")
        accel = reader.read("f")
        radius_mm = reader.read("h")
        return cls(
            speed=speed,
            accel=accel,
            radius_mm=radius_mm)


class MoveLift(Packet):
    """ Move the lift at a speed. """

    __slots__ = (
        "_speed_rad_per_sec",  # float
    )

    _speed_rad_per_sec: float

    def __init__(self,
                 speed_rad_per_sec: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x34)
        self.speed_rad_per_sec = speed_rad_per_sec

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_rad_per_sec={speed_rad_per_sec})".format(
                type=type(self).__name__,
                speed_rad_per_sec=self._speed_rad_per_sec)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_rad_per_sec, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_rad_per_sec = reader.read("f")
        return cls(
            speed_rad_per_sec=speed_rad_per_sec)


class MoveHead(Packet):
    """ Move the head at a speed. """

    __slots__ = (
        "_speed_rad_per_sec",  # float
    )

    _speed_rad_per_sec: float

    def __init__(self,
                 speed_rad_per_sec: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x35)
        self.speed_rad_per_sec = speed_rad_per_sec

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_rad_per_sec={speed_rad_per_sec})".format(
                type=type(self).__name__,
                speed_rad_per_sec=self._speed_rad_per_sec)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_rad_per_sec, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_rad_per_sec = reader.read("f")
        return cls(
            speed_rad_per_sec=speed_rad_per_sec)


class SetLiftHeight(Packet):
    """ Move the lift to a height. """

    __slots__ = (
        "_height_mm",  # float
        "_max_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_duration_sec",  # float
        "_action_id",  # uint8
    )

    _height_mm: float
    _max_speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _duration_sec: float
    _action_id: int

    def __init__(self,
                 height_mm: float = 0.0,
                 max_speed_rad_per_sec: float = 3.0,
                 accel_rad_per_sec2: float = 20.0,
                 duration_sec: float = 0.0,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x36)
        self.height_mm = height_mm
        self.max_speed_rad_per_sec = max_speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.duration_sec = duration_sec
        # Not present in v2214 and older.
        self.action_id = action_id

    @property
    def height_mm(self) -> float:
        """ float """
        return self._height_mm

    @height_mm.setter
    def height_mm(self, value: float) -> None:
        self._height_mm = validate_float("height_mm", value)

    @property
    def max_speed_rad_per_sec(self) -> float:
        """ float """
        return self._max_speed_rad_per_sec

    @max_speed_rad_per_sec.setter
    def max_speed_rad_per_sec(self, value: float) -> None:
        self._max_speed_rad_per_sec = validate_float("max_speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def duration_sec(self) -> float:
        """ float """
        return self._duration_sec

    @duration_sec.setter
    def duration_sec(self, value: float) -> None:
        self._duration_sec = validate_float("duration_sec", value)

    @property
    def action_id(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "height_mm={height_mm}, " \
               "max_speed_rad_per_sec={max_speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "duration_sec={duration_sec}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                height_mm=self._height_mm,
                max_speed_rad_per_sec=self._max_speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                duration_sec=self._duration_sec,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._height_mm, "f")
        writer.write(self._max_speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._duration_sec, "f")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        height_mm = reader.read("f")
        max_speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        duration_sec = reader.read("f")
        action_id = reader.read("B")
        return cls(
            height_mm=height_mm,
            max_speed_rad_per_sec=max_speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            duration_sec=duration_sec,
            action_id=action_id)


class SetHeadAngle(Packet):
    """ Move the head to an angle. """

    __slots__ = (
        "_angle_rad",  # float
        "_max_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_duration_sec",  # float
        "_action_id",  # uint8
    )

    _angle_rad: float
    _max_speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _duration_sec: float
    _action_id: int

    def __init__(self,
                 angle_rad: float = 0.0,
                 max_speed_rad_per_sec: float = 15.0,
                 accel_rad_per_sec2: float = 20.0,
                 duration_sec: float = 0.0,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x37)
        self.angle_rad = angle_rad
        self.max_speed_rad_per_sec = max_speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.duration_sec = duration_sec
        # Not present in v2214 and older.
        self.action_id = action_id

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def max_speed_rad_per_sec(self) -> float:
        """ float """
        return self._max_speed_rad_per_sec

    @max_speed_rad_per_sec.setter
    def max_speed_rad_per_sec(self, value: float) -> None:
        self._max_speed_rad_per_sec = validate_float("max_speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def duration_sec(self) -> float:
        """ float """
        return self._duration_sec

    @duration_sec.setter
    def duration_sec(self, value: float) -> None:
        self._duration_sec = validate_float("duration_sec", value)

    @property
    def action_id(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "angle_rad={angle_rad}, " \
               "max_speed_rad_per_sec={max_speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "duration_sec={duration_sec}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                angle_rad=self._angle_rad,
                max_speed_rad_per_sec=self._max_speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                duration_sec=self._duration_sec,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._angle_rad, "f")
        writer.write(self._max_speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._duration_sec, "f")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        angle_rad = reader.read("f")
        max_speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        duration_sec = reader.read("f")
        action_id = reader.read("B")
        return cls(
            angle_rad=angle_rad,
            max_speed_rad_per_sec=max_speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            duration_sec=duration_sec,
            action_id=action_id)


class TurnInPlace(Packet):
    """ Turn in place by an angle, or to an absolute heading. """

    __slots__ = (
        "_angle_rad",  # float
        "_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
        "_angle_tolerance_rad",  # float
        "_num_half_revolutions",  # uint16
        "_is_absolute",  # bool
        "_action_id",  # uint8
    )

    _angle_rad: float
    _speed_rad_per_sec: float
    _accel_rad_per_sec2: float
    _angle_tolerance_rad: float
    _num_half_revolutions: int
    _is_absolute: bool
    _action_id: int

    def __init__(self,
                 angle_rad: float = 0.0,
                 speed_rad_per_sec: float = 0.0,
                 accel_rad_per_sec2: float = 0.0,
                 angle_tolerance_rad: float = 0.0,
                 num_half_revolutions: int = 0,
                 is_absolute: bool = False,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x39)
        self.angle_rad = angle_rad
        self.speed_rad_per_sec = speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2
        self.angle_tolerance_rad = angle_tolerance_rad
        self.num_half_revolutions = num_half_revolutions
        # Turn to an absolute heading instead of by an angle.
        self.is_absolute = is_absolute
        self.action_id = action_id

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    @property
    def angle_tolerance_rad(self) -> float:
        """ float """
        return self._angle_tolerance_rad

    @angle_tolerance_rad.setter
    def angle_tolerance_rad(self, value: float) -> None:
        self._angle_tolerance_rad = validate_float("angle_tolerance_rad", value)

    @property
    def num_half_revolutions(self) -> int:
        """ uint16 """
        return self._num_half_revolutions

    @num_half_revolutions.setter
    def num_half_revolutions(self, value: int) -> None:
        self._num_half_revolutions = validate_integer("num_half_revolutions", value, 0, 65535)

    @property
    def is_absolute(self) -> bool:
        """ bool: Turn to an absolute heading instead of by an angle. """
        return self._is_absolute

    @is_absolute.setter
    def is_absolute(self, value: bool) -> None:
        self._is_absolute = validate_bool("is_absolute", value)

    @property
    def action_id(self) -> int:
        """ uint8 """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            2 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "angle_rad={angle_rad}, " \
               "speed_rad_per_sec={speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2}, " \
               "angle_tolerance_rad={angle_tolerance_rad}, " \
               "num_half_revolutions={num_half_revolutions}, " \
               "is_absolute={is_absolute}, " \
               "action_id={action_id})".format(
                type=type(self).__name__,
                angle_rad=self._angle_rad,
                speed_rad_per_sec=self._speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2,
                angle_tolerance_rad=self._angle_tolerance_rad,
                num_half_revolutions=self._num_half_revolutions,
                is_absolute=self._is_absolute,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._angle_rad, "f")
        writer.write(self._speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")
        writer.write(self._angle_tolerance_rad, "f")
        writer.write(self._num_half_revolutions, "H")
        writer.write(int(self._is_absolute), "b")
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        angle_rad = reader.read("f")
        speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        angle_tolerance_rad = reader.read("f")
        num_half_revolutions = reader.read("H")
        is_absolute = bool(reader.read("b"))
        action_id = reader.read("B")
        return cls(
            angle_rad=angle_rad,
            speed_rad_per_sec=speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2,
            angle_tolerance_rad=angle_tolerance_rad,
            num_half_revolutions=num_half_revolutions,
            is_absolute=is_absolute,
            action_id=action_id)


class StopAllMotors(Packet):
    """ Stop all motors. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3b)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class ClearPath(Packet):
    """ Clear the path to follow. """

    __slots__ = (
        "_unknown",  # uint16
    )

    _unknown: int

    def __init__(self,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3c)
        self.unknown = unknown

    @property
    def unknown(self) -> int:
        """ uint16 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown})".format(
                type=type(self).__name__,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("H")
        return cls(
            unknown=unknown)


class AppendPathSegLine(Packet):
    """ Add a straight segment to the path. """

    __slots__ = (
        "_from_x",  # float
        "_from_y",  # float
        "_to_x",  # float
        "_to_y",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _from_x: float
    _from_y: float
    _to_x: float
    _to_y: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 from_x: float = 0.0,
                 from_y: float = 0.0,
                 to_x: float = 0.0,
                 to_y: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3d)
        self.from_x = from_x
        self.from_y = from_y
        self.to_x = to_x
        self.to_y = to_y
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2

    @property
    def from_x(self) -> float:
        """ float """
        return self._from_x

    @from_x.setter
    def from_x(self, value: float) -> None:
        self._from_x = validate_float("from_x", value)

    @property
    def from_y(self) -> float:
        """ float """
        return self._from_y

    @from_y.setter
    def from_y(self, value: float) -> None:
        self._from_y = validate_float("from_y", value)

    @property
    def to_x(self) -> float:
        """ float """
        return self._to_x

    @to_x.setter
    def to_x(self, value: float) -> None:
        self._to_x = validate_float("to_x", value)

    @property
    def to_y(self) -> float:
        """ float """
        return self._to_y

    @to_y.setter
    def to_y(self, value: float) -> None:
        self._to_y = validate_float("to_y", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "from_x={from_x}, " \
               "from_y={from_y}, " \
               "to_x={to_x}, " \
               "to_y={to_y}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                from_x=self._from_x,
                from_y=self._from_y,
                to_x=self._to_x,
                to_y=self._to_y,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._from_x, "f")
        writer.write(self._from_y, "f")
        writer.write(self._to_x, "f")
        writer.write(self._to_y, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        from_x = reader.read("f")
        from_y = reader.read("f")
        to_x = reader.read("f")
        to_y = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            from_x=from_x,
            from_y=from_y,
            to_x=to_x,
            to_y=to_y,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class AppendPathSegArc(Packet):
    """ Add an arc segment to the path. """

    __slots__ = (
        "_center_x",  # float
        "_center_y",  # float
        "_radius_mm",  # float
        "_start_angle_rad",  # float
        "_sweep_rad",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
    )

    _center_x: float
    _center_y: float
    _radius_mm: float
    _start_angle_rad: float
    _sweep_rad: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float

    def __init__(self,
                 center_x: float = 0.0,
                 center_y: float = 0.0,
                 radius_mm: float = 0.0,
                 start_angle_rad: float = 0.0,
                 sweep_rad: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3e)
        self.center_x = center_x
        self.center_y = center_y
        self.radius_mm = radius_mm
        self.start_angle_rad = start_angle_rad
        self.sweep_rad = sweep_rad
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2

    @property
    def center_x(self) -> float:
        """ float """
        return self._center_x

    @center_x.setter
    def center_x(self, value: float) -> None:
        self._center_x = validate_float("center_x", value)

    @property
    def center_y(self) -> float:
        """ float """
        return self._center_y

    @center_y.setter
    def center_y(self, value: float) -> None:
        self._center_y = validate_float("center_y", value)

    @property
    def radius_mm(self) -> float:
        """ float """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: float) -> None:
        self._radius_mm = validate_float("radius_mm", value)

    @property
    def start_angle_rad(self) -> float:
        """ float """
        return self._start_angle_rad

    @start_angle_rad.setter
    def start_angle_rad(self, value: float) -> None:
        self._start_angle_rad = validate_float("start_angle_rad", value)

    @property
    def sweep_rad(self) -> float:
        """ float """
        return self._sweep_rad

    @sweep_rad.setter
    def sweep_rad(self, value: float) -> None:
        self._sweep_rad = validate_float("sweep_rad", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "center_x={center_x}, " \
               "center_y={center_y}, " \
               "radius_mm={radius_mm}, " \
               "start_angle_rad={start_angle_rad}, " \
               "sweep_rad={sweep_rad}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2})".format(
                type=type(self).__name__,
                center_x=self._center_x,
                center_y=self._center_y,
                radius_mm=self._radius_mm,
                start_angle_rad=self._start_angle_rad,
                sweep_rad=self._sweep_rad,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._center_x, "f")
        writer.write(self._center_y, "f")
        writer.write(self._radius_mm, "f")
        writer.write(self._start_angle_rad, "f")
        writer.write(self._sweep_rad, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        center_x = reader.read("f")
        center_y = reader.read("f")
        radius_mm = reader.read("f")
        start_angle_rad = reader.read("f")
        sweep_rad = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        return cls(
            center_x=center_x,
            center_y=center_y,
            radius_mm=radius_mm,
            start_angle_rad=start_angle_rad,
            sweep_rad=sweep_rad,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2)


class AppendPathSegPointTurn(Packet):
    """ Add a turn in place to the path. """

    __slots__ = (
        "_x",  # float
        "_y",  # float
        "_angle_rad",  # float
        "_angle_tolerance_rad",  # float
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
        "_use_shortest_direction",  # bool
    )

    _x: float
    _y: float
    _angle_rad: float
    _angle_tolerance_rad: float
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float
    _use_shortest_direction: bool

    def __init__(self,
                 x: float = 0.0,
                 y: float = 0.0,
                 angle_rad: float = 0.0,
                 angle_tolerance_rad: float = 0.0,
                 speed_mmps: float = 0.0,
                 accel_mmps2: float = 0.0,
                 decel_mmps2: float = 0.0,
                 use_shortest_direction: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3f)
        self.x = x
        self.y = y
        self.angle_rad = angle_rad
        self.angle_tolerance_rad = angle_tolerance_rad
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2
        self.use_shortest_direction = use_shortest_direction

    @property
    def x(self) -> float:
        """ float """
        return self._x

    @x.setter
    def x(self, value: float) -> None:
        self._x = validate_float("x", value)

    @property
    def y(self) -> float:
        """ float """
        return self._y

    @y.setter
    def y(self, value: float) -> None:
        self._y = validate_float("y", value)

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    @property
    def angle_tolerance_rad(self) -> float:
        """ float """
        return self._angle_tolerance_rad

    @angle_tolerance_rad.setter
    def angle_tolerance_rad(self, value: float) -> None:
        self._angle_tolerance_rad = validate_float("angle_tolerance_rad", value)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    @property
    def use_shortest_direction(self) -> bool:
        """ bool """
        return self._use_shortest_direction

    @use_shortest_direction.setter
    def use_shortest_direction(self, value: bool) -> None:
        self._use_shortest_direction = validate_bool("use_shortest_direction", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "x={x}, " \
               "y={y}, " \
               "angle_rad={angle_rad}, " \
               "angle_tolerance_rad={angle_tolerance_rad}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2}, " \
               "use_shortest_direction={use_shortest_direction})".format(
                type=type(self).__name__,
                x=self._x,
                y=self._y,
                angle_rad=self._angle_rad,
                angle_tolerance_rad=self._angle_tolerance_rad,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2,
                use_shortest_direction=self._use_shortest_direction)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._x, "f")
        writer.write(self._y, "f")
        writer.write(self._angle_rad, "f")
        writer.write(self._angle_tolerance_rad, "f")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")
        writer.write(int(self._use_shortest_direction), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        x = reader.read("f")
        y = reader.read("f")
        angle_rad = reader.read("f")
        angle_tolerance_rad = reader.read("f")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        use_shortest_direction = bool(reader.read("b"))
        return cls(
            x=x,
            y=y,
            angle_rad=angle_rad,
            angle_tolerance_rad=angle_tolerance_rad,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2,
            use_shortest_direction=use_shortest_direction)


class TrimPath(Packet):
    """ Remove segments from the start and the end of the path. """

    __slots__ = (
        "_head",  # uint8
        "_tail",  # uint8
    )

    _head: int
    _tail: int

    def __init__(self,
                 head: int = 0,
                 tail: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x40)
        self.head = head
        self.tail = tail

    @property
    def head(self) -> int:
        """ uint8 """
        return self._head

    @head.setter
    def head(self, value: int) -> None:
        self._head = validate_integer("head", value, 0, 255)

    @property
    def tail(self) -> int:
        """ uint8 """
        return self._tail

    @tail.setter
    def tail(self, value: int) -> None:
        self._tail = validate_integer("tail", value, 0, 255)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "head={head}, " \
               "tail={tail})".format(
                type=type(self).__name__,
                head=self._head,
                tail=self._tail)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._head, "B")
        writer.write(self._tail, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        head = reader.read("B")
        tail = reader.read("B")
        return cls(
            head=head,
            tail=tail)


class ExecutePath(Packet):
    """ Start following the path. """

    __slots__ = (
        "_event_id",  # uint16
        "_unknown",  # bool
    )

    _event_id: int
    _unknown: bool

    def __init__(self,
                 event_id: int = 0,
                 unknown: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x41)
        # Reported in PathFollowingEvent.
        self.event_id = event_id
        self.unknown = unknown

    @property
    def event_id(self) -> int:
        """ uint16: Reported in PathFollowingEvent. """
        return self._event_id

    @event_id.setter
    def event_id(self, value: int) -> None:
        self._event_id = validate_integer("event_id", value, 0, 65535)

    @property
    def unknown(self) -> bool:
        """ bool """
        return self._unknown

    @unknown.setter
    def unknown(self, value: bool) -> None:
        self._unknown = validate_bool("unknown", value)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "event_id={event_id}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                event_id=self._event_id,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._event_id, "H")
        writer.write(int(self._unknown), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        event_id = reader.read("H")
        unknown = bool(reader.read("b"))
        return cls(
            event_id=event_id,
            unknown=unknown)


class DockWithObject(Packet):
    """ Command 0x42. """

    __slots__ = (
        "_reserved",  # uint32
        "_speed_mmps",  # float
        "_accel_mmps2",  # float
        "_decel_mmps2",  # float
        "_action",  # DockAction
        "_do_lift_load_check",  # bool
        "_num_retries",  # uint8
        "_docking_method",  # DockingMethod
        "_back_up_while_lifting_cube",  # bool
    )

    _reserved: int
    _speed_mmps: float
    _accel_mmps2: float
    _decel_mmps2: float
    _action: DockAction
    _do_lift_load_check: bool
    _num_retries: int
    _docking_method: DockingMethod
    _back_up_while_lifting_cube: bool

    def __init__(self,
                 reserved: int = 0,
                 speed_mmps: float = 60.0,
                 accel_mmps2: float = 200.0,
                 decel_mmps2: float = 500.0,
                 action: DockAction | int = 0,
                 do_lift_load_check: bool = False,
                 num_retries: int = 0,
                 docking_method: DockingMethod | int = 0,
                 back_up_while_lifting_cube: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x42)
        # Observed as 0.
        self.reserved = reserved
        self.speed_mmps = speed_mmps
        self.accel_mmps2 = accel_mmps2
        self.decel_mmps2 = decel_mmps2
        self.action = DockAction(action)
        self.do_lift_load_check = do_lift_load_check
        self.num_retries = num_retries
        self.docking_method = DockingMethod(docking_method)
        self.back_up_while_lifting_cube = back_up_while_lifting_cube

    @property
    def reserved(self) -> int:
        """ uint32: Observed as 0. """
        return self._reserved

    @reserved.setter
    def reserved(self, value: int) -> None:
        self._reserved = validate_integer("reserved", value, 0, 4294967295)

    @property
    def speed_mmps(self) -> float:
        """ float """
        return self._speed_mmps

    @speed_mmps.setter
    def speed_mmps(self, value: float) -> None:
        self._speed_mmps = validate_float("speed_mmps", value)

    @property
    def accel_mmps2(self) -> float:
        """ float """
        return self._accel_mmps2

    @accel_mmps2.setter
    def accel_mmps2(self, value: float) -> None:
        self._accel_mmps2 = validate_float("accel_mmps2", value)

    @property
    def decel_mmps2(self) -> float:
        """ float """
        return self._decel_mmps2

    @decel_mmps2.setter
    def decel_mmps2(self, value: float) -> None:
        self._decel_mmps2 = validate_float("decel_mmps2", value)

    @property
    def action(self) -> DockAction:
        """ DockAction """
        return self._action

    @action.setter
    def action(self, value: DockAction) -> None:
        self._action = value
        validate_integer("action", value.value, -128, 127)

    @property
    def do_lift_load_check(self) -> bool:
        """ bool """
        return self._do_lift_load_check

    @do_lift_load_check.setter
    def do_lift_load_check(self, value: bool) -> None:
        self._do_lift_load_check = validate_bool("do_lift_load_check", value)

    @property
    def num_retries(self) -> int:
        """ uint8 """
        return self._num_retries

    @num_retries.setter
    def num_retries(self, value: int) -> None:
        self._num_retries = validate_integer("num_retries", value, 0, 255)

    @property
    def docking_method(self) -> DockingMethod:
        """ DockingMethod """
        return self._docking_method

    @docking_method.setter
    def docking_method(self, value: DockingMethod) -> None:
        self._docking_method = value
        validate_integer("docking_method", value.value, -128, 127)

    @property
    def back_up_while_lifting_cube(self) -> bool:
        """ bool """
        return self._back_up_while_lifting_cube

    @back_up_while_lifting_cube.setter
    def back_up_while_lifting_cube(self, value: bool) -> None:
        self._back_up_while_lifting_cube = validate_bool("back_up_while_lifting_cube", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "reserved={reserved}, " \
               "speed_mmps={speed_mmps}, " \
               "accel_mmps2={accel_mmps2}, " \
               "decel_mmps2={decel_mmps2}, " \
               "action={action}, " \
               "do_lift_load_check={do_lift_load_check}, " \
               "num_retries={num_retries}, " \
               "docking_method={docking_method}, " \
               "back_up_while_lifting_cube={back_up_while_lifting_cube})".format(
                type=type(self).__name__,
                reserved=self._reserved,
                speed_mmps=self._speed_mmps,
                accel_mmps2=self._accel_mmps2,
                decel_mmps2=self._decel_mmps2,
                action=self._action,
                do_lift_load_check=self._do_lift_load_check,
                num_retries=self._num_retries,
                docking_method=self._docking_method,
                back_up_while_lifting_cube=self._back_up_while_lifting_cube)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._reserved, "L")
        writer.write(self._speed_mmps, "f")
        writer.write(self._accel_mmps2, "f")
        writer.write(self._decel_mmps2, "f")
        writer.write(self._action.value, "b")
        writer.write(int(self._do_lift_load_check), "b")
        writer.write(self._num_retries, "B")
        writer.write(self._docking_method.value, "b")
        writer.write(int(self._back_up_while_lifting_cube), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        reserved = reader.read("L")
        speed_mmps = reader.read("f")
        accel_mmps2 = reader.read("f")
        decel_mmps2 = reader.read("f")
        action = reader.read("b")
        do_lift_load_check = bool(reader.read("b"))
        num_retries = reader.read("B")
        docking_method = reader.read("b")
        back_up_while_lifting_cube = bool(reader.read("b"))
        return cls(
            reserved=reserved,
            speed_mmps=speed_mmps,
            accel_mmps2=accel_mmps2,
            decel_mmps2=decel_mmps2,
            action=action,
            do_lift_load_check=do_lift_load_check,
            num_retries=num_retries,
            docking_method=docking_method,
            back_up_while_lifting_cube=back_up_while_lifting_cube)


class AbortDocking(Packet):
    """ Command 0x43. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x43)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class SetOrigin(Packet):
    """ Set the pose origin. """

    __slots__ = (
        "_timestamp",  # uint32
        "_pose_frame_id",  # uint32
        "_pose_origin_id",  # uint32
        "_pose_x",  # float
        "_pose_y",  # float
        "_pose_angle_rad",  # float
    )

    _timestamp: int
    _pose_frame_id: int
    _pose_origin_id: int
    _pose_x: float
    _pose_y: float
    _pose_angle_rad: float

    def __init__(self,
                 timestamp: int = 0,
                 pose_frame_id: int = 0,
                 pose_origin_id: int = 1,
                 pose_x: float = 0.0,
                 pose_y: float = 0.0,
                 pose_angle_rad: float = -0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x45)
        self.timestamp = timestamp
        self.pose_frame_id = pose_frame_id
        self.pose_origin_id = pose_origin_id
        self.pose_x = pose_x
        self.pose_y = pose_y
        self.pose_angle_rad = pose_angle_rad

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def pose_frame_id(self) -> int:
        """ uint32 """
        return self._pose_frame_id

    @pose_frame_id.setter
    def pose_frame_id(self, value: int) -> None:
        self._pose_frame_id = validate_integer("pose_frame_id", value, 0, 4294967295)

    @property
    def pose_origin_id(self) -> int:
        """ uint32 """
        return self._pose_origin_id

    @pose_origin_id.setter
    def pose_origin_id(self, value: int) -> None:
        self._pose_origin_id = validate_integer("pose_origin_id", value, 0, 4294967295)

    @property
    def pose_x(self) -> float:
        """ float """
        return self._pose_x

    @pose_x.setter
    def pose_x(self, value: float) -> None:
        self._pose_x = validate_float("pose_x", value)

    @property
    def pose_y(self) -> float:
        """ float """
        return self._pose_y

    @pose_y.setter
    def pose_y(self, value: float) -> None:
        self._pose_y = validate_float("pose_y", value)

    @property
    def pose_angle_rad(self) -> float:
        """ float """
        return self._pose_angle_rad

    @pose_angle_rad.setter
    def pose_angle_rad(self, value: float) -> None:
        self._pose_angle_rad = validate_float("pose_angle_rad", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "pose_frame_id={pose_frame_id}, " \
               "pose_origin_id={pose_origin_id}, " \
               "pose_x={pose_x}, " \
               "pose_y={pose_y}, " \
               "pose_angle_rad={pose_angle_rad})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                pose_frame_id=self._pose_frame_id,
                pose_origin_id=self._pose_origin_id,
                pose_x=self._pose_x,
                pose_y=self._pose_y,
                pose_angle_rad=self._pose_angle_rad)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._pose_frame_id, "L")
        writer.write(self._pose_origin_id, "L")
        writer.write(self._pose_x, "f")
        writer.write(self._pose_y, "f")
        writer.write(self._pose_angle_rad, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        pose_frame_id = reader.read("L")
        pose_origin_id = reader.read("L")
        pose_x = reader.read("f")
        pose_y = reader.read("f")
        pose_angle_rad = reader.read("f")
        return cls(
            timestamp=timestamp,
            pose_frame_id=pose_frame_id,
            pose_origin_id=pose_origin_id,
            pose_x=pose_x,
            pose_y=pose_y,
            pose_angle_rad=pose_angle_rad)


class DockingErrorSignal(Packet):
    """ Command 0x48. """

    __slots__ = (
        "_timestamp",  # uint32
        "_x_dist_err_mm",  # float
        "_y_hor_err_mm",  # float
        "_z_height_mm",  # float
        "_angle_err_rad",  # float
        "_is_approximate",  # bool
        "_did_tracking_succeed",  # bool
    )

    _timestamp: int
    _x_dist_err_mm: float
    _y_hor_err_mm: float
    _z_height_mm: float
    _angle_err_rad: float
    _is_approximate: bool
    _did_tracking_succeed: bool

    def __init__(self,
                 timestamp: int = 0,
                 x_dist_err_mm: float = 0.0,
                 y_hor_err_mm: float = 0.0,
                 z_height_mm: float = 0.0,
                 angle_err_rad: float = 0.0,
                 is_approximate: bool = False,
                 did_tracking_succeed: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x48)
        # Robot timestamp of the image the marker was seen in.
        self.timestamp = timestamp
        # Marker distance ahead of the robot, minus a placement offset.
        self.x_dist_err_mm = x_dist_err_mm
        # Marker lateral offset (left positive), plus a placement offset.
        self.y_hor_err_mm = y_hor_err_mm
        # Marker height.
        self.z_height_mm = z_height_mm
        # Marker yaw error; 0 when facing it squarely.
        self.angle_err_rad = angle_err_rad
        self.is_approximate = is_approximate
        self.did_tracking_succeed = did_tracking_succeed

    @property
    def timestamp(self) -> int:
        """ uint32: Robot timestamp of the image the marker was seen in. """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def x_dist_err_mm(self) -> float:
        """ float: Marker distance ahead of the robot, minus a placement offset. """
        return self._x_dist_err_mm

    @x_dist_err_mm.setter
    def x_dist_err_mm(self, value: float) -> None:
        self._x_dist_err_mm = validate_float("x_dist_err_mm", value)

    @property
    def y_hor_err_mm(self) -> float:
        """ float: Marker lateral offset (left positive), plus a placement offset. """
        return self._y_hor_err_mm

    @y_hor_err_mm.setter
    def y_hor_err_mm(self, value: float) -> None:
        self._y_hor_err_mm = validate_float("y_hor_err_mm", value)

    @property
    def z_height_mm(self) -> float:
        """ float: Marker height. """
        return self._z_height_mm

    @z_height_mm.setter
    def z_height_mm(self, value: float) -> None:
        self._z_height_mm = validate_float("z_height_mm", value)

    @property
    def angle_err_rad(self) -> float:
        """ float: Marker yaw error; 0 when facing it squarely. """
        return self._angle_err_rad

    @angle_err_rad.setter
    def angle_err_rad(self, value: float) -> None:
        self._angle_err_rad = validate_float("angle_err_rad", value)

    @property
    def is_approximate(self) -> bool:
        """ bool """
        return self._is_approximate

    @is_approximate.setter
    def is_approximate(self, value: bool) -> None:
        self._is_approximate = validate_bool("is_approximate", value)

    @property
    def did_tracking_succeed(self) -> bool:
        """ bool """
        return self._did_tracking_succeed

    @did_tracking_succeed.setter
    def did_tracking_succeed(self, value: bool) -> None:
        self._did_tracking_succeed = validate_bool("did_tracking_succeed", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "x_dist_err_mm={x_dist_err_mm}, " \
               "y_hor_err_mm={y_hor_err_mm}, " \
               "z_height_mm={z_height_mm}, " \
               "angle_err_rad={angle_err_rad}, " \
               "is_approximate={is_approximate}, " \
               "did_tracking_succeed={did_tracking_succeed})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                x_dist_err_mm=self._x_dist_err_mm,
                y_hor_err_mm=self._y_hor_err_mm,
                z_height_mm=self._z_height_mm,
                angle_err_rad=self._angle_err_rad,
                is_approximate=self._is_approximate,
                did_tracking_succeed=self._did_tracking_succeed)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._x_dist_err_mm, "f")
        writer.write(self._y_hor_err_mm, "f")
        writer.write(self._z_height_mm, "f")
        writer.write(self._angle_err_rad, "f")
        writer.write(int(self._is_approximate), "b")
        writer.write(int(self._did_tracking_succeed), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        x_dist_err_mm = reader.read("f")
        y_hor_err_mm = reader.read("f")
        z_height_mm = reader.read("f")
        angle_err_rad = reader.read("f")
        is_approximate = bool(reader.read("b"))
        did_tracking_succeed = bool(reader.read("b"))
        return cls(
            timestamp=timestamp,
            x_dist_err_mm=x_dist_err_mm,
            y_hor_err_mm=y_hor_err_mm,
            z_height_mm=z_height_mm,
            angle_err_rad=angle_err_rad,
            is_approximate=is_approximate,
            did_tracking_succeed=did_tracking_succeed)


class SetCarryState(Packet):
    """ Command 0x49. """

    __slots__ = (
        "_state",  # CarryState
    )

    _state: CarryState

    def __init__(self,
                 state: CarryState | int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x49)
        self.state = CarryState(state)

    @property
    def state(self) -> CarryState:
        """ CarryState """
        return self._state

    @state.setter
    def state(self, value: CarryState) -> None:
        self._state = value
        validate_integer("state", value.value, -128, 127)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "state={state})".format(
                type=type(self).__name__,
                state=self._state)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._state.value, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        state = reader.read("b")
        return cls(
            state=state)


class SyncTime(Packet):
    """ Synchronize the robot time. """

    __slots__ = (
        "_timestamp",  # uint32
        "_unknown",  # uint32
    )

    _timestamp: int
    _unknown: int

    def __init__(self,
                 timestamp: int = 0,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4b)
        self.timestamp = timestamp
        self.unknown = unknown

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "unknown={unknown})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._unknown, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        unknown = reader.read("L")
        return cls(
            timestamp=timestamp,
            unknown=unknown)


class EnableCamera(Packet):
    """ Enable or disable camera images. """

    __slots__ = (
        "_image_send_mode",  # ImageSendMode
        "_image_resolution",  # ImageResolution
    )

    _image_send_mode: ImageSendMode
    _image_resolution: ImageResolution

    def __init__(self,
                 image_send_mode: ImageSendMode | int = 1,
                 image_resolution: ImageResolution | int = 4) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4c)
        self.image_send_mode = ImageSendMode(image_send_mode)
        self.image_resolution = ImageResolution(image_resolution)

    @property
    def image_send_mode(self) -> ImageSendMode:
        """ ImageSendMode """
        return self._image_send_mode

    @image_send_mode.setter
    def image_send_mode(self, value: ImageSendMode) -> None:
        self._image_send_mode = value
        validate_integer("image_send_mode", value.value, -128, 127)

    @property
    def image_resolution(self) -> ImageResolution:
        """ ImageResolution """
        return self._image_resolution

    @image_resolution.setter
    def image_resolution(self, value: ImageResolution) -> None:
        self._image_resolution = value
        validate_integer("image_resolution", value.value, -128, 127)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "image_send_mode={image_send_mode}, " \
               "image_resolution={image_resolution})".format(
                type=type(self).__name__,
                image_send_mode=self._image_send_mode,
                image_resolution=self._image_resolution)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._image_send_mode.value, "b")
        writer.write(self._image_resolution.value, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image_send_mode = reader.read("b")
        image_resolution = reader.read("b")
        return cls(
            image_send_mode=image_send_mode,
            image_resolution=image_resolution)


class CheckLiftLoad(Packet):
    """ Command 0x4f. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4f)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class SetCameraParams(Packet):
    """ Set the camera gain and exposure. """

    __slots__ = (
        "_gain",  # float
        "_exposure_ms",  # uint16
        "_auto_exposure_enabled",  # bool
    )

    _gain: float
    _exposure_ms: int
    _auto_exposure_enabled: bool

    def __init__(self,
                 gain: float = 0.0,
                 exposure_ms: int = 0,
                 auto_exposure_enabled: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x57)
        self.gain = gain
        self.exposure_ms = exposure_ms
        self.auto_exposure_enabled = auto_exposure_enabled

    @property
    def gain(self) -> float:
        """ float """
        return self._gain

    @gain.setter
    def gain(self, value: float) -> None:
        self._gain = validate_float("gain", value)

    @property
    def exposure_ms(self) -> int:
        """ uint16 """
        return self._exposure_ms

    @exposure_ms.setter
    def exposure_ms(self, value: int) -> None:
        self._exposure_ms = validate_integer("exposure_ms", value, 0, 65535)

    @property
    def auto_exposure_enabled(self) -> bool:
        """ bool """
        return self._auto_exposure_enabled

    @auto_exposure_enabled.setter
    def auto_exposure_enabled(self, value: bool) -> None:
        self._auto_exposure_enabled = validate_bool("auto_exposure_enabled", value)

    def __len__(self) -> int:
        return \
            4 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "gain={gain}, " \
               "exposure_ms={exposure_ms}, " \
               "auto_exposure_enabled={auto_exposure_enabled})".format(
                type=type(self).__name__,
                gain=self._gain,
                exposure_ms=self._exposure_ms,
                auto_exposure_enabled=self._auto_exposure_enabled)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._gain, "f")
        writer.write(self._exposure_ms, "H")
        writer.write(int(self._auto_exposure_enabled), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        gain = reader.read("f")
        exposure_ms = reader.read("H")
        auto_exposure_enabled = bool(reader.read("b"))
        return cls(
            gain=gain,
            exposure_ms=exposure_ms,
            auto_exposure_enabled=auto_exposure_enabled)


class StartMotorCalibration(Packet):
    """ Calibrate the head and lift motors. """

    __slots__ = (
        "_head",  # bool
        "_lift",  # bool
    )

    _head: bool
    _lift: bool

    def __init__(self,
                 head: bool = False,
                 lift: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x58)
        self.head = head
        self.lift = lift

    @property
    def head(self) -> bool:
        """ bool """
        return self._head

    @head.setter
    def head(self, value: bool) -> None:
        self._head = validate_bool("head", value)

    @property
    def lift(self) -> bool:
        """ bool """
        return self._lift

    @lift.setter
    def lift(self, value: bool) -> None:
        self._lift = validate_bool("lift", value)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "head={head}, " \
               "lift={lift})".format(
                type=type(self).__name__,
                head=self._head,
                lift=self._lift)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._head), "b")
        writer.write(int(self._lift), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        head = bool(reader.read("b"))
        lift = bool(reader.read("b"))
        return cls(
            head=head,
            lift=lift)


class EnableStopOnCliff(Packet):
    """ Enable or disable stopping at cliffs. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x60)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class SetRobotVolume(Packet):
    """ Set the speaker volume. """

    __slots__ = (
        "_level",  # uint16
    )

    _level: int

    def __init__(self,
                 level: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x64)
        # 0-65535.
        self.level = level

    @property
    def level(self) -> int:
        """ uint16: 0-65535. """
        return self._level

    @level.setter
    def level(self, value: int) -> None:
        self._level = validate_integer("level", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "level={level})".format(
                type=type(self).__name__,
                level=self._level)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._level, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        level = reader.read("H")
        return cls(
            level=level)


class EnableColorImages(Packet):
    """ Enable color camera images instead of grayscale. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x66)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class NvStorageOp(Packet):
    """ Read, write or erase non-volatile storage. The robot replies with NvStorageOpResult. """

    __slots__ = (
        "_tag",  # NvEntryTag
        "_length",  # int32
        "_op",  # NvOperation
        "_unknown",  # uint8
        "_data",  # uint8[uint16]
    )

    _tag: NvEntryTag
    _length: int
    _op: NvOperation
    _unknown: int
    _data: Sequence[int]

    def __init__(self,
                 tag: NvEntryTag | int = 4294967295,
                 length: int = 0,
                 op: NvOperation | int = 0,
                 unknown: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x81)
        self.tag = NvEntryTag(tag)
        self.length = length
        self.op = NvOperation(op)
        self.unknown = unknown
        self.data = data

    @property
    def tag(self) -> NvEntryTag:
        """ NvEntryTag """
        return self._tag

    @tag.setter
    def tag(self, value: NvEntryTag) -> None:
        self._tag = value
        validate_integer("tag", value.value, 0, 4294967295)

    @property
    def length(self) -> int:
        """ int32 """
        return self._length

    @length.setter
    def length(self, value: int) -> None:
        self._length = validate_integer("length", value, -2147483648, 2147483647)

    @property
    def op(self) -> NvOperation:
        """ NvOperation """
        return self._op

    @op.setter
    def op(self, value: NvOperation) -> None:
        self._op = value
        validate_integer("op", value.value, 0, 255)

    @property
    def unknown(self) -> int:
        """ uint8 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 255)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "tag={tag}, " \
               "length={length}, " \
               "op={op}, " \
               "unknown={unknown}, " \
               "data={data})".format(
                type=type(self).__name__,
                tag=self._tag,
                length=self._length,
                op=self._op,
                unknown=self._unknown,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._tag.value, "L")
        writer.write(self._length, "l")
        writer.write(self._op.value, "B")
        writer.write(self._unknown, "B")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        tag = reader.read("L")
        length = reader.read("l")
        op = reader.read("B")
        unknown = reader.read("B")
        data = reader.read_varray("B", "H")
        return cls(
            tag=tag,
            length=length,
            op=op,
            unknown=unknown,
            data=data)


class AbortAnimation(Packet):
    """ Clear the animation buffer. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8d)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class OutputAudio(Packet):
    """ One animation frame with audio. See docs/audio.md. """

    __slots__ = (
        "_samples",  # uint8[744]
    )

    _samples: Sequence[int]

    def __init__(self,
                 samples: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8e)
        # 744 samples at 22,320 Hz.
        self.samples = samples

    @property
    def samples(self) -> Sequence[int]:
        """ uint8[744]: 744 samples at 22,320 Hz. """
        return self._samples

    @samples.setter
    def samples(self, value: Sequence[int]) -> None:
        self._samples = validate_farray(
            "samples", value, 744, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            744

    def __repr__(self) -> str:
        return "{type}(" \
               "samples={samples})".format(
                type=type(self).__name__,
                samples=self._samples)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._samples, "B", 744)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        samples = reader.read_farray("B", 744)
        return cls(
            samples=samples)


class OutputSilence(Packet):
    """ One animation frame without audio. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x8f)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RecordHeading(Packet):
    """ Record the current heading for TurnToRecordedHeading. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x91)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class TurnToRecordedHeading(Packet):
    """ Turn to a heading relative to the recorded heading. """

    __slots__ = (
        "_offset_deg",  # int16
        "_speed_deg_per_sec",  # int16
        "_accel_deg_per_sec_2",  # int16
        "_decel_deg_per_sec_2",  # int16
        "_tolerance_deg",  # uint16
        "_num_half_revs",  # uint16
        "_use_shortest_dir",  # bool
    )

    _offset_deg: int
    _speed_deg_per_sec: int
    _accel_deg_per_sec_2: int
    _decel_deg_per_sec_2: int
    _tolerance_deg: int
    _num_half_revs: int
    _use_shortest_dir: bool

    def __init__(self,
                 offset_deg: int = 0,
                 speed_deg_per_sec: int = 0,
                 accel_deg_per_sec_2: int = 1000,
                 decel_deg_per_sec_2: int = 1000,
                 tolerance_deg: int = 2,
                 num_half_revs: int = 0,
                 use_shortest_dir: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x92)
        # Added to the recorded heading.
        self.offset_deg = offset_deg
        self.speed_deg_per_sec = speed_deg_per_sec
        self.accel_deg_per_sec_2 = accel_deg_per_sec_2
        self.decel_deg_per_sec_2 = decel_deg_per_sec_2
        self.tolerance_deg = tolerance_deg
        self.num_half_revs = num_half_revs
        self.use_shortest_dir = use_shortest_dir

    @property
    def offset_deg(self) -> int:
        """ int16: Added to the recorded heading. """
        return self._offset_deg

    @offset_deg.setter
    def offset_deg(self, value: int) -> None:
        self._offset_deg = validate_integer("offset_deg", value, -32768, 32767)

    @property
    def speed_deg_per_sec(self) -> int:
        """ int16 """
        return self._speed_deg_per_sec

    @speed_deg_per_sec.setter
    def speed_deg_per_sec(self, value: int) -> None:
        self._speed_deg_per_sec = validate_integer("speed_deg_per_sec", value, -32768, 32767)

    @property
    def accel_deg_per_sec_2(self) -> int:
        """ int16 """
        return self._accel_deg_per_sec_2

    @accel_deg_per_sec_2.setter
    def accel_deg_per_sec_2(self, value: int) -> None:
        self._accel_deg_per_sec_2 = validate_integer("accel_deg_per_sec_2", value, -32768, 32767)

    @property
    def decel_deg_per_sec_2(self) -> int:
        """ int16 """
        return self._decel_deg_per_sec_2

    @decel_deg_per_sec_2.setter
    def decel_deg_per_sec_2(self, value: int) -> None:
        self._decel_deg_per_sec_2 = validate_integer("decel_deg_per_sec_2", value, -32768, 32767)

    @property
    def tolerance_deg(self) -> int:
        """ uint16 """
        return self._tolerance_deg

    @tolerance_deg.setter
    def tolerance_deg(self, value: int) -> None:
        self._tolerance_deg = validate_integer("tolerance_deg", value, 0, 65535)

    @property
    def num_half_revs(self) -> int:
        """ uint16 """
        return self._num_half_revs

    @num_half_revs.setter
    def num_half_revs(self, value: int) -> None:
        self._num_half_revs = validate_integer("num_half_revs", value, 0, 65535)

    @property
    def use_shortest_dir(self) -> bool:
        """ bool """
        return self._use_shortest_dir

    @use_shortest_dir.setter
    def use_shortest_dir(self, value: bool) -> None:
        self._use_shortest_dir = validate_bool("use_shortest_dir", value)

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "offset_deg={offset_deg}, " \
               "speed_deg_per_sec={speed_deg_per_sec}, " \
               "accel_deg_per_sec_2={accel_deg_per_sec_2}, " \
               "decel_deg_per_sec_2={decel_deg_per_sec_2}, " \
               "tolerance_deg={tolerance_deg}, " \
               "num_half_revs={num_half_revs}, " \
               "use_shortest_dir={use_shortest_dir})".format(
                type=type(self).__name__,
                offset_deg=self._offset_deg,
                speed_deg_per_sec=self._speed_deg_per_sec,
                accel_deg_per_sec_2=self._accel_deg_per_sec_2,
                decel_deg_per_sec_2=self._decel_deg_per_sec_2,
                tolerance_deg=self._tolerance_deg,
                num_half_revs=self._num_half_revs,
                use_shortest_dir=self._use_shortest_dir)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._offset_deg, "h")
        writer.write(self._speed_deg_per_sec, "h")
        writer.write(self._accel_deg_per_sec_2, "h")
        writer.write(self._decel_deg_per_sec_2, "h")
        writer.write(self._tolerance_deg, "H")
        writer.write(self._num_half_revs, "H")
        writer.write(int(self._use_shortest_dir), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        offset_deg = reader.read("h")
        speed_deg_per_sec = reader.read("h")
        accel_deg_per_sec_2 = reader.read("h")
        decel_deg_per_sec_2 = reader.read("h")
        tolerance_deg = reader.read("H")
        num_half_revs = reader.read("H")
        use_shortest_dir = bool(reader.read("b"))
        return cls(
            offset_deg=offset_deg,
            speed_deg_per_sec=speed_deg_per_sec,
            accel_deg_per_sec_2=accel_deg_per_sec_2,
            decel_deg_per_sec_2=decel_deg_per_sec_2,
            tolerance_deg=tolerance_deg,
            num_half_revs=num_half_revs,
            use_shortest_dir=use_shortest_dir)


class AnimHead(Packet):
    """ Move the head to an angle over a duration, in an animation. """

    __slots__ = (
        "_duration_ms",  # uint16
        "_angle_deg",  # int8
    )

    _duration_ms: int
    _angle_deg: int

    def __init__(self,
                 duration_ms: int = 0,
                 angle_deg: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x93)
        # Time to reach the angle. Up to 65535 ms.
        self.duration_ms = duration_ms
        self.angle_deg = angle_deg

    @property
    def duration_ms(self) -> int:
        """ uint16: Time to reach the angle. Up to 65535 ms. """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 65535)

    @property
    def angle_deg(self) -> int:
        """ int8 """
        return self._angle_deg

    @angle_deg.setter
    def angle_deg(self, value: int) -> None:
        self._angle_deg = validate_integer("angle_deg", value, -128, 127)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "duration_ms={duration_ms}, " \
               "angle_deg={angle_deg})".format(
                type=type(self).__name__,
                duration_ms=self._duration_ms,
                angle_deg=self._angle_deg)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._duration_ms, "H")
        writer.write(self._angle_deg, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        duration_ms = reader.read("H")
        angle_deg = reader.read("b")
        return cls(
            duration_ms=duration_ms,
            angle_deg=angle_deg)


class AnimLift(Packet):
    """ Move the lift to a height over a duration, in an animation. """

    __slots__ = (
        "_duration_ms",  # uint16
        "_height_mm",  # uint8
    )

    _duration_ms: int
    _height_mm: int

    def __init__(self,
                 duration_ms: int = 0,
                 height_mm: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x94)
        # Time to reach the height. Up to 65535 ms.
        self.duration_ms = duration_ms
        self.height_mm = height_mm

    @property
    def duration_ms(self) -> int:
        """ uint16: Time to reach the height. Up to 65535 ms. """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 65535)

    @property
    def height_mm(self) -> int:
        """ uint8 """
        return self._height_mm

    @height_mm.setter
    def height_mm(self, value: int) -> None:
        self._height_mm = validate_integer("height_mm", value, 0, 255)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "duration_ms={duration_ms}, " \
               "height_mm={height_mm})".format(
                type=type(self).__name__,
                duration_ms=self._duration_ms,
                height_mm=self._height_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._duration_ms, "H")
        writer.write(self._height_mm, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        duration_ms = reader.read("H")
        height_mm = reader.read("B")
        return cls(
            duration_ms=duration_ms,
            height_mm=height_mm)


class AnimEvent(Packet):
    """ Command 0x95. """

    __slots__ = (
        "_event_id",  # AnimEventType
    )

    _event_id: AnimEventType

    def __init__(self,
                 event_id: AnimEventType | int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x95)
        # Echoed back by the robot in AnimationEvent when played.
        self.event_id = AnimEventType(event_id)

    @property
    def event_id(self) -> AnimEventType:
        """ AnimEventType: Echoed back by the robot in AnimationEvent when played. """
        return self._event_id

    @event_id.setter
    def event_id(self, value: AnimEventType) -> None:
        self._event_id = value
        validate_integer("event_id", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "event_id={event_id})".format(
                type=type(self).__name__,
                event_id=self._event_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._event_id.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        event_id = reader.read("B")
        return cls(
            event_id=event_id)


class DisplayImage(Packet):
    """ Show a 128x32 run-length encoded image on the display. """

    __slots__ = (
        "_image",  # uint8[uint16]
    )

    _image: Sequence[int]

    def __init__(self,
                 image: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x97)
        self.image = image

    @property
    def image(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._image

    @image.setter
    def image(self, value: Sequence[int]) -> None:
        self._image = validate_varray(
            "image", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            get_varray_size(self._image, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "image={image})".format(
                type=type(self).__name__,
                image=self._image)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_varray(self._image, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image = reader.read_varray("B", "H")
        return cls(
            image=image)


class AnimBackpackLights(Packet):
    """ Set the backpack lights, in an animation. """

    __slots__ = (
        "_colors",  # uint16[5]
    )

    _colors: Sequence[int]

    def __init__(self,
                 colors: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x98)
        # Left, front, middle, back, and right.
        self.colors = colors

    @property
    def colors(self) -> Sequence[int]:
        """ uint16[5]: Left, front, middle, back, and right. """
        return self._colors

    @colors.setter
    def colors(self, value: Sequence[int]) -> None:
        self._colors = validate_farray(
            "colors", value, 5, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    def __len__(self) -> int:
        return \
            10

    def __repr__(self) -> str:
        return "{type}(" \
               "colors={colors})".format(
                type=type(self).__name__,
                colors=self._colors)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._colors, "H", 5)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        colors = reader.read_farray("H", 5)
        return cls(
            colors=colors)


class AnimBody(Packet):
    """ Drive along an arc, or turn in place, in an animation. """

    __slots__ = (
        "_speed",  # int16
        "_radius_mm",  # int16
    )

    _speed: int
    _radius_mm: int

    def __init__(self,
                 speed: int = 0,
                 radius_mm: int = 32767) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x99)
        # Speed in mm/s, or degrees per second when turning in place.
        self.speed = speed
        # 0x7fff drives straight, 0 turns in place, any other value drives an arc.
        self.radius_mm = radius_mm

    @property
    def speed(self) -> int:
        """ int16: Speed in mm/s, or degrees per second when turning in place. """
        return self._speed

    @speed.setter
    def speed(self, value: int) -> None:
        self._speed = validate_integer("speed", value, -32768, 32767)

    @property
    def radius_mm(self) -> int:
        """ int16: 0x7fff drives straight, 0 turns in place, any other value drives an arc. """
        return self._radius_mm

    @radius_mm.setter
    def radius_mm(self, value: int) -> None:
        self._radius_mm = validate_integer("radius_mm", value, -32768, 32767)

    def __len__(self) -> int:
        return \
            2 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "speed={speed}, " \
               "radius_mm={radius_mm})".format(
                type=type(self).__name__,
                speed=self._speed,
                radius_mm=self._radius_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed, "h")
        writer.write(self._radius_mm, "h")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed = reader.read("h")
        radius_mm = reader.read("h")
        return cls(
            speed=speed,
            radius_mm=radius_mm)


class EndAnimation(Packet):
    """ End the active animation tracks and stop body motion. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9a)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class StartAnimation(Packet):
    """ Start an animation. The robot replies with AnimationStarted. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9b)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class InitAnimController(Packet):
    """ Initialize the animation controller. The robot then sends AnimationState events. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x9f)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class ShutdownRobot(Packet):
    """ Turn the robot off. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa9)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class WifiOff(Packet):
    """ Command 0xae. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xae)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class FirmwareUpdate(Packet):
    """ Firmware update chunk. """

    __slots__ = (
        "_chunk_id",  # uint16
        "_data",  # uint8[1024]
    )

    _chunk_id: int
    _data: Sequence[int]

    def __init__(self,
                 chunk_id: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xaf)
        self.chunk_id = chunk_id
        self.data = data

    @property
    def chunk_id(self) -> int:
        """ uint16 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 65535)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[1024] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_farray(
            "data", value, 1024, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            2 + \
            1024

    def __repr__(self) -> str:
        return "{type}(" \
               "chunk_id={chunk_id}, " \
               "data={data})".format(
                type=type(self).__name__,
                chunk_id=self._chunk_id,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._chunk_id, "H")
        writer.write_farray(self._data, "B", 1024)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        chunk_id = reader.read("H")
        data = reader.read_farray("B", 1024)
        return cls(
            chunk_id=chunk_id,
            data=data)


class DebugData(Packet):
    """ Robot log message. """

    __slots__ = (
        "_format_id",  # uint16
        "_unused",  # uint16
        "_name_id",  # uint16
        "_level",  # int8
        "_args",  # uint32[uint8]
    )

    _format_id: int
    _unused: int
    _name_id: int
    _level: int
    _args: Sequence[int]

    def __init__(self,
                 format_id: int = 0,
                 unused: int = 0,
                 name_id: int = 0,
                 level: int = 0,
                 args: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb0)
        # AnkiLogStringTables.json formatTable key.
        self.format_id = format_id
        # Always 0.
        self.unused = unused
        # AnkiLogStringTables.json nameTable key.
        self.name_id = name_id
        # Log level. Observed: -1, 1, 2, 3, 5.
        self.level = level
        self.args = args

    @property
    def format_id(self) -> int:
        """ uint16: AnkiLogStringTables.json formatTable key. """
        return self._format_id

    @format_id.setter
    def format_id(self, value: int) -> None:
        self._format_id = validate_integer("format_id", value, 0, 65535)

    @property
    def unused(self) -> int:
        """ uint16: Always 0. """
        return self._unused

    @unused.setter
    def unused(self, value: int) -> None:
        self._unused = validate_integer("unused", value, 0, 65535)

    @property
    def name_id(self) -> int:
        """ uint16: AnkiLogStringTables.json nameTable key. """
        return self._name_id

    @name_id.setter
    def name_id(self, value: int) -> None:
        self._name_id = validate_integer("name_id", value, 0, 65535)

    @property
    def level(self) -> int:
        """ int8: Log level. Observed: -1, 1, 2, 3, 5. """
        return self._level

    @level.setter
    def level(self, value: int) -> None:
        self._level = validate_integer("level", value, -128, 127)

    @property
    def args(self) -> Sequence[int]:
        """ uint32[uint8] """
        return self._args

    @args.setter
    def args(self, value: Sequence[int]) -> None:
        self._args = validate_varray(
            "args", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            2 + \
            1 + \
            get_varray_size(self._args, 'B', 'L')

    def __repr__(self) -> str:
        return "{type}(" \
               "format_id={format_id}, " \
               "unused={unused}, " \
               "name_id={name_id}, " \
               "level={level}, " \
               "args={args})".format(
                type=type(self).__name__,
                format_id=self._format_id,
                unused=self._unused,
                name_id=self._name_id,
                level=self._level,
                args=self._args)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._format_id, "H")
        writer.write(self._unused, "H")
        writer.write(self._name_id, "H")
        writer.write(self._level, "b")
        writer.write_varray(self._args, "L", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        format_id = reader.read("H")
        unused = reader.read("H")
        name_id = reader.read("H")
        level = reader.read("b")
        args = reader.read_varray("L", "B")
        return cls(
            format_id=format_id,
            unused=unused,
            name_id=name_id,
            level=level,
            args=args)


class ObjectMoved(Packet):
    """ An object started moving. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_active_accel_x",  # float
        "_active_accel_y",  # float
        "_active_accel_z",  # float
        "_axis_of_accel",  # UpAxis
    )

    _timestamp: int
    _object_id: int
    _active_accel_x: float
    _active_accel_y: float
    _active_accel_z: float
    _axis_of_accel: UpAxis

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 active_accel_x: float = 0.0,
                 active_accel_y: float = 0.0,
                 active_accel_z: float = 0.0,
                 axis_of_accel: UpAxis | int = 7) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb4)
        self.timestamp = timestamp
        self.object_id = object_id
        self.active_accel_x = active_accel_x
        self.active_accel_y = active_accel_y
        self.active_accel_z = active_accel_z
        self.axis_of_accel = UpAxis(axis_of_accel)

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def active_accel_x(self) -> float:
        """ float """
        return self._active_accel_x

    @active_accel_x.setter
    def active_accel_x(self, value: float) -> None:
        self._active_accel_x = validate_float("active_accel_x", value)

    @property
    def active_accel_y(self) -> float:
        """ float """
        return self._active_accel_y

    @active_accel_y.setter
    def active_accel_y(self, value: float) -> None:
        self._active_accel_y = validate_float("active_accel_y", value)

    @property
    def active_accel_z(self) -> float:
        """ float """
        return self._active_accel_z

    @active_accel_z.setter
    def active_accel_z(self, value: float) -> None:
        self._active_accel_z = validate_float("active_accel_z", value)

    @property
    def axis_of_accel(self) -> UpAxis:
        """ UpAxis """
        return self._axis_of_accel

    @axis_of_accel.setter
    def axis_of_accel(self, value: UpAxis) -> None:
        self._axis_of_accel = value
        validate_integer("axis_of_accel", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "active_accel_x={active_accel_x}, " \
               "active_accel_y={active_accel_y}, " \
               "active_accel_z={active_accel_z}, " \
               "axis_of_accel={axis_of_accel})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                active_accel_x=self._active_accel_x,
                active_accel_y=self._active_accel_y,
                active_accel_z=self._active_accel_z,
                axis_of_accel=self._axis_of_accel)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._active_accel_x, "f")
        writer.write(self._active_accel_y, "f")
        writer.write(self._active_accel_z, "f")
        writer.write(self._axis_of_accel.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        active_accel_x = reader.read("f")
        active_accel_y = reader.read("f")
        active_accel_z = reader.read("f")
        axis_of_accel = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            active_accel_x=active_accel_x,
            active_accel_y=active_accel_y,
            active_accel_z=active_accel_z,
            axis_of_accel=axis_of_accel)


class ObjectStoppedMoving(Packet):
    """ An object stopped moving. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
    )

    _timestamp: int
    _object_id: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb5)
        self.timestamp = timestamp
        self.object_id = object_id

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        return cls(
            timestamp=timestamp,
            object_id=object_id)


class ObjectTapped(Packet):
    """ An object was tapped. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_num_taps",  # uint8
        "_tap_time",  # uint8
        "_tap_neg",  # int8
        "_tap_pos",  # int8
    )

    _timestamp: int
    _object_id: int
    _num_taps: int
    _tap_time: int
    _tap_neg: int
    _tap_pos: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 num_taps: int = 0,
                 tap_time: int = 0,
                 tap_neg: int = 0,
                 tap_pos: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb6)
        self.timestamp = timestamp
        self.object_id = object_id
        self.num_taps = num_taps
        self.tap_time = tap_time
        self.tap_neg = tap_neg
        self.tap_pos = tap_pos

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def num_taps(self) -> int:
        """ uint8 """
        return self._num_taps

    @num_taps.setter
    def num_taps(self, value: int) -> None:
        self._num_taps = validate_integer("num_taps", value, 0, 255)

    @property
    def tap_time(self) -> int:
        """ uint8 """
        return self._tap_time

    @tap_time.setter
    def tap_time(self, value: int) -> None:
        self._tap_time = validate_integer("tap_time", value, 0, 255)

    @property
    def tap_neg(self) -> int:
        """ int8 """
        return self._tap_neg

    @tap_neg.setter
    def tap_neg(self, value: int) -> None:
        self._tap_neg = validate_integer("tap_neg", value, -128, 127)

    @property
    def tap_pos(self) -> int:
        """ int8 """
        return self._tap_pos

    @tap_pos.setter
    def tap_pos(self, value: int) -> None:
        self._tap_pos = validate_integer("tap_pos", value, -128, 127)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "num_taps={num_taps}, " \
               "tap_time={tap_time}, " \
               "tap_neg={tap_neg}, " \
               "tap_pos={tap_pos})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                num_taps=self._num_taps,
                tap_time=self._tap_time,
                tap_neg=self._tap_neg,
                tap_pos=self._tap_pos)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._num_taps, "B")
        writer.write(self._tap_time, "B")
        writer.write(self._tap_neg, "b")
        writer.write(self._tap_pos, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        num_taps = reader.read("B")
        tap_time = reader.read("B")
        tap_neg = reader.read("b")
        tap_pos = reader.read("b")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            num_taps=num_taps,
            tap_time=tap_time,
            tap_neg=tap_neg,
            tap_pos=tap_pos)


class PickAndPlaceResult(Packet):
    """ Command 0xb8. """

    __slots__ = (
        "_timestamp",  # uint32
        "_did_succeed",  # bool
        "_result",  # DockingResult
        "_block_status",  # uint8
    )

    _timestamp: int
    _did_succeed: bool
    _result: DockingResult
    _block_status: int

    def __init__(self,
                 timestamp: int = 0,
                 did_succeed: bool = False,
                 result: DockingResult | int = 0,
                 block_status: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb8)
        self.timestamp = timestamp
        self.did_succeed = did_succeed
        self.result = DockingResult(result)
        self.block_status = block_status

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def did_succeed(self) -> bool:
        """ bool """
        return self._did_succeed

    @did_succeed.setter
    def did_succeed(self, value: bool) -> None:
        self._did_succeed = validate_bool("did_succeed", value)

    @property
    def result(self) -> DockingResult:
        """ DockingResult """
        return self._result

    @result.setter
    def result(self, value: DockingResult) -> None:
        self._result = value
        validate_integer("result", value.value, -128, 127)

    @property
    def block_status(self) -> int:
        """ uint8 """
        return self._block_status

    @block_status.setter
    def block_status(self, value: int) -> None:
        self._block_status = validate_integer("block_status", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "did_succeed={did_succeed}, " \
               "result={result}, " \
               "block_status={block_status})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                did_succeed=self._did_succeed,
                result=self._result,
                block_status=self._block_status)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(int(self._did_succeed), "b")
        writer.write(self._result.value, "b")
        writer.write(self._block_status, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        did_succeed = bool(reader.read("b"))
        result = reader.read("b")
        block_status = reader.read("B")
        return cls(
            timestamp=timestamp,
            did_succeed=did_succeed,
            result=result,
            block_status=block_status)


class ObjectTapFiltered(Packet):
    """ Command 0xb9. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_time",  # uint8
        "_intensity",  # uint8
    )

    _timestamp: int
    _object_id: int
    _time: int
    _intensity: int

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 time: int = 0,
                 intensity: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb9)
        self.timestamp = timestamp
        self.object_id = object_id
        self.time = time
        self.intensity = intensity

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def time(self) -> int:
        """ uint8 """
        return self._time

    @time.setter
    def time(self, value: int) -> None:
        self._time = validate_integer("time", value, 0, 255)

    @property
    def intensity(self) -> int:
        """ uint8 """
        return self._intensity

    @intensity.setter
    def intensity(self, value: int) -> None:
        self._intensity = validate_integer("intensity", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "time={time}, " \
               "intensity={intensity})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                time=self._time,
                intensity=self._intensity)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._time, "B")
        writer.write(self._intensity, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        time = reader.read("B")
        intensity = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            time=time,
            intensity=intensity)


class AcknowledgeAction(Packet):
    """ Acknowledges a motion command with an action ID. """

    __slots__ = (
        "_action_id",  # uint8
    )

    _action_id: int

    def __init__(self,
                 action_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc4)
        self.action_id = action_id

    @property
    def action_id(self) -> int:
        """ uint8 """
        return self._action_id

    @action_id.setter
    def action_id(self, value: int) -> None:
        self._action_id = validate_integer("action_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "action_id={action_id})".format(
                type=type(self).__name__,
                action_id=self._action_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._action_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        action_id = reader.read("B")
        return cls(
            action_id=action_id)


class RobotDelocalized(Packet):
    """ The robot lost track of its position. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc2)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RobotPoked(Packet):
    """ The robot was poked. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc3)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class MovingLiftPostDock(Packet):
    """ Command 0xc5. """

    __slots__ = (
        "_value",  # uint8
    )

    _value: int

    def __init__(self,
                 value: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc5)
        self.value = value

    @property
    def value(self) -> int:
        """ uint8 """
        return self._value

    @value.setter
    def value(self, value: int) -> None:
        self._value = validate_integer("value", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "value={value})".format(
                type=type(self).__name__,
                value=self._value)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        value = reader.read("B")
        return cls(
            value=value)


class PathFollowingEvent(Packet):
    """ Path following started, was interrupted or completed. """

    __slots__ = (
        "_event_id",  # uint16
        "_event_type",  # PathEventType
    )

    _event_id: int
    _event_type: PathEventType

    def __init__(self,
                 event_id: int = 0,
                 event_type: PathEventType | int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc6)
        self.event_id = event_id
        self.event_type = PathEventType(event_type)

    @property
    def event_id(self) -> int:
        """ uint16 """
        return self._event_id

    @event_id.setter
    def event_id(self, value: int) -> None:
        self._event_id = validate_integer("event_id", value, 0, 65535)

    @property
    def event_type(self) -> PathEventType:
        """ PathEventType """
        return self._event_type

    @event_type.setter
    def event_type(self, value: PathEventType) -> None:
        self._event_type = value
        validate_integer("event_type", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "event_id={event_id}, " \
               "event_type={event_type})".format(
                type=type(self).__name__,
                event_id=self._event_id,
                event_type=self._event_type)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._event_id, "H")
        writer.write(self._event_type.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        event_id = reader.read("H")
        event_type = reader.read("B")
        return cls(
            event_id=event_id,
            event_type=event_type)


class HardwareInfo(Packet):
    """ Head hardware information, sent on connection. """

    __slots__ = (
        "_serial_number_head",  # uint32
        "_hw_version",  # uint16
    )

    _serial_number_head: int
    _hw_version: int

    def __init__(self,
                 serial_number_head: int = 0,
                 hw_version: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc9)
        # Head serial number.
        self.serial_number_head = serial_number_head
        self.hw_version = hw_version

    @property
    def serial_number_head(self) -> int:
        """ uint32: Head serial number. """
        return self._serial_number_head

    @serial_number_head.setter
    def serial_number_head(self, value: int) -> None:
        self._serial_number_head = validate_integer("serial_number_head", value, 0, 4294967295)

    @property
    def hw_version(self) -> int:
        """ uint16 """
        return self._hw_version

    @hw_version.setter
    def hw_version(self, value: int) -> None:
        self._hw_version = validate_integer("hw_version", value, 0, 65535)

    def __len__(self) -> int:
        return \
            4 + \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "serial_number_head={serial_number_head}, " \
               "hw_version={hw_version})".format(
                type=type(self).__name__,
                serial_number_head=self._serial_number_head,
                hw_version=self._hw_version)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._serial_number_head, "L")
        writer.write(self._hw_version, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        serial_number_head = reader.read("L")
        hw_version = reader.read("H")
        return cls(
            serial_number_head=serial_number_head,
            hw_version=hw_version)


class AnimationStarted(Packet):
    """ An animation started. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xca)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class AnimationEnded(Packet):
    """ An animation ended. """

    __slots__ = (
        "_anim_id",  # uint8
    )

    _anim_id: int

    def __init__(self,
                 anim_id: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xcb)
        self.anim_id = anim_id

    @property
    def anim_id(self) -> int:
        """ uint8 """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "anim_id={anim_id})".format(
                type=type(self).__name__,
                anim_id=self._anim_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._anim_id, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        anim_id = reader.read("B")
        return cls(
            anim_id=anim_id)


class NvStorageOpResult(Packet):
    """ Result of an NvStorageOp. """

    __slots__ = (
        "_tag",  # NvEntryTag
        "_length",  # int32
        "_op",  # NvOperation
        "_result",  # NvResult
        "_data",  # uint8[uint16]
    )

    _tag: NvEntryTag
    _length: int
    _op: NvOperation
    _result: NvResult
    _data: Sequence[int]

    def __init__(self,
                 tag: NvEntryTag | int = 4294967295,
                 length: int = 0,
                 op: NvOperation | int = 0,
                 result: NvResult | int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xcd)
        self.tag = NvEntryTag(tag)
        self.length = length
        self.op = NvOperation(op)
        self.result = NvResult(result)
        self.data = data

    @property
    def tag(self) -> NvEntryTag:
        """ NvEntryTag """
        return self._tag

    @tag.setter
    def tag(self, value: NvEntryTag) -> None:
        self._tag = value
        validate_integer("tag", value.value, 0, 4294967295)

    @property
    def length(self) -> int:
        """ int32 """
        return self._length

    @length.setter
    def length(self, value: int) -> None:
        self._length = validate_integer("length", value, -2147483648, 2147483647)

    @property
    def op(self) -> NvOperation:
        """ NvOperation """
        return self._op

    @op.setter
    def op(self, value: NvOperation) -> None:
        self._op = value
        validate_integer("op", value.value, 0, 255)

    @property
    def result(self) -> NvResult:
        """ NvResult """
        return self._result

    @result.setter
    def result(self, value: NvResult) -> None:
        self._result = value
        validate_integer("result", value.value, -128, 127)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            1 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "tag={tag}, " \
               "length={length}, " \
               "op={op}, " \
               "result={result}, " \
               "data={data})".format(
                type=type(self).__name__,
                tag=self._tag,
                length=self._length,
                op=self._op,
                result=self._result,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._tag.value, "L")
        writer.write(self._length, "l")
        writer.write(self._op.value, "B")
        writer.write(self._result.value, "b")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        tag = reader.read("L")
        length = reader.read("l")
        op = reader.read("B")
        result = reader.read("b")
        data = reader.read_varray("B", "H")
        return cls(
            tag=tag,
            length=length,
            op=op,
            result=result,
            data=data)


class ObjectPowerLevel(Packet):
    """ Object battery level. """

    __slots__ = (
        "_object_id",  # uint32
        "_missed_packets",  # uint32
        "_battery_level",  # uint8
    )

    _object_id: int
    _missed_packets: int
    _battery_level: int

    def __init__(self,
                 object_id: int = 0,
                 missed_packets: int = 0,
                 battery_level: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xce)
        self.object_id = object_id
        self.missed_packets = missed_packets
        self.battery_level = battery_level

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def missed_packets(self) -> int:
        """ uint32 """
        return self._missed_packets

    @missed_packets.setter
    def missed_packets(self, value: int) -> None:
        self._missed_packets = validate_integer("missed_packets", value, 0, 4294967295)

    @property
    def battery_level(self) -> int:
        """ uint8 """
        return self._battery_level

    @battery_level.setter
    def battery_level(self, value: int) -> None:
        self._battery_level = validate_integer("battery_level", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "missed_packets={missed_packets}, " \
               "battery_level={battery_level})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                missed_packets=self._missed_packets,
                battery_level=self._battery_level)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._missed_packets, "L")
        writer.write(self._battery_level, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        missed_packets = reader.read("L")
        battery_level = reader.read("B")
        return cls(
            object_id=object_id,
            missed_packets=missed_packets,
            battery_level=battery_level)


class ObjectConnectionState(Packet):
    """ An object connected or disconnected. """

    __slots__ = (
        "_object_id",  # uint32
        "_factory_id",  # uint32
        "_object_type",  # ObjectType
        "_connected",  # bool
    )

    _object_id: int
    _factory_id: int
    _object_type: ObjectType
    _connected: bool

    def __init__(self,
                 object_id: int = 0,
                 factory_id: int = 0,
                 object_type: ObjectType | int = -1,
                 connected: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd0)
        self.object_id = object_id
        self.factory_id = factory_id
        self.object_type = ObjectType(object_type)
        self.connected = connected

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def factory_id(self) -> int:
        """ uint32 """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_type(self) -> ObjectType:
        """ ObjectType """
        return self._object_type

    @object_type.setter
    def object_type(self, value: ObjectType) -> None:
        self._object_type = value
        validate_integer("object_type", value.value, -2147483648, 2147483647)

    @property
    def connected(self) -> bool:
        """ bool """
        return self._connected

    @connected.setter
    def connected(self, value: bool) -> None:
        self._connected = validate_bool("connected", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "factory_id={factory_id}, " \
               "object_type={object_type}, " \
               "connected={connected})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                factory_id=self._factory_id,
                object_type=self._object_type,
                connected=self._connected)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._factory_id, "L")
        writer.write(self._object_type.value, "l")
        writer.write(int(self._connected), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        factory_id = reader.read("L")
        object_type = reader.read("l")
        connected = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            factory_id=factory_id,
            object_type=object_type,
            connected=connected)


class MotorCalibration(Packet):
    """ Motor calibration started or finished. """

    __slots__ = (
        "_motor_id",  # MotorID
        "_calib_started",  # bool
        "_auto_started",  # bool
    )

    _motor_id: MotorID
    _calib_started: bool
    _auto_started: bool

    def __init__(self,
                 motor_id: MotorID | int = 0,
                 calib_started: bool = False,
                 auto_started: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd1)
        self.motor_id = MotorID(motor_id)
        self.calib_started = calib_started
        self.auto_started = auto_started

    @property
    def motor_id(self) -> MotorID:
        """ MotorID """
        return self._motor_id

    @motor_id.setter
    def motor_id(self, value: MotorID) -> None:
        self._motor_id = value
        validate_integer("motor_id", value.value, 0, 255)

    @property
    def calib_started(self) -> bool:
        """ bool """
        return self._calib_started

    @calib_started.setter
    def calib_started(self, value: bool) -> None:
        self._calib_started = validate_bool("calib_started", value)

    @property
    def auto_started(self) -> bool:
        """ bool """
        return self._auto_started

    @auto_started.setter
    def auto_started(self, value: bool) -> None:
        self._auto_started = validate_bool("auto_started", value)

    def __len__(self) -> int:
        return \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "motor_id={motor_id}, " \
               "calib_started={calib_started}, " \
               "auto_started={auto_started})".format(
                type=type(self).__name__,
                motor_id=self._motor_id,
                calib_started=self._calib_started,
                auto_started=self._auto_started)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._motor_id.value, "B")
        writer.write(int(self._calib_started), "b")
        writer.write(int(self._auto_started), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        motor_id = reader.read("B")
        calib_started = bool(reader.read("b"))
        auto_started = bool(reader.read("b"))
        return cls(
            motor_id=motor_id,
            calib_started=calib_started,
            auto_started=auto_started)


class DockingStatus(Packet):
    """ Command 0xd3. """

    __slots__ = (
        "_timestamp",  # uint32
        "_status",  # uint8
    )

    _timestamp: int
    _status: int

    def __init__(self,
                 timestamp: int = 0,
                 status: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd3)
        self.timestamp = timestamp
        self.status = status

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def status(self) -> int:
        """ uint8 """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "status={status})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                status=self._status)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._status, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        status = reader.read("B")
        return cls(
            timestamp=timestamp,
            status=status)


class AnimationEvent(Packet):
    """ Command 0xd5. """

    __slots__ = (
        "_timestamp",  # uint32
        "_anim_id",  # uint8
        "_event_id",  # AnimEventType
    )

    _timestamp: int
    _anim_id: int
    _event_id: AnimEventType

    def __init__(self,
                 timestamp: int = 0,
                 anim_id: int = 0,
                 event_id: AnimEventType | int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd5)
        # Robot time in ms when the event was played.
        self.timestamp = timestamp
        # Tag of the animation, as sent with StartAnimation.
        self.anim_id = anim_id
        self.event_id = AnimEventType(event_id)

    @property
    def timestamp(self) -> int:
        """ uint32: Robot time in ms when the event was played. """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def anim_id(self) -> int:
        """ uint8: Tag of the animation, as sent with StartAnimation. """
        return self._anim_id

    @anim_id.setter
    def anim_id(self, value: int) -> None:
        self._anim_id = validate_integer("anim_id", value, 0, 255)

    @property
    def event_id(self) -> AnimEventType:
        """ AnimEventType """
        return self._event_id

    @event_id.setter
    def event_id(self, value: AnimEventType) -> None:
        self._event_id = value
        validate_integer("event_id", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "anim_id={anim_id}, " \
               "event_id={event_id})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                anim_id=self._anim_id,
                event_id=self._event_id)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._anim_id, "B")
        writer.write(self._event_id.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        anim_id = reader.read("B")
        event_id = reader.read("B")
        return cls(
            timestamp=timestamp,
            anim_id=anim_id,
            event_id=event_id)


class ObjectUpAxisChanged(Packet):
    """ An object was turned to another side. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_axis",  # UpAxis
    )

    _timestamp: int
    _object_id: int
    _axis: UpAxis

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 axis: UpAxis | int = 7) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd7)
        self.timestamp = timestamp
        self.object_id = object_id
        self.axis = UpAxis(axis)

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def axis(self) -> UpAxis:
        """ UpAxis """
        return self._axis

    @axis.setter
    def axis(self, value: UpAxis) -> None:
        self._axis = value
        validate_integer("axis", value.value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "axis={axis})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                axis=self._axis)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._axis.value, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        axis = reader.read("B")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            axis=axis)


class LiftLoad(Packet):
    """ Command 0xda. """

    __slots__ = (
        "_has_load",  # bool
    )

    _has_load: bool

    def __init__(self,
                 has_load: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xda)
        self.has_load = has_load

    @property
    def has_load(self) -> bool:
        """ bool """
        return self._has_load

    @has_load.setter
    def has_load(self, value: bool) -> None:
        self._has_load = validate_bool("has_load", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "has_load={has_load})".format(
                type=type(self).__name__,
                has_load=self._has_load)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._has_load), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        has_load = bool(reader.read("b"))
        return cls(
            has_load=has_load)


class ButtonPressed(Packet):
    """ The backpack button was pressed or released. Newer models only. """

    __slots__ = (
        "_pressed",  # bool
    )

    _pressed: bool

    def __init__(self,
                 pressed: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xdb)
        self.pressed = pressed

    @property
    def pressed(self) -> bool:
        """ bool """
        return self._pressed

    @pressed.setter
    def pressed(self, value: bool) -> None:
        self._pressed = validate_bool("pressed", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "pressed={pressed})".format(
                type=type(self).__name__,
                pressed=self._pressed)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._pressed), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        pressed = bool(reader.read("b"))
        return cls(
            pressed=pressed)


class FallingStarted(Packet):
    """ The robot started falling. """

    __slots__ = (
        "_unknown",  # uint32
    )

    _unknown: int

    def __init__(self,
                 unknown: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xdd)
        self.unknown = unknown

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown})".format(
                type=type(self).__name__,
                unknown=self._unknown)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("L")
        return cls(
            unknown=unknown)


class FallingStopped(Packet):
    """ The robot stopped falling. """

    __slots__ = (
        "_unknown",  # uint32
        "_duration_ms",  # uint32
        "_impact_intensity",  # float
    )

    _unknown: int
    _duration_ms: int
    _impact_intensity: float

    def __init__(self,
                 unknown: int = 0,
                 duration_ms: int = 0,
                 impact_intensity: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xde)
        self.unknown = unknown
        self.duration_ms = duration_ms
        self.impact_intensity = impact_intensity

    @property
    def unknown(self) -> int:
        """ uint32 """
        return self._unknown

    @unknown.setter
    def unknown(self, value: int) -> None:
        self._unknown = validate_integer("unknown", value, 0, 4294967295)

    @property
    def duration_ms(self) -> int:
        """ uint32 """
        return self._duration_ms

    @duration_ms.setter
    def duration_ms(self, value: int) -> None:
        self._duration_ms = validate_integer("duration_ms", value, 0, 4294967295)

    @property
    def impact_intensity(self) -> float:
        """ float """
        return self._impact_intensity

    @impact_intensity.setter
    def impact_intensity(self, value: float) -> None:
        self._impact_intensity = validate_float("impact_intensity", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown={unknown}, " \
               "duration_ms={duration_ms}, " \
               "impact_intensity={impact_intensity})".format(
                type=type(self).__name__,
                unknown=self._unknown,
                duration_ms=self._duration_ms,
                impact_intensity=self._impact_intensity)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown, "L")
        writer.write(self._duration_ms, "L")
        writer.write(self._impact_intensity, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown = reader.read("L")
        duration_ms = reader.read("L")
        impact_intensity = reader.read("f")
        return cls(
            unknown=unknown,
            duration_ms=duration_ms,
            impact_intensity=impact_intensity)


class BodyInfo(Packet):
    """ Body hardware information, sent after Enable. """

    __slots__ = (
        "_serial_number",  # uint32
        "_body_hw_version",  # uint32
        "_body_color",  # BodyColor
    )

    _serial_number: int
    _body_hw_version: int
    _body_color: BodyColor

    def __init__(self,
                 serial_number: int = 0,
                 body_hw_version: int = 0,
                 body_color: BodyColor | int = -1) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xed)
        self.serial_number = serial_number
        # Production units report 5. Development units report 7.
        self.body_hw_version = body_hw_version
        self.body_color = BodyColor(body_color)

    @property
    def serial_number(self) -> int:
        """ uint32 """
        return self._serial_number

    @serial_number.setter
    def serial_number(self, value: int) -> None:
        self._serial_number = validate_integer("serial_number", value, 0, 4294967295)

    @property
    def body_hw_version(self) -> int:
        """ uint32: Production units report 5. Development units report 7. """
        return self._body_hw_version

    @body_hw_version.setter
    def body_hw_version(self, value: int) -> None:
        self._body_hw_version = validate_integer("body_hw_version", value, 0, 4294967295)

    @property
    def body_color(self) -> BodyColor:
        """ BodyColor """
        return self._body_color

    @body_color.setter
    def body_color(self, value: BodyColor) -> None:
        self._body_color = value
        validate_integer("body_color", value.value, -2147483648, 2147483647)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "serial_number={serial_number}, " \
               "body_hw_version={body_hw_version}, " \
               "body_color={body_color})".format(
                type=type(self).__name__,
                serial_number=self._serial_number,
                body_hw_version=self._body_hw_version,
                body_color=self._body_color)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._serial_number, "L")
        writer.write(self._body_hw_version, "L")
        writer.write(self._body_color.value, "l")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        serial_number = reader.read("L")
        body_hw_version = reader.read("L")
        body_color = reader.read("l")
        return cls(
            serial_number=serial_number,
            body_hw_version=body_hw_version,
            body_color=body_color)


class FirmwareSignature(Packet):
    """ Firmware version, sent on connection. """

    __slots__ = (
        "_robot_id",  # uint16
        "_signature",  # str
    )

    _robot_id: int
    _signature: str

    def __init__(self,
                 robot_id: int = 0,
                 signature: str = '') -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xee)
        # Last 2 bytes of head s/n?
        self.robot_id = robot_id
        self.signature = signature

    @property
    def robot_id(self) -> int:
        """ uint16: Last 2 bytes of head s/n? """
        return self._robot_id

    @robot_id.setter
    def robot_id(self, value: int) -> None:
        self._robot_id = validate_integer("robot_id", value, 0, 65535)

    @property
    def signature(self) -> str:
        """ str """
        return self._signature

    @signature.setter
    def signature(self, value: str) -> None:
        self._signature = validate_string("signature", value, 65535)

    def __len__(self) -> int:
        return \
            2 + \
            get_string_size(self._signature, 'H')

    def __repr__(self) -> str:
        return "{type}(" \
               "robot_id={robot_id}, " \
               "signature={signature})".format(
                type=type(self).__name__,
                robot_id=self._robot_id,
                signature=self._signature)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._robot_id, "H")
        writer.write_string(self._signature, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        robot_id = reader.read("H")
        signature = reader.read_string("H")
        return cls(
            robot_id=robot_id,
            signature=signature)


class FirmwareUpdateResult(Packet):
    """ Firmware update progress. """

    __slots__ = (
        "_byte_count",  # uint32
        "_chunk_id",  # uint16
        "_status",  # uint8
    )

    _byte_count: int
    _chunk_id: int
    _status: int

    def __init__(self,
                 byte_count: int = 0,
                 chunk_id: int = 0,
                 status: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xef)
        self.byte_count = byte_count
        self.chunk_id = chunk_id
        # 0=OK; 0x0a=complete?
        self.status = status

    @property
    def byte_count(self) -> int:
        """ uint32 """
        return self._byte_count

    @byte_count.setter
    def byte_count(self, value: int) -> None:
        self._byte_count = validate_integer("byte_count", value, 0, 4294967295)

    @property
    def chunk_id(self) -> int:
        """ uint16 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 65535)

    @property
    def status(self) -> int:
        """ uint8: 0=OK; 0x0a=complete? """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "byte_count={byte_count}, " \
               "chunk_id={chunk_id}, " \
               "status={status})".format(
                type=type(self).__name__,
                byte_count=self._byte_count,
                chunk_id=self._chunk_id,
                status=self._status)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._byte_count, "L")
        writer.write(self._chunk_id, "H")
        writer.write(self._status, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        byte_count = reader.read("L")
        chunk_id = reader.read("H")
        status = reader.read("B")
        return cls(
            byte_count=byte_count,
            chunk_id=chunk_id,
            status=status)


class RobotState(Packet):
    """ Robot state. """

    __slots__ = (
        "_timestamp",  # uint32
        "_pose_frame_id",  # uint32
        "_pose_origin_id",  # uint32
        "_pose_x",  # float
        "_pose_y",  # float
        "_pose_z",  # float
        "_pose_angle_rad",  # float
        "_pose_pitch_rad",  # float
        "_lwheel_speed_mmps",  # float
        "_rwheel_speed_mmps",  # float
        "_head_angle_rad",  # float
        "_lift_angle_rad",  # float
        "_accel_x",  # float
        "_accel_y",  # float
        "_accel_z",  # float
        "_gyro_x",  # float
        "_gyro_y",  # float
        "_gyro_z",  # float
        "_battery_voltage",  # float
        "_status",  # uint32
        "_cliff_data_raw",  # uint16[4]
        "_backpack_touch_sensor_raw",  # uint16
        "_curr_path_segment",  # uint8
    )

    _timestamp: int
    _pose_frame_id: int
    _pose_origin_id: int
    _pose_x: float
    _pose_y: float
    _pose_z: float
    _pose_angle_rad: float
    _pose_pitch_rad: float
    _lwheel_speed_mmps: float
    _rwheel_speed_mmps: float
    _head_angle_rad: float
    _lift_angle_rad: float
    _accel_x: float
    _accel_y: float
    _accel_z: float
    _gyro_x: float
    _gyro_y: float
    _gyro_z: float
    _battery_voltage: float
    _status: int
    _cliff_data_raw: Sequence[int]
    _backpack_touch_sensor_raw: int
    _curr_path_segment: int

    def __init__(self,
                 timestamp: int = 0,
                 pose_frame_id: int = 0,
                 pose_origin_id: int = 0,
                 pose_x: float = 0.0,
                 pose_y: float = 0.0,
                 pose_z: float = 0.0,
                 pose_angle_rad: float = 0.0,
                 pose_pitch_rad: float = 0.0,
                 lwheel_speed_mmps: float = 0.0,
                 rwheel_speed_mmps: float = 0.0,
                 head_angle_rad: float = 0.0,
                 lift_angle_rad: float = 0.0,
                 accel_x: float = 0.0,
                 accel_y: float = 0.0,
                 accel_z: float = 0.0,
                 gyro_x: float = 0.0,
                 gyro_y: float = 0.0,
                 gyro_z: float = 0.0,
                 battery_voltage: float = 0.0,
                 status: int = 0,
                 cliff_data_raw: Sequence[int] = (),
                 backpack_touch_sensor_raw: int = 0,
                 curr_path_segment: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf0)
        self.timestamp = timestamp
        self.pose_frame_id = pose_frame_id
        self.pose_origin_id = pose_origin_id
        self.pose_x = pose_x
        self.pose_y = pose_y
        self.pose_z = pose_z
        self.pose_angle_rad = pose_angle_rad
        self.pose_pitch_rad = pose_pitch_rad
        self.lwheel_speed_mmps = lwheel_speed_mmps
        self.rwheel_speed_mmps = rwheel_speed_mmps
        self.head_angle_rad = head_angle_rad
        # Lift arm angle in radians.
        self.lift_angle_rad = lift_angle_rad
        self.accel_x = accel_x
        self.accel_y = accel_y
        self.accel_z = accel_z
        self.gyro_x = gyro_x
        self.gyro_y = gyro_y
        self.gyro_z = gyro_z
        # Battery voltage in volts.
        self.battery_voltage = battery_voltage
        # Status flags. See robot.RobotStatusFlag.
        self.status = status
        # Raw cliff sensor readings.
        self.cliff_data_raw = cliff_data_raw
        # Raw backpack touch sensor reading.
        self.backpack_touch_sensor_raw = backpack_touch_sensor_raw
        self.curr_path_segment = curr_path_segment

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def pose_frame_id(self) -> int:
        """ uint32 """
        return self._pose_frame_id

    @pose_frame_id.setter
    def pose_frame_id(self, value: int) -> None:
        self._pose_frame_id = validate_integer("pose_frame_id", value, 0, 4294967295)

    @property
    def pose_origin_id(self) -> int:
        """ uint32 """
        return self._pose_origin_id

    @pose_origin_id.setter
    def pose_origin_id(self, value: int) -> None:
        self._pose_origin_id = validate_integer("pose_origin_id", value, 0, 4294967295)

    @property
    def pose_x(self) -> float:
        """ float """
        return self._pose_x

    @pose_x.setter
    def pose_x(self, value: float) -> None:
        self._pose_x = validate_float("pose_x", value)

    @property
    def pose_y(self) -> float:
        """ float """
        return self._pose_y

    @pose_y.setter
    def pose_y(self, value: float) -> None:
        self._pose_y = validate_float("pose_y", value)

    @property
    def pose_z(self) -> float:
        """ float """
        return self._pose_z

    @pose_z.setter
    def pose_z(self, value: float) -> None:
        self._pose_z = validate_float("pose_z", value)

    @property
    def pose_angle_rad(self) -> float:
        """ float """
        return self._pose_angle_rad

    @pose_angle_rad.setter
    def pose_angle_rad(self, value: float) -> None:
        self._pose_angle_rad = validate_float("pose_angle_rad", value)

    @property
    def pose_pitch_rad(self) -> float:
        """ float """
        return self._pose_pitch_rad

    @pose_pitch_rad.setter
    def pose_pitch_rad(self, value: float) -> None:
        self._pose_pitch_rad = validate_float("pose_pitch_rad", value)

    @property
    def lwheel_speed_mmps(self) -> float:
        """ float """
        return self._lwheel_speed_mmps

    @lwheel_speed_mmps.setter
    def lwheel_speed_mmps(self, value: float) -> None:
        self._lwheel_speed_mmps = validate_float("lwheel_speed_mmps", value)

    @property
    def rwheel_speed_mmps(self) -> float:
        """ float """
        return self._rwheel_speed_mmps

    @rwheel_speed_mmps.setter
    def rwheel_speed_mmps(self, value: float) -> None:
        self._rwheel_speed_mmps = validate_float("rwheel_speed_mmps", value)

    @property
    def head_angle_rad(self) -> float:
        """ float """
        return self._head_angle_rad

    @head_angle_rad.setter
    def head_angle_rad(self, value: float) -> None:
        self._head_angle_rad = validate_float("head_angle_rad", value)

    @property
    def lift_angle_rad(self) -> float:
        """ float: Lift arm angle in radians. """
        return self._lift_angle_rad

    @lift_angle_rad.setter
    def lift_angle_rad(self, value: float) -> None:
        self._lift_angle_rad = validate_float("lift_angle_rad", value)

    @property
    def accel_x(self) -> float:
        """ float """
        return self._accel_x

    @accel_x.setter
    def accel_x(self, value: float) -> None:
        self._accel_x = validate_float("accel_x", value)

    @property
    def accel_y(self) -> float:
        """ float """
        return self._accel_y

    @accel_y.setter
    def accel_y(self, value: float) -> None:
        self._accel_y = validate_float("accel_y", value)

    @property
    def accel_z(self) -> float:
        """ float """
        return self._accel_z

    @accel_z.setter
    def accel_z(self, value: float) -> None:
        self._accel_z = validate_float("accel_z", value)

    @property
    def gyro_x(self) -> float:
        """ float """
        return self._gyro_x

    @gyro_x.setter
    def gyro_x(self, value: float) -> None:
        self._gyro_x = validate_float("gyro_x", value)

    @property
    def gyro_y(self) -> float:
        """ float """
        return self._gyro_y

    @gyro_y.setter
    def gyro_y(self, value: float) -> None:
        self._gyro_y = validate_float("gyro_y", value)

    @property
    def gyro_z(self) -> float:
        """ float """
        return self._gyro_z

    @gyro_z.setter
    def gyro_z(self, value: float) -> None:
        self._gyro_z = validate_float("gyro_z", value)

    @property
    def battery_voltage(self) -> float:
        """ float: Battery voltage in volts. """
        return self._battery_voltage

    @battery_voltage.setter
    def battery_voltage(self, value: float) -> None:
        self._battery_voltage = validate_float("battery_voltage", value)

    @property
    def status(self) -> int:
        """ uint32: Status flags. See robot.RobotStatusFlag. """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 4294967295)

    @property
    def cliff_data_raw(self) -> Sequence[int]:
        """ uint16[4]: Raw cliff sensor readings. """
        return self._cliff_data_raw

    @cliff_data_raw.setter
    def cliff_data_raw(self, value: Sequence[int]) -> None:
        self._cliff_data_raw = validate_farray(
            "cliff_data_raw", value, 4, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    @property
    def backpack_touch_sensor_raw(self) -> int:
        """ uint16: Raw backpack touch sensor reading. """
        return self._backpack_touch_sensor_raw

    @backpack_touch_sensor_raw.setter
    def backpack_touch_sensor_raw(self, value: int) -> None:
        self._backpack_touch_sensor_raw = validate_integer("backpack_touch_sensor_raw", value, 0, 65535)

    @property
    def curr_path_segment(self) -> int:
        """ uint8 """
        return self._curr_path_segment

    @curr_path_segment.setter
    def curr_path_segment(self, value: int) -> None:
        self._curr_path_segment = validate_integer("curr_path_segment", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            8 + \
            2 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "pose_frame_id={pose_frame_id}, " \
               "pose_origin_id={pose_origin_id}, " \
               "pose_x={pose_x}, " \
               "pose_y={pose_y}, " \
               "pose_z={pose_z}, " \
               "pose_angle_rad={pose_angle_rad}, " \
               "pose_pitch_rad={pose_pitch_rad}, " \
               "lwheel_speed_mmps={lwheel_speed_mmps}, " \
               "rwheel_speed_mmps={rwheel_speed_mmps}, " \
               "head_angle_rad={head_angle_rad}, " \
               "lift_angle_rad={lift_angle_rad}, " \
               "accel_x={accel_x}, " \
               "accel_y={accel_y}, " \
               "accel_z={accel_z}, " \
               "gyro_x={gyro_x}, " \
               "gyro_y={gyro_y}, " \
               "gyro_z={gyro_z}, " \
               "battery_voltage={battery_voltage}, " \
               "status={status}, " \
               "cliff_data_raw={cliff_data_raw}, " \
               "backpack_touch_sensor_raw={backpack_touch_sensor_raw}, " \
               "curr_path_segment={curr_path_segment})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                pose_frame_id=self._pose_frame_id,
                pose_origin_id=self._pose_origin_id,
                pose_x=self._pose_x,
                pose_y=self._pose_y,
                pose_z=self._pose_z,
                pose_angle_rad=self._pose_angle_rad,
                pose_pitch_rad=self._pose_pitch_rad,
                lwheel_speed_mmps=self._lwheel_speed_mmps,
                rwheel_speed_mmps=self._rwheel_speed_mmps,
                head_angle_rad=self._head_angle_rad,
                lift_angle_rad=self._lift_angle_rad,
                accel_x=self._accel_x,
                accel_y=self._accel_y,
                accel_z=self._accel_z,
                gyro_x=self._gyro_x,
                gyro_y=self._gyro_y,
                gyro_z=self._gyro_z,
                battery_voltage=self._battery_voltage,
                status=self._status,
                cliff_data_raw=self._cliff_data_raw,
                backpack_touch_sensor_raw=self._backpack_touch_sensor_raw,
                curr_path_segment=self._curr_path_segment)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._pose_frame_id, "L")
        writer.write(self._pose_origin_id, "L")
        writer.write(self._pose_x, "f")
        writer.write(self._pose_y, "f")
        writer.write(self._pose_z, "f")
        writer.write(self._pose_angle_rad, "f")
        writer.write(self._pose_pitch_rad, "f")
        writer.write(self._lwheel_speed_mmps, "f")
        writer.write(self._rwheel_speed_mmps, "f")
        writer.write(self._head_angle_rad, "f")
        writer.write(self._lift_angle_rad, "f")
        writer.write(self._accel_x, "f")
        writer.write(self._accel_y, "f")
        writer.write(self._accel_z, "f")
        writer.write(self._gyro_x, "f")
        writer.write(self._gyro_y, "f")
        writer.write(self._gyro_z, "f")
        writer.write(self._battery_voltage, "f")
        writer.write(self._status, "L")
        writer.write_farray(self._cliff_data_raw, "H", 4)
        writer.write(self._backpack_touch_sensor_raw, "H")
        writer.write(self._curr_path_segment, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        pose_frame_id = reader.read("L")
        pose_origin_id = reader.read("L")
        pose_x = reader.read("f")
        pose_y = reader.read("f")
        pose_z = reader.read("f")
        pose_angle_rad = reader.read("f")
        pose_pitch_rad = reader.read("f")
        lwheel_speed_mmps = reader.read("f")
        rwheel_speed_mmps = reader.read("f")
        head_angle_rad = reader.read("f")
        lift_angle_rad = reader.read("f")
        accel_x = reader.read("f")
        accel_y = reader.read("f")
        accel_z = reader.read("f")
        gyro_x = reader.read("f")
        gyro_y = reader.read("f")
        gyro_z = reader.read("f")
        battery_voltage = reader.read("f")
        status = reader.read("L")
        cliff_data_raw = reader.read_farray("H", 4)
        backpack_touch_sensor_raw = reader.read("H")
        curr_path_segment = reader.read("B")
        return cls(
            timestamp=timestamp,
            pose_frame_id=pose_frame_id,
            pose_origin_id=pose_origin_id,
            pose_x=pose_x,
            pose_y=pose_y,
            pose_z=pose_z,
            pose_angle_rad=pose_angle_rad,
            pose_pitch_rad=pose_pitch_rad,
            lwheel_speed_mmps=lwheel_speed_mmps,
            rwheel_speed_mmps=rwheel_speed_mmps,
            head_angle_rad=head_angle_rad,
            lift_angle_rad=lift_angle_rad,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z,
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z,
            battery_voltage=battery_voltage,
            status=status,
            cliff_data_raw=cliff_data_raw,
            backpack_touch_sensor_raw=backpack_touch_sensor_raw,
            curr_path_segment=curr_path_segment)


class AnimationState(Packet):
    """ Animation playback state. """

    __slots__ = (
        "_timestamp",  # uint32
        "_num_anim_bytes_played",  # int32
        "_num_audio_frames_played",  # int32
        "_enabled_anim_tracks",  # uint8
        "_tag",  # uint8
        "_client_drop_count",  # uint8
    )

    _timestamp: int
    _num_anim_bytes_played: int
    _num_audio_frames_played: int
    _enabled_anim_tracks: int
    _tag: int
    _client_drop_count: int

    def __init__(self,
                 timestamp: int = 0,
                 num_anim_bytes_played: int = 0,
                 num_audio_frames_played: int = 0,
                 enabled_anim_tracks: int = 0,
                 tag: int = 0,
                 client_drop_count: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf1)
        self.timestamp = timestamp
        self.num_anim_bytes_played = num_anim_bytes_played
        self.num_audio_frames_played = num_audio_frames_played
        self.enabled_anim_tracks = enabled_anim_tracks
        self.tag = tag
        # Not present in v2214 and older.
        self.client_drop_count = client_drop_count

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def num_anim_bytes_played(self) -> int:
        """ int32 """
        return self._num_anim_bytes_played

    @num_anim_bytes_played.setter
    def num_anim_bytes_played(self, value: int) -> None:
        self._num_anim_bytes_played = validate_integer("num_anim_bytes_played", value, -2147483648, 2147483647)

    @property
    def num_audio_frames_played(self) -> int:
        """ int32 """
        return self._num_audio_frames_played

    @num_audio_frames_played.setter
    def num_audio_frames_played(self, value: int) -> None:
        self._num_audio_frames_played = validate_integer("num_audio_frames_played", value, -2147483648, 2147483647)

    @property
    def enabled_anim_tracks(self) -> int:
        """ uint8 """
        return self._enabled_anim_tracks

    @enabled_anim_tracks.setter
    def enabled_anim_tracks(self, value: int) -> None:
        self._enabled_anim_tracks = validate_integer("enabled_anim_tracks", value, 0, 255)

    @property
    def tag(self) -> int:
        """ uint8 """
        return self._tag

    @tag.setter
    def tag(self, value: int) -> None:
        self._tag = validate_integer("tag", value, 0, 255)

    @property
    def client_drop_count(self) -> int:
        """ uint8: Not present in v2214 and older. """
        return self._client_drop_count

    @client_drop_count.setter
    def client_drop_count(self, value: int) -> None:
        self._client_drop_count = validate_integer("client_drop_count", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "num_anim_bytes_played={num_anim_bytes_played}, " \
               "num_audio_frames_played={num_audio_frames_played}, " \
               "enabled_anim_tracks={enabled_anim_tracks}, " \
               "tag={tag}, " \
               "client_drop_count={client_drop_count})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                num_anim_bytes_played=self._num_anim_bytes_played,
                num_audio_frames_played=self._num_audio_frames_played,
                enabled_anim_tracks=self._enabled_anim_tracks,
                tag=self._tag,
                client_drop_count=self._client_drop_count)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._num_anim_bytes_played, "l")
        writer.write(self._num_audio_frames_played, "l")
        writer.write(self._enabled_anim_tracks, "B")
        writer.write(self._tag, "B")
        writer.write(self._client_drop_count, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        num_anim_bytes_played = reader.read("l")
        num_audio_frames_played = reader.read("l")
        enabled_anim_tracks = reader.read("B")
        tag = reader.read("B")
        client_drop_count = reader.read("B")
        return cls(
            timestamp=timestamp,
            num_anim_bytes_played=num_anim_bytes_played,
            num_audio_frames_played=num_audio_frames_played,
            enabled_anim_tracks=enabled_anim_tracks,
            tag=tag,
            client_drop_count=client_drop_count)


class ImageChunk(Packet):
    """ Part of a camera image. """

    __slots__ = (
        "_frame_timestamp",  # uint32
        "_image_id",  # uint32
        "_chunk_debug",  # uint32
        "_image_encoding",  # ImageEncoding
        "_image_resolution",  # ImageResolution
        "_image_chunk_count",  # uint8
        "_chunk_id",  # uint8
        "_status",  # uint16
        "_data",  # uint8[uint16]
    )

    _frame_timestamp: int
    _image_id: int
    _chunk_debug: int
    _image_encoding: ImageEncoding
    _image_resolution: ImageResolution
    _image_chunk_count: int
    _chunk_id: int
    _status: int
    _data: Sequence[int]

    def __init__(self,
                 frame_timestamp: int = 0,
                 image_id: int = 0,
                 chunk_debug: int = 0,
                 image_encoding: ImageEncoding | int = 0,
                 image_resolution: ImageResolution | int = 0,
                 image_chunk_count: int = 0,
                 chunk_id: int = 0,
                 status: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf2)
        self.frame_timestamp = frame_timestamp
        self.image_id = image_id
        self.chunk_debug = chunk_debug
        self.image_encoding = ImageEncoding(image_encoding)
        self.image_resolution = ImageResolution(image_resolution)
        self.image_chunk_count = image_chunk_count
        self.chunk_id = chunk_id
        self.status = status
        self.data = data

    @property
    def frame_timestamp(self) -> int:
        """ uint32 """
        return self._frame_timestamp

    @frame_timestamp.setter
    def frame_timestamp(self, value: int) -> None:
        self._frame_timestamp = validate_integer("frame_timestamp", value, 0, 4294967295)

    @property
    def image_id(self) -> int:
        """ uint32 """
        return self._image_id

    @image_id.setter
    def image_id(self, value: int) -> None:
        self._image_id = validate_integer("image_id", value, 0, 4294967295)

    @property
    def chunk_debug(self) -> int:
        """ uint32 """
        return self._chunk_debug

    @chunk_debug.setter
    def chunk_debug(self, value: int) -> None:
        self._chunk_debug = validate_integer("chunk_debug", value, 0, 4294967295)

    @property
    def image_encoding(self) -> ImageEncoding:
        """ ImageEncoding """
        return self._image_encoding

    @image_encoding.setter
    def image_encoding(self, value: ImageEncoding) -> None:
        self._image_encoding = value
        validate_integer("image_encoding", value.value, -128, 127)

    @property
    def image_resolution(self) -> ImageResolution:
        """ ImageResolution """
        return self._image_resolution

    @image_resolution.setter
    def image_resolution(self, value: ImageResolution) -> None:
        self._image_resolution = value
        validate_integer("image_resolution", value.value, -128, 127)

    @property
    def image_chunk_count(self) -> int:
        """ uint8 """
        return self._image_chunk_count

    @image_chunk_count.setter
    def image_chunk_count(self, value: int) -> None:
        self._image_chunk_count = validate_integer("image_chunk_count", value, 0, 255)

    @property
    def chunk_id(self) -> int:
        """ uint8 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 255)

    @property
    def status(self) -> int:
        """ uint16 """
        return self._status

    @status.setter
    def status(self, value: int) -> None:
        self._status = validate_integer("status", value, 0, 65535)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint16] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 65535, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1 + \
            2 + \
            get_varray_size(self._data, 'H', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "frame_timestamp={frame_timestamp}, " \
               "image_id={image_id}, " \
               "chunk_debug={chunk_debug}, " \
               "image_encoding={image_encoding}, " \
               "image_resolution={image_resolution}, " \
               "image_chunk_count={image_chunk_count}, " \
               "chunk_id={chunk_id}, " \
               "status={status}, " \
               "data={data})".format(
                type=type(self).__name__,
                frame_timestamp=self._frame_timestamp,
                image_id=self._image_id,
                chunk_debug=self._chunk_debug,
                image_encoding=self._image_encoding,
                image_resolution=self._image_resolution,
                image_chunk_count=self._image_chunk_count,
                chunk_id=self._chunk_id,
                status=self._status,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._frame_timestamp, "L")
        writer.write(self._image_id, "L")
        writer.write(self._chunk_debug, "L")
        writer.write(self._image_encoding.value, "b")
        writer.write(self._image_resolution.value, "b")
        writer.write(self._image_chunk_count, "B")
        writer.write(self._chunk_id, "B")
        writer.write(self._status, "H")
        writer.write_varray(self._data, "B", "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        frame_timestamp = reader.read("L")
        image_id = reader.read("L")
        chunk_debug = reader.read("L")
        image_encoding = reader.read("b")
        image_resolution = reader.read("b")
        image_chunk_count = reader.read("B")
        chunk_id = reader.read("B")
        status = reader.read("H")
        data = reader.read_varray("B", "H")
        return cls(
            frame_timestamp=frame_timestamp,
            image_id=image_id,
            chunk_debug=chunk_debug,
            image_encoding=image_encoding,
            image_resolution=image_resolution,
            image_chunk_count=image_chunk_count,
            chunk_id=chunk_id,
            status=status,
            data=data)


class ObjectAvailable(Packet):
    """ An object that is not connected announced itself. See SetAccessoryDiscovery. """

    __slots__ = (
        "_factory_id",  # uint32
        "_object_type",  # ObjectType
        "_rssi",  # int8
    )

    _factory_id: int
    _object_type: ObjectType
    _rssi: int

    def __init__(self,
                 factory_id: int = 0,
                 object_type: ObjectType | int = -1,
                 rssi: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf3)
        self.factory_id = factory_id
        self.object_type = ObjectType(object_type)
        # Received signal strength.
        self.rssi = rssi

    @property
    def factory_id(self) -> int:
        """ uint32 """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_type(self) -> ObjectType:
        """ ObjectType """
        return self._object_type

    @object_type.setter
    def object_type(self, value: ObjectType) -> None:
        self._object_type = value
        validate_integer("object_type", value.value, -2147483648, 2147483647)

    @property
    def rssi(self) -> int:
        """ int8: Received signal strength. """
        return self._rssi

    @rssi.setter
    def rssi(self, value: int) -> None:
        self._rssi = validate_integer("rssi", value, -128, 127)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "factory_id={factory_id}, " \
               "object_type={object_type}, " \
               "rssi={rssi})".format(
                type=type(self).__name__,
                factory_id=self._factory_id,
                object_type=self._object_type,
                rssi=self._rssi)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._factory_id, "L")
        writer.write(self._object_type.value, "l")
        writer.write(self._rssi, "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        factory_id = reader.read("L")
        object_type = reader.read("l")
        rssi = reader.read("b")
        return cls(
            factory_id=factory_id,
            object_type=object_type,
            rssi=rssi)


class ImageImuData(Packet):
    """ Event 0xf4. """

    __slots__ = (
        "_image_id",  # uint32
        "_rate_x",  # float
        "_rate_y",  # float
        "_rate_z",  # float
        "_line_2_number",  # uint8
    )

    _image_id: int
    _rate_x: float
    _rate_y: float
    _rate_z: float
    _line_2_number: int

    def __init__(self,
                 image_id: int = 0,
                 rate_x: float = 0.0,
                 rate_y: float = 0.0,
                 rate_z: float = 0.0,
                 line_2_number: int = 0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf4)
        self.image_id = image_id
        self.rate_x = rate_x
        self.rate_y = rate_y
        self.rate_z = rate_z
        self.line_2_number = line_2_number

    @property
    def image_id(self) -> int:
        """ uint32 """
        return self._image_id

    @image_id.setter
    def image_id(self, value: int) -> None:
        self._image_id = validate_integer("image_id", value, 0, 4294967295)

    @property
    def rate_x(self) -> float:
        """ float """
        return self._rate_x

    @rate_x.setter
    def rate_x(self, value: float) -> None:
        self._rate_x = validate_float("rate_x", value)

    @property
    def rate_y(self) -> float:
        """ float """
        return self._rate_y

    @rate_y.setter
    def rate_y(self, value: float) -> None:
        self._rate_y = validate_float("rate_y", value)

    @property
    def rate_z(self) -> float:
        """ float """
        return self._rate_z

    @rate_z.setter
    def rate_z(self, value: float) -> None:
        self._rate_z = validate_float("rate_z", value)

    @property
    def line_2_number(self) -> int:
        """ uint8 """
        return self._line_2_number

    @line_2_number.setter
    def line_2_number(self, value: int) -> None:
        self._line_2_number = validate_integer("line_2_number", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "image_id={image_id}, " \
               "rate_x={rate_x}, " \
               "rate_y={rate_y}, " \
               "rate_z={rate_z}, " \
               "line_2_number={line_2_number})".format(
                type=type(self).__name__,
                image_id=self._image_id,
                rate_x=self._rate_x,
                rate_y=self._rate_y,
                rate_z=self._rate_z,
                line_2_number=self._line_2_number)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._image_id, "L")
        writer.write(self._rate_x, "f")
        writer.write(self._rate_y, "f")
        writer.write(self._rate_z, "f")
        writer.write(self._line_2_number, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        image_id = reader.read("L")
        rate_x = reader.read("f")
        rate_y = reader.read("f")
        rate_z = reader.read("f")
        line_2_number = reader.read("B")
        return cls(
            image_id=image_id,
            rate_x=rate_x,
            rate_y=rate_y,
            rate_z=rate_z,
            line_2_number=line_2_number)


class ObjectAccel(Packet):
    """ Object accelerometer reading. See StreamObjectAccel. """

    __slots__ = (
        "_timestamp",  # uint32
        "_object_id",  # uint32
        "_accel_x",  # float
        "_accel_y",  # float
        "_accel_z",  # float
    )

    _timestamp: int
    _object_id: int
    _accel_x: float
    _accel_y: float
    _accel_z: float

    def __init__(self,
                 timestamp: int = 0,
                 object_id: int = 0,
                 accel_x: float = 0.0,
                 accel_y: float = 0.0,
                 accel_z: float = 0.0) -> None:
        super().__init__(PacketType.EVENT, packet_id=0xf5)
        self.timestamp = timestamp
        self.object_id = object_id
        self.accel_x = accel_x
        self.accel_y = accel_y
        self.accel_z = accel_z

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def accel_x(self) -> float:
        """ float """
        return self._accel_x

    @accel_x.setter
    def accel_x(self, value: float) -> None:
        self._accel_x = validate_float("accel_x", value)

    @property
    def accel_y(self) -> float:
        """ float """
        return self._accel_y

    @accel_y.setter
    def accel_y(self, value: float) -> None:
        self._accel_y = validate_float("accel_y", value)

    @property
    def accel_z(self) -> float:
        """ float """
        return self._accel_z

    @accel_z.setter
    def accel_z(self, value: float) -> None:
        self._accel_z = validate_float("accel_z", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "object_id={object_id}, " \
               "accel_x={accel_x}, " \
               "accel_y={accel_y}, " \
               "accel_z={accel_z})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                object_id=self._object_id,
                accel_x=self._accel_x,
                accel_y=self._accel_y,
                accel_z=self._accel_z)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._object_id, "L")
        writer.write(self._accel_x, "f")
        writer.write(self._accel_y, "f")
        writer.write(self._accel_z, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        object_id = reader.read("L")
        accel_x = reader.read("f")
        accel_y = reader.read("f")
        accel_z = reader.read("f")
        return cls(
            timestamp=timestamp,
            object_id=object_id,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z)


class AdjustTimestamp(Packet):
    """ Command 0x01. """

    __slots__ = (
        "_timestamp",  # uint32
    )

    _timestamp: int

    def __init__(self,
                 timestamp: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x01)
        self.timestamp = timestamp

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp})".format(
                type=type(self).__name__,
                timestamp=self._timestamp)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        return cls(
            timestamp=timestamp)


class BackpackSetLayer(Packet):
    """ Command 0x02. """

    __slots__ = (
        "_layer",  # uint8
    )

    _layer: int

    def __init__(self,
                 layer: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x02)
        self.layer = layer

    @property
    def layer(self) -> int:
        """ uint8 """
        return self._layer

    @layer.setter
    def layer(self, value: int) -> None:
        self._layer = validate_integer("layer", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "layer={layer})".format(
                type=type(self).__name__,
                layer=self._layer)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._layer, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        layer = reader.read("B")
        return cls(
            layer=layer)


class KillBodyCode(Packet):
    """ Command 0x06. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x06)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class SetBodyRadioMode(Packet):
    """ Command 0x07. """

    __slots__ = (
        "_radio_mode",  # uint8
        "_wifi_channel",  # uint8
    )

    _radio_mode: int
    _wifi_channel: int

    def __init__(self,
                 radio_mode: int = 0,
                 wifi_channel: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x07)
        self.radio_mode = radio_mode
        self.wifi_channel = wifi_channel

    @property
    def radio_mode(self) -> int:
        """ uint8 """
        return self._radio_mode

    @radio_mode.setter
    def radio_mode(self, value: int) -> None:
        self._radio_mode = validate_integer("radio_mode", value, 0, 255)

    @property
    def wifi_channel(self) -> int:
        """ uint8 """
        return self._wifi_channel

    @wifi_channel.setter
    def wifi_channel(self, value: int) -> None:
        self._wifi_channel = validate_integer("wifi_channel", value, 0, 255)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "radio_mode={radio_mode}, " \
               "wifi_channel={wifi_channel})".format(
                type=type(self).__name__,
                radio_mode=self._radio_mode,
                wifi_channel=self._wifi_channel)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._radio_mode, "B")
        writer.write(self._wifi_channel, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        radio_mode = reader.read("B")
        wifi_channel = reader.read("B")
        return cls(
            radio_mode=radio_mode,
            wifi_channel=wifi_channel)


class ReadBodyStorage(Packet):
    """ Command 0x0e. """

    __slots__ = (
        "_unknown0",  # uint8
        "_unknown1",  # uint8
    )

    _unknown0: int
    _unknown1: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0e)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def unknown1(self) -> int:
        """ uint8 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, 0, 255)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write(self._unknown1, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        unknown1 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class SendDTMCommand(Packet):
    """ Command 0x12. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # int32
        "_unknown3",  # int32
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x12)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> int:
        """ int32 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -2147483648, 2147483647)

    @property
    def unknown3(self) -> int:
        """ int32 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, -2147483648, 2147483647)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(self._unknown2, "l")
        writer.write(self._unknown3, "l")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = reader.read("l")
        unknown3 = reader.read("l")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3)


class GetBodySerialNumber(Packet):
    """ Command 0x24. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x24)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class HeadAngleUpdate(Packet):
    """ Command 0x38. """

    __slots__ = (
        "_angle_rad",  # float
    )

    _angle_rad: float

    def __init__(self,
                 angle_rad: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x38)
        self.angle_rad = angle_rad

    @property
    def angle_rad(self) -> float:
        """ float """
        return self._angle_rad

    @angle_rad.setter
    def angle_rad(self, value: float) -> None:
        self._angle_rad = validate_float("angle_rad", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "angle_rad={angle_rad})".format(
                type=type(self).__name__,
                angle_rad=self._angle_rad)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._angle_rad, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        angle_rad = reader.read("f")
        return cls(
            angle_rad=angle_rad)


class TurnInPlaceAtAngularSpeed(Packet):
    """ Command 0x3a. """

    __slots__ = (
        "_speed_rad_per_sec",  # float
        "_accel_rad_per_sec2",  # float
    )

    _speed_rad_per_sec: float
    _accel_rad_per_sec2: float

    def __init__(self,
                 speed_rad_per_sec: float = 0.0,
                 accel_rad_per_sec2: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x3a)
        self.speed_rad_per_sec = speed_rad_per_sec
        self.accel_rad_per_sec2 = accel_rad_per_sec2

    @property
    def speed_rad_per_sec(self) -> float:
        """ float """
        return self._speed_rad_per_sec

    @speed_rad_per_sec.setter
    def speed_rad_per_sec(self, value: float) -> None:
        self._speed_rad_per_sec = validate_float("speed_rad_per_sec", value)

    @property
    def accel_rad_per_sec2(self) -> float:
        """ float """
        return self._accel_rad_per_sec2

    @accel_rad_per_sec2.setter
    def accel_rad_per_sec2(self, value: float) -> None:
        self._accel_rad_per_sec2 = validate_float("accel_rad_per_sec2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "speed_rad_per_sec={speed_rad_per_sec}, " \
               "accel_rad_per_sec2={accel_rad_per_sec2})".format(
                type=type(self).__name__,
                speed_rad_per_sec=self._speed_rad_per_sec,
                accel_rad_per_sec2=self._accel_rad_per_sec2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._speed_rad_per_sec, "f")
        writer.write(self._accel_rad_per_sec2, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        speed_rad_per_sec = reader.read("f")
        accel_rad_per_sec2 = reader.read("f")
        return cls(
            speed_rad_per_sec=speed_rad_per_sec,
            accel_rad_per_sec2=accel_rad_per_sec2)


class PlaceObjectOnGround(Packet):
    """ Command 0x44. """

    __slots__ = (
        "_unknown0",  # float
        "_unknown1",  # float
        "_unknown2",  # float
        "_unknown3",  # float
        "_unknown4",  # float
        "_unknown5",  # float
        "_unknown6",  # bool
    )

    _unknown0: float
    _unknown1: float
    _unknown2: float
    _unknown3: float
    _unknown4: float
    _unknown5: float
    _unknown6: bool

    def __init__(self,
                 unknown0: float = 0.0,
                 unknown1: float = 0.0,
                 unknown2: float = 0.0,
                 unknown3: float = 0.0,
                 unknown4: float = 0.0,
                 unknown5: float = 0.0,
                 unknown6: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x44)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4
        self.unknown5 = unknown5
        self.unknown6 = unknown6

    @property
    def unknown0(self) -> float:
        """ float """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: float) -> None:
        self._unknown0 = validate_float("unknown0", value)

    @property
    def unknown1(self) -> float:
        """ float """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: float) -> None:
        self._unknown1 = validate_float("unknown1", value)

    @property
    def unknown2(self) -> float:
        """ float """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: float) -> None:
        self._unknown2 = validate_float("unknown2", value)

    @property
    def unknown3(self) -> float:
        """ float """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: float) -> None:
        self._unknown3 = validate_float("unknown3", value)

    @property
    def unknown4(self) -> float:
        """ float """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: float) -> None:
        self._unknown4 = validate_float("unknown4", value)

    @property
    def unknown5(self) -> float:
        """ float """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: float) -> None:
        self._unknown5 = validate_float("unknown5", value)

    @property
    def unknown6(self) -> bool:
        """ bool """
        return self._unknown6

    @unknown6.setter
    def unknown6(self, value: bool) -> None:
        self._unknown6 = validate_bool("unknown6", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4}, " \
               "unknown5={unknown5}, " \
               "unknown6={unknown6})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4,
                unknown5=self._unknown5,
                unknown6=self._unknown6)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "f")
        writer.write(self._unknown1, "f")
        writer.write(self._unknown2, "f")
        writer.write(self._unknown3, "f")
        writer.write(self._unknown4, "f")
        writer.write(self._unknown5, "f")
        writer.write(int(self._unknown6), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("f")
        unknown1 = reader.read("f")
        unknown2 = reader.read("f")
        unknown3 = reader.read("f")
        unknown4 = reader.read("f")
        unknown5 = reader.read("f")
        unknown6 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4,
            unknown5=unknown5,
            unknown6=unknown6)


class StartControllerTestMode(Packet):
    """ Command 0x46. """

    __slots__ = (
        "_p1",  # int32
        "_p2",  # int32
        "_p3",  # int32
        "_mode",  # uint8
    )

    _p1: int
    _p2: int
    _p3: int
    _mode: int

    def __init__(self,
                 p1: int = 0,
                 p2: int = 0,
                 p3: int = 0,
                 mode: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x46)
        self.p1 = p1
        self.p2 = p2
        self.p3 = p3
        self.mode = mode

    @property
    def p1(self) -> int:
        """ int32 """
        return self._p1

    @p1.setter
    def p1(self, value: int) -> None:
        self._p1 = validate_integer("p1", value, -2147483648, 2147483647)

    @property
    def p2(self) -> int:
        """ int32 """
        return self._p2

    @p2.setter
    def p2(self, value: int) -> None:
        self._p2 = validate_integer("p2", value, -2147483648, 2147483647)

    @property
    def p3(self) -> int:
        """ int32 """
        return self._p3

    @p3.setter
    def p3(self, value: int) -> None:
        self._p3 = validate_integer("p3", value, -2147483648, 2147483647)

    @property
    def mode(self) -> int:
        """ uint8 """
        return self._mode

    @mode.setter
    def mode(self, value: int) -> None:
        self._mode = validate_integer("mode", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "p1={p1}, " \
               "p2={p2}, " \
               "p3={p3}, " \
               "mode={mode})".format(
                type=type(self).__name__,
                p1=self._p1,
                p2=self._p2,
                p3=self._p3,
                mode=self._mode)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._p1, "l")
        writer.write(self._p2, "l")
        writer.write(self._p3, "l")
        writer.write(self._mode, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        p1 = reader.read("l")
        p2 = reader.read("l")
        p3 = reader.read("l")
        mode = reader.read("B")
        return cls(
            p1=p1,
            p2=p2,
            p3=p3,
            mode=mode)


class ControllerGains(Packet):
    """ Command 0x47. """

    __slots__ = (
        "_kp",  # float
        "_ki",  # float
        "_kd",  # float
        "_max_integral_error",  # float
        "_controller",  # uint8
    )

    _kp: float
    _ki: float
    _kd: float
    _max_integral_error: float
    _controller: int

    def __init__(self,
                 kp: float = 0.0,
                 ki: float = 0.0,
                 kd: float = 0.0,
                 max_integral_error: float = 0.0,
                 controller: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x47)
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.max_integral_error = max_integral_error
        self.controller = controller

    @property
    def kp(self) -> float:
        """ float """
        return self._kp

    @kp.setter
    def kp(self, value: float) -> None:
        self._kp = validate_float("kp", value)

    @property
    def ki(self) -> float:
        """ float """
        return self._ki

    @ki.setter
    def ki(self, value: float) -> None:
        self._ki = validate_float("ki", value)

    @property
    def kd(self) -> float:
        """ float """
        return self._kd

    @kd.setter
    def kd(self, value: float) -> None:
        self._kd = validate_float("kd", value)

    @property
    def max_integral_error(self) -> float:
        """ float """
        return self._max_integral_error

    @max_integral_error.setter
    def max_integral_error(self, value: float) -> None:
        self._max_integral_error = validate_float("max_integral_error", value)

    @property
    def controller(self) -> int:
        """ uint8 """
        return self._controller

    @controller.setter
    def controller(self, value: int) -> None:
        self._controller = validate_integer("controller", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "kp={kp}, " \
               "ki={ki}, " \
               "kd={kd}, " \
               "max_integral_error={max_integral_error}, " \
               "controller={controller})".format(
                type=type(self).__name__,
                kp=self._kp,
                ki=self._ki,
                kd=self._kd,
                max_integral_error=self._max_integral_error,
                controller=self._controller)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._kp, "f")
        writer.write(self._ki, "f")
        writer.write(self._kd, "f")
        writer.write(self._max_integral_error, "f")
        writer.write(self._controller, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        kp = reader.read("f")
        ki = reader.read("f")
        kd = reader.read("f")
        max_integral_error = reader.read("f")
        controller = reader.read("B")
        return cls(
            kp=kp,
            ki=ki,
            kd=kd,
            max_integral_error=max_integral_error,
            controller=controller)


class IMURequest(Packet):
    """ Command 0x4a. """

    __slots__ = (
        "_length_ms",  # uint32
    )

    _length_ms: int

    def __init__(self,
                 length_ms: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4a)
        # Duration of the stream of IMURawDataChunk, in milliseconds.
        self.length_ms = length_ms

    @property
    def length_ms(self) -> int:
        """ uint32: Duration of the stream of IMURawDataChunk, in milliseconds. """
        return self._length_ms

    @length_ms.setter
    def length_ms(self, value: int) -> None:
        self._length_ms = validate_integer("length_ms", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "length_ms={length_ms})".format(
                type=type(self).__name__,
                length_ms=self._length_ms)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._length_ms, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        length_ms = reader.read("L")
        return cls(
            length_ms=length_ms)


class ObjectBeingCarried(Packet):
    """ Command 0x4e. """

    __slots__ = (
        "_object_id",  # uint32
        "_carried",  # bool
    )

    _object_id: int
    _carried: bool

    def __init__(self,
                 object_id: int = 0,
                 carried: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x4e)
        self.object_id = object_id
        self.carried = carried

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def carried(self) -> bool:
        """ bool """
        return self._carried

    @carried.setter
    def carried(self, value: bool) -> None:
        self._carried = validate_bool("carried", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "carried={carried})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                carried=self._carried)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(int(self._carried), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        carried = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            carried=carried)


class EnableMotorPower(Packet):
    """ Command 0x50. """

    __slots__ = (
        "_motor_id",  # MotorID
        "_enable",  # bool
    )

    _motor_id: MotorID
    _enable: bool

    def __init__(self,
                 motor_id: MotorID | int = 0,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x50)
        self.motor_id = MotorID(motor_id)
        self.enable = enable

    @property
    def motor_id(self) -> MotorID:
        """ MotorID """
        return self._motor_id

    @motor_id.setter
    def motor_id(self, value: MotorID) -> None:
        self._motor_id = value
        validate_integer("motor_id", value.value, 0, 255)

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "motor_id={motor_id}, " \
               "enable={enable})".format(
                type=type(self).__name__,
                motor_id=self._motor_id,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._motor_id.value, "B")
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        motor_id = reader.read("B")
        enable = bool(reader.read("b"))
        return cls(
            motor_id=motor_id,
            enable=enable)


class SetMotionModelParams(Packet):
    """ Command 0x51. """

    __slots__ = (
        "_slip_factor",  # float
    )

    _slip_factor: float

    def __init__(self,
                 slip_factor: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x51)
        self.slip_factor = slip_factor

    @property
    def slip_factor(self) -> float:
        """ float """
        return self._slip_factor

    @slip_factor.setter
    def slip_factor(self, value: float) -> None:
        self._slip_factor = validate_float("slip_factor", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "slip_factor={slip_factor})".format(
                type=type(self).__name__,
                slip_factor=self._slip_factor)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._slip_factor, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        slip_factor = reader.read("f")
        return cls(
            slip_factor=slip_factor)


class EnterSleepMode(Packet):
    """ Command 0x52. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x52)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class PowerState(Packet):
    """ Command 0x53. """

    __slots__ = (
        "_v_bat_fixed",  # int32
        "_v_ext_fixed",  # int32
        "_unused",  # int32
        "_battery_level",  # uint8
        "_on_charger",  # bool
        "_is_charging",  # bool
        "_operating_mode",  # uint8
        "_charger_oos",  # bool
    )

    _v_bat_fixed: int
    _v_ext_fixed: int
    _unused: int
    _battery_level: int
    _on_charger: bool
    _is_charging: bool
    _operating_mode: int
    _charger_oos: bool

    def __init__(self,
                 v_bat_fixed: int = 0,
                 v_ext_fixed: int = 0,
                 unused: int = 0,
                 battery_level: int = 0,
                 on_charger: bool = False,
                 is_charging: bool = False,
                 operating_mode: int = 0,
                 charger_oos: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x53)
        self.v_bat_fixed = v_bat_fixed
        self.v_ext_fixed = v_ext_fixed
        self.unused = unused
        self.battery_level = battery_level
        self.on_charger = on_charger
        self.is_charging = is_charging
        self.operating_mode = operating_mode
        self.charger_oos = charger_oos

    @property
    def v_bat_fixed(self) -> int:
        """ int32 """
        return self._v_bat_fixed

    @v_bat_fixed.setter
    def v_bat_fixed(self, value: int) -> None:
        self._v_bat_fixed = validate_integer("v_bat_fixed", value, -2147483648, 2147483647)

    @property
    def v_ext_fixed(self) -> int:
        """ int32 """
        return self._v_ext_fixed

    @v_ext_fixed.setter
    def v_ext_fixed(self, value: int) -> None:
        self._v_ext_fixed = validate_integer("v_ext_fixed", value, -2147483648, 2147483647)

    @property
    def unused(self) -> int:
        """ int32 """
        return self._unused

    @unused.setter
    def unused(self, value: int) -> None:
        self._unused = validate_integer("unused", value, -2147483648, 2147483647)

    @property
    def battery_level(self) -> int:
        """ uint8 """
        return self._battery_level

    @battery_level.setter
    def battery_level(self, value: int) -> None:
        self._battery_level = validate_integer("battery_level", value, 0, 255)

    @property
    def on_charger(self) -> bool:
        """ bool """
        return self._on_charger

    @on_charger.setter
    def on_charger(self, value: bool) -> None:
        self._on_charger = validate_bool("on_charger", value)

    @property
    def is_charging(self) -> bool:
        """ bool """
        return self._is_charging

    @is_charging.setter
    def is_charging(self, value: bool) -> None:
        self._is_charging = validate_bool("is_charging", value)

    @property
    def operating_mode(self) -> int:
        """ uint8 """
        return self._operating_mode

    @operating_mode.setter
    def operating_mode(self, value: int) -> None:
        self._operating_mode = validate_integer("operating_mode", value, 0, 255)

    @property
    def charger_oos(self) -> bool:
        """ bool """
        return self._charger_oos

    @charger_oos.setter
    def charger_oos(self, value: bool) -> None:
        self._charger_oos = validate_bool("charger_oos", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "v_bat_fixed={v_bat_fixed}, " \
               "v_ext_fixed={v_ext_fixed}, " \
               "unused={unused}, " \
               "battery_level={battery_level}, " \
               "on_charger={on_charger}, " \
               "is_charging={is_charging}, " \
               "operating_mode={operating_mode}, " \
               "charger_oos={charger_oos})".format(
                type=type(self).__name__,
                v_bat_fixed=self._v_bat_fixed,
                v_ext_fixed=self._v_ext_fixed,
                unused=self._unused,
                battery_level=self._battery_level,
                on_charger=self._on_charger,
                is_charging=self._is_charging,
                operating_mode=self._operating_mode,
                charger_oos=self._charger_oos)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._v_bat_fixed, "l")
        writer.write(self._v_ext_fixed, "l")
        writer.write(self._unused, "l")
        writer.write(self._battery_level, "B")
        writer.write(int(self._on_charger), "b")
        writer.write(int(self._is_charging), "b")
        writer.write(self._operating_mode, "B")
        writer.write(int(self._charger_oos), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        v_bat_fixed = reader.read("l")
        v_ext_fixed = reader.read("l")
        unused = reader.read("l")
        battery_level = reader.read("B")
        on_charger = bool(reader.read("b"))
        is_charging = bool(reader.read("b"))
        operating_mode = reader.read("B")
        charger_oos = bool(reader.read("b"))
        return cls(
            v_bat_fixed=v_bat_fixed,
            v_ext_fixed=v_ext_fixed,
            unused=unused,
            battery_level=battery_level,
            on_charger=on_charger,
            is_charging=is_charging,
            operating_mode=operating_mode,
            charger_oos=charger_oos)


class SetCliffDetectThreshold(Packet):
    """ Command 0x54. """

    __slots__ = (
        "_threshold",  # uint16
    )

    _threshold: int

    def __init__(self,
                 threshold: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x54)
        self.threshold = threshold

    @property
    def threshold(self) -> int:
        """ uint16 """
        return self._threshold

    @threshold.setter
    def threshold(self, value: int) -> None:
        self._threshold = validate_integer("threshold", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "threshold={threshold})".format(
                type=type(self).__name__,
                threshold=self._threshold)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._threshold, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        threshold = reader.read("H")
        return cls(
            threshold=threshold)


class EnableReadToolCodeMode(Packet):
    """ Command 0x55. """

    __slots__ = (
        "_unknown0",  # float
        "_unknown1",  # float
        "_unknown2",  # bool
    )

    _unknown0: float
    _unknown1: float
    _unknown2: bool

    def __init__(self,
                 unknown0: float = 0.0,
                 unknown1: float = 0.0,
                 unknown2: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x55)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2

    @property
    def unknown0(self) -> float:
        """ float """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: float) -> None:
        self._unknown0 = validate_float("unknown0", value)

    @property
    def unknown1(self) -> float:
        """ float """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: float) -> None:
        self._unknown1 = validate_float("unknown1", value)

    @property
    def unknown2(self) -> bool:
        """ bool """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: bool) -> None:
        self._unknown2 = validate_bool("unknown2", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "f")
        writer.write(self._unknown1, "f")
        writer.write(int(self._unknown2), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("f")
        unknown1 = reader.read("f")
        unknown2 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2)


class RollActionParams(Packet):
    """ Command 0x59. """

    __slots__ = (
        "_lift_height_mm",  # float
        "_drive_speed_mmps",  # float
        "_drive_accel_mmps2",  # float
        "_drive_duration_ms",  # uint32
        "_back_up_dist_mm",  # float
    )

    _lift_height_mm: float
    _drive_speed_mmps: float
    _drive_accel_mmps2: float
    _drive_duration_ms: int
    _back_up_dist_mm: float

    def __init__(self,
                 lift_height_mm: float = 0.0,
                 drive_speed_mmps: float = 0.0,
                 drive_accel_mmps2: float = 0.0,
                 drive_duration_ms: int = 0,
                 back_up_dist_mm: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x59)
        self.lift_height_mm = lift_height_mm
        self.drive_speed_mmps = drive_speed_mmps
        self.drive_accel_mmps2 = drive_accel_mmps2
        self.drive_duration_ms = drive_duration_ms
        self.back_up_dist_mm = back_up_dist_mm

    @property
    def lift_height_mm(self) -> float:
        """ float """
        return self._lift_height_mm

    @lift_height_mm.setter
    def lift_height_mm(self, value: float) -> None:
        self._lift_height_mm = validate_float("lift_height_mm", value)

    @property
    def drive_speed_mmps(self) -> float:
        """ float """
        return self._drive_speed_mmps

    @drive_speed_mmps.setter
    def drive_speed_mmps(self, value: float) -> None:
        self._drive_speed_mmps = validate_float("drive_speed_mmps", value)

    @property
    def drive_accel_mmps2(self) -> float:
        """ float """
        return self._drive_accel_mmps2

    @drive_accel_mmps2.setter
    def drive_accel_mmps2(self, value: float) -> None:
        self._drive_accel_mmps2 = validate_float("drive_accel_mmps2", value)

    @property
    def drive_duration_ms(self) -> int:
        """ uint32 """
        return self._drive_duration_ms

    @drive_duration_ms.setter
    def drive_duration_ms(self, value: int) -> None:
        self._drive_duration_ms = validate_integer("drive_duration_ms", value, 0, 4294967295)

    @property
    def back_up_dist_mm(self) -> float:
        """ float """
        return self._back_up_dist_mm

    @back_up_dist_mm.setter
    def back_up_dist_mm(self, value: float) -> None:
        self._back_up_dist_mm = validate_float("back_up_dist_mm", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "lift_height_mm={lift_height_mm}, " \
               "drive_speed_mmps={drive_speed_mmps}, " \
               "drive_accel_mmps2={drive_accel_mmps2}, " \
               "drive_duration_ms={drive_duration_ms}, " \
               "back_up_dist_mm={back_up_dist_mm})".format(
                type=type(self).__name__,
                lift_height_mm=self._lift_height_mm,
                drive_speed_mmps=self._drive_speed_mmps,
                drive_accel_mmps2=self._drive_accel_mmps2,
                drive_duration_ms=self._drive_duration_ms,
                back_up_dist_mm=self._back_up_dist_mm)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._lift_height_mm, "f")
        writer.write(self._drive_speed_mmps, "f")
        writer.write(self._drive_accel_mmps2, "f")
        writer.write(self._drive_duration_ms, "L")
        writer.write(self._back_up_dist_mm, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        lift_height_mm = reader.read("f")
        drive_speed_mmps = reader.read("f")
        drive_accel_mmps2 = reader.read("f")
        drive_duration_ms = reader.read("L")
        back_up_dist_mm = reader.read("f")
        return cls(
            lift_height_mm=lift_height_mm,
            drive_speed_mmps=drive_speed_mmps,
            drive_accel_mmps2=drive_accel_mmps2,
            drive_duration_ms=drive_duration_ms,
            back_up_dist_mm=back_up_dist_mm)


class CameraFOVInfo(Packet):
    """ Command 0x5a. """

    __slots__ = (
        "_unknown0",  # float
        "_unknown1",  # float
    )

    _unknown0: float
    _unknown1: float

    def __init__(self,
                 unknown0: float = 0.0,
                 unknown1: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x5a)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> float:
        """ float """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: float) -> None:
        self._unknown0 = validate_float("unknown0", value)

    @property
    def unknown1(self) -> float:
        """ float """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: float) -> None:
        self._unknown1 = validate_float("unknown1", value)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "f")
        writer.write(self._unknown1, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("f")
        unknown1 = reader.read("f")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class ForceDelocalizeSimulatedRobot(Packet):
    """ Command 0x61. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x61)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class ObjectConnectionStateToRobot(Packet):
    """ Command 0x62. """

    __slots__ = (
        "_object_id",  # uint32
        "_factory_id",  # uint32
        "_object_type",  # int32
        "_connected",  # bool
    )

    _object_id: int
    _factory_id: int
    _object_type: int
    _connected: bool

    def __init__(self,
                 object_id: int = 0,
                 factory_id: int = 0,
                 object_type: int = 0,
                 connected: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x62)
        self.object_id = object_id
        self.factory_id = factory_id
        self.object_type = object_type
        self.connected = connected

    @property
    def object_id(self) -> int:
        """ uint32 """
        return self._object_id

    @object_id.setter
    def object_id(self, value: int) -> None:
        self._object_id = validate_integer("object_id", value, 0, 4294967295)

    @property
    def factory_id(self) -> int:
        """ uint32 """
        return self._factory_id

    @factory_id.setter
    def factory_id(self, value: int) -> None:
        self._factory_id = validate_integer("factory_id", value, 0, 4294967295)

    @property
    def object_type(self) -> int:
        """ int32 """
        return self._object_type

    @object_type.setter
    def object_type(self, value: int) -> None:
        self._object_type = validate_integer("object_type", value, -2147483648, 2147483647)

    @property
    def connected(self) -> bool:
        """ bool """
        return self._connected

    @connected.setter
    def connected(self, value: bool) -> None:
        self._connected = validate_bool("connected", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "object_id={object_id}, " \
               "factory_id={factory_id}, " \
               "object_type={object_type}, " \
               "connected={connected})".format(
                type=type(self).__name__,
                object_id=self._object_id,
                factory_id=self._factory_id,
                object_type=self._object_type,
                connected=self._connected)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._object_id, "L")
        writer.write(self._factory_id, "L")
        writer.write(self._object_type, "l")
        writer.write(int(self._connected), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        object_id = reader.read("L")
        factory_id = reader.read("L")
        object_type = reader.read("l")
        connected = bool(reader.read("b"))
        return cls(
            object_id=object_id,
            factory_id=factory_id,
            object_type=object_type,
            connected=connected)


class EnableBraceWhenFalling(Packet):
    """ Command 0x63. """

    __slots__ = (
        "_enable",  # bool
    )

    _enable: bool

    def __init__(self,
                 enable: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x63)
        self.enable = enable

    @property
    def enable(self) -> bool:
        """ bool """
        return self._enable

    @enable.setter
    def enable(self, value: bool) -> None:
        self._enable = validate_bool("enable", value)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "enable={enable})".format(
                type=type(self).__name__,
                enable=self._enable)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(int(self._enable), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        enable = bool(reader.read("b"))
        return cls(
            enable=enable)


class GenerateTestTone(Packet):
    """ Command 0x65. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x65)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RequestCrashReports(Packet):
    """ Command 0x80. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x80)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class EnableWiFiTelemetry(Packet):
    """ Command 0x82. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x82)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class DebugSetRTTO(Packet):
    """ Command 0x89. """

    __slots__ = (
        "_unknown0",  # uint16
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x89)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint16 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 65535)

    def __len__(self) -> int:
        return \
            2

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "H")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("H")
        return cls(
            unknown0=unknown0)


class AnimEventToRTIP(Packet):
    """ Command 0x96. """

    __slots__ = (
        "_unknown0",  # uint8
        "_unknown1",  # uint8
    )

    _unknown0: int
    _unknown1: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x96)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def unknown1(self) -> int:
        """ uint8 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, 0, 255)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write(self._unknown1, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        unknown1 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class EnterFactoryTestMode(Packet):
    """ Command 0xa2. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
    )

    _unknown0: int
    _unknown1: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa2)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    def __len__(self) -> int:
        return \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class DisplayNumber(Packet):
    """ Command 0xa3. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # uint8
        "_unknown2",  # uint8
        "_unknown3",  # uint8
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa3)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ uint8 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, 0, 255)

    @property
    def unknown2(self) -> int:
        """ uint8 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, 0, 255)

    @property
    def unknown3(self) -> int:
        """ uint8 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "B")
        writer.write(self._unknown2, "B")
        writer.write(self._unknown3, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("B")
        unknown2 = reader.read("B")
        unknown3 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3)


class BodySerialNumber(Packet):
    """ Command 0xa5. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa5)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class AppConnectConfigFlags(Packet):
    """ Command 0xab. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # int16
        "_unknown3",  # uint8
        "_unknown4",  # uint8
        "_unknown5",  # uint8
        "_unknown6",  # uint8
        "_unknown7",  # uint8
        "_unknown8",  # uint8
        "_unknown9",  # uint8
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: int
    _unknown4: int
    _unknown5: int
    _unknown6: int
    _unknown7: int
    _unknown8: int
    _unknown9: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: int = 0,
                 unknown4: int = 0,
                 unknown5: int = 0,
                 unknown6: int = 0,
                 unknown7: int = 0,
                 unknown8: int = 0,
                 unknown9: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xab)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4
        self.unknown5 = unknown5
        self.unknown6 = unknown6
        self.unknown7 = unknown7
        self.unknown8 = unknown8
        self.unknown9 = unknown9

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> int:
        """ int16 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -32768, 32767)

    @property
    def unknown3(self) -> int:
        """ uint8 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, 0, 255)

    @property
    def unknown4(self) -> int:
        """ uint8 """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: int) -> None:
        self._unknown4 = validate_integer("unknown4", value, 0, 255)

    @property
    def unknown5(self) -> int:
        """ uint8 """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: int) -> None:
        self._unknown5 = validate_integer("unknown5", value, 0, 255)

    @property
    def unknown6(self) -> int:
        """ uint8 """
        return self._unknown6

    @unknown6.setter
    def unknown6(self, value: int) -> None:
        self._unknown6 = validate_integer("unknown6", value, 0, 255)

    @property
    def unknown7(self) -> int:
        """ uint8 """
        return self._unknown7

    @unknown7.setter
    def unknown7(self, value: int) -> None:
        self._unknown7 = validate_integer("unknown7", value, 0, 255)

    @property
    def unknown8(self) -> int:
        """ uint8 """
        return self._unknown8

    @unknown8.setter
    def unknown8(self, value: int) -> None:
        self._unknown8 = validate_integer("unknown8", value, 0, 255)

    @property
    def unknown9(self) -> int:
        """ uint8 """
        return self._unknown9

    @unknown9.setter
    def unknown9(self, value: int) -> None:
        self._unknown9 = validate_integer("unknown9", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            2 + \
            1 + \
            1 + \
            1 + \
            1 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4}, " \
               "unknown5={unknown5}, " \
               "unknown6={unknown6}, " \
               "unknown7={unknown7}, " \
               "unknown8={unknown8}, " \
               "unknown9={unknown9})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4,
                unknown5=self._unknown5,
                unknown6=self._unknown6,
                unknown7=self._unknown7,
                unknown8=self._unknown8,
                unknown9=self._unknown9)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(self._unknown2, "h")
        writer.write(self._unknown3, "B")
        writer.write(self._unknown4, "B")
        writer.write(self._unknown5, "B")
        writer.write(self._unknown6, "B")
        writer.write(self._unknown7, "B")
        writer.write(self._unknown8, "B")
        writer.write(self._unknown9, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = reader.read("h")
        unknown3 = reader.read("B")
        unknown4 = reader.read("B")
        unknown5 = reader.read("B")
        unknown6 = reader.read("B")
        unknown7 = reader.read("B")
        unknown8 = reader.read("B")
        unknown9 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4,
            unknown5=unknown5,
            unknown6=unknown6,
            unknown7=unknown7,
            unknown8=unknown8,
            unknown9=unknown9)


class AppConnectConfigIPInfo(Packet):
    """ Command 0xac. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # int32
        "_unknown3",  # uint8
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xac)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> int:
        """ int32 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -2147483648, 2147483647)

    @property
    def unknown3(self) -> int:
        """ uint8 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, 0, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(self._unknown2, "l")
        writer.write(self._unknown3, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = reader.read("l")
        unknown3 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3)


class AppConnectGetRobotIP(Packet):
    """ Command 0xad. """

    __slots__ = (
        "_unknown0",  # uint8
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xad)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        return cls(
            unknown0=unknown0)


class MainCycleTimeError(Packet):
    """ Command 0xb2. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # int32
        "_unknown3",  # int32
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: int

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb2)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> int:
        """ int32 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -2147483648, 2147483647)

    @property
    def unknown3(self) -> int:
        """ int32 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, -2147483648, 2147483647)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(self._unknown2, "l")
        writer.write(self._unknown3, "l")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = reader.read("l")
        unknown3 = reader.read("l")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3)


class RampTraverseStart(Packet):
    """ Command 0xba. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xba)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class RampTraverseComplete(Packet):
    """ Command 0xbb. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # bool
    )

    _unknown0: int
    _unknown1: bool

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xbb)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> bool:
        """ bool """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: bool) -> None:
        self._unknown1 = validate_bool("unknown1", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(int(self._unknown1), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class BridgeTraverseStart(Packet):
    """ Command 0xbc. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xbc)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class BridgeTraverseComplete(Packet):
    """ Command 0xbd. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # bool
    )

    _unknown0: int
    _unknown1: bool

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xbd)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> bool:
        """ bool """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: bool) -> None:
        self._unknown1 = validate_bool("unknown1", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(int(self._unknown1), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class CliffEvent(Packet):
    """ Command 0xc0. """

    __slots__ = (
        "_timestamp",  # uint32
        "_detected_flags",  # uint8
        "_did_stop_for_cliff",  # bool
    )

    _timestamp: int
    _detected_flags: int
    _did_stop_for_cliff: bool

    def __init__(self,
                 timestamp: int = 0,
                 detected_flags: int = 0,
                 did_stop_for_cliff: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc0)
        self.timestamp = timestamp
        self.detected_flags = detected_flags
        self.did_stop_for_cliff = did_stop_for_cliff

    @property
    def timestamp(self) -> int:
        """ uint32 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 4294967295)

    @property
    def detected_flags(self) -> int:
        """ uint8 """
        return self._detected_flags

    @detected_flags.setter
    def detected_flags(self, value: int) -> None:
        self._detected_flags = validate_integer("detected_flags", value, 0, 255)

    @property
    def did_stop_for_cliff(self) -> bool:
        """ bool """
        return self._did_stop_for_cliff

    @did_stop_for_cliff.setter
    def did_stop_for_cliff(self, value: bool) -> None:
        self._did_stop_for_cliff = validate_bool("did_stop_for_cliff", value)

    def __len__(self) -> int:
        return \
            4 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "timestamp={timestamp}, " \
               "detected_flags={detected_flags}, " \
               "did_stop_for_cliff={did_stop_for_cliff})".format(
                type=type(self).__name__,
                timestamp=self._timestamp,
                detected_flags=self._detected_flags,
                did_stop_for_cliff=self._did_stop_for_cliff)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._timestamp, "L")
        writer.write(self._detected_flags, "B")
        writer.write(int(self._did_stop_for_cliff), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        timestamp = reader.read("L")
        detected_flags = reader.read("B")
        did_stop_for_cliff = bool(reader.read("b"))
        return cls(
            timestamp=timestamp,
            detected_flags=detected_flags,
            did_stop_for_cliff=did_stop_for_cliff)


class PotentialCliff(Packet):
    """ Command 0xc1. """

    __slots__ = (
    )

    def __init__(self) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc1)
        pass

    def __len__(self) -> int:
        return 0

    def __repr__(self) -> str:
        return "{type}()".format(type=type(self).__name__)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        pass

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        del reader
        return cls(
            )


class RobotStopped(Packet):
    """ Command 0xd4. """

    __slots__ = (
        "_unknown0",  # uint8
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd4)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    def __len__(self) -> int:
        return \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        return cls(
            unknown0=unknown0)


class FactoryTestParameter(Packet):
    """ Command 0xd6. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd6)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class MotorAutoEnabled(Packet):
    """ The robot disabled or re-enabled the head or lift motor, e.g. to protect a blocked motor. """

    __slots__ = (
        "_motor_id",  # MotorID
        "_enabled",  # bool
    )

    _motor_id: MotorID
    _enabled: bool

    def __init__(self,
                 motor_id: MotorID | int = 0,
                 enabled: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd8)
        self.motor_id = MotorID(motor_id)
        self.enabled = enabled

    @property
    def motor_id(self) -> MotorID:
        """ MotorID """
        return self._motor_id

    @motor_id.setter
    def motor_id(self, value: MotorID) -> None:
        self._motor_id = value
        validate_integer("motor_id", value.value, 0, 255)

    @property
    def enabled(self) -> bool:
        """ bool """
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = validate_bool("enabled", value)

    def __len__(self) -> int:
        return \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "motor_id={motor_id}, " \
               "enabled={enabled})".format(
                type=type(self).__name__,
                motor_id=self._motor_id,
                enabled=self._enabled)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._motor_id.value, "B")
        writer.write(int(self._enabled), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        motor_id = reader.read("B")
        enabled = bool(reader.read("b"))
        return cls(
            motor_id=motor_id,
            enabled=enabled)


class RobotErrorReport(Packet):
    """ Command 0xd9. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # bool
    )

    _unknown0: int
    _unknown1: bool

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd9)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> bool:
        """ bool """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: bool) -> None:
        self._unknown1 = validate_bool("unknown1", value)

    def __len__(self) -> int:
        return \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(int(self._unknown1), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class IMUTemperature(Packet):
    """ Command 0xdc. """

    __slots__ = (
        "_temperature_degc",  # float
    )

    _temperature_degc: float

    def __init__(self,
                 temperature_degc: float = 0.0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xdc)
        self.temperature_degc = temperature_degc

    @property
    def temperature_degc(self) -> float:
        """ float """
        return self._temperature_degc

    @temperature_degc.setter
    def temperature_degc(self, value: float) -> None:
        self._temperature_degc = validate_float("temperature_degc", value)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "temperature_degc={temperature_degc})".format(
                type=type(self).__name__,
                temperature_degc=self._temperature_degc)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._temperature_degc, "f")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        temperature_degc = reader.read("f")
        return cls(
            temperature_degc=temperature_degc)


class WiFiFlashID(Packet):
    """ Command 0xec. """

    __slots__ = (
        "_unknown0",  # uint32
    )

    _unknown0: int

    def __init__(self,
                 unknown0: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xec)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    def __len__(self) -> int:
        return \
            4

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        return cls(
            unknown0=unknown0)


class IMURawDataChunk(Packet):
    """ Command 0xc7. """

    __slots__ = (
        "_gyro_x",  # int16
        "_gyro_y",  # int16
        "_gyro_z",  # int16
        "_accel_x",  # int16
        "_accel_y",  # int16
        "_accel_z",  # int16
        "_order",  # uint8
        "_timestamp",  # uint8
    )

    _gyro_x: int
    _gyro_y: int
    _gyro_z: int
    _accel_x: int
    _accel_y: int
    _accel_z: int
    _order: int
    _timestamp: int

    def __init__(self,
                 gyro_x: int = 0,
                 gyro_y: int = 0,
                 gyro_z: int = 0,
                 accel_x: int = 0,
                 accel_y: int = 0,
                 accel_z: int = 0,
                 order: int = 0,
                 timestamp: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc7)
        # Raw value.
        self.gyro_x = gyro_x
        # Raw value.
        self.gyro_y = gyro_y
        # Raw value.
        self.gyro_z = gyro_z
        # Raw value, about 10450 for 1 g.
        self.accel_x = accel_x
        # Raw value, about 10450 for 1 g.
        self.accel_y = accel_y
        # Raw value, about 10450 for 1 g.
        self.accel_z = accel_z
        self.order = order
        self.timestamp = timestamp

    @property
    def gyro_x(self) -> int:
        """ int16: Raw value. """
        return self._gyro_x

    @gyro_x.setter
    def gyro_x(self, value: int) -> None:
        self._gyro_x = validate_integer("gyro_x", value, -32768, 32767)

    @property
    def gyro_y(self) -> int:
        """ int16: Raw value. """
        return self._gyro_y

    @gyro_y.setter
    def gyro_y(self, value: int) -> None:
        self._gyro_y = validate_integer("gyro_y", value, -32768, 32767)

    @property
    def gyro_z(self) -> int:
        """ int16: Raw value. """
        return self._gyro_z

    @gyro_z.setter
    def gyro_z(self, value: int) -> None:
        self._gyro_z = validate_integer("gyro_z", value, -32768, 32767)

    @property
    def accel_x(self) -> int:
        """ int16: Raw value, about 10450 for 1 g. """
        return self._accel_x

    @accel_x.setter
    def accel_x(self, value: int) -> None:
        self._accel_x = validate_integer("accel_x", value, -32768, 32767)

    @property
    def accel_y(self) -> int:
        """ int16: Raw value, about 10450 for 1 g. """
        return self._accel_y

    @accel_y.setter
    def accel_y(self, value: int) -> None:
        self._accel_y = validate_integer("accel_y", value, -32768, 32767)

    @property
    def accel_z(self) -> int:
        """ int16: Raw value, about 10450 for 1 g. """
        return self._accel_z

    @accel_z.setter
    def accel_z(self, value: int) -> None:
        self._accel_z = validate_integer("accel_z", value, -32768, 32767)

    @property
    def order(self) -> int:
        """ uint8 """
        return self._order

    @order.setter
    def order(self, value: int) -> None:
        self._order = validate_integer("order", value, 0, 255)

    @property
    def timestamp(self) -> int:
        """ uint8 """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: int) -> None:
        self._timestamp = validate_integer("timestamp", value, 0, 255)

    def __len__(self) -> int:
        return \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            2 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "gyro_x={gyro_x}, " \
               "gyro_y={gyro_y}, " \
               "gyro_z={gyro_z}, " \
               "accel_x={accel_x}, " \
               "accel_y={accel_y}, " \
               "accel_z={accel_z}, " \
               "order={order}, " \
               "timestamp={timestamp})".format(
                type=type(self).__name__,
                gyro_x=self._gyro_x,
                gyro_y=self._gyro_y,
                gyro_z=self._gyro_z,
                accel_x=self._accel_x,
                accel_y=self._accel_y,
                accel_z=self._accel_z,
                order=self._order,
                timestamp=self._timestamp)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._gyro_x, "h")
        writer.write(self._gyro_y, "h")
        writer.write(self._gyro_z, "h")
        writer.write(self._accel_x, "h")
        writer.write(self._accel_y, "h")
        writer.write(self._accel_z, "h")
        writer.write(self._order, "B")
        writer.write(self._timestamp, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        gyro_x = reader.read("h")
        gyro_y = reader.read("h")
        gyro_z = reader.read("h")
        accel_x = reader.read("h")
        accel_y = reader.read("h")
        accel_z = reader.read("h")
        order = reader.read("B")
        timestamp = reader.read("B")
        return cls(
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z,
            accel_x=accel_x,
            accel_y=accel_y,
            accel_z=accel_z,
            order=order,
            timestamp=timestamp)


class WriteBodyStorage(Packet):
    """ Command 0x0f. """

    __slots__ = (
        "_unknown0",  # uint8
        "_data",  # uint8[uint8]
    )

    _unknown0: int
    _data: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0x0f)
        self.unknown0 = unknown0
        self.data = data

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint8] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            1 + \
            get_varray_size(self._data, 'B', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "data={data})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write_varray(self._data, "B", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        data = reader.read_varray("B", "B")
        return cls(
            unknown0=unknown0,
            data=data)


class SetAppRunID(Packet):
    """ Command 0xa0. """

    __slots__ = (
        "_unknown0",  # uint32[4]
    )

    _unknown0: Sequence[int]

    def __init__(self,
                 unknown0: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa0)
        self.unknown0 = unknown0

    @property
    def unknown0(self) -> Sequence[int]:
        """ uint32[4] """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: Sequence[int]) -> None:
        self._unknown0 = validate_farray(
            "unknown0", value, 4, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    def __len__(self) -> int:
        return \
            16

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0})".format(
                type=type(self).__name__,
                unknown0=self._unknown0)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._unknown0, "L", 4)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read_farray("L", 4)
        return cls(
            unknown0=unknown0)


class TestState(Packet):
    """ Command 0xa1. """

    __slots__ = (
        "_unknown0",  # uint32[4]
        "_unknown1",  # uint32[4]
        "_unknown2",  # int16
        "_unknown3",  # uint16[3]
        "_unknown4",  # uint16[3]
        "_unknown5",  # uint8
        "_unknown6",  # uint8
        "_unknown7",  # uint8
    )

    _unknown0: Sequence[int]
    _unknown1: Sequence[int]
    _unknown2: int
    _unknown3: Sequence[int]
    _unknown4: Sequence[int]
    _unknown5: int
    _unknown6: int
    _unknown7: int

    def __init__(self,
                 unknown0: Sequence[int] = (),
                 unknown1: Sequence[int] = (),
                 unknown2: int = 0,
                 unknown3: Sequence[int] = (),
                 unknown4: Sequence[int] = (),
                 unknown5: int = 0,
                 unknown6: int = 0,
                 unknown7: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa1)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4
        self.unknown5 = unknown5
        self.unknown6 = unknown6
        self.unknown7 = unknown7

    @property
    def unknown0(self) -> Sequence[int]:
        """ uint32[4] """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: Sequence[int]) -> None:
        self._unknown0 = validate_farray(
            "unknown0", value, 4, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    @property
    def unknown1(self) -> Sequence[int]:
        """ uint32[4] """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: Sequence[int]) -> None:
        self._unknown1 = validate_farray(
            "unknown1", value, 4, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    @property
    def unknown2(self) -> int:
        """ int16 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -32768, 32767)

    @property
    def unknown3(self) -> Sequence[int]:
        """ uint16[3] """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: Sequence[int]) -> None:
        self._unknown3 = validate_farray(
            "unknown3", value, 3, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    @property
    def unknown4(self) -> Sequence[int]:
        """ uint16[3] """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: Sequence[int]) -> None:
        self._unknown4 = validate_farray(
            "unknown4", value, 3, lambda name, value_inner: validate_integer(name, value_inner, 0, 65535))

    @property
    def unknown5(self) -> int:
        """ uint8 """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: int) -> None:
        self._unknown5 = validate_integer("unknown5", value, 0, 255)

    @property
    def unknown6(self) -> int:
        """ uint8 """
        return self._unknown6

    @unknown6.setter
    def unknown6(self, value: int) -> None:
        self._unknown6 = validate_integer("unknown6", value, 0, 255)

    @property
    def unknown7(self) -> int:
        """ uint8 """
        return self._unknown7

    @unknown7.setter
    def unknown7(self, value: int) -> None:
        self._unknown7 = validate_integer("unknown7", value, 0, 255)

    def __len__(self) -> int:
        return \
            16 + \
            16 + \
            2 + \
            6 + \
            6 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4}, " \
               "unknown5={unknown5}, " \
               "unknown6={unknown6}, " \
               "unknown7={unknown7})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4,
                unknown5=self._unknown5,
                unknown6=self._unknown6,
                unknown7=self._unknown7)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._unknown0, "L", 4)
        writer.write_farray(self._unknown1, "L", 4)
        writer.write(self._unknown2, "h")
        writer.write_farray(self._unknown3, "H", 3)
        writer.write_farray(self._unknown4, "H", 3)
        writer.write(self._unknown5, "B")
        writer.write(self._unknown6, "B")
        writer.write(self._unknown7, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read_farray("L", 4)
        unknown1 = reader.read_farray("L", 4)
        unknown2 = reader.read("h")
        unknown3 = reader.read_farray("H", 3)
        unknown4 = reader.read_farray("H", 3)
        unknown5 = reader.read("B")
        unknown6 = reader.read("B")
        unknown7 = reader.read("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4,
            unknown5=unknown5,
            unknown6=unknown6,
            unknown7=unknown7)


class BodyStorageContents(Packet):
    """ Command 0xa4. """

    __slots__ = (
        "_unknown0",  # uint8
        "_unknown1",  # uint8
        "_data",  # uint8[uint8]
    )

    _unknown0: int
    _unknown1: int
    _data: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xa4)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.data = data

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def unknown1(self) -> int:
        """ uint8 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, 0, 255)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint8] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            1 + \
            1 + \
            get_varray_size(self._data, 'B', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "data={data})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write(self._unknown1, "B")
        writer.write_varray(self._data, "B", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        unknown1 = reader.read("B")
        data = reader.read_varray("B", "B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            data=data)


class AppConnectConfigString(Packet):
    """ Command 0xaa. """

    __slots__ = (
        "_unknown0",  # uint8
        "_unknown1",  # uint8[16]
    )

    _unknown0: int
    _unknown1: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xaa)
        self.unknown0 = unknown0
        self.unknown1 = unknown1

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def unknown1(self) -> Sequence[int]:
        """ uint8[16] """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: Sequence[int]) -> None:
        self._unknown1 = validate_farray(
            "unknown1", value, 16, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            1 + \
            16

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write_farray(self._unknown1, "B", 16)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        unknown1 = reader.read_farray("B", 16)
        return cls(
            unknown0=unknown0,
            unknown1=unknown1)


class PrintText(Packet):
    """ Command 0xb1. """

    __slots__ = (
        "_unknown0",  # uint8
        "_text",  # str
    )

    _unknown0: int
    _text: str

    def __init__(self,
                 unknown0: int = 0,
                 text: str = '') -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb1)
        self.unknown0 = unknown0
        self.text = text

    @property
    def unknown0(self) -> int:
        """ uint8 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 255)

    @property
    def text(self) -> str:
        """ str """
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        self._text = validate_string("text", value, 255)

    def __len__(self) -> int:
        return \
            1 + \
            get_string_size(self._text, 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "text={text})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                text=self._text)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "B")
        writer.write_string(self._text, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("B")
        text = reader.read_string("B")
        return cls(
            unknown0=unknown0,
            text=text)


class GoalPose(Packet):
    """ Command 0xb3. """

    __slots__ = (
        "_unknown0",  # float
        "_unknown1",  # float
        "_unknown2",  # float
        "_unknown3",  # float
        "_unknown4",  # uint32
        "_unknown5",  # bool
    )

    _unknown0: float
    _unknown1: float
    _unknown2: float
    _unknown3: float
    _unknown4: int
    _unknown5: bool

    def __init__(self,
                 unknown0: float = 0.0,
                 unknown1: float = 0.0,
                 unknown2: float = 0.0,
                 unknown3: float = 0.0,
                 unknown4: int = 0,
                 unknown5: bool = False) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb3)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4
        self.unknown5 = unknown5

    @property
    def unknown0(self) -> float:
        """ float """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: float) -> None:
        self._unknown0 = validate_float("unknown0", value)

    @property
    def unknown1(self) -> float:
        """ float """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: float) -> None:
        self._unknown1 = validate_float("unknown1", value)

    @property
    def unknown2(self) -> float:
        """ float """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: float) -> None:
        self._unknown2 = validate_float("unknown2", value)

    @property
    def unknown3(self) -> float:
        """ float """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: float) -> None:
        self._unknown3 = validate_float("unknown3", value)

    @property
    def unknown4(self) -> int:
        """ uint32 """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: int) -> None:
        self._unknown4 = validate_integer("unknown4", value, 0, 4294967295)

    @property
    def unknown5(self) -> bool:
        """ bool """
        return self._unknown5

    @unknown5.setter
    def unknown5(self, value: bool) -> None:
        self._unknown5 = validate_bool("unknown5", value)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            4 + \
            4 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4}, " \
               "unknown5={unknown5})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4,
                unknown5=self._unknown5)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "f")
        writer.write(self._unknown1, "f")
        writer.write(self._unknown2, "f")
        writer.write(self._unknown3, "f")
        writer.write(self._unknown4, "L")
        writer.write(int(self._unknown5), "b")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("f")
        unknown1 = reader.read("f")
        unknown2 = reader.read("f")
        unknown3 = reader.read("f")
        unknown4 = reader.read("L")
        unknown5 = bool(reader.read("b"))
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4,
            unknown5=unknown5)


class DataDump(Packet):
    """ Command 0xb7. """

    __slots__ = (
        "_unknown0",  # uint32
        "_data",  # uint8[uint8]
    )

    _unknown0: int
    _data: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 data: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xb7)
        self.unknown0 = unknown0
        self.data = data

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def data(self) -> Sequence[int]:
        """ uint8[uint8] """
        return self._data

    @data.setter
    def data(self, value: Sequence[int]) -> None:
        self._data = validate_varray(
            "data", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            get_varray_size(self._data, 'B', 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "data={data})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                data=self._data)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write_varray(self._data, "B", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        data = reader.read_varray("B", "B")
        return cls(
            unknown0=unknown0,
            data=data)


class TimeProfileStat(Packet):
    """ Command 0xbe. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # bool
        "_name",  # str
    )

    _unknown0: int
    _unknown1: int
    _unknown2: bool
    _name: str

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: bool = False,
                 name: str = '') -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xbe)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.name = name

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> bool:
        """ bool """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: bool) -> None:
        self._unknown2 = validate_bool("unknown2", value)

    @property
    def name(self) -> str:
        """ str """
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_string("name", value, 255)

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            1 + \
            get_string_size(self._name, 'B')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "name={name})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                name=self._name)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(int(self._unknown2), "b")
        writer.write_string(self._name, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = bool(reader.read("b"))
        name = reader.read_string("B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            name=name)


class IMUDataChunk(Packet):
    """ Command 0xbf. """

    __slots__ = (
        "_a_x",  # float[8]
        "_a_y",  # float[8]
        "_a_z",  # float[8]
        "_g_x",  # float[8]
        "_g_y",  # float[8]
        "_g_z",  # float[8]
        "_seq_id",  # uint8
        "_chunk_id",  # uint8
        "_total_num_chunks",  # uint8
    )

    _a_x: Sequence[float]
    _a_y: Sequence[float]
    _a_z: Sequence[float]
    _g_x: Sequence[float]
    _g_y: Sequence[float]
    _g_z: Sequence[float]
    _seq_id: int
    _chunk_id: int
    _total_num_chunks: int

    def __init__(self,
                 a_x: Sequence[float] = (),
                 a_y: Sequence[float] = (),
                 a_z: Sequence[float] = (),
                 g_x: Sequence[float] = (),
                 g_y: Sequence[float] = (),
                 g_z: Sequence[float] = (),
                 seq_id: int = 0,
                 chunk_id: int = 0,
                 total_num_chunks: int = 0) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xbf)
        self.a_x = a_x
        self.a_y = a_y
        self.a_z = a_z
        self.g_x = g_x
        self.g_y = g_y
        self.g_z = g_z
        self.seq_id = seq_id
        self.chunk_id = chunk_id
        self.total_num_chunks = total_num_chunks

    @property
    def a_x(self) -> Sequence[float]:
        """ float[8] """
        return self._a_x

    @a_x.setter
    def a_x(self, value: Sequence[float]) -> None:
        self._a_x = validate_farray(
            "a_x", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def a_y(self) -> Sequence[float]:
        """ float[8] """
        return self._a_y

    @a_y.setter
    def a_y(self, value: Sequence[float]) -> None:
        self._a_y = validate_farray(
            "a_y", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def a_z(self) -> Sequence[float]:
        """ float[8] """
        return self._a_z

    @a_z.setter
    def a_z(self, value: Sequence[float]) -> None:
        self._a_z = validate_farray(
            "a_z", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def g_x(self) -> Sequence[float]:
        """ float[8] """
        return self._g_x

    @g_x.setter
    def g_x(self, value: Sequence[float]) -> None:
        self._g_x = validate_farray(
            "g_x", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def g_y(self) -> Sequence[float]:
        """ float[8] """
        return self._g_y

    @g_y.setter
    def g_y(self, value: Sequence[float]) -> None:
        self._g_y = validate_farray(
            "g_y", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def g_z(self) -> Sequence[float]:
        """ float[8] """
        return self._g_z

    @g_z.setter
    def g_z(self, value: Sequence[float]) -> None:
        self._g_z = validate_farray(
            "g_z", value, 8, lambda name, value_inner: validate_float(name, value_inner))

    @property
    def seq_id(self) -> int:
        """ uint8 """
        return self._seq_id

    @seq_id.setter
    def seq_id(self, value: int) -> None:
        self._seq_id = validate_integer("seq_id", value, 0, 255)

    @property
    def chunk_id(self) -> int:
        """ uint8 """
        return self._chunk_id

    @chunk_id.setter
    def chunk_id(self, value: int) -> None:
        self._chunk_id = validate_integer("chunk_id", value, 0, 255)

    @property
    def total_num_chunks(self) -> int:
        """ uint8 """
        return self._total_num_chunks

    @total_num_chunks.setter
    def total_num_chunks(self, value: int) -> None:
        self._total_num_chunks = validate_integer("total_num_chunks", value, 0, 255)

    def __len__(self) -> int:
        return \
            32 + \
            32 + \
            32 + \
            32 + \
            32 + \
            32 + \
            1 + \
            1 + \
            1

    def __repr__(self) -> str:
        return "{type}(" \
               "a_x={a_x}, " \
               "a_y={a_y}, " \
               "a_z={a_z}, " \
               "g_x={g_x}, " \
               "g_y={g_y}, " \
               "g_z={g_z}, " \
               "seq_id={seq_id}, " \
               "chunk_id={chunk_id}, " \
               "total_num_chunks={total_num_chunks})".format(
                type=type(self).__name__,
                a_x=self._a_x,
                a_y=self._a_y,
                a_z=self._a_z,
                g_x=self._g_x,
                g_y=self._g_y,
                g_z=self._g_z,
                seq_id=self._seq_id,
                chunk_id=self._chunk_id,
                total_num_chunks=self._total_num_chunks)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write_farray(self._a_x, "f", 8)
        writer.write_farray(self._a_y, "f", 8)
        writer.write_farray(self._a_z, "f", 8)
        writer.write_farray(self._g_x, "f", 8)
        writer.write_farray(self._g_y, "f", 8)
        writer.write_farray(self._g_z, "f", 8)
        writer.write(self._seq_id, "B")
        writer.write(self._chunk_id, "B")
        writer.write(self._total_num_chunks, "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        a_x = reader.read_farray("f", 8)
        a_y = reader.read_farray("f", 8)
        a_z = reader.read_farray("f", 8)
        g_x = reader.read_farray("f", 8)
        g_y = reader.read_farray("f", 8)
        g_z = reader.read_farray("f", 8)
        seq_id = reader.read("B")
        chunk_id = reader.read("B")
        total_num_chunks = reader.read("B")
        return cls(
            a_x=a_x,
            a_y=a_y,
            a_z=a_z,
            g_x=g_x,
            g_y=g_y,
            g_z=g_z,
            seq_id=seq_id,
            chunk_id=chunk_id,
            total_num_chunks=total_num_chunks)


class DefaultCameraParams(Packet):
    """ Command 0xc8. """

    __slots__ = (
        "_unknown0",  # float
        "_unknown1",  # float
        "_unknown2",  # uint16
        "_unknown3",  # int16
        "_unknown4",  # uint8[17]
    )

    _unknown0: float
    _unknown1: float
    _unknown2: int
    _unknown3: int
    _unknown4: Sequence[int]

    def __init__(self,
                 unknown0: float = 0.0,
                 unknown1: float = 0.0,
                 unknown2: int = 0,
                 unknown3: int = 0,
                 unknown4: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xc8)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4

    @property
    def unknown0(self) -> float:
        """ float """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: float) -> None:
        self._unknown0 = validate_float("unknown0", value)

    @property
    def unknown1(self) -> float:
        """ float """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: float) -> None:
        self._unknown1 = validate_float("unknown1", value)

    @property
    def unknown2(self) -> int:
        """ uint16 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, 0, 65535)

    @property
    def unknown3(self) -> int:
        """ int16 """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: int) -> None:
        self._unknown3 = validate_integer("unknown3", value, -32768, 32767)

    @property
    def unknown4(self) -> Sequence[int]:
        """ uint8[17] """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: Sequence[int]) -> None:
        self._unknown4 = validate_farray(
            "unknown4", value, 17, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            2 + \
            2 + \
            17

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "f")
        writer.write(self._unknown1, "f")
        writer.write(self._unknown2, "H")
        writer.write(self._unknown3, "h")
        writer.write_farray(self._unknown4, "B", 17)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("f")
        unknown1 = reader.read("f")
        unknown2 = reader.read("H")
        unknown3 = reader.read("h")
        unknown4 = reader.read_farray("B", 17)
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4)


class CrashReport(Packet):
    """ Command 0xcf. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int16
        "_unknown2",  # uint8
        "_dump",  # uint32[uint8]
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _dump: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 dump: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xcf)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.dump = dump

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int16 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -32768, 32767)

    @property
    def unknown2(self) -> int:
        """ uint8 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, 0, 255)

    @property
    def dump(self) -> Sequence[int]:
        """ uint32[uint8] """
        return self._dump

    @dump.setter
    def dump(self, value: Sequence[int]) -> None:
        self._dump = validate_varray(
            "dump", value, 255, lambda name, value_inner: validate_integer(name, value_inner, 0, 4294967295))

    def __len__(self) -> int:
        return \
            4 + \
            2 + \
            1 + \
            get_varray_size(self._dump, 'B', 'L')

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "dump={dump})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                dump=self._dump)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "h")
        writer.write(self._unknown2, "B")
        writer.write_varray(self._dump, "L", "B")

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("h")
        unknown2 = reader.read("B")
        dump = reader.read_varray("L", "B")
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            dump=dump)


class FWVersionInfo(Packet):
    """ Command 0xd2. """

    __slots__ = (
        "_unknown0",  # uint32
        "_unknown1",  # int32
        "_unknown2",  # int32
        "_unknown3",  # uint8[16]
        "_unknown4",  # uint8[16]
    )

    _unknown0: int
    _unknown1: int
    _unknown2: int
    _unknown3: Sequence[int]
    _unknown4: Sequence[int]

    def __init__(self,
                 unknown0: int = 0,
                 unknown1: int = 0,
                 unknown2: int = 0,
                 unknown3: Sequence[int] = (),
                 unknown4: Sequence[int] = ()) -> None:
        super().__init__(PacketType.COMMAND, packet_id=0xd2)
        self.unknown0 = unknown0
        self.unknown1 = unknown1
        self.unknown2 = unknown2
        self.unknown3 = unknown3
        self.unknown4 = unknown4

    @property
    def unknown0(self) -> int:
        """ uint32 """
        return self._unknown0

    @unknown0.setter
    def unknown0(self, value: int) -> None:
        self._unknown0 = validate_integer("unknown0", value, 0, 4294967295)

    @property
    def unknown1(self) -> int:
        """ int32 """
        return self._unknown1

    @unknown1.setter
    def unknown1(self, value: int) -> None:
        self._unknown1 = validate_integer("unknown1", value, -2147483648, 2147483647)

    @property
    def unknown2(self) -> int:
        """ int32 """
        return self._unknown2

    @unknown2.setter
    def unknown2(self, value: int) -> None:
        self._unknown2 = validate_integer("unknown2", value, -2147483648, 2147483647)

    @property
    def unknown3(self) -> Sequence[int]:
        """ uint8[16] """
        return self._unknown3

    @unknown3.setter
    def unknown3(self, value: Sequence[int]) -> None:
        self._unknown3 = validate_farray(
            "unknown3", value, 16, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    @property
    def unknown4(self) -> Sequence[int]:
        """ uint8[16] """
        return self._unknown4

    @unknown4.setter
    def unknown4(self, value: Sequence[int]) -> None:
        self._unknown4 = validate_farray(
            "unknown4", value, 16, lambda name, value_inner: validate_integer(name, value_inner, 0, 255))

    def __len__(self) -> int:
        return \
            4 + \
            4 + \
            4 + \
            16 + \
            16

    def __repr__(self) -> str:
        return "{type}(" \
               "unknown0={unknown0}, " \
               "unknown1={unknown1}, " \
               "unknown2={unknown2}, " \
               "unknown3={unknown3}, " \
               "unknown4={unknown4})".format(
                type=type(self).__name__,
                unknown0=self._unknown0,
                unknown1=self._unknown1,
                unknown2=self._unknown2,
                unknown3=self._unknown3,
                unknown4=self._unknown4)

    def to_bytes(self) -> bytes:
        writer = BinaryWriter()
        self.to_writer(writer)
        return writer.dumps()

    def to_writer(self, writer: BinaryWriter) -> None:
        writer.write(self._unknown0, "L")
        writer.write(self._unknown1, "l")
        writer.write(self._unknown2, "l")
        writer.write_farray(self._unknown3, "B", 16)
        writer.write_farray(self._unknown4, "B", 16)

    @classmethod
    def from_bytes(cls, buffer: bytes) -> Self:
        reader = BinaryReader(buffer)
        obj = cls.from_reader(reader)
        return obj

    @classmethod
    def from_reader(cls, reader: BinaryReader) -> Self:
        unknown0 = reader.read("L")
        unknown1 = reader.read("l")
        unknown2 = reader.read("l")
        unknown3 = reader.read_farray("B", 16)
        unknown4 = reader.read_farray("B", 16)
        return cls(
            unknown0=unknown0,
            unknown1=unknown1,
            unknown2=unknown2,
            unknown3=unknown3,
            unknown4=unknown4)


PACKETS_BY_ID: dict[int, type[Packet]] = {
    0x01: AdjustTimestamp,  # 1
    0x02: BackpackSetLayer,  # 2
    0x03: LightStateCenter,  # 3
    0x04: CubeLights,  # 4
    0x05: ObjectConnect,  # 5
    0x06: KillBodyCode,  # 6
    0x07: SetBodyRadioMode,  # 7
    0x08: StreamObjectAccel,  # 8
    0x0a: SetAccessoryDiscovery,  # 10
    0x0b: SetHeadLight,  # 11
    0x0c: SetCubeGamma,  # 12
    0x0e: ReadBodyStorage,  # 14
    0x0f: WriteBodyStorage,  # 15
    0x10: CubeId,  # 16
    0x11: LightStateSide,  # 17
    0x12: SendDTMCommand,  # 18
    0x24: GetBodySerialNumber,  # 36
    0x25: Enable,  # 37
    0x32: DriveWheels,  # 50
    0x33: DriveArc,  # 51
    0x34: MoveLift,  # 52
    0x35: MoveHead,  # 53
    0x36: SetLiftHeight,  # 54
    0x37: SetHeadAngle,  # 55
    0x38: HeadAngleUpdate,  # 56
    0x39: TurnInPlace,  # 57
    0x3a: TurnInPlaceAtAngularSpeed,  # 58
    0x3b: StopAllMotors,  # 59
    0x3c: ClearPath,  # 60
    0x3d: AppendPathSegLine,  # 61
    0x3e: AppendPathSegArc,  # 62
    0x3f: AppendPathSegPointTurn,  # 63
    0x40: TrimPath,  # 64
    0x41: ExecutePath,  # 65
    0x42: DockWithObject,  # 66
    0x43: AbortDocking,  # 67
    0x44: PlaceObjectOnGround,  # 68
    0x45: SetOrigin,  # 69
    0x46: StartControllerTestMode,  # 70
    0x47: ControllerGains,  # 71
    0x48: DockingErrorSignal,  # 72
    0x49: SetCarryState,  # 73
    0x4a: IMURequest,  # 74
    0x4b: SyncTime,  # 75
    0x4c: EnableCamera,  # 76
    0x4e: ObjectBeingCarried,  # 78
    0x4f: CheckLiftLoad,  # 79
    0x50: EnableMotorPower,  # 80
    0x51: SetMotionModelParams,  # 81
    0x52: EnterSleepMode,  # 82
    0x53: PowerState,  # 83
    0x54: SetCliffDetectThreshold,  # 84
    0x55: EnableReadToolCodeMode,  # 85
    0x57: SetCameraParams,  # 87
    0x58: StartMotorCalibration,  # 88
    0x59: RollActionParams,  # 89
    0x5a: CameraFOVInfo,  # 90
    0x60: EnableStopOnCliff,  # 96
    0x61: ForceDelocalizeSimulatedRobot,  # 97
    0x62: ObjectConnectionStateToRobot,  # 98
    0x63: EnableBraceWhenFalling,  # 99
    0x64: SetRobotVolume,  # 100
    0x65: GenerateTestTone,  # 101
    0x66: EnableColorImages,  # 102
    0x80: RequestCrashReports,  # 128
    0x81: NvStorageOp,  # 129
    0x82: EnableWiFiTelemetry,  # 130
    0x89: DebugSetRTTO,  # 137
    0x8d: AbortAnimation,  # 141
    0x8e: OutputAudio,  # 142
    0x8f: OutputSilence,  # 143
    0x91: RecordHeading,  # 145
    0x92: TurnToRecordedHeading,  # 146
    0x93: AnimHead,  # 147
    0x94: AnimLift,  # 148
    0x95: AnimEvent,  # 149
    0x96: AnimEventToRTIP,  # 150
    0x97: DisplayImage,  # 151
    0x98: AnimBackpackLights,  # 152
    0x99: AnimBody,  # 153
    0x9a: EndAnimation,  # 154
    0x9b: StartAnimation,  # 155
    0x9f: InitAnimController,  # 159
    0xa0: SetAppRunID,  # 160
    0xa1: TestState,  # 161
    0xa2: EnterFactoryTestMode,  # 162
    0xa3: DisplayNumber,  # 163
    0xa4: BodyStorageContents,  # 164
    0xa5: BodySerialNumber,  # 165
    0xa9: ShutdownRobot,  # 169
    0xaa: AppConnectConfigString,  # 170
    0xab: AppConnectConfigFlags,  # 171
    0xac: AppConnectConfigIPInfo,  # 172
    0xad: AppConnectGetRobotIP,  # 173
    0xae: WifiOff,  # 174
    0xaf: FirmwareUpdate,  # 175
    0xb0: DebugData,  # 176
    0xb1: PrintText,  # 177
    0xb2: MainCycleTimeError,  # 178
    0xb3: GoalPose,  # 179
    0xb4: ObjectMoved,  # 180
    0xb5: ObjectStoppedMoving,  # 181
    0xb6: ObjectTapped,  # 182
    0xb7: DataDump,  # 183
    0xb8: PickAndPlaceResult,  # 184
    0xb9: ObjectTapFiltered,  # 185
    0xba: RampTraverseStart,  # 186
    0xbb: RampTraverseComplete,  # 187
    0xbc: BridgeTraverseStart,  # 188
    0xbd: BridgeTraverseComplete,  # 189
    0xbe: TimeProfileStat,  # 190
    0xbf: IMUDataChunk,  # 191
    0xc0: CliffEvent,  # 192
    0xc1: PotentialCliff,  # 193
    0xc2: RobotDelocalized,  # 194
    0xc3: RobotPoked,  # 195
    0xc4: AcknowledgeAction,  # 196
    0xc5: MovingLiftPostDock,  # 197
    0xc6: PathFollowingEvent,  # 198
    0xc7: IMURawDataChunk,  # 199
    0xc8: DefaultCameraParams,  # 200
    0xc9: HardwareInfo,  # 201
    0xca: AnimationStarted,  # 202
    0xcb: AnimationEnded,  # 203
    0xcd: NvStorageOpResult,  # 205
    0xce: ObjectPowerLevel,  # 206
    0xcf: CrashReport,  # 207
    0xd0: ObjectConnectionState,  # 208
    0xd1: MotorCalibration,  # 209
    0xd2: FWVersionInfo,  # 210
    0xd3: DockingStatus,  # 211
    0xd4: RobotStopped,  # 212
    0xd5: AnimationEvent,  # 213
    0xd6: FactoryTestParameter,  # 214
    0xd7: ObjectUpAxisChanged,  # 215
    0xd8: MotorAutoEnabled,  # 216
    0xd9: RobotErrorReport,  # 217
    0xda: LiftLoad,  # 218
    0xdb: ButtonPressed,  # 219
    0xdc: IMUTemperature,  # 220
    0xdd: FallingStarted,  # 221
    0xde: FallingStopped,  # 222
    0xec: WiFiFlashID,  # 236
    0xed: BodyInfo,  # 237
    0xee: FirmwareSignature,  # 238
    0xef: FirmwareUpdateResult,  # 239
    0xf0: RobotState,  # 240
    0xf1: AnimationState,  # 241
    0xf2: ImageChunk,  # 242
    0xf3: ObjectAvailable,  # 243
    0xf4: ImageImuData,  # 244
    0xf5: ObjectAccel,  # 245
}


PACKETS_BY_GROUP: dict[str, set[int]] = {
    "anim": {
        0x8d,  # AbortAnimation
        0x91,  # RecordHeading
        0x92,  # TurnToRecordedHeading
        0x93,  # AnimHead
        0x94,  # AnimLift
        0x95,  # AnimEvent
        0x96,  # AnimEventToRTIP
        0x98,  # AnimBackpackLights
        0x99,  # AnimBody
        0x9a,  # EndAnimation
        0x9b,  # StartAnimation
        0xca,  # AnimationStarted
        0xcb,  # AnimationEnded
        0xd5,  # AnimationEvent
    },
    "audio": {
        0x64,  # SetRobotVolume
        0x8e,  # OutputAudio
        0x8f,  # OutputSilence
    },
    "camera": {
        0x0b,  # SetHeadLight
        0x4c,  # EnableCamera
        0x57,  # SetCameraParams
        0x5a,  # CameraFOVInfo
        0x66,  # EnableColorImages
        0xc8,  # DefaultCameraParams
    },
    "debug": {
        0xb0,  # DebugData
        0xb1,  # PrintText
        0xb2,  # MainCycleTimeError
        0xb7,  # DataDump
        0xbe,  # TimeProfileStat
    },
    "display": {
        0x97,  # DisplayImage
    },
    "docking": {
        0x42,  # DockWithObject
        0x43,  # AbortDocking
        0x44,  # PlaceObjectOnGround
        0x48,  # DockingErrorSignal
        0x49,  # SetCarryState
        0x4f,  # CheckLiftLoad
        0x55,  # EnableReadToolCodeMode
        0x59,  # RollActionParams
        0xb8,  # PickAndPlaceResult
        0xba,  # RampTraverseStart
        0xbb,  # RampTraverseComplete
        0xbc,  # BridgeTraverseStart
        0xbd,  # BridgeTraverseComplete
        0xc5,  # MovingLiftPostDock
        0xd3,  # DockingStatus
        0xda,  # LiftLoad
    },
    "factory": {
        0x06,  # KillBodyCode
        0x07,  # SetBodyRadioMode
        0x0e,  # ReadBodyStorage
        0x0f,  # WriteBodyStorage
        0x12,  # SendDTMCommand
        0x24,  # GetBodySerialNumber
        0x46,  # StartControllerTestMode
        0x47,  # ControllerGains
        0xa1,  # TestState
        0xa2,  # EnterFactoryTestMode
        0xa3,  # DisplayNumber
        0xa4,  # BodyStorageContents
        0xa5,  # BodySerialNumber
        0xaa,  # AppConnectConfigString
        0xab,  # AppConnectConfigFlags
        0xac,  # AppConnectConfigIPInfo
        0xad,  # AppConnectGetRobotIP
        0xd6,  # FactoryTestParameter
        0xec,  # WiFiFlashID
    },
    "firmware": {
        0xaf,  # FirmwareUpdate
        0xef,  # FirmwareUpdateResult
    },
    "lights": {
        0x02,  # BackpackSetLayer
        0x03,  # LightStateCenter
        0x11,  # LightStateSide
    },
    "localization": {
        0x45,  # SetOrigin
        0x4e,  # ObjectBeingCarried
        0x61,  # ForceDelocalizeSimulatedRobot
        0xc2,  # RobotDelocalized
        0xc3,  # RobotPoked
        0xdd,  # FallingStarted
        0xde,  # FallingStopped
    },
    "motors": {
        0x32,  # DriveWheels
        0x33,  # DriveArc
        0x34,  # MoveLift
        0x35,  # MoveHead
        0x36,  # SetLiftHeight
        0x37,  # SetHeadAngle
        0x38,  # HeadAngleUpdate
        0x39,  # TurnInPlace
        0x3a,  # TurnInPlaceAtAngularSpeed
        0x3b,  # StopAllMotors
        0x3c,  # ClearPath
        0x3d,  # AppendPathSegLine
        0x3e,  # AppendPathSegArc
        0x3f,  # AppendPathSegPointTurn
        0x40,  # TrimPath
        0x41,  # ExecutePath
        0x50,  # EnableMotorPower
        0x51,  # SetMotionModelParams
        0x58,  # StartMotorCalibration
        0x60,  # EnableStopOnCliff
        0xc4,  # AcknowledgeAction
        0xc6,  # PathFollowingEvent
        0xd1,  # MotorCalibration
        0xd8,  # MotorAutoEnabled
    },
    "nv": {
        0x81,  # NvStorageOp
        0xcd,  # NvStorageOpResult
    },
    "objects": {
        0x04,  # CubeLights
        0x05,  # ObjectConnect
        0x08,  # StreamObjectAccel
        0x0a,  # SetAccessoryDiscovery
        0x0c,  # SetCubeGamma
        0x10,  # CubeId
        0x62,  # ObjectConnectionStateToRobot
        0xb4,  # ObjectMoved
        0xb5,  # ObjectStoppedMoving
        0xb6,  # ObjectTapped
        0xb9,  # ObjectTapFiltered
        0xce,  # ObjectPowerLevel
        0xd0,  # ObjectConnectionState
        0xd7,  # ObjectUpAxisChanged
    },
    "state": {
        0xb3,  # GoalPose
        0xbf,  # IMUDataChunk
        0xc0,  # CliffEvent
        0xc1,  # PotentialCliff
        0xc7,  # IMURawDataChunk
        0xd4,  # RobotStopped
        0xd9,  # RobotErrorReport
        0xdc,  # IMUTemperature
        0xf0,  # RobotState
        0xf1,  # AnimationState
        0xf2,  # ImageChunk
        0xf3,  # ObjectAvailable
        0xf4,  # ImageImuData
        0xf5,  # ObjectAccel
    },
    "system": {
        0x01,  # AdjustTimestamp
        0x25,  # Enable
        0x4a,  # IMURequest
        0x4b,  # SyncTime
        0x52,  # EnterSleepMode
        0x53,  # PowerState
        0x54,  # SetCliffDetectThreshold
        0x63,  # EnableBraceWhenFalling
        0x65,  # GenerateTestTone
        0x80,  # RequestCrashReports
        0x82,  # EnableWiFiTelemetry
        0x89,  # DebugSetRTTO
        0x9f,  # InitAnimController
        0xa0,  # SetAppRunID
        0xa9,  # ShutdownRobot
        0xae,  # WifiOff
        0xc9,  # HardwareInfo
        0xcf,  # CrashReport
        0xd2,  # FWVersionInfo
        0xdb,  # ButtonPressed
        0xed,  # BodyInfo
        0xee,  # FirmwareSignature
    },
}
