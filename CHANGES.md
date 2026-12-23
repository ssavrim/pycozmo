Revision History
================

Unreleased
----------
- Merged upstream PyCozmo up to da6d40a (0.10.0 and #116 to #143), listed below. What upstream now covers is
    removed from the fork, or follows upstream's names. Breaking changes:
    - `pycozmo.vision` is upstream's motion detection (`Client.vision`). The fork's `FaceVision` moved to
      `pycozmo.face_vision`.
    - `RobotState.lift_height_rad` is now `lift_angle_rad`, and `EnableAnimationState` is `InitAnimController`.
    - `pycozmo.behavior` is upstream's package. The fork's behavior configurations and reaction trigger manager are
      its modules `config` and `reaction_trigger`; `pycozmo.behavior` still exports the same names.
    - `Client.drive_wheels()` accelerations no longer accept None.
    - `pycozmo.brain.BEHAVIOR_TIMEOUT` is replaced by `Behavior.max_runtime`.
- Merged upstream PyCozmo up to fa68171 (#93, #145 to #147): the off-line animation renderer and `pycozmo_render`,
    faster display image encoding and an ImageDecoder fix. In the fork, the renderer scales the backpack light colors
    of clips, which are fractions of the full intensity, to 0-255 with the new `AnimLight.rgb()`.
- Fixed pings being held back while the send window is full, in the fork's transport, which could make the robot
    drop the connection. As in upstream, they are sent right away.
- `Brain(motion=True)` lets the brain drive: off the charger, toward motion and to pounce on it. It is off by default,
    unlike in upstream. The behaviors that drive use leases, check the robot state and the known table edges first, and
    stop when they are interrupted; no behavior plays wheel keyframes. A reaction to a cliff, a pickup or a fall is
    never disabled by a running behavior.
- Merged upstream PyCozmo up to f77b84d (#94, #148, #149): `Client.play_anim()` and `play_anim_group()` now play the
    sound of animations, also in the behaviors and the MCP server. Set `Client.anim_audio_mixer` to None to mute them.
    `pycozmo.anim_audio` is now upstream's module. The fork's `AnimAudioRenderer`, which also applies the settings of
    the sound banks, moved to `pycozmo.wwise_audio`. `Client` uses it, and falls back to upstream's `AnimAudioMixer`
    if it cannot load the sound banks or finds no event in them. Without the WWise Vorbis codebooks, animations play without these sounds.
- Fixed `Dispatcher.wait_for()` leaving its handler registered after a timeout.
- WEM audio is decoded by the built-in decoder of `pycozmo.audiokinetic` instead of an external vgmstream-cli:
    `audio.load_wem()`, `Client.play_wem()`, the animation sound renderer and the validation tool's sound test.
    `VgmstreamDecoder`, the `decoder` arguments of `AnimAudioRenderer`, `audio.load_wem()` and `Client.play_wem()`
    and the validation tool's `--vgmstream` option are removed; add `audio.decode_wem()`. WWise Vorbis needs the
    codebooks of `pycozmo_resources download`, and the error names that command when they are missing.
    `audio.load_wem()` now resamples to 22,320 Hz like `load_wav()`, instead of 22,050 Hz. Looped media that have a
    loop region (`smpl` chunk), such as the singing notes and the dizzy loops, repeat that region as in WWise instead
    of the whole file.
- Merged upstream PyCozmo up to 56e8aa7 (#109 to #112). The fork's tools moved into `pycozmo.tools` too:
    `pycozmo_mcp` and `pycozmo_tts_dataset` are installed as commands, and the robot validation and marker evaluation
    tools are run with `python -m pycozmo.tools.validate` and `python -m pycozmo.tools.markers_eval`.
    `Client.set_object_connection(factory_id, slot=1)` takes the object slot 0-3 instead of the `connect` flag (the
    default sends the same byte as `connect=True`; factory ID 0 frees the slot). `MotorAutoEnabled` was already
    declared by the fork; upstream's head and lift motor enabled state and events only report it and drive nothing.
- Rebased on upstream PyCozmo of 2026-12-21. The fork follows upstream's names: `pycozmo.objects`, `DriveArc`
    (0x33, formerly `TurnInPlaceAtSpeed`) and `AnimBody.radius_mm` (formerly `curvature_radius_mm`, still 0x7fff,
    straight, by default). Audio uses upstream's `audio.encode_sample()` (the animation sounds too) and `load_wav()`
    resampling to 22,320 Hz. Our continuous angular turn is now `Client.turn_in_place_at_angular_speed()`, since
    upstream's `Client.turn_in_place()` turns by an angle. Upstream's new motion methods go through the motion
    safety of the fork. Host-side head and lift variability is kept. The WWise Vorbis codebooks are kept in
    `$PYCOZMO_DIR/wwise`, out of the prepared resources, and `pycozmo_resources.py download` only fetches them.
- Transport (#33) retries the outstanding window oldest first after 100 ms and every 33.3 ms thereafter.
    Partial acknowledgments preserve packet age, missed retries are skipped and stops retain priority.
    Clarify the outbound frame limit and the larger receive buffer. Verified offline only.
- Add tools/pycozmo_tts_dataset.py and pycozmo.speech_capture: rebuild the audio that the Cozmo app streams
    to the robot from pcap captures, cut it into utterances and write a speech dataset in LJSpeech format
    (docs/tts_dataset.md). Add pycozmo.audio.u_law_decoding() and cozmo_to_pcm(), the inverse of the
    robot audio encoding.
- Transport (audit #28): `StopAllMotors` has a reserved slot in the send window, goes before unsent commands and
    discards the queued motion and path commands; unacknowledged packets are resent even when no acknowledgement was
    ever received, and frames of a split batch carry the sequence number of their own last packet. An acknowledgement is
    not proof that the motors stopped (docs/architecture.md).
- Transport (audit #28): send errors are logged instead of silently ignored, and a packet that cannot be serialized is
    dropped instead of blocking the ones after it. A client ignores frames outside of a session, engine-only frame types
    and acknowledgements of packets never sent; packets of a closed session are not dispatched. A packet cannot be read
    past its declared length, malformed frames raise `ValueError` instead of failing an assertion, and a packet that
    cannot be decoded is not acknowledged, so that it is sent again. The protocol still has no authentication.
- `Client` motion (audit #28), including upstream's `drive_straight`, `drive_arc`, `turn_in_place` and
    `turn_in_place_at_speed`: values that are not finite raise `ValueError`, and speeds, accelerations, head angle,
    lift height and durations are limited (a `drive_wheels` duration to 10 s; the motors are also stopped when the wait
    is interrupted). `drive_wheels` and `turn_in_place_at_angular_speed` take an optional `lease`, after which the
    motors stop unless another wheel command came; without it or a duration, the wheels still run until stopped. `disconnect` and `stop`
    stop the wheels and paths started by the client. Add `Client.state_age`.
- `Client.go_to_pose` (audit #28) goes at most 300 mm and 20 s (new `timeout`), needs a fresh robot state without a
    cliff, pick up or known edge in the way, and raises `InvalidOperation` or `Timeout` instead of waiting forever.
- Animations (audit #28): a clip is limited to 30 s and to the animation keyframe packets, and a full queue raises
    `NoSpace` instead of dropping frames. A clip that moves the wheels is refused without a fresh and safe robot state,
    and is cancelled when the state stops being safe, the calling thread exits or playback takes too long.
    `play_anim_ppclip(clip, supervised=True)` skips the state and thread checks for a caller that supervises the
    movement itself, for example to turn the robot back over.
- MCP server (audit #28): `drive`, `turn` and `play_animation` with `wheels` are refused, or stopped (`stopped_by`
    "stale state"), when the robot state is more than 0.5 s old. `stop` and `disconnect` also cancel the movements and
    animations asked before them that have not started, the checks are made when a movement starts, and a wheel
    animation also stops near a known edge. Limits that are not positive finite numbers are refused.
- Table edges (audit #28): `TableMemory` and `CliffRetreat` fail safe on values that are not finite (no turn, no room to
    drive or back up, and the retreat gives up).
- Resources (audit #28): `prepare` refuses an APK or OBB whose SHA-256 differs from the reference 3.4.0 package unless
    `allow_unverified` (`--allow-unverified`) is given, and checks and extracts a private copy of the input. The
    certificate check is not a signature verification (docs/specs/resources.md).
- Firmware update tool (audit #28): tools/pycozmo_update.py asks to type `yes` before updating, checks the size and the
    header of the .safe file, and fails on a missing or unexpected confirmation of the robot. The signatures and
    contents of the firmware are still not verified.
- CI installs the `mcp` extra, so that the tests with the MCP SDK run there, and limits the build jobs to 20 minutes.
- These safety and protocol changes were checked offline only, not on a robot.
- Safety (audit #28, P0-1): `Brain` requests firmware cliff protection before starting, requests an immediate motor
    stop on cliff/pickup/fall and on shutdown, cancels the running behavior, prioritizes safety reactions and checks
    their current posture before activation. Built-in animation behaviors no longer play wheel tracks, including
    in freeplay. Missing animation groups finish immediately; the heartbeat stops behaviors after 20 seconds.
    Verified offline only; stop delivery and physical safety remain unverified (docs/specs/reaction-triggers.md).
- Validation tool (audit #28, P1-8): closed stdin refuses confirmation; `--no-motion` uses an explicit allowlist of
    reviewed wheel-free tests, skipping wheel tests, Brain tests and unreviewed additions. Head/lift tests remain
    available under this option.
- Sound: `AnimationController` holds a frame of sound while more than 6000 bytes wait on the robot
    (`AnimationController.BUFFER_BYTES`). Spoken sentences still lost parts when the reports of the robot arrived late,
    as its buffer discards what does not fit.
- Sound: `AnimationController` keeps a lead of 7 frames instead of 14. A robot discarded most of a spoken sentence when
    more frames of sound were queued.
- MCP server: `turn` uses the angular speed command of the robot (`Client.turn_in_place_at_angular_speed`) and stops
    at the heading asked, with `turned_deg` in the answer. Wheel speeds computed from the width of the robot turned it
    by 38 of 90 degrees. `camera_image` and `find_markers` wait 2 s after the camera starts, whose first images are distorted
    (`Client.camera_settle_remaining`).
- The backpack lights of the animation clips are lit: their components are fractions of the full intensity, which were
    truncated to integers (`anim_encoder.AnimLight` now holds floats).
- Orientation: an inverted robot is reported `UPSIDE_DOWN` and no longer `ON_FACE`, and without the pitch a robot with
    its nose down is `ON_FACE` and no longer `ON_BACK`.
- MCP server: `play_animation` drives the wheels only with `wheels` true (by default its body motion and turn-to-heading
    keyframes are left out; with `wheels`, the checks of a drive apply and a pick up or a cliff stops it), and refuses
    an unknown group, or a group that cannot play now, at once instead of waiting 20 s; `stop` also cancels the animation
    and ends a drive, a turn or an animation in progress (`stopped_by` "stop"); a drive or a turn longer than the time
    limit reports the distance or angle actually allowed (`limited_by` "time"). The `mcp` extra now requires the SDK 2.x,
    which serves `stop` while another tool runs.
- `Client.play_anim_group` takes `allowed_types` like `play_anim`, and returns the name of the clip that plays (None
    when none plays).
- The MCP server uses the memory of the table edges (pycozmo.edges): it backs up only onto floor that the robot has driven
    over, drives forward only until a known edge, turns on the spot only clear of a known edge, and stops a backward move when
    the floor runs out (`--no-edge-guard` turns it off). `status` reports `known_edges` and `backup_room_mm`.
- The validation tool (tools/pycozmo_validate.py) writes on the screen of the robot what the operator has to do or to watch
    (lift me, wake a cube, table edge, hand under me...), with the head raised so that it can be read.
- Add an MCP server (pycozmo.mcp_server, tools/pycozmo_mcp.py, docs/specs/mcp-server.md; `pip install pycozmo[mcp]`) that
    lets an AI assistant connect to the robot, read its state, move the head and lift, drive and turn in short bounded steps
    that stop on a pick up or a cliff, light the backpack and the cubes, speak, play animations and get a camera image.
- Add pycozmo.edges (docs/specs/edges.md), ported from Cozmonaute: TableMemory remembers the drops that the cliff sensor saw
    and the floor that the robot stood on (observe, backup_room, can_turn, clear_ahead), and CliffRetreat is the reflex that
    backs off and turns away from a drop.
- Integrate the cube light animations and the markers in Brain: a cube that connects plays the animation `Connected`
    (`CubeLightManager`, `Brain.play_cube_animation`); with `Brain(cli, markers=True)`, a thread (`MarkerWatcher`) looks for
    markers in the camera images and a cube or the charger that appears posts `ObjectPositionUpdated`; a cube that moves
    posts `CubeMoved`. The detector no longer emits warnings on a collapsed frame.
- Declare the 13 remaining messages of the original application, which have arrays or strings (WriteBodyStorage,
    PrintText, DataDump, TimeProfileStat, IMUDataChunk, DefaultCameraParams, CrashReport, FWVersionInfo...), read from the
    unpacking functions of the original: a length on 1 byte for arrays and strings. All the messages of the original are now declared except FlashObjectIDs, which
    had no visible effect on a cube.
- Name the fields of the messages from the C# code of the application (CliffEvent, PowerState, IMURawDataChunk...), and
    of TurnInPlace (num_half_revolutions), AppendPathSegPointTurn (use_shortest_direction), SetOrigin (timestamp,
    pose_angle_rad), HardwareInfo (hw_version, one uint16 instead of two uint8) and FirmwareSignature (robot_id). The
    keywords unknown* of these fields no longer exist; the wire format is the same. IMUDataChunk and IMUTemperature hold
    floats.
- Declare 51 messages of the original application that PyCozmo did not (docs/specs/protocol-gaps.md): commands of the
    robot (TurnInPlaceAtAngularSpeed, IMURequest, SetCliffDetectThreshold, EnableMotorPower, EnableBraceWhenFalling,
    the factory and test ones...) and messages from the robot (IMURawDataChunk, CliffEvent, MotorAutoEnabled,
    RobotStopped...), with the layout of the original; the fields are named only where the name of the message says
    what they are. A packet with one of these numbers is now decoded instead of being an UnknownCommand. The messages
    of the group factory must not be sent. Add a reference of the numbers, names and sizes with a test.
- Add pycozmo.markers (docs/specs/markers.md): recognize the markers of Cozmo (faces of the cubes, charger, custom
    object markers) in an image, with MarkerDetector, and estimate_marker_pose (sizes of the cube and charger markers
    included); tools/pycozmo_markers_eval.py measures it on synthetic images. The library of symbols is read from the
    engine library of the APK by pycozmo_resources.py prepare (3.4.0 only; a warning when it is not available) and kept
    in the resources of the user as cozmo_resources/config/engine/vision/markers.npz.
- Add the SetCubeGamma command (0x0c) and send it from Client.set_cube_lights before the first lights of a cube, and
    again after the cube connects again, as the original application does (without it white shows as yellow and
    red). New parameter gamma (default CUBE_GAMMA, None to not send it).
- Client.set_all_backpack_lights turns the left and right backpack LEDs off for white and grey: they are red only and
    showed red next to a white line. Add lights.is_white_shade and lights.side_light. Other colors are unchanged.
- Use the needs, the mood, the reaction triggers and the behavior selection in Brain: it updates the needs, runs the
    reaction that ReactionTriggerManager fires (Frustration now picks the minor or the major reaction from the
    Confident emotion), lets a reaction interrupt the running behavior, and, with Brain(cli, freeplay=True), chooses
    the next behavior of the freeplay when nothing runs. Brain.reaction_trigger_beahvior_map is replaced by
    Brain.reaction_manager. Add select_reaction_trigger.
- Add pycozmo.cube_lights (docs/specs/cube-light-patterns.md): read the cube light animations and the cube animation
    triggers of the prepared resources, convert a pattern to the four LightState of a cube and its rotation period,
    and play an animation with CubeLightPlayer (durations, resume of the previous animation, canBeOverridden). The
    color and frame conversions are in pycozmo.lights (encode_color, white_balance, ms_to_frames, make_light_state,
    Color.to_int16). Breaking: Color.to_int16 now encodes as the original application does (channels divided by 8, bit
    15 set when the alpha is not 0, which is the case of the colors made from an RGB value), so a few values differ by
    one step from before; Color.to_int16(balance=True) adds the white balance of the cube lights, which the backpack
    lights do not use.
- Decide which reaction triggers fire (docs/specs/reaction-triggers.md): ReactionTriggerManager, with the
    parameters of FistBump and Frustration read by ReactionTrigger, and load_reaction_triggers, which keeps the
    entries that share a trigger (load_reaction_trigger_behavior_map keeps the last one). SelectionContext gains the
    state that the triggers need. The decision starts no behavior.
- Choose the next behavior (docs/specs/behavior-selection.md): Activity.choose() and the new StrictPriorityActivity
    choose among the sub-activities and the behaviors with their strategies (ActivityStrategy), from a
    SelectionContext; the choice starts no behavior. BehaviorChooser follows the specification: the repetition penalty
    is evaluated at the time since the behavior stopped (it was a count), with the penalty of a running behavior,
    the random value and the bonus of the behavior that runs; apply_repetition_penalty() now means "the behavior
    stopped". Breaking: BehaviorChooser loses behavior_scores, behavior_names, behavior_repetitions, total_score and
    repetition_penalties. Add behavior.BehaviorConfig and behavior.load_behavior_configs.
- Add pycozmo.needs.NeedsModel (repair, energy and play levels with decay by band, modifiers, brackets,
    fullness cooldown, actions and broken parts) and pycozmo.emotions.Mood, driven by the needs and mood
    configuration of the prepared resources (docs/specs/needs.md, docs/specs/mood.md).
- Fix emotions (pycozmo.emotions): there are nine emotion types, not seven (Charged and Winning were missing);
    the decay follows the graph from the last strengthening instead of restarting at every change; emotion events
    apply their repetition penalty. Brain applies emotion events through Mood. EmotionType accepts an injectable
    clock. Breaking: the decay of an emotion now continues after an add() instead of restarting, unless the
    value is strengthened by more than 0.05 or changes sign; EmotionType loses its last_change and last_value
    attributes (the decay is no longer computed from them).
- Depend on opencv-contrib-python-headless (4.12 to 5.x) in place of opencv-python: face
    recognition and, from OpenCV 5, face detection need the contrib modules, and PyCozmo uses no
    OpenCV window. Breaking: remove opencv-python from environments that had it, as both
    provide the cv2 module.
- Fix Client.lift_position: the lift_height_mm field of RobotState is the angle of the lift arm in
    radians, not a height; the position was read as a few millimeters. Breaking: the field is renamed
    to lift_angle_rad (the encoded bytes are unchanged).
- Report the end of an animation from the frame count: the robot does not send AnimationEnded
    for animations with sound, so EvtAnimationCompleted was never dispatched. The AnimationEnded
    that answers the cancel of the previous animation no longer ends the next one.
- Fix the animation frame layout: keyframes whose trigger times fall in the same 1/30 s frame
    share it (one frame per keyframe stretched clips and put silence between audio frames), and
    frames are no longer sent in bursts while an animation is streamed.
- Fix animation stream messages (docs/specs/animation-stream.md):
    AnimHead and AnimLift durations are 16-bit (the former variability byte was the high
    byte), so moves longer than 255 ms are no longer truncated; head/lift variability is
    drawn on the host. AnimBody's second field is the curvature radius: body motions are
    sent as-is (straight, in place, or arc) and stopped at the end, instead of host-computed
    wheel speeds with a wrong arc formula. Breaking: AnimHead/AnimLift lose the
    variability argument and AnimBody.unknown becomes radius_mm.
- Add AnimEvent (0x95) and AnimationEvent (0xd5); stream event keyframes and dispatch
    EvtAnimationEvent when the robot plays them.
- Add pycozmo.anim_library.AnimationLibrary: clips, animation groups and triggers of the
    prepared resources, with the selection of docs/specs/animation-library.md (shared per-clip cooldowns,
    head angle ranges in radians, mood and fallbacks). AnimationGroup.choose_member and
    Client.play_anim_group use it; groups whose weights are all zero no longer fail.
- Play face animation keyframes (PNG frames, one per animation frame) in
    PreprocessedClip; they replace procedural faces while they play.
- Play the sound of original animations: pycozmo.audiokinetic.hierarchy reads Wwise
    version 120 banks (events, actions, sounds, containers, properties, embedded media);
    pycozmo.anim_audio chooses the event of each RobotAudio keyframe with its
    probabilities, resolves it (random/shuffle/sequence containers, avoid-repeat, switches,
    layers, volume, pitch, filters, delays, loops, Stop, Seek), decodes media with
    vgmstream-cli and mixes them at 22,320 Hz into OutputAudio packets.
    AnimationLibrary.enable_audio() turns it on.
- Prepare resources from the user's copy of the Cozmo application (XAPK, APK and OBB,
    or OBB alone) with pycozmo.resources.prepare() and 'pycozmo_resources.py prepare':
    version and signer checks, safe extraction (no path traversal, links or archive bombs),
    atomic replacement, and a manifest with checksums checked by 'verify'. Sound banks go
    to cozmo_resources/sound/AudioAssets. The automatic download from a third-party mirror,
    which disabled TLS certificate verification, is removed. See docs/specs/resources.md.
- Clamp u-law output to valid bytes and decode PCM as little-endian.
- Wait reliably for robot initialization and handle reused cube object slots.
- Load animations from a custom directory and optionally filter keyframe types.
- Add a deterministic companion decision policy independent of robot I/O.
- Add optional local face recognition and motion detection via OpenCV.
- Add optional eSpeak NG text-to-speech and cube light/accelerometer helpers.
- Encode audio in the robot's 8-bit format without mu-law bias or +1 offset: silence
    no longer becomes a +/-132 square wave and loud positive samples no longer flip sign
    (now upstream's audio.encode_sample()).
- Keep a 14-frame lead of animation frames on the robot, regulated with
    AnimationState, so Wi-Fi jitter no longer interrupts audio playback.
- Fix play_anim_ppclip padding: it inserted an empty frame after every keyframe,
    interleaving animation audio with silence and slowing dense clips.
- Detect body orientation from gravity (IMU reading rotated by the head angle) with
    hysteresis; the pose heading no longer reports the robot as lying on a side.
    Add RobotOrientation.UPSIDE_DOWN.
- Add EvtRobotTapped, detected from IMU readings while the robot is still, and
    Client.battery_percent, an indicative charge estimate (pycozmo.sensors).

### From upstream

- Replaced flake8 with ruff for linting.
- Enabled stricter mypy checks, e.g. for missing generic type arguments, implicit re-exports and unreachable
    code, and fixed their findings.
- Added type hints to all code, including the generated protocol encoder, and enabled mypy strict mode.
- The Client.drive_wheels() acceleration arguments no longer accept None, which failed with a TypeError.
- BinaryReader.seek_set() and seek_cur() now raise ValueError for invalid offsets, instead of moving past the end
    of the buffer. Frames with a packet length past the end of the frame are rejected.
- Added descriptions to the protocol declaration. They appear as docstrings and comments in the protocol encoder.
- Fixed changes of the IS_ANIMATING_IDLE status flag triggering EvtRobotAnimatingChange instead of
    EvtRobotAnimatingIdleChange.
- Fixed Client.lift_position. RobotState reports the lift arm angle in radians, not the lift height, so its
    lift_height_mm field is renamed to lift_angle_rad (thanks to Sebastien Savrimoutou / ssavrim).
- Fixed animations failing with a ValueError after 255 animations, because the animation ID was not wrapped to one
    byte (thanks to Sebastien Savrimoutou / ssavrim and Gaétan / gaetsiffert).
- Fixed ImageDecoder shifting parts of some images by a column, when a blank column follows a drawn one.
- Errors in the connection send thread are now logged instead of ignored (thanks to Arthur / RetroAndDev).
- Fixed animations playing slower than intended. An empty frame was added after every keyframe. Keyframes are now
    sent in the frame that contains their trigger time (thanks to MarkDrei and Gaétan / gaetsiffert).
- Renamed the EnableAnimationState command to InitAnimController, after its name in the Cozmo app.
- Added docstrings to all public classes, methods and functions, and the vorbis and json_loader modules to the API
    documentation.
- Client.camera_config now includes the camera skew and the image size from the robot's camera calibration. Added
    CameraConfig.from_calibration().
- Added camera motion detection: Client.vision.enable_motion_detection() reports EvtMotionDetected and
    EvtPeripheralMotion events. The brain enables it as configured in the Cozmo app's vision_config.json. See
    examples/motion.py .
- The brain turns toward motion at the edges of the camera image and pounces on motion with the new
    PounceOnMotion behavior.
- The brain enables stopping at cliffs and drives off the charger at start, with the DriveOffCharger behavior. Added
    Client.enable_stop_on_cliff().
- Moved behaviors to the pycozmo.behavior package, with a module for each behavior class.
- Converted the tests from unittest to pytest style and moved them to a top-level tests directory, so that they
    are no longer installed with the package.
- Added the ReactToPickup and ReactToOnCharger behaviors. The robot reacts while it is held, less and less often,
    and goes to sleep on the charger. Behaviors can disable reaction triggers while they run, with
    Behavior.disabled_reaction_triggers.
- The brain uses one thread instead of two. Emotions are updated once per second instead of 30 times.
- Added Client.cliff_data_raw and Client.calibrate_motors().
- Fixed the connection send thread using a whole CPU core while the send window is full, e.g. when Wi-Fi stalls, and
    after disconnecting. The connection thread wakes up less often when idle.
- Loading animation groups, and so starting the brain, is about 1 s faster. Resource files are indexed once instead of
    being searched for each group.
- Made the conversion of camera images to JPEG about 60 times faster.
- Made the encoding of display images about 10 times faster. Animations start sooner when first played.
- Added off-line animation rendering: pycozmo.anim_renderer turns animation clips into per-frame display,
    head, lift and backpack light states, and pycozmo_render renders them to MP4 or GIF without a robot
    (thanks to MarkDrei).
- Added animation sound: audiokinetic.resolver.EventResolver resolves the WWise events of animation audio keyframes to
    WEM files, and anim_audio.AnimAudioMixer mixes a clip's sounds into one track at the robot's sample rate.
    SoundBankReader now reads containers and parent IDs (thanks to MarkDrei).
- Animations play with their sound. Client.load_anims() loads Cozmo's soundbanks, and Client.play_anim() mixes
    the clip's sounds and sends them with its frames. Added audio.encode_pcm() and util.get_cozmo_sound_dir().

v0.10.0 (Dec 21, 2026)
----------------------

### Connection and protocol

- Fixed the robot dropping the connection, e.g. while playing animations. Lost packets were not resent while the robot
    kept sending frames, and pings were held back while the send window was full.
- Fixed the sequence number in the header of frames when a batch of packets is split across frames.
- Added the MotorAutoEnabled message, sent when the robot disables or re-enables the head or lift motor, and the
    EvtHeadMotorEnabledChange and EvtLiftMotorEnabledChange events (thanks to kellentow).
- The last ObjectConnect argument is now object_id, the connection slot 0-3. It was a connect flag before.
- Renamed TurnInPlaceAtSpeed to DriveArc with speed, accel and radius_mm fields, and AnimBody.unknown to radius_mm.
- Robot debug messages with arguments that don't match their format are now logged instead of raising an
    exception.

### Client API and events

- Added Client.drive_straight(), drive_arc(), turn_in_place(), turn_in_place_at_speed() and Client.robot_on_charger
    and robot_charging (thanks to Reakain / reakain)
- Fixed images displayed with Client.display_image() being replaced by procedural face on the next frame, which
    made the duration parameter ineffective (thanks to Aitor Miguel Blanco / gimait)
- Fixed Client.last_image_timestamp always being 0 (thanks to Antoine Debor / ADebor)
- Fixed event handlers not being removed when Dispatcher.del_handler() is given the handler function.
- Fixed event handlers being skipped when they follow a one-shot handler, e.g. one registered by wait_for().
- Renamed BodyColor.DEV to BodyColor.WHITE_v17. Body color 5 is used by Cozmo HW v1.7.
- Fixed the default name of unnamed lights.Color objects.

### Animations and faces

- Fixed animation body motion turning in place and along arcs.
- Fixed animation head and lift moves longer than 255 ms. AnimHead and AnimLift have a 16-bit duration and no
    variability field.
- Fixed animation TurnToRecordedHeading keyframes being sent without their offset and motion parameters.
- Fixed the end of animations cutting short motions that start at the last keyframe.
- Queued animation frames and audio are now kept while animations are disabled, instead of being dropped.
- Fixed animation controller status change handlers failing on every animation status change, which aborted
    processing of the rest of the robot state update.
- Fixed procedural face rendering failing for lids with negative bend and for eyes with large corner radii, e.g. in
    the stock animations anim_bored_01 and anim_bored_02.
- Fixed gap in procedural face eyes with large inner corner radii.
- Fixed AnimLiftHeight.from_dict() failing when the height variability is not specified.
- Animation group members with null head angle limits no longer fail to load.
- Fixed the maximum number of random completions of activity objectives and StrictPriority behavior choosers failing
    before a reset.

### Audio

- Fixed audio encoding, which is not u-law, and playback speed. WAVE files are resampled to the 22320 Hz audio rate
    and stereo channels are mixed. audio.u_law_encoding() is replaced by audio.encode_sample().
- Added WWise IMA ADPCM decoding of WEM files, a first step towards animation sounds.
- Added WWise Vorbis decoding of WEM files. soundfile is a new dependency.
- Malformed SoundbanksInfo.xml files now raise AudioKineticFormatError.

### Tools

- The tools are now in the pycozmo.tools package and are installed as commands without the .py extension, e.g.
    "pycozmo_resources download" instead of "pycozmo_resources.py download". pycozmo_anim is now installed too.
- pycozmo_dump and pycozmo_replay now support --help instead of treating it as a file or interface name.
- The protocol generator is now run with "python -m pycozmo.tools.protocol_generator" from any directory.
- pycozmo_resources.py no longer disables TLS certificate verification for downloads.

### Other

- Renamed the pycozmo.object module to pycozmo.objects, so that it doesn't shadow the built-in object.
- Removed unused code: Client._latest_image, Connection.send_last, AnimationController.num_frames_played,
    SoundBankReader._read_uint8(), Pose._create_from_clad() and Pose._create_default().
- Pillow 9.1 or newer is now required.
- Fixed all mypy findings and made mypy checks required in CI. Modernized type hints for Python 3.11+.

v0.9.0 (Nov 15, 2026)
---------------------
- Dropped support for Python 3.6 - 3.10 and added support for Python 3.11 - 3.15.
- Replaced setup.py and requirements files with pyproject.toml.
- Replaced the standard library chunk module, removed in Python 3.13, with a built-in implementation
    (thanks to Hossam Khader / hossamkhader)
- Updated FlatBuffers usage to the 2.x API. FlatBuffers 2.0 or newer is now required.
    (thanks to Hossam Khader / hossamkhader)
- Updated flake8 and mypy configuration and fixed lint findings.
- Switched documentation to the MyST Markdown parser and added Read the Docs configuration.
- Added OpenCV as a dependency.
- Reading of saved cube IDs from robot NV storage. Exposed as Client.saved_objects .
- Reading of camera calibration from robot NV storage. Exposed as Client.camera_config, with a camera matrix
    suitable for use with OpenCV.
- Emotion type value updates and emotion events, applied by the brain on reaction triggers.

v0.8.0 (Nov 12, 2020)
---------------------
- New animation controller that synchronizes animations, audio playback, and image displaying.
- Procedural face generation to bring the roboto to life.
- Loading of Cozmo resource files - activities, behaviors, emotions, light animations
    (thanks to Aitor Miguel Blanco / gimait)
- pycozmo.audiokinetic module for working with Audiokinetic WWise SoundBank files.
- New tool for managing Cozmo resources - pycozmo_resources.py .
- Initial Cozmo application with rudimentary reactions and behaviors - pycozmo_app.py .
- Cozmo protocol client robustness improvements.
- CLAD encoding optimizations.
- Cliff detection and procedural face rendering improvements (thanks to Aitor Miguel Blanco / gimait)
- Replaced pycozmo.run_program() with pycozmo.connect() context manager. 
- Renamed the NextFrame packet to OutputSilence to better describe its function.
- Dropped support for Python 3.5 and added support for Python 3.9.
- Bug fixes and documentation improvements.

v0.7.0 (Sep 26, 2020)
---------------------
- Full robot audio support and a new AudioManager class (thanks to Aitor Miguel Blanco / gimait).  
- Cozmo protocol client robustness improvements (thanks to Aitor Miguel Blanco / gimait):
    - frame retransmission
    - transmission of multiple packets in a single frame
- Procedural face rendering improvements (thanks to Catherine Chambers / ca2-chambers).
- Added support for robot firmware debug message decoding.
- Added a new video.py example.
- Added a tool for over-the-air firmware updates - pycozmo_update.py (thanks to Einfari).
- Added hardware version description.
- Bug fixes and documentation improvements.

v0.6.0 (Jan 2, 2020)
--------------------
- Improved localization - SetOrigin and SyncTime commands and pose (position and orientation) interpretation.
- Added new path tracking commands (AppendPath*, ExecutePath, etc.) and examples (path.py, go_to_pose.py). 
- Added support for drawing procedural faces (thanks to Pedro Tiago Pereira / ppedro74).
- Added support for reading and writing animations in FlatBuffers (.bin) and JSON format.
- Added a new tool for examining and manipulating animation files - pycozmo_anim.py .
- Added commands for working with cube/object accelerometers - StreamObjectAccel, ObjectAccel.
- Improved function description. 
- Bug fixes and documentation improvements.

v0.5.0 (Oct 12, 2019)
---------------------
- Added initial client API.
- Separated low-level Cozmo connection handling into a new ClientConnection class.
- Improved the ImageDecoder class and added a new ImageEncoder class for handling Cozmo protocol image encoding.
- Added new examples for displaying images from files and drawing on Cozmo's OLED display.
- New protocol commands: EnableBodyACC, EnableAnimationState, AnimHead, AnimLift, AnimBackpackLights, AnimBody,
    StartAnimation, EndAnimation, AnimationStarted, AnimationEnded, DebugData.
- Initial support for Cozmo animations in FlatBuffer .bin files.
- Improved filtering through packet groups for pycozmo_dump.py and pycozmo_replay.py .
- Added type hints in the protocol generator.
- Bug fixes and documentation improvements.

v0.4.0 (Sep 13, 2019)
---------------------
- New commands: Enable, TurnInPlace, DriveStraight, ButtonPressed, HardwareInfo, BodyInfo, EnableColorImages,
    EnableStopOnCliff, NvStorageOp, NvStorageOpResult, FirmwareUpdate, FirmwareUpdateResult.
- New events: AnimationState, ObjectAvailable, ImageIMUData.
- New examples: cube_lights.py, charger_lights.py, cube_light_animation.py.
- Improved handling of 0x04 frames
- Added support for Int8, Int32, and enumeration packet fields.
- Improved robot state access.
- Added object availability and animation state access.
- Added initial pycozmo_replay.py tool for replaying PCAP files to Cozmo.
- Added OLED display initial image encoder code. 
- Added initial function description.

v0.3.0 (Sep 1, 2019)
--------------------
- Camera control and image reconstruction commands.
- Initial robot state commands (coordinates, orientation, track speed, battery voltage).
- Cube control commands.
- Fall detection commands.
- Audio volume control command.
- Firmware signature identification commands.
- Improved logging control.
- Python 3.5 compatibility fixes (thanks to Cyke).

v0.2.0 (Aug 25, 2019)
---------------------
- Backpack light control commands and example.
- Raw display control commands and example.
- Audio output commands and example.

v0.1.0 (Aug 15, 2019)
---------------------
- Initial release.
