"""

The fork's additions to the protocol declaration.

``pycozmo/protocol_declaration.py`` is upstream's declaration, kept verbatim so that upstream changes rebase without
conflicts. Its last lines pass its ``PROTOCOL`` to ``extend()``, which applies the fork's changes to upstream's
declarations and adds the enumerations and packets that the fork declares, after upstream's.
``pycozmo/protocol_encoder.py`` is generated from the result with ``python -m pycozmo.tools.protocol_generator``.

When upstream declares a message that the fork declares too, ``extend()`` raises ValueError: remove the fork's
declaration, or its change, once upstream's matches it.

"""

from .protocol_ast import Argument, BoolArgument, Command, Enum, EnumArgument, EnumMember, FArrayArgument, \
    FloatArgument, Int16Argument, Int32Argument, Packet, Protocol, StringArgument, UInt8Argument, UInt16Argument, \
    UInt32Argument, VArrayArgument


__all__ = [
    "ENUMS",
    "extend",
]


ANIM_EVENT = Enum("AnimEventType", members=[
    EnumMember("DEVICE_AUDIO_TRIGGER", 0),
    EnumMember("ENERGY_DRAINCUBE_END", 1),
    EnumMember("TAPPED_BLOCK", 2),
])
DOCK_ACTION = Enum("DockAction", members=[
    EnumMember("DA_PICKUP_LOW", 0),
    EnumMember("DA_PICKUP_HIGH", 1),
    EnumMember("DA_PLACE_HIGH", 2),
    EnumMember("DA_PLACE_LOW", 3),
    EnumMember("DA_PLACE_LOW_BLIND", 4),
    EnumMember("DA_ROLL_LOW", 5),
    EnumMember("DA_DEEP_ROLL_LOW", 6),
    EnumMember("DA_POST_DOCK_ROLL", 7),
    EnumMember("DA_FACE_PLANT", 8),
    EnumMember("DA_POP_A_WHEELIE", 9),
    EnumMember("DA_ALIGN", 10),
    EnumMember("DA_ALIGN_SPECIAL", 11),
    EnumMember("DA_RAMP_ASCEND", 12),
    EnumMember("DA_RAMP_DESCEND", 13),
    EnumMember("DA_CROSS_BRIDGE", 14),
])
DOCKING_METHOD = Enum("DockingMethod", members=[
    EnumMember("BLIND_DOCKING", 0),
    EnumMember("TRACKER_DOCKING", 1),
    EnumMember("HYBRID_DOCKING", 2),
    EnumMember("EVEN_BLINDER_DOCKING", 3),
])
DOCKING_RESULT = Enum("DockingResult", members=[
    EnumMember("DOCK_UNKNOWN", 0),
    EnumMember("DOCK_INTERRUPTED", 1),
    EnumMember("DOCK_SUCCESS", 2),
    EnumMember("DOCK_SUCCESS_RETRY", 3),
    EnumMember("DOCK_SUCCESS_HANNS_MANEUVER", 4),
    EnumMember("DOCK_FAILURE", 5),
    EnumMember("DOCK_FAILURE_TOO_LONG_WITHOUT_BLOCKPOSE", 6),
    EnumMember("DOCK_FAILURE_TOO_HIGH", 7),
    EnumMember("DOCK_FAILURE_RETRY", 8),
])
CARRY_STATE = Enum("CarryState", members=[
    EnumMember("CARRY_NONE", 0),
    EnumMember("CARRY_1_BLOCK", 1),
    EnumMember("CARRY_2_BLOCK", 2),
])

#: Enumerations that the fork declares.
ENUMS = [
    ANIM_EVENT,
    DOCK_ACTION,
    DOCKING_METHOD,
    DOCKING_RESULT,
    CARRY_STATE,
]


def _packets(motor_id_enum: Enum) -> list[Packet]:
    """ Packets that the fork declares. """
    return [
        Command(0x0c, "SetCubeGamma", group="objects", arguments=[
            UInt8Argument("gamma", description="Gamma of the cube LEDs; the original application sets 0x80."),
        ]),
        # Docking: the robot's own controller drives to a marker reported each frame by
        # DockingErrorSignal, then lifts, places or rolls (layouts recovered for firmware 2381,
        # not yet validated on hardware).
        Command(0x42, "DockWithObject", group="docking", arguments=[
            UInt32Argument("reserved", description="Observed as 0."),
            FloatArgument("speed_mmps", default=60.0),
            FloatArgument("accel_mmps2", default=200.0),
            FloatArgument("decel_mmps2", default=500.0),
            EnumArgument("action", DOCK_ACTION),
            BoolArgument("do_lift_load_check"),
            UInt8Argument("num_retries"),
            EnumArgument("docking_method", DOCKING_METHOD),
            BoolArgument("back_up_while_lifting_cube"),
        ]),
        Command(0x43, "AbortDocking", group="docking"),
        Command(0x48, "DockingErrorSignal", group="docking", arguments=[
            UInt32Argument("timestamp", description="Robot timestamp of the image the marker was seen in."),
            FloatArgument("x_dist_err_mm",
                          description="Marker distance ahead of the robot, minus a placement offset."),
            FloatArgument("y_hor_err_mm",
                          description="Marker lateral offset (left positive), plus a placement offset."),
            FloatArgument("z_height_mm", description="Marker height."),
            FloatArgument("angle_err_rad", description="Marker yaw error; 0 when facing it squarely."),
            BoolArgument("is_approximate"),
            BoolArgument("did_tracking_succeed"),
        ]),
        Command(0x49, "SetCarryState", group="docking", arguments=[
            EnumArgument("state", CARRY_STATE),
        ]),
        Command(0x4f, "CheckLiftLoad", group="docking"),
        Command(0x95, "AnimEvent", group="anim", arguments=[
            EnumArgument("event_id", ANIM_EVENT, data_type=UInt8Argument(),
                         description="Echoed back by the robot in AnimationEvent when played."),
        ]),
        Command(0xb8, "PickAndPlaceResult", group="docking", arguments=[
            UInt32Argument("timestamp"),
            BoolArgument("did_succeed"),
            EnumArgument("result", DOCKING_RESULT),
            UInt8Argument("block_status"),
        ]),
        Command(0xc5, "MovingLiftPostDock", group="docking", arguments=[
            UInt8Argument("value"),
        ]),
        Command(0xd3, "DockingStatus", group="docking", arguments=[
            UInt32Argument("timestamp"),
            UInt8Argument("status"),
        ]),
        Command(0xd5, "AnimationEvent", group="anim", arguments=[
            UInt32Argument("timestamp", description="Robot time in ms when the event was played."),
            UInt8Argument("anim_id", description="Tag of the animation, as sent with StartAnimation."),
            EnumArgument("event_id", ANIM_EVENT, data_type=UInt8Argument()),
        ]),
        Command(0xda, "LiftLoad", group="docking", arguments=[
            BoolArgument("has_load"),
        ]),
        # Messages of the original application that PyCozmo did not declare (docs/specs/protocol-gaps.md). The layout
        # comes from the original application; the fields are named only where the name of the message says what they
        # are, and the others are unknown. The meaning of these messages was not validated: some are for the factory
        # or for tests and must not be sent to a robot.
        Command(0x01, "AdjustTimestamp", group="system", arguments=[
            UInt32Argument("timestamp"),
        ]),
        Command(0x02, "BackpackSetLayer", group="lights", arguments=[
            UInt8Argument("layer"),
        ]),
        Command(0x06, "KillBodyCode", group="factory"),
        Command(0x07, "SetBodyRadioMode", group="factory", arguments=[
            UInt8Argument("radio_mode"),
            UInt8Argument("wifi_channel"),
        ]),
        Command(0x0e, "ReadBodyStorage", group="factory", arguments=[
            UInt8Argument("unknown0"),
            UInt8Argument("unknown1"),
        ]),
        Command(0x12, "SendDTMCommand", group="factory", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            Int32Argument("unknown2"),
            Int32Argument("unknown3"),
        ]),
        Command(0x24, "GetBodySerialNumber", group="factory"),
        Command(0x38, "HeadAngleUpdate", group="motors", arguments=[
            FloatArgument("angle_rad"),
        ]),
        Command(0x3a, "TurnInPlaceAtAngularSpeed", group="motors", arguments=[
            FloatArgument("speed_rad_per_sec"),
            FloatArgument("accel_rad_per_sec2"),
        ]),
        Command(0x44, "PlaceObjectOnGround", group="docking", arguments=[
            FloatArgument("unknown0"),
            FloatArgument("unknown1"),
            FloatArgument("unknown2"),
            FloatArgument("unknown3"),
            FloatArgument("unknown4"),
            FloatArgument("unknown5"),
            BoolArgument("unknown6"),
        ]),
        Command(0x46, "StartControllerTestMode", group="factory", arguments=[
            Int32Argument("p1"),
            Int32Argument("p2"),
            Int32Argument("p3"),
            UInt8Argument("mode"),
        ]),
        Command(0x47, "ControllerGains", group="factory", arguments=[
            FloatArgument("kp"),
            FloatArgument("ki"),
            FloatArgument("kd"),
            FloatArgument("max_integral_error"),
            UInt8Argument("controller"),
        ]),
        Command(0x4a, "IMURequest", group="system", arguments=[
            UInt32Argument("length_ms", description="Duration of the stream of IMURawDataChunk, in milliseconds."),
        ]),
        Command(0x4e, "ObjectBeingCarried", group="localization", arguments=[
            UInt32Argument("object_id"),
            BoolArgument("carried"),
        ]),
        Command(0x50, "EnableMotorPower", group="motors", arguments=[
            EnumArgument("motor_id", motor_id_enum, data_type=UInt8Argument()),
            BoolArgument("enable"),
        ]),
        Command(0x51, "SetMotionModelParams", group="motors", arguments=[
            FloatArgument("slip_factor"),
        ]),
        Command(0x52, "EnterSleepMode", group="system"),
        Command(0x53, "PowerState", group="system", arguments=[
            Int32Argument("v_bat_fixed"),
            Int32Argument("v_ext_fixed"),
            Int32Argument("unused"),
            UInt8Argument("battery_level"),
            BoolArgument("on_charger"),
            BoolArgument("is_charging"),
            UInt8Argument("operating_mode"),
            BoolArgument("charger_oos"),
        ]),
        Command(0x54, "SetCliffDetectThreshold", group="system", arguments=[
            UInt16Argument("threshold"),
        ]),
        Command(0x55, "EnableReadToolCodeMode", group="docking", arguments=[
            FloatArgument("unknown0"),
            FloatArgument("unknown1"),
            BoolArgument("unknown2"),
        ]),
        Command(0x59, "RollActionParams", group="docking", arguments=[
            FloatArgument("lift_height_mm"),
            FloatArgument("drive_speed_mmps"),
            FloatArgument("drive_accel_mmps2"),
            UInt32Argument("drive_duration_ms"),
            FloatArgument("back_up_dist_mm"),
        ]),
        Command(0x5a, "CameraFOVInfo", group="camera", arguments=[
            FloatArgument("unknown0"),
            FloatArgument("unknown1"),
        ]),
        Command(0x61, "ForceDelocalizeSimulatedRobot", group="localization"),
        Command(0x62, "ObjectConnectionStateToRobot", group="objects", arguments=[
            UInt32Argument("object_id"),
            UInt32Argument("factory_id"),
            Int32Argument("object_type"),
            BoolArgument("connected"),
        ]),
        Command(0x63, "EnableBraceWhenFalling", group="system", arguments=[
            BoolArgument("enable"),
        ]),
        Command(0x65, "GenerateTestTone", group="system"),
        Command(0x80, "RequestCrashReports", group="system", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0x82, "EnableWiFiTelemetry", group="system"),
        Command(0x89, "DebugSetRTTO", group="system", arguments=[
            UInt16Argument("unknown0"),
        ]),
        Command(0x96, "AnimEventToRTIP", group="anim", arguments=[
            UInt8Argument("unknown0"),
            UInt8Argument("unknown1"),
        ]),
        Command(0xa2, "EnterFactoryTestMode", group="factory", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
        ]),
        Command(0xa3, "DisplayNumber", group="factory", arguments=[
            UInt32Argument("unknown0"),
            UInt8Argument("unknown1"),
            UInt8Argument("unknown2"),
            UInt8Argument("unknown3"),
        ]),
        Command(0xa5, "BodySerialNumber", group="factory", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0xab, "AppConnectConfigFlags", group="factory", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            Int16Argument("unknown2"),
            UInt8Argument("unknown3"),
            UInt8Argument("unknown4"),
            UInt8Argument("unknown5"),
            UInt8Argument("unknown6"),
            UInt8Argument("unknown7"),
            UInt8Argument("unknown8"),
            UInt8Argument("unknown9"),
        ]),
        Command(0xac, "AppConnectConfigIPInfo", group="factory", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            Int32Argument("unknown2"),
            UInt8Argument("unknown3"),
        ]),
        Command(0xad, "AppConnectGetRobotIP", group="factory", arguments=[
            UInt8Argument("unknown0"),
        ]),
        Command(0xb2, "MainCycleTimeError", group="debug", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            Int32Argument("unknown2"),
            Int32Argument("unknown3"),
        ]),
        Command(0xba, "RampTraverseStart", group="docking", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0xbb, "RampTraverseComplete", group="docking", arguments=[
            UInt32Argument("unknown0"),
            BoolArgument("unknown1"),
        ]),
        Command(0xbc, "BridgeTraverseStart", group="docking", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0xbd, "BridgeTraverseComplete", group="docking", arguments=[
            UInt32Argument("unknown0"),
            BoolArgument("unknown1"),
        ]),
        Command(0xc0, "CliffEvent", group="state", arguments=[
            UInt32Argument("timestamp"),
            UInt8Argument("detected_flags"),
            BoolArgument("did_stop_for_cliff"),
        ]),
        Command(0xc1, "PotentialCliff", group="state"),
        Command(0xd4, "RobotStopped", group="state", arguments=[
            UInt8Argument("unknown0"),
        ]),
        Command(0xd6, "FactoryTestParameter", group="factory", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0xd9, "RobotErrorReport", group="state", arguments=[
            UInt32Argument("unknown0"),
            BoolArgument("unknown1"),
        ]),
        Command(0xdc, "IMUTemperature", group="state", arguments=[
            FloatArgument("temperature_degc"),
        ]),
        Command(0xec, "WiFiFlashID", group="factory", arguments=[
            UInt32Argument("unknown0"),
        ]),
        Command(0xc7, "IMURawDataChunk", group="state", arguments=[
            Int16Argument("gyro_x", description="Raw value."),
            Int16Argument("gyro_y", description="Raw value."),
            Int16Argument("gyro_z", description="Raw value."),
            Int16Argument("accel_x", description="Raw value, about 10450 for 1 g."),
            Int16Argument("accel_y", description="Raw value, about 10450 for 1 g."),
            Int16Argument("accel_z", description="Raw value, about 10450 for 1 g."),
            UInt8Argument("order"),
            UInt8Argument("timestamp"),
        ]),
        # Messages with arrays and strings, read from the unpacking functions of the original application
        # (docs/specs/protocol-gaps.md). Arrays and strings have a length on 1 byte.
        Command(0x0f, "WriteBodyStorage", group="factory", arguments=[
            UInt8Argument("unknown0"),
            VArrayArgument("data", data_type=UInt8Argument(), length_type=UInt8Argument()),
        ]),
        Command(0xa0, "SetAppRunID", group="system", arguments=[
            FArrayArgument("unknown0", data_type=UInt32Argument(), length=4),
        ]),
        Command(0xa1, "TestState", group="factory", arguments=[
            FArrayArgument("unknown0", data_type=UInt32Argument(), length=4),
            FArrayArgument("unknown1", data_type=UInt32Argument(), length=4),
            Int16Argument("unknown2"),
            FArrayArgument("unknown3", data_type=UInt16Argument(), length=3),
            FArrayArgument("unknown4", data_type=UInt16Argument(), length=3),
            UInt8Argument("unknown5"),
            UInt8Argument("unknown6"),
            UInt8Argument("unknown7"),
        ]),
        Command(0xa4, "BodyStorageContents", group="factory", arguments=[
            UInt8Argument("unknown0"),
            UInt8Argument("unknown1"),
            VArrayArgument("data", data_type=UInt8Argument(), length_type=UInt8Argument()),
        ]),
        Command(0xaa, "AppConnectConfigString", group="factory", arguments=[
            UInt8Argument("unknown0"),
            FArrayArgument("unknown1", data_type=UInt8Argument(), length=16),
        ]),
        Command(0xb1, "PrintText", group="debug", arguments=[
            UInt8Argument("unknown0"),
            StringArgument("text", length_type=UInt8Argument()),
        ]),
        Command(0xb3, "GoalPose", group="state", arguments=[
            FloatArgument("unknown0"),
            FloatArgument("unknown1"),
            FloatArgument("unknown2"),
            FloatArgument("unknown3"),
            UInt32Argument("unknown4"),
            BoolArgument("unknown5"),
        ]),
        Command(0xb7, "DataDump", group="debug", arguments=[
            UInt32Argument("unknown0"),
            VArrayArgument("data", data_type=UInt8Argument(), length_type=UInt8Argument()),
        ]),
        Command(0xbe, "TimeProfileStat", group="debug", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            BoolArgument("unknown2"),
            StringArgument("name", length_type=UInt8Argument()),
        ]),
        Command(0xbf, "IMUDataChunk", group="state", arguments=[
            FArrayArgument("a_x", data_type=FloatArgument(), length=8),
            FArrayArgument("a_y", data_type=FloatArgument(), length=8),
            FArrayArgument("a_z", data_type=FloatArgument(), length=8),
            FArrayArgument("g_x", data_type=FloatArgument(), length=8),
            FArrayArgument("g_y", data_type=FloatArgument(), length=8),
            FArrayArgument("g_z", data_type=FloatArgument(), length=8),
            UInt8Argument("seq_id"),
            UInt8Argument("chunk_id"),
            UInt8Argument("total_num_chunks"),
        ]),
        Command(0xc8, "DefaultCameraParams", group="camera", arguments=[
            FloatArgument("unknown0"),
            FloatArgument("unknown1"),
            UInt16Argument("unknown2"),
            Int16Argument("unknown3"),
            FArrayArgument("unknown4", data_type=UInt8Argument(), length=17),
        ]),
        Command(0xcf, "CrashReport", group="system", arguments=[
            UInt32Argument("unknown0"),
            Int16Argument("unknown1"),
            UInt8Argument("unknown2"),
            VArrayArgument("dump", data_type=UInt32Argument(), length_type=UInt8Argument()),
        ]),
        Command(0xd2, "FWVersionInfo", group="system", arguments=[
            UInt32Argument("unknown0"),
            Int32Argument("unknown1"),
            Int32Argument("unknown2"),
            FArrayArgument("unknown3", data_type=UInt8Argument(), length=16),
            FArrayArgument("unknown4", data_type=UInt8Argument(), length=16),
        ]),
    ]


def _packet(protocol: Protocol, name: str) -> Packet:
    for packet in protocol.packets:
        if packet.name == name:
            return packet
    raise ValueError("Upstream does not declare {} any more: update pycozmo/protocol_declaration_fork.py.".format(name))


def _argument(packet: Packet, name: str) -> Argument:
    for argument in packet.arguments:
        if argument.name == name:
            return argument
    raise ValueError("Upstream's {} has no {} argument any more: update pycozmo/protocol_declaration_fork.py.".format(
        packet.name, name))


def _replace_arguments(protocol: Protocol, packet_name: str, names: list[str], arguments: list[Argument]) -> None:
    """ Replace consecutive arguments of an upstream packet. """
    packet = _packet(protocol, packet_name)
    index = packet.arguments.index(_argument(packet, names[0]))
    if [argument.name for argument in packet.arguments[index:index + len(names)]] != names:
        raise ValueError("Upstream changed the arguments of {}: update pycozmo/protocol_declaration_fork.py.".format(
            packet_name))
    packet.arguments[index:index + len(names)] = arguments


def _change_upstream_declarations(protocol: Protocol) -> None:
    """ The fork's changes to upstream's declarations. """
    # Unknown fields named after the C# code of the original application (proposed upstream).
    _replace_arguments(protocol, "TurnInPlace", ["unknown4", "unknown5"], [UInt16Argument("num_half_revolutions")])
    _replace_arguments(protocol, "AppendPathSegPointTurn", ["unknown"], [BoolArgument("use_shortest_direction")])
    _replace_arguments(protocol, "SetOrigin", ["unknown0"], [UInt32Argument("timestamp")])
    _replace_arguments(protocol, "SetOrigin", ["unknown5"], [FloatArgument("pose_angle_rad", default=-0.0)])
    _replace_arguments(protocol, "HardwareInfo", ["unknown1", "unknown2"], [UInt16Argument("hw_version")])
    _argument(_packet(protocol, "FirmwareSignature"), "unknown").name = "robot_id"
    # Animation keyframes: the duration limit, and a body motion that drives straight by default.
    _argument(_packet(protocol, "AnimHead"), "duration_ms").description = "Time to reach the angle. Up to 65535 ms."
    _argument(_packet(protocol, "AnimLift"), "duration_ms").description = "Time to reach the height. Up to 65535 ms."
    radius = _argument(_packet(protocol, "AnimBody"), "radius_mm")
    radius.default = 0x7fff
    radius.description = "0x7fff drives straight, 0 turns in place, any other value drives an arc."


def extend(protocol: Protocol) -> None:
    """ Apply the fork's changes to upstream's protocol declaration and add the fork's declarations to it. """
    _change_upstream_declarations(protocol)
    enum_names = {enum.name for enum in protocol.enums}
    packet_ids = {packet.id for packet in protocol.packets if packet.id is not None}
    packet_names = {packet.name for packet in protocol.packets}
    for enum in ENUMS:
        if enum.name in enum_names:
            raise ValueError("Upstream declares {} too: remove it from pycozmo/protocol_declaration_fork.py.".format(
                enum.name))
    motor_id_enum = next(enum for enum in protocol.enums if enum.name == "MotorID")
    packets = _packets(motor_id_enum)
    for packet in packets:
        if packet.name in packet_names or packet.id in packet_ids:
            raise ValueError("Upstream declares {} (0x{:02x}) too: remove it from "
                             "pycozmo/protocol_declaration_fork.py.".format(packet.name, packet.id or 0))
    protocol.enums.extend(ENUMS)
    protocol.packets.extend(packets)
