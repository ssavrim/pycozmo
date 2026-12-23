Changes of the ssavrim fork
===========================

What the fork changes on top of upstream PyCozmo (see [FORK.md](FORK.md)). Upstream's changes are in
[CHANGES.md](CHANGES.md), which the fork leaves as it is.

Unreleased
----------
- The fork's changes are now on `feat/cozmonaute`, rebased on zayfod/master 46df85b (#189 to #252); `master` is a copy
    of zayfod's. What upstream now covers is removed from the fork: `Client.wait_for_robot()` waiting for the
    initialization (#198), and most of the fork's `PreprocessedClip`. Breaking changes:
    - The fork's `Brain`, behaviors, `activity`, `emotions` and `needs` are now in `pycozmo.fork_brain`, for example
      `pycozmo.fork_brain.emotions.Mood`. The former names are upstream's modules. `pycozmo.brain.Brain` is upstream's
      and drives on its own; `pycozmo_app` still runs the fork's.
    - `Client.robot_on_charger`, `robot_charging` and `robot_picked_up` are now `is_on_charger`, `is_charging` and
      `is_picked_up` (#252).
    - `PreprocessedClip.from_anim_clip()` is upstream's, with `allowed_types`, `rng` and `audio`: procedural faces are
      interpolated unless `interpolate_faces` is false, a body motion replaced by another one no longer stops the
      wheels in between, and face animations are skipped without `face_anim_dir`. `anim.body_motion_command()` is
      removed.
    - `AnimationGroup.choose_member()` is upstream's; `Client.play_anim_group()` still applies cooldowns.
    - New from upstream: singing (`Client.sing()`, `play_song()`), also with the fork's resources and sound engine.
- `AnimationController` no longer lets frames that the robot never counts as played inflate the lead of frames for good:
    after they did, frames went at 15 per second outside animations and every animation with sound timed out until the
    next connection. The lead is corrected when the robot plays much less than 30 frames per second while it should
    have frames, never goes below 0, and at most `MAX_BURST` frames go back to back. The playback timeout cancels an
    animation only while frames of it remain to be sent; after its end is sent it ends the animation and keeps the queue
    (sound queued with `play_audio()` after it), and frames held for room in the buffer of the robot extend it.
    `cancel_anim()` clears `playing_animation`. New `AnimationController.sound_pending()`. The logger
    `pycozmo.animation.stream` and the cancellation warning describe the stream for diagnosis on a robot.
- The animation sound renderer (`pycozmo.wwise_audio`) comes closer to WWise:
    - It renders the Wwise Compressor of the sound banks, on the voice where it is inserted (Cozmo's voice) and on
      buses, before the voice's volume as in WWise. The bank reader reads the effects of objects, the buses and the
      effect objects (`hierarchy.Bus`, `Effect`, `EffectSlot`, `Hierarchy.effects()`, `output_bus()`,
      `bus_effects()`). The other effects (Harmonizer, Expander, Parametric EQ, Peak Limiter) are logged at debug
      level, not rendered.
    - Media and pitch shifts are resampled with a band-limited windowed sinc instead of linear interpolation, which
      folded the content of 44.1 and 48 kHz media above 11 kHz back into the audible band.
    - LPF and HPF values map to cut-off frequencies with Audiokinetic's table (LPF 15, Cozmo's voice, is now 13.5 kHz,
      which the robot's 22,320 Hz cannot carry, instead of 8 kHz; HPF 20 is 95 Hz). Filters no longer loop over
      samples in Python.
    - `AnimAudioRenderer.mix_with_picks()` returns the samples of `mix()` with an `AudioPick` per keyframe: the event
      and media played, or why nothing played (`PickStatus`). `AudioTrack.picks` gives them for `render()`.
    - Sounds can be registered for event IDs (`AnimAudioRenderer.register_sound()`, `SoundRegistry`), and a
      `custom_sound` function can supply those of IDs that are not in the sound banks. IDs from 2 ** 32, e.g. user
      sounds from 2 ** 40, are no longer reduced to 32 bits (`choose_audio_event()` keeps them) and never looked up in
      the banks. `AnimAudioRenderer.empty()` makes a renderer without banks. `Client.register_anim_sound()` and
      `Client.anim_sounds` play them in `play_anim()`, also without Cozmo's sound resources.
    - New module `pycozmo.wwise_dsp`: `resample()`, `filter_cutoff_hz()`, `one_pole()` and `Compressor`.
- `Client.play_anim_ppclip()` no longer drops an `OutputAudio` packet that falls in the same frame as another one
    (keyframes on a 33 ms grid do about every 100 frames): it goes in the next frame without one, with a warning.
- Rebased on zayfod/master b72ffab (#152 to #199). What upstream now covers is removed from the fork:
    `Dispatcher.wait_for()` removing its handler after a timeout (#152), the backpack light colors of clips as
    fractions with `AnimLight.rgb()` and lights that no longer flicker or stay off (#160, #161, `anim_encoder.py` and
    `anim_renderer.py` are upstream's again), and the `ValueError` of a RESET or FIN frame with data (#162).
    Changes Cozmonaute may notice:
    - `Client.robot_moving` is removed by upstream (#171); use `Client.are_wheels_moving` or `Client.is_moving`.
    - `Client.play_anim()` and `play_anim_group()` accept upstream's `ignore_body_track`, `ignore_head_track` and
      `ignore_lift_track` (#199) as well as the fork's `allowed_types`, and `play_anim_ppclip()` the same flags.
    - `AnimationController.anim_id` (#183) is the fork's ID of the last started animation. The fork's controller
      still sends `EndAnimation` at once on a cancel, and still completes a cancelled animation when the robot
      ends it, where upstream's does not.
    - `lights.Color.from_int16()` rounds to the nearest level (#178); `to_int16()` keeps the encoding of the
      original application.
    - The `clock` of `EmotionType` defaults to None, for `time.perf_counter()` looked up when called, so that
      upstream's tests of #184 can patch it.
    - `ThreadedBehavior` holds upstream's behavior lock (#188), so a deactivation before the first animation plays
      nothing. `PounceOnMotion`'s own lock is now `motion_lock`.
    - Upstream's new behaviors (reactions to being handled, #188, which play no wheel tracks in the fork) and its
      `Freeplay` activity runner (#183) are available, but the fork's `Brain` and `pycozmo.activity` keep their own
      choice of behaviors and do not run them.
    - `pycozmo_resources download` still fetches only the codebooks, so upstream's retry of incomplete resource
      installations (#165) does not apply.
- The fork is now zayfod/master plus a stack of commits, one per theme, rebased on upstream at each sync instead of
    merging it. `scripts/sync-upstream.sh` rebases; the previous masters are kept as `archive/master-*` tags. Fork
    changes are listed in this file instead of CHANGES.md, and fork code lives in files of its own: `Client` is
    composed in the `pycozmo.client` package from upstream's client (`pycozmo/client_upstream.py`) and the fork's
    mixins, and the fork's protocol declarations are in `pycozmo.protocol_declaration_fork`.
- With the rebase on zayfod/master 285be6f, `Client.robot_orientation` comes from upstream's
    `robot.get_orientation()` (zayfod/pycozmo#151), checked on a robot: a robot on its left side is `ON_LEFT_SIDE`
    when the accelerometer's y axis points up, the opposite of the fork's former side convention, and the back and
    face come from the accelerometer instead of the pitch. The fork adds `UPSIDE_DOWN` for an inverted robot.
    `sensors.detect_orientation()` is unchanged.
- `frame.MAX_ENGINE_FRAME_SIZE` and `MAX_ENGINE_FRAME_PAYLOAD_SIZE`, aliases of upstream's `MAX_FRAME_SIZE` and
    `MAX_FRAME_PAYLOAD_SIZE`, are removed.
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
