# The ssavrim fork of PyCozmo

This fork of [zayfod/pycozmo](https://github.com/zayfod/pycozmo) is the robot layer of Cozmonaute (its
`third_party/pycozmo` submodule). On top of upstream it adds a safety layer for motion (finite values, speed,
acceleration and duration limits, a 10 s cap on wheel commands, leases, stop on failure and a prioritized
`StopAllMotors`), a hardened transport, the companion brain, mood and needs, cube light patterns, marker
recognition, preparation of the original resources from the user's APK, an MCP server, a speech dataset tool and
the robot validation tool. [CHANGES-fork.md](CHANGES-fork.md), [docs/fork.md](docs/fork.md) and
[docs/specs/](docs/specs/) describe them.

Where the fork differs from upstream on purpose:

- `Brain` does not drive unless it is created with `motion=True`. Behaviors that drive set `drives = True`, use the
  `_drive()` and `_turn()` helpers of `ThreadedBehavior`, and never play wheel keyframes.
- `pycozmo/conn.py` is the fork's transport (prioritized stop, checked acknowledgements). Port upstream's fixes to it
  by hand.
- `Client.robot_orientation` is upstream's orientation from the accelerometer, plus `RobotOrientation.UPSIDE_DOWN`
  when the robot lies on its back with its treads up.
- CI runs all 15 combinations of system and Python version. The ruleset of `master` requires the Linux and Windows
  ones, `docs` and `package` by name, so renaming a job blocks merges. The macOS ones are not required: GitHub often
  has no macOS runner free.
- `pycozmo.wwise_audio` makes the sound of animations with the settings of the sound banks. `pycozmo.anim_audio` is
  upstream's simpler engine, kept unchanged as the fallback; playback in `Client` is upstream's too.
- `pycozmo.face_vision` detects and recognizes faces; `pycozmo.vision` is upstream's motion detection.

## How master is built

`master` is zayfod/master plus a short, linear stack of commits:

1. Structure commits, which set up where fork code goes (see [Layout rules](#layout-rules)).
2. One commit per theme of the fork: tooling and instructions, CI, protocol messages, transport and connection,
   resources, WWise sound, animation library, motion safety, vision, markers and cube lights, companion brain,
   robot tools, documentation. The message of each commit lists what it adds and the fork pull requests it comes
   from.

At each sync, the stack is rebased onto the latest zayfod/master and `master` is force-pushed. The previous `master`
is kept as a tag `archive/master-YYYY-MM-DD-<sha>`, so that old Cozmonaute submodule pins stay reachable. History
before the rebase model (merges of zayfod/master, until 2026-12-23) is kept the same way.

## Keeping up with zayfod

1. Run `scripts/sync-upstream.sh --dry-run` to see the new upstream commits and rehearse the rebase in a temporary
   worktree, then `scripts/sync-upstream.sh` (or `scripts/sync-upstream.sh BASE`, default `origin/master`). It tags
   BASE as `archive/master-DATE-SHA`, creates `sync/zayfod-DATE` from BASE and rebases it onto zayfod/master with
   rerere enabled, squashing `fixup!` commits. When `pycozmo/protocol_encoder.py` conflicts, it regenerates it; when
   upstream changes a file that the fork removes (see [Layout rules](#layout-rules)), it keeps it removed and says so.
2. If it stops on a conflict, resolve it, `git add` the files and run `scripts/sync-upstream.sh --continue`. Anything
   new that drives the motors must go through the fork's motion safety layer. Git remembers resolutions (rerere) for
   the next time.
3. The script lists the upstream commits that touch files the fork changes or overrides (check that the fork kept
   each change), checks that the encoder is up to date and runs ruff, mypy and pytest.
4. Try the result on the robot.
5. Publish it with the commands the script prints: push the archive tag, then
   `git push --force-with-lease=master:<old master> origin sync/zayfod-DATE:master`. The script never pushes.
6. Bump the Cozmonaute submodule `third_party/pycozmo` to the new master.

A weekly workflow (`.github/workflows/upstream-watch.yml`) opens or updates the issue "New zayfod commits to rebase
on" when zayfod/master has commits that master is not based on, and closes it once master is rebased.

## Changing the fork

- A change to an existing theme: commit it on a branch from `master` with `git commit --fixup=<theme commit>`, then
  squash it with `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash zayfod/master` before publishing (the sync script
  also squashes `fixup!` commits that reached `master`).
- A new theme: add a commit to the stack, before the documentation commit, with a short subject and a body that lists
  what it adds and the pull requests it comes from.
- Publishing a rewritten `master` follows step 5 above: tag the previous one, then force-push with a lease.

## Layout rules

The cost of a rebase is the number of places where fork commits change the same lines as upstream. Upstream changes
CHANGES.md, `pycozmo/client.py`, README.md, the animation and brain modules, the protocol declaration and the tests
most often. So:

- **Fork code lives in new files.** Upstream files get small, stable hooks: an import, a base class, a one-line call.
  The hooks are: `pycozmo/client/` and `pycozmo/client_upstream.py` (below), the last lines of
  `pycozmo/protocol_declaration.py` and `pycozmo/__init__.py` (`pycozmo/fork_modules.py`), one line in
  `docs/source/index.rst` (`docs/source/fork.rst`), in README.md and in AGENTS.md.
- **Client:** `pycozmo/client_upstream.py` is upstream's `pycozmo/client.py`, renamed without a change so that git
  carries upstream's changes over. Never edit it. `pycozmo/client/__init__.py` composes `Client` from it and one
  mixin module per theme (`connection`, `sound`, `animations`, `robot_state`, `motion`, `objects`). Override an
  upstream method in a mixin and call `super()`; replace it only when the fork really changes its body, and say so in
  the docstring.
- **Protocol:** declare messages and changes to upstream's declarations in `pycozmo/protocol_declaration_fork.py`.
  The encoder is generated: never resolve a conflict in it by hand, regenerate it.
- **Changes and documentation:** list fork changes in [CHANGES-fork.md](CHANGES-fork.md), never in upstream's
  CHANGES.md, which upstream writes at release time. The fork has no releases, so its entries come with each change,
  and each sync adds one for the upstream changes that affect the fork. Fork documentation goes in this file,
  [docs/fork.md](docs/fork.md) and `docs/specs/`; README.md and upstream's documentation pages stay upstream's.
- **Tests:** fork tests go in new files (`tests/test_*_fork.py`, or the test file of a fork module). An upstream test
  changes only when a fork change deliberately changes what it checks: `tests/test_send_thread.py` and
  `tests/test_conn.py` (retransmission), `tests/test_animation_wire.py` (host-side variability, body motion stopped
  with `AnimBody`), `tests/test_anim_controller.py` (the fork's animation controller sends the `EndAnimation` of a
  cancellation at once, and completes a cancelled animation when the robot ends it), `tests/test_lights.py` and
  `tests/test_anim.py` (colors encoded like the original application, with bit 15), and `tests/behavior/fakes.py`,
  `orientation.py`, `test_react_to_robot_shaken.py`, `test_drive_off_charger.py` and `test_pounce_on_motion.py`
  (behaviors that drive with leases and play no wheel keyframes). Upstream tests that check the internals of modules
  that the fork rewrites are removed: `tests/test_brain.py` (replaced by `tests/test_brain_fork.py`),
  `tests/test_activity.py` (replaced by `tests/test_activity_fork.py`; its tests of `Behavior.wants_to_run()` are in
  `tests/behavior/test_wants_to_run_fork.py`) and `tests/tools/test_resources.py` (the download of the resources,
  which the fork removes).
- **Fork-owned upstream modules:** where the fork rewrote an upstream module rather than adding to it, it changes it
  in place, and a conflict there is a reminder to port upstream's change by hand: `pycozmo/conn.py`, `frame.py`,
  `anim_controller.py`, `anim.py`, `audio.py`, `lights.py`, `brain.py`, `activity.py`, `emotions.py`, `behavior/`,
  `tools/update.py`, `tools/resources.py` and `examples/cube_lights.py` and `cube_light_animation.py`. Other upstream
  files get a few lines: `event.py` (events of the fork), `robot.py` (`UPSIDE_DOWN`), `camera.py` (`SETTLE_TIME`),
  `util.py`, `protocol_utils.py` and `tools/render.py`.
- `pyproject.toml` and `.github/workflows/` changes stay minimal, in blocks of their own where possible.

To measure the footprint: `git diff --stat zayfod/master master -- $(git ls-tree -r --name-only zayfod/master)` (`pycozmo/client.py`
shows as removed: it is `pycozmo/client_upstream.py`, unchanged).
