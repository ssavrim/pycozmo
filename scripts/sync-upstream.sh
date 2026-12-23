#!/usr/bin/env bash
# Merge zayfod/pycozmo master into this fork, check the result and open a pull request.
#
#   scripts/sync-upstream.sh [BASE]    merge zayfod/master into a new branch made from BASE (default origin/master)
#   scripts/sync-upstream.sh --continue  after resolving conflicts and "git merge --continue": check, push, open the PR
#   scripts/sync-upstream.sh --check     run the checks only (no push, no PR)
#
# See FORK.md. The fork always merges upstream (no rebase), so zayfod/master stays an ancestor of the fork.
set -euo pipefail

REPO=ssavrim/pycozmo
UPSTREAM_URL=https://github.com/zayfod/pycozmo.git
UP=zayfod/master
PY=$(command -v python || command -v python3 || echo python3)

cd "$(git rev-parse --show-toplevel)"

fetch() {
    git remote get-url zayfod >/dev/null 2>&1 || git remote add zayfod "$UPSTREAM_URL"
    git fetch --quiet origin
    git fetch --quiet zayfod master
}

# The upstream commit the fork had before the latest merge of upstream: the merge base of the parents of the newest
# merge whose first parent is fork-only and whose second parent is upstream.
previous_upstream() {
    local m
    for m in $(git rev-list --merges HEAD); do
        if git merge-base --is-ancestor "$m^2" "$UP" && ! git merge-base --is-ancestor "$m^1" "$UP"; then
            git merge-base "$m^1" "$m^2"
            return
        fi
    done
    git merge-base HEAD "$UP"
}

# Lines that upstream added under pycozmo/ since the previous merge and that HEAD's version of the file lacks.
# Renames are followed, so a moved file only reports the lines that changed.
missing_lines() {
    local old=$1 f
    git diff -M -U0 --diff-filter=AMR "$old" "$UP" \
        | awk '/^\+\+\+ /{ f = substr($0, 7); next } /^\+/ && f ~ /^pycozmo\// { print f "\t" substr($0, 2) }' > "$TMP/added"
    cut -f1 "$TMP/added" | sort -u | while read -r f; do
        git show "HEAD:$f" > "$TMP/head" 2>/dev/null || : > "$TMP/head"
        awk -v f="$f" 'function trim(s) { gsub(/^[ \t]+|[ \t\r]+$/, "", s); return s }
            NR == FNR { seen[trim($0)] = 1; next }
            index($0, f "\t") == 1 { l = trim(substr($0, length(f) + 2)); if (l != "" && !(l in seen)) print f ": " l }' \
            "$TMP/head" "$TMP/added"
    done
}

checks() {
    local old
    TMP=$(mktemp -d)
    trap 'rm -rf "$TMP"' EXIT
    echo "== zayfod/master is an ancestor of HEAD"
    if ! git merge-base --is-ancestor "$UP" HEAD; then
        echo "No: $(git rev-list --count HEAD.."$UP") upstream commits are missing. Merge $UP first." >&2
        exit 1
    fi
    echo "yes"

    echo "== Test suite (python -m pytest -q)"
    if ! "$PY" -c "import pytest" 2>/dev/null; then
        echo "pytest is not installed for $PY. Install it with: $PY -m pip install -e '.[mcp]' --group test" >&2
        exit 1
    fi
    if ! "$PY" -m pytest -q 2>&1 | tee "$TMP/pytest"; then
        echo "Tests failed: fix them on this branch, commit, then run $0 --continue." >&2
        exit 1
    fi
    TESTS=$(tail -n 1 "$TMP/pytest")

    old=$(previous_upstream)
    echo "== Upstream lines added since $(git rev-parse --short "$old") and missing from HEAD (information only)"
    missing_lines "$old" > "$TMP/missing"
    MISSING=$(cat "$TMP/missing")
    if [ -n "$MISSING" ]; then
        echo "$MISSING"
        echo "($(wc -l < "$TMP/missing") lines: check that each was dropped on purpose)"
    else
        echo "none"
    fi
}

publish() {
    local branch base short body
    branch=$(git rev-parse --abbrev-ref HEAD)
    base=$(git config "branch.$branch.syncbase" || echo origin/master)
    base=${base#origin/}
    short=$(git rev-parse --short "$UP")
    body=$(printf 'Merges zayfod/master (%s) into the fork.\n\n## Upstream commits\n\n%s\n\n## Tests\n\n%s\n\n## Upstream lines missing from the fork (information)\n\n```\n%s\n```\n\nNext: robot trial, then merge this PR with a merge commit (not squash), then bump the Cozmonaute submodule third_party/pycozmo to the merge commit.\n' \
        "$short" "$(git log --oneline --no-merges "origin/$base..$UP" | sed 's/^/- /')" "$TESTS" "${MISSING:-none}")
    git push -u origin "$branch"
    gh pr create -R "$REPO" --base "$base" --head "$branch" --title "Merge zayfod/master ($short) into the fork" --body "$body"
    echo
    echo "After the robot trial and the merge of this PR, bump third_party/pycozmo in Cozmonaute to the merge commit."
}

case "${1:-}" in
--continue)
    fetch
    if [ -f "$(git rev-parse --git-path MERGE_HEAD)" ]; then
        echo "The merge is still in progress: resolve, git add, git merge --continue, then rerun." >&2
        exit 1
    fi
    checks
    publish
    ;;
--check)
    fetch
    checks
    ;;
*)
    BASE=${1:-origin/master}
    fetch
    if git merge-base --is-ancestor "$UP" "$BASE"; then
        echo "Already up to date with zayfod"
        exit 0
    fi
    echo "New upstream commits:"
    git log --oneline "$BASE..$UP"
    branch=sync/zayfod-$(date +%F)
    n=1
    while git show-ref --quiet "refs/heads/$branch" || git show-ref --quiet "refs/remotes/origin/$branch"; do
        n=$((n + 1))
        branch=sync/zayfod-$(date +%F)-$n
    done
    git switch -c "$branch" "$BASE"
    git config "branch.$branch.syncbase" "$BASE"
    # Remember conflict resolutions so that the next sync does not ask twice.
    git config rerere.enabled true
    git config rerere.autoupdate true
    if ! git merge --no-ff "$UP" -m "Merge zayfod/master ($(git rev-parse --short "$UP")) into the fork"; then
        echo
        echo "Conflicts in:"
        git diff --name-only --diff-filter=U | sed 's/^/  /'
        echo
        echo "Next steps:"
        echo "  1. Resolve them (motion must keep going through the fork's safety layer, see FORK.md)."
        echo "  2. git add <files>"
        echo "  3. git merge --continue"
        echo "  4. $0 --continue"
        exit 1
    fi
    checks
    publish
    ;;
esac
