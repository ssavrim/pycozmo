# Instructions for the ssavrim fork

This repository is the ssavrim fork of zayfod/pycozmo, the robot layer of
Cozmonaute. These instructions add to upstream's [AGENTS.md](AGENTS.md) and take
precedence over it where they differ. `CLAUDE.md` imports both files. Read
[FORK.md](FORK.md) first: it says what the fork adds, how it follows upstream (a
stack of theme commits on `feat/cozmonaute`, rebased on `master`, which is zayfod's) and where fork code goes.
Consult [the architecture](docs/architecture.md), [the fork's notes](docs/fork.md),
the relevant contracts in [docs/specs/](docs/specs/), and
[the support audit](docs/robot_support_audit.md). An implemented API or passing
offline test does not establish hardware support.

## Setup and checks

The setup and the checks are upstream's (see [AGENTS.md](AGENTS.md)); installing
with `--group dev` requires pip 25.1 or newer. In the fork:

- Install the `mcp` extra too (`pip install -e ".[mcp]" --group dev`): the tests
  of the MCP server need it.
- CI runs the checks on Linux, Windows and macOS with every Python version from
  3.11 to 3.15 (see [the Python workflow](.github/workflows/pythonpackage.yml)).
- `pytest tests/test_protocol_reference.py` checks the protocol declarations
  against the original application's.
- `scripts/sync-upstream.sh` rebases the fork on upstream (see [FORK.md](FORK.md)).

Report which checks ran, failures, unavailable dependencies, and what remains
unverified on hardware.

## Where fork code goes

Keep the fork's footprint in upstream's files small, so that the stack rebases on
zayfod/master without conflicts. The rules are in [FORK.md](FORK.md#layout-rules);
in short:

- Put fork code in new files. Upstream files get one-line hooks at most.
- `Client` is composed in `pycozmo/client/` from upstream's
  `pycozmo/client_upstream.py`, which must stay verbatim, and one mixin module per
  theme. Override upstream methods in a mixin and call `super()`.
- Declare protocol messages in `pycozmo/protocol_declaration_fork.py`, not in
  `pycozmo/protocol_declaration.py`, then regenerate `pycozmo/protocol_encoder.py`
  with `python -m pycozmo.tools.protocol_generator` and include the output.
- Never edit upstream's CHANGES.md, which upstream writes at release time. The
  fork has no releases: every library change adds a short entry to the
  "Unreleased" section of [CHANGES-fork.md](CHANGES-fork.md), with the public API
  changes, in the same change (a `fixup!` of the documentation commit). Each
  sync adds an entry for the upstream changes that affect the fork.
- Write new tests in new files (`tests/test_*_fork.py`, or the test file of a fork
  module). Change an upstream test only when a fork change deliberately changes
  what it checks.
- Each change belongs to one theme commit of the stack: commit it with
  `git commit --fixup=<theme commit>`, or start a new theme commit.

## Code layout of the fork

- `pycozmo/conn.py`, `frame.py`: the fork's transport (prioritized stop, checked
  acknowledgements). `pycozmo/client/motion.py` and `robot_state.py`: the motion
  safety layer. `pycozmo/anim_controller.py`: animation streaming with a lead of
  frames on the robot.
- `pycozmo/wwise_audio.py`, `pycozmo/audiokinetic/hierarchy.py`: animation sound
  with the settings of the sound banks. `pycozmo/anim_library.py`: the animation
  library of the original application.
- `pycozmo/fork_brain/`: the companion brain and its decision engine.
  `pycozmo/brain.py`, `activity.py`, `emotions.py`, `needs.py` and `behavior/`
  are upstream's: do not change them. `pycozmo/anim_tracks.py`: the fork's changes
  to the packets of clips. `face_vision.py`: faces. `markers.py`,
  `cube_lights.py`, `edges.py`, `sensors.py`, `resources.py`: the other fork
  modules.
- `pycozmo/tools/`: also `validate.py` (on a robot), `markers_eval.py`, `mcp.py`
  and `tts_dataset.py`. `scripts/`: fork maintenance.

## Robot behavior and data

- Use fakes and offline fixtures for routine verification. Examples, replay,
  freeplay and animation tools can send real motor commands; they are not
  substitutes for an offline test suite.
- Anything new that drives the motors goes through the motion safety layer of
  `Client` (`pycozmo/client/motion.py`).
- Preserve the MCP stop, cancellation, posture, cliff and known-edge checks,
  bounded movements and opt-in wheel animation behavior described in
  [the MCP contract](docs/specs/mcp-server.md). MCP uses standard input/output;
  keep diagnostics out of its protocol output.
- `CompanionBrain` suggests actions; the calling application supplies fresh
  observations and enforces motion safety. `fork_brain`'s `Brain.start()` enables the
  firmware's stop on cliff; `Client` alone does not.
- Firmware updates, persistent robot writes and live movement are physical
  operations, separate from ordinary build and test commands. Verify behavior on
  a robot when possible.
- `pycozmo_resources prepare` prepares the original resources from the user's
  application package; `pycozmo_resources download` only fetches the WWise
  Vorbis codebooks. `PYCOZMO_DIR` selects where they are stored.
- Do not add original application packages, extracted resources, firmware,
  credentials, camera images, face samples or private captures to commits.
  Use small synthetic fixtures where possible and preserve license notices.

## Documentation

Keep documentation in English and update the applicable contracts in
[docs/specs/](docs/specs/) when behavior changes, in the same change. Fork
documentation goes in [FORK.md](FORK.md), [docs/fork.md](docs/fork.md) and
`docs/specs/`; leave upstream's README.md and documentation pages alone. List
the fork's new modules in `docs/source/fork.rst` and its examples in
[docs/fork.md](docs/fork.md), rather than in `docs/source/api.rst` and README.md
as upstream's AGENTS.md asks. Keep this file concise and durable.
