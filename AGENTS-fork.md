# Instructions for the ssavrim fork

This repository is the ssavrim fork of zayfod/pycozmo, the robot layer of
Cozmonaute. These instructions add to upstream's [AGENTS.md](AGENTS.md) and take
precedence over it where they differ. `CLAUDE.md` imports both files. Read
[FORK.md](FORK.md) first: it says what the fork adds, how it follows upstream (a
stack of theme commits rebased on zayfod/master) and where fork code goes.
Consult [the architecture](docs/architecture.md), [the fork's notes](docs/fork.md),
the relevant contracts in [docs/specs/](docs/specs/), and
[the support audit](docs/robot_support_audit.md). An implemented API or passing
offline test does not establish hardware support.

## Setup and checks

Run these commands from the repository root in an activated virtual environment.
The installation command requires pip 25.1 or newer.

| Purpose | Command |
| --- | --- |
| Install the editable package and development dependencies | `python -m pip install -e . --group dev` |
| Lint | `ruff check` |
| Check types using the project configuration | `mypy` |
| Run Python tests | `pytest` |
| Run focused protocol tests | `pytest tests/test_protocol_reference.py` |
| Build documentation as in CI | `sphinx-build -W --keep-going -b html docs/source docs/source/build/html` |
| Rebase the fork on upstream | `scripts/sync-upstream.sh` (see [FORK.md](FORK.md)) |

For Python changes, `ruff check`, `mypy` and `pytest` must pass; CI runs them on
Linux, Windows and macOS with Python 3.11 to 3.15 (see
[the Python workflow](.github/workflows/pythonpackage.yml)). For Sphinx
documentation changes, build the docs. Report which checks ran, failures,
unavailable dependencies, and what remains unverified on hardware.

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
- Every library change adds a short entry to the "Unreleased" section of
  [CHANGES-fork.md](CHANGES-fork.md), not to upstream's CHANGES.md; keep public API
  changes deliberate and listed there.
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
- `pycozmo/brain.py`, `activity.py`, `emotions.py`, `needs.py`,
  `behavior/`: the companion brain. `face_vision.py`: faces. `markers.py`,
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
  observations and enforces motion safety. `Brain.start()` enables the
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
`docs/specs/`; leave upstream's README.md and documentation pages alone. Keep
this file concise and durable.
