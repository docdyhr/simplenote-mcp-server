#!/usr/bin/env bash
# Start each given workflow on main when main's HEAD has no run of it.
#
# Usage: REPO=owner/name [DRY_RUN=1] [SHA=<commit>] ensure_main_ci.sh <workflow.yml>...
#
# SHA (dry runs only) checks another commit than main's HEAD.
# Any API error fails the script: "could not look" must not read as "has a run".
set -euo pipefail

: "${REPO:?set REPO to owner/name}"
[ "$#" -gt 0 ] || { echo "usage: ensure_main_ci.sh <workflow.yml>..." >&2; exit 2; }
if [ -n "${SHA:-}" ] && [ -z "${DRY_RUN:-}" ]; then
  echo "SHA is for DRY_RUN only: a dispatch always runs main's HEAD" >&2
  exit 2
fi

sha="${SHA:-$(gh api "repos/$REPO/commits/main" --jq .sha)}"
echo "main: $sha"

# A pull_request run never counts: a fork's branch can be called main too.
runs_on_main() { # workflow
  gh api "repos/$REPO/actions/workflows/$1/runs?head_sha=$sha&branch=main&per_page=100" \
    --jq '[.workflow_runs[] | select(.event | IN("push", "workflow_dispatch", "schedule"))] | length'
}

for workflow in "$@"; do
  count="$(runs_on_main "$workflow")"
  if [ "$count" -gt 0 ]; then
    echo "$workflow: has $count run(s), nothing to do"
  elif [ -n "${DRY_RUN:-}" ]; then
    echo "$workflow: no run, would start one"
  else
    echo "$workflow: no run, starting one"
    gh workflow run "$workflow" --repo "$REPO" --ref main
    # Runs take a few seconds to be listed; the next queued job must see this one.
    count=0
    for _ in 1 2 3 4 5 6; do
      sleep "${POLL_SECONDS:-5}"
      count="$(runs_on_main "$workflow")"
      [ "$count" -eq 0 ] || break
    done
    # Started, but on a newer HEAD if main moved meanwhile; the next check looks again.
    [ "$count" -gt 0 ] || echo "::warning::$workflow was started but no run is listed for $sha yet"
  fi
done
