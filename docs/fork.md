The ssavrim fork
================

This fork of PyCozmo is the robot layer of Cozmonaute. It adds to upstream PyCozmo a hardened transport, a motion
safety layer, the resources, animations and sounds of the original application, face vision and marker recognition,
cube lights, a companion brain and robot tools. `FORK.md`, at the root of the repository, says how the fork follows
upstream and where its code goes; `CHANGES-fork.md` lists its changes. This page describes how to use what it adds.
The contracts of the fork's modules are in `docs/specs/`.


Installation and development
----------------------------

Python 3.11 or newer is required. The dependencies are Pillow, NumPy, FlatBuffers, dpkt and OpenCV with its contrib
modules (`opencv-contrib-python-headless`, installed automatically). Clone the fork and install its `feat/cozmonaute` branch
into a virtual environment:

```bash
git clone --branch feat/cozmonaute https://github.com/ssavrim/pycozmo.git
cd pycozmo
python -m venv .venv
# Activate .venv for your platform, then:
python -m pip install .
```

To work on the library, install it with the development dependencies (pip 25.1 or newer) and run the checks:

```bash
python -m pip install -e . --group dev
ruff check
mypy
pytest
```

The PyPI package named `pycozmo` is an upstream release and does not include the fork's changes.


Original resources
------------------

PyCozmo does not include Cozmo's proprietary resources. Prepare them from your own copy of the Cozmo Android
application 3.4.0 (an XAPK, or the APK with `main.1204.com.anki.cozmo.obb`, or the OBB alone):

```bash
pycozmo_resources prepare cozmo-3.4.0.xapk      # or: prepare app.apk --obb main.1204.com.anki.cozmo.obb
pycozmo_resources verify
```

The files are not downloaded by PyCozmo. If you do not have them, `docs/specs/resources.md` explains how to get them
without a phone, for example from an Android emulator on your computer. The APK is needed for the recognition of the
markers (`pycozmo.markers`); an OBB alone is enough for the other resources.

Resources go to `~/.pycozmo/assets` (or `$PYCOZMO_DIR/assets`, or `--dest`), with a `resources-manifest.json` that
records the version, the checksums of the package and of the extracted files. The tool checks the version and Anki's
signing certificate; it does not extract the TTS voices nor the robot firmware (`--include-firmware` to get the
firmware). From Python, use `pycozmo.resources.prepare()`. `pycozmo_resources download` only fetches the WWise Vorbis
codebooks, to `$PYCOZMO_DIR/wwise/`, next to the prepared resources.


Animations and sound
--------------------

If you have extracted animation files otherwise, load their directory explicitly with `cli.load_anims(path)` and
inspect `cli.anim_names`. `cli.play_anim(name)` may move the robot. To restrict a clip to face and head tracks, use:

```python
from pycozmo import anim_encoder

cli.play_anim(name, allowed_types=(anim_encoder.AnimProceduralFace,
                                   anim_encoder.AnimHeadAngle))
```

Upstream's `ignore_body_track`, `ignore_head_track` and `ignore_lift_track` flags work too, alone or with
`allowed_types`.

`cli.play_anim(name)` plays original animations with their sound. `Client` renders it with
`pycozmo.wwise_audio.AnimAudioRenderer`, which applies the volumes, loops and other container settings of the sound
banks (see `docs/specs/animation-audio.md`): band-limited resampling, the filters and the Wwise Compressor of the
voice, and the buses. It falls back to upstream's `AnimAudioMixer` if it cannot load the sound banks. Set
`cli.anim_audio_mixer = None` to mute them. `cli.register_anim_sound(event_id, samples, rate)` plays a sound of your
own for an event ID of the clips (use IDs from 2 ** 40), and `AnimAudioRenderer.mix_with_picks(clip)` tells which
event and media each keyframe played, or why it played nothing. To play clips of the animation library with sound, use:

```python
from pycozmo import anim_library

lib = anim_library.AnimationLibrary.load()
lib.enable_audio()
cli.play_anim_ppclip(lib.preprocess(lib.choose("CodeLabHappy")))
```

WWise `.wem` audio can be played with `cli.play_wem(path)`. `audio.decode_wem()` and `audio.load_wem()`, `play_wem()`
and the sound of original animations use the built-in decoder of `pycozmo.audiokinetic`; WWise Vorbis needs the
codebooks that `pycozmo_resources download` fetches. The default decoded duration limit is 60 seconds. On the 2,214
WEM files of the application 3.4.0, the decoder gives the same samples as vgmstream within 1 LSB (vgmstream rounds
where PyCozmo truncates). vgmstream's command line repeats the 42 files that have a loop region (twice, then a 10 s
fade); PyCozmo decodes each file once, and the animation sound renderer repeats the loop region itself.
`cli.set_volume(level)` accepts an integer from 0 to 65535.

For text-to-speech, install [eSpeak NG](https://github.com/espeak-ng/espeak-ng) separately and use
`cli.say_text("Bonjour Cozmo", voice="fr")`. Audio is synthesized on the computer and queued for playback on the
robot. It is a substitute voice, not the original Cozmo voice. eSpeak NG is a separate project licensed under
GPL-3.0-or-later; neither its executable nor voice data is bundled with PyCozmo. See `examples/say_text.py`.

The robot buffers frames sent ahead of playback and plays them on its own clock. Sending each frame just in time
makes any network delay longer than one frame audible as a gap; `AnimationController` keeps a lead of 7 frames,
measured with `AnimationState.num_audio_frames_played`. The buffer holds about ten frames of sound: beyond, the robot
discards them (the counter of frames played then advances several times faster than 30 per second). The controller
therefore also keeps the bytes sent but not yet reported as played (`AnimationState.num_anim_bytes_played`) under
6000: a frame takes the ID and the payload of each of its packets. Discarded bytes are never counted as played, so a
frame held while the robot plays nothing for half a second is sent anyway.

Frames that the robot never counts as played would stay in the lead for good: frames then went at 15 per second
outside animations, and every animation with sound ended on its playback timeout, until the next connection. When the
robot plays much less than 30 frames per second for two seconds while the lead says that it has frames waiting, the
controller removes from the lead the frames that the robot never played. A lead below 0 is reset to 0, and at most
`MAX_BURST` frames go back to back. An animation is cancelled on its timeout only while frames of it remain to be sent:
once its end is sent, the timeout ends it without clearing what was queued after it, such as sound queued with
`play_audio()`. `AnimationController.sound_pending()` tells whether sound is queued or not yet reported as played by the
robot. The logger `pycozmo.animation.stream` reports, at debug level, each animation submitted, streamed and played,
the frames cleared by a cancellation, lead corrections and, every 5 s, the frames sent and played, holds for room,
capped bursts and late ticks of the controller thread. The cancellation warning gives the same figures.

Animation keyframes:

- `AnimHead` and `AnimLift` carry a 16-bit duration in milliseconds. Angle and height variability of original
  keyframes is drawn on the host before sending.
- `AnimBody` carries a speed and a turning radius: `0x7fff` drives straight, `0` turns in place (speed in degrees per
  second), any other value drives an arc. The robot computes the wheel speeds. A body motion ends with
  `AnimBody(speed=0, radius_mm=0x7fff)`.
- `AnimEvent` marks a moment of the animation. When the robot plays it, it sends back `AnimationEvent` with its
  timestamp and the animation ID given in `StartAnimation`. `Client` dispatches `EvtAnimationEvent` for the current
  animation.

`RobotState.lift_angle_rad` is the angle of the lift arm in radians; `Client.lift_position` converts it to a height.


Motion safety
-------------

The motion methods of `Client` reject values that are not finite, limit speeds, accelerations, head angle, lift
height and durations, and stop the motors when a timed movement is interrupted. `drive_wheels()`, `drive_arc()`,
`turn_in_place_at_speed()` and `turn_in_place_at_angular_speed()` take a lease after which the motors stop unless
another wheel command came. `go_to_pose()` goes at most 300 mm and 20 s and needs a fresh robot state without a cliff,
a pick up or a known table edge in the way (`docs/specs/edges.md`). Animations that move the wheels need a fresh and
safe state too, and are cancelled when it stops being safe. `Client.state_age()` tells how old the state is.

`Client.robot_orientation` is upstream's orientation from the accelerometer, plus `UPSIDE_DOWN` for an inverted robot.
`EvtRobotTapped` reports taps on the still robot and `Client.battery_percent` an indicative charge
(`pycozmo.sensors`).


Transport
---------

The 1051-byte frame limit applies to engine-to-robot traffic. The sender packs packets while their combined payload
stays strictly below 1037 bytes (frame size below 1051 bytes). Robot-to-engine frames of 1414 bytes have been
observed, so the default 2048-byte receive buffer must remain large enough for at least 1414 bytes. When emulating the
robot in server mode, PyCozmo conservatively reuses the engine frame limit and does not emit 1414-byte frames.

The oldest unacknowledged packet starts a 100 ms timeout at sequencing, which approximates its first transmission in
the same send-loop iteration. On expiry the sender retries the entire outstanding window, oldest first. Each retry
schedules the next batch 1/30 second (about 33.3 ms) from the current time. A stalled loop skips missed retries
without a catch-up burst. A partial acknowledgment sets the deadline to the later of the new oldest packet's
sequencing time plus 100 ms and the last retry plus 1/30 second. An empty window cancels the timer. The timer limits
idle waits and never gates new traffic or stops.

On the client side, one reliable-window slot is reserved for `StopAllMotors`. A stop takes precedence over unsent
commands and discards queued motion and path commands that have not yet been sequenced. Packets already sequenced are
not removed or renumbered. If every slot is occupied, the pending stop is sent when an acknowledgment makes room.
Unacknowledged packets are retried, including when the first transmission gets no acknowledgment. This improves stop
delivery under load, but an acknowledgment is not proof of physical motor state and an unresponsive link cannot
guarantee a stop. The application remains responsible for cancelling producers of further motion and authorizing
resume.


Cubes and markers
-----------------

`cli.available_objects` lists discovered factory IDs. Use `cli.set_object_connection(factory_id)` to request a
connection and wait for `ObjectConnectionState` before addressing its reported `object_id`. Register handlers before
requesting a connection; events may arrive quickly. Some robots reuse an object slot when another cube connects. Use
`cli.set_cube_lights(object_id, states)` for four LED states and `cli.set_object_accel_stream(object_id)` to request
accelerometer packets. See `examples/cube_lights.py`. `pycozmo.cube_lights` plays the cube light patterns of the
original application (`docs/specs/cube-light-patterns.md`), and `pycozmo.markers` recognizes the markers of the cubes,
the charger and custom objects (`docs/specs/markers.md`).


Faces
-----

`pycozmo.face_vision.FaceVision(callback, face_dir=...)` accepts PIL camera frames via `submit`; the callback receives
face rectangles, image dimensions, a monotonic timestamp, a recognized name or `None`, and a motion score. Call
`close()` when finished. Recognition requires explicit `enroll(name)` with a recently detected face. Samples are saved
locally to `face_dir`, or by default under `~/.local/share/pycozmo/faces`. `registry.clear()` removes managed samples
and preserves unrelated files in that directory. Face and motion detection do not by themselves control the robot.
See `examples/face_detection.py` for connecting the vision worker to camera events.


Companion brain
---------------

The `pycozmo.companion` module provides a deterministic policy for observations such as faces, cube taps and low
battery. It returns suggested actions and never commands motors. Applications must provide fresh observations,
implement each action, stop on `halt`, and enforce movement safety themselves; this is a policy building block, not a
complete autonomous controller.

`pycozmo.fork_brain.brain.Brain` and its freeplay use built-in animation behaviors without wheel tracks. They request stops on reported cliff,
pickup and fall events, and expire behaviors after 20 seconds while the heartbeat runs. `Brain(motion=True)` lets the
brain drive. See the Brain safety policy in `docs/specs/reaction-triggers.md` for the contract and limits. These
changes have offline tests only; they do not establish safe autonomous operation on a table or guarantee stop
delivery. Upstream's `pycozmo.brain.Brain` is a different one, which drives on its own.


Tools
-----

- `pycozmo_tts_dataset` builds a speech dataset of Cozmo's voice from captures of the Cozmo app talking to the robot
  (see [the speech dataset](tts_dataset.md)).
- `pycozmo_mcp` is an [MCP](https://modelcontextprotocol.io/) server that lets an AI assistant look through Cozmo's
  camera, move it in short bounded steps, light it and make it talk (`docs/specs/mcp-server.md`;
  `pip install pycozmo[mcp]`).
- `python -m pycozmo.tools.validate` and `python -m pycozmo.tools.markers_eval` check animation playback on a robot
  and measure marker recognition.


Robot support
-------------

A checked item of the README's support list means that an API or protocol implementation exists; it does not mean
that every robot, firmware version or peripheral has been tested. See [the implementation audit](robot_support_audit.md)
for evidence and priorities. In the fork:

- Speaker: 8-bit audio, 744 samples per frame at 30 frames/s; playback verified on a robot.
- Cozmo animations from FlatBuffers .bin files: frame timing verified on a robot; some tracks are not played.
- Personality engine and Cozmo behaviors: partial, work in progress.
- Visual object detection (cubes and charging platform): not yet; Bluetooth discovery is available.
- Basic face detection (OpenCV Haar cascade) and basic local face recognition (OpenCV LBPH).
- Text-to-speech via an independently installed eSpeak NG, not the original Cozmo voice.

Bug reports and changes for the fork go to [ssavrim/pycozmo](https://github.com/ssavrim/pycozmo/issues).
