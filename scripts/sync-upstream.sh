#!/usr/bin/env bash
# Rebase the fork's stack of commits onto the latest zayfod/pycozmo master. See FORK.md.
#
#   scripts/sync-upstream.sh [--dry-run] [BASE]   rebase BASE (default origin/feat/cozmonaute) onto zayfod/master
#   scripts/sync-upstream.sh --continue           after resolving a conflict: continue the rebase, then check
#   scripts/sync-upstream.sh --check              run the checks on the current branch only
#   scripts/sync-upstream.sh --help
#
# The script tags BASE as archive/cozmonaute-DATE-SHA (old Cozmonaute submodule pins stay reachable after the
# force-push), creates sync/zayfod-DATE from BASE and rebases it onto zayfod/master with rerere enabled. Squashes
# "fixup!" commits into their theme commit. When pycozmo/protocol_encoder.py conflicts, it regenerates it instead of
# resolving it by hand; an upstream file that the fork removes stays removed. Then it runs ruff, mypy and pytest
# and prints the commands that publish the result. It never pushes. With --dry-run, it only rehearses the rebase in
# a temporary worktree and reports the conflicts.
#
# Set PYTHON to the interpreter of the development environment (default: python, or python3). To rehearse with
# another upstream revision, set UPSTREAM to it and NO_FETCH=1.
set -euo pipefail

UPSTREAM_URL=https://github.com/zayfod/pycozmo.git
UPSTREAM=${UPSTREAM:-zayfod/master}
ENCODER=pycozmo/protocol_encoder.py
DECLARATIONS="pycozmo/protocol_declaration.py pycozmo/protocol_declaration_fork.py pycozmo/tools/protocol_generator.py"
PYTHON=${PYTHON:-$(command -v python || command -v python3 || echo python3)}
GIT_REBASE=(git -c rerere.enabled=true -c rerere.autoupdate=true -c core.editor=true)

cd "$(git rev-parse --show-toplevel)"
STATE=$(git rev-parse --git-path sync-upstream.env)

usage() {
    sed -n '2,/^set -euo/p' "$0" | sed '$d; s/^# \{0,1\}//'
}

die() {
    echo "sync-upstream: $*" >&2
    exit 1
}

fetch() {
    [ "${NO_FETCH:-0}" = 1 ] && return 0
    git remote get-url zayfod >/dev/null 2>&1 || git remote add zayfod "$UPSTREAM_URL"
    git fetch --quiet zayfod master
    git fetch --quiet --tags origin 2>/dev/null || echo "(could not fetch origin: using the local refs)"
}

rebase_in_progress() {
    [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]
}

conflicts() {
    git diff --name-only --diff-filter=U
}

# Regenerate the protocol encoder when it is the only thing left in conflict among the protocol files.
regenerate_encoder() {
    local f
    conflicts | grep -qx "$ENCODER" || return 0
    for f in $DECLARATIONS; do
        if conflicts | grep -qx "$f"; then
            echo "Resolve $f first; $ENCODER is regenerated afterwards."
            return 0
        fi
    done
    echo "Regenerating $ENCODER instead of merging it."
    "$PYTHON" -m pycozmo.tools.protocol_generator >/dev/null
    git add "$ENCODER"
}

# Keep deleted the upstream files that a fork commit deletes (tests/tools/test_resources.py, see FORK.md), when
# upstream changed them: a modify/delete conflict.
resolve_removed() {
    local f
    for f in $(git status --porcelain | sed -n 's/^UD //p'); do
        echo "The fork removes $f, which upstream changed: kept removed. Port upstream's change to the fork's file."
        git rm --quiet -- "$f"
    done
}

# Continue the rebase as long as every conflict is solved by rerere, by regenerating the encoder or by keeping a
# file that the fork removes removed.
drive_rebase() {
    local previous="" current
    while rebase_in_progress; do
        regenerate_encoder
        resolve_removed
        current=$(git rev-parse --quiet --verify REBASE_HEAD 2>/dev/null || echo none)
        if [ -n "$(conflicts)" ]; then
            echo
            echo "Conflicts while applying $(git log -1 --format='%h %s' "$current" 2>/dev/null || echo "$current"),"
            echo "to resolve by hand (the fork's change must keep working on top of upstream's):"
            conflicts | sed 's/^/  /'
            echo
            echo "Resolve them, 'git add' the files, then run: scripts/sync-upstream.sh --continue"
            echo "To give up: git rebase --abort"
            return 1
        fi
        if [ "$current" = "$previous" ]; then
            git status --short
            die "the rebase does not move on (an empty commit?): finish it by hand, then run --continue."
        fi
        previous=$current
        "${GIT_REBASE[@]}" rebase --continue >/dev/null 2>&1 || true
    done
}

# The rebase, from the start, in the current worktree.
run_rebase() {
    local onto=$1
    GIT_SEQUENCE_EDITOR=: "${GIT_REBASE[@]}" rebase --interactive --autosquash "$onto" >/dev/null 2>&1 || true
    drive_rebase
}

# Upstream changes that the fork must check by hand: upstream files that the fork also changes, and upstream's
# client (pycozmo/client.py, kept as pycozmo/client_upstream.py), whose methods the fork's mixins override.
review_upstream_changes() {
    local old=$1 new=$2 files
    files=$(git diff --name-only "$new" HEAD --diff-filter=MD -- $(git ls-tree -r --name-only "$new") | grep -vx "$ENCODER" || true)
    files="$files pycozmo/client.py"
    echo "== Upstream commits since the previous sync that touch files the fork changes or overrides"
    git log --oneline "$old..$new" -- $files | sed 's/^/  /'
    echo "   Check that the fork's version keeps each of these changes (git show <commit>)."
}

checks() {
    echo "== Protocol encoder matches the declarations"
    "$PYTHON" -m pycozmo.tools.protocol_generator >/dev/null
    if ! git diff --quiet -- "$ENCODER"; then
        git diff --stat -- "$ENCODER"
        die "$ENCODER is stale: commit it with 'git commit --fixup' into the protocol commit of the stack."
    fi
    echo "== ruff";   "$PYTHON" -m ruff check
    echo "== mypy";   "$PYTHON" -m mypy
    echo "== pytest"; "$PYTHON" -m pytest -q
}

publish_hint() {
    # shellcheck disable=SC1090
    . "$STATE"
    echo
    echo "Checks passed on $BRANCH. Try it on the robot, then publish it:"
    echo
    echo "  git push origin refs/tags/$TAG"
    echo "  git push origin $NEW_UPSTREAM:refs/heads/master"
    echo "  git push --force-with-lease=feat/cozmonaute:$BASE_SHA origin $BRANCH:feat/cozmonaute"
    echo
    echo "Then bump the Cozmonaute submodule third_party/pycozmo to the new feat/cozmonaute."
}

finish() {
    # shellcheck disable=SC1090
    . "$STATE"
    git merge-base --is-ancestor "$NEW_UPSTREAM" HEAD || die "HEAD is not on top of zayfod $NEW_UPSTREAM."
    review_upstream_changes "$OLD_UPSTREAM" "$NEW_UPSTREAM"
    checks
    publish_hint
}

DRY_RUN_DIR=""

remove_dry_run_worktree() {
    [ -n "$DRY_RUN_DIR" ] || return 0
    git worktree remove --force "$DRY_RUN_DIR" >/dev/null 2>&1 || true
    rm -rf "$DRY_RUN_DIR"
}

dry_run() {
    local base_sha=$1 new=$2 status=0
    DRY_RUN_DIR=$(mktemp -d)
    trap remove_dry_run_worktree EXIT
    git worktree add --quiet --detach "$DRY_RUN_DIR" "$base_sha"
    echo "== Rehearsing the rebase in $DRY_RUN_DIR"
    (
        cd "$DRY_RUN_DIR"
        GIT_SEQUENCE_EDITOR=: "${GIT_REBASE[@]}" rebase --interactive --autosquash "$new" >/dev/null 2>&1 || true
        while rebase_in_progress; do
            regenerate_encoder
            resolve_removed
            if [ -n "$(conflicts)" ]; then
                echo "Conflict while applying: $(git log -1 --format='%h %s' REBASE_HEAD 2>/dev/null || echo '?')"
                conflicts | sed 's/^/  /'
                git rebase --abort
                exit 1
            fi
            "${GIT_REBASE[@]}" rebase --continue >/dev/null 2>&1 || true
        done
        echo "The stack rebases onto $UPSTREAM; the result is $(git rev-parse --short HEAD)."
        "$PYTHON" -m pycozmo.tools.protocol_generator >/dev/null
        git diff --quiet -- "$ENCODER" || echo "Warning: the rebased $ENCODER is stale; the sync regenerates it."
    ) || status=$?
    return $status
}

start() {
    local dry=$1 base=$2 base_sha new old date tag branch n
    git diff --quiet && git diff --cached --quiet || die "the working tree has uncommitted changes."
    rebase_in_progress && die "a rebase is in progress: finish it or run 'git rebase --abort'."
    fetch
    base_sha=$(git rev-parse --verify "$base^{commit}")
    new=$(git rev-parse "$UPSTREAM")
    old=$(git merge-base "$base_sha" "$new")
    echo "Fork:     $base ($(git rev-parse --short "$base_sha")), on zayfod $(git rev-parse --short "$old")"
    echo "Upstream: $UPSTREAM ($(git rev-parse --short "$new"))"
    if [ "$old" = "$new" ]; then
        echo "The fork is already on the latest zayfod/master."
        exit 0
    fi
    if [ -n "$(git rev-list --merges "$old..$base_sha")" ]; then
        die "$base has merge commits on top of zayfod: the stack must be linear (see FORK.md)."
    fi
    echo
    echo "New upstream commits:"
    git log --oneline --no-merges "$old..$new" | sed 's/^/  /'
    echo "Fork commits to replay:"
    git log --oneline --reverse "$old..$base_sha" | sed 's/^/  /'
    echo

    if [ "$dry" = 1 ]; then
        dry_run "$base_sha" "$new"
        return
    fi

    date=$(date +%Y-%m-%d)
    tag="archive/cozmonaute-$date-$(git rev-parse --short=7 "$base_sha")"
    branch="sync/zayfod-$date"
    n=2
    while git show-ref --quiet --verify "refs/heads/$branch"; do
        branch="sync/zayfod-$date-$n"
        n=$((n + 1))
    done
    git show-ref --quiet --verify "refs/tags/$tag" || git tag -a -m "feat/cozmonaute before the sync of $date" "$tag" "$base_sha"
    echo "Archived $base as tag $tag (pushed later, with the result)."
    git switch --quiet -c "$branch" "$base_sha"
    cat > "$STATE" <<STATE_EOF
OLD_UPSTREAM=$old
NEW_UPSTREAM=$new
BASE_SHA=$base_sha
TAG=$tag
BRANCH=$branch
STATE_EOF
    echo "Rebasing $branch onto $UPSTREAM..."
    run_rebase "$new" || exit 1
    finish
}

case "${1:-}" in
    -h|--help)
        usage
        ;;
    --continue)
        [ -f "$STATE" ] || die "no sync in progress."
        if rebase_in_progress; then
            regenerate_encoder
            [ -z "$(conflicts)" ] || die "files are still in conflict: $(conflicts | tr '\n' ' ')"
            "${GIT_REBASE[@]}" rebase --continue >/dev/null || true
            drive_rebase || exit 1
        fi
        finish
        ;;
    --check)
        checks
        ;;
    -n|--dry-run)
        start 1 "${2:-origin/feat/cozmonaute}"
        ;;
    -*)
        usage >&2
        exit 2
        ;;
    *)
        start 0 "${1:-origin/feat/cozmonaute}"
        ;;
esac
