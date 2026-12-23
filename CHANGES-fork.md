Changes of the ssavrim fork
===========================

What the fork changes on top of upstream PyCozmo (see [FORK.md](FORK.md)). Upstream's changes are in
[CHANGES.md](CHANGES.md), which the fork leaves as it is.

Unreleased
----------
- The fork is now zayfod/master plus a stack of commits, one per theme, rebased on upstream at each sync instead of
    merging it. `scripts/sync-upstream.sh` rebases; the previous masters are kept as `archive/master-*` tags. Fork
    changes are listed in this file instead of CHANGES.md, and fork code lives in files of its own: `Client` is
    composed in the `pycozmo.client` package from upstream's client (`pycozmo/client_upstream.py`) and the fork's
    mixins, and the fork's protocol declarations are in `pycozmo.protocol_declaration_fork`.
