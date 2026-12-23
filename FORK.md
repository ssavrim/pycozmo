# The ssavrim fork of PyCozmo

This fork of [zayfod/pycozmo](https://github.com/zayfod/pycozmo) is the robot layer of Cozmonaute (its
`third_party/pycozmo` submodule). On top of upstream it adds a safety layer for motion (finite values, speed,
acceleration and duration limits, a 10 s cap on wheel commands, leases, stop on failure and a prioritized
`StopAllMotors`), a hardened transport, the companion brain, mood and needs, cube light patterns, marker
recognition, preparation of the original resources from the user's APK, an MCP server, a speech dataset tool and
the robot validation tool. [CHANGES.md](CHANGES.md) and [docs/specs/](docs/specs/) describe them.

Where the fork differs from upstream on purpose:

- `Brain` does not drive unless it is created with `motion=True`. Behaviors that drive set `drives = True`, use the
  `_drive()` and `_turn()` helpers of `ThreadedBehavior`, and never play wheel keyframes.
- `pycozmo/conn.py` is the fork's transport (prioritized stop, checked acknowledgements). Port upstream's fixes to it
  by hand.
- CI runs all 15 combinations of system and Python version. The ruleset of `master` requires the Linux and Windows
  ones, `docs` and `package` by name, so renaming a job blocks merges. The macOS ones are not required: GitHub often
  has no macOS runner free.
- `pycozmo.wwise_audio` makes the sound of animations with the settings of the sound banks. `pycozmo.anim_audio` is
  upstream's simpler engine, kept unchanged as the fallback; playback in `Client` is upstream's too.
- `pycozmo.face_vision` detects and recognizes faces; `pycozmo.vision` is upstream's motion detection.

## Keeping up with zayfod

The fork merges upstream; it does not rebase any more, so zayfod/master stays an ancestor of the fork's master.

1. Run `scripts/sync-upstream.sh` (or `scripts/sync-upstream.sh BASE`, default `origin/master`). It creates
   `sync/zayfod-YYYY-MM-DD` and merges zayfod/master into it.
2. If it reports conflicts, resolve them, `git add` the files, `git merge --continue`, then run
   `scripts/sync-upstream.sh --continue`. Anything new that drives the motors must go through the fork's motion
   safety layer in `pycozmo/client.py`. Git remembers resolutions (rerere) for the next time.
3. The script checks that zayfod/master is an ancestor, runs the tests, lists upstream lines that the fork lacks
   (check that each was dropped on purpose), pushes the branch and opens a pull request.
4. Try the result on the robot.
5. Merge the pull request with a merge commit, not a squash or a rebase, so that upstream history stays an ancestor.
6. Bump the Cozmonaute submodule `third_party/pycozmo` to the merge commit.

A weekly workflow (`.github/workflows/upstream-watch.yml`) opens or updates the issue "New zayfod commits to merge"
when zayfod/master has commits that master lacks, and closes it once they are merged.
