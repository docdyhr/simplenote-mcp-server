"""Tests for scripts/ci/ensure_main_ci.sh and the workflow that runs it.

GitHub starts no push workflows for a merge made with GITHUB_TOKEN, so six
Dependabot merges reached main on 2026-12-27 with no CI run and no security
scan. The script starts whichever is missing. A fake ``gh`` on PATH records
every call, so no test touches GitHub.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "ci" / "ensure_main_ci.sh"
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
SHA = "94f53520f33e508ee3c177ee5f338acbb062f68c"

pytestmark = pytest.mark.skipif(
    not (shutil.which("bash") and shutil.which("jq")), reason="needs bash and jq"
)

# Runs exist for the workflows named in FAKE_HAS_RUN (event FAKE_EVENT), and for any
# dispatched here. The script's own --jq filter runs on the reply, as gh would run it.
FAKE_GH = r"""#!/bin/bash
echo "$*" >> "$FAKE_GH_LOG"
case "$*" in
  "api repos/o/r/commits/main "*) echo "$FAKE_SHA" ;;
  "api repos/o/r/actions/workflows/"*"/runs?head_sha=$FAKE_SHA&branch=main"*)
    [ -z "${FAKE_API_FAILS:-}" ] || exit 1
    wf="${2#*workflows/}"; wf="${wf%%/*}"
    if [[ " $FAKE_HAS_RUN " == *" $wf "* ]] || grep -q "^workflow run $wf " "$FAKE_GH_LOG"
    then runs="{\"event\":\"${FAKE_EVENT:-push}\"}"; else runs=""; fi
    [ -z "${FAKE_NEVER_LISTED:-}" ] || runs=""
    echo "{\"workflow_runs\":[$runs]}" | jq "$4" ;;
  "workflow run "*" --repo o/r --ref main") ;;
  *) echo "unexpected gh call: $*" >&2; exit 2 ;;
esac
"""


def _run(tmp_path: Path, *workflows: str, **env: str):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    log = tmp_path / "gh.log"
    log.touch()
    base = {k: v for k, v in os.environ.items() if k not in {"SHA", "DRY_RUN"}}
    result = subprocess.run(
        ["bash", str(SCRIPT), *workflows],
        env={
            **base,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "FAKE_GH_LOG": str(log),
            "FAKE_SHA": SHA,
            "FAKE_HAS_RUN": "",
            "REPO": "o/r",
            "POLL_SECONDS": "0",
            **env,
        },
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    calls = log.read_text().splitlines()
    return result, [c.split()[2] for c in calls if c.startswith("workflow run ")]


def test_starts_every_missing_run(tmp_path):
    result, started = _run(tmp_path, "unified-ci.yml", "security.yml")
    assert result.returncode == 0, result.stderr
    assert started == ["unified-ci.yml", "security.yml"]


def test_a_head_that_has_its_runs_gets_no_second_one(tmp_path):
    result, started = _run(
        tmp_path,
        "unified-ci.yml",
        "security.yml",
        FAKE_HAS_RUN="unified-ci.yml security.yml",
    )
    assert result.returncode == 0, result.stderr
    assert started == []


def test_starts_only_the_missing_one(tmp_path):
    result, started = _run(
        tmp_path, "unified-ci.yml", "security.yml", FAKE_HAS_RUN="unified-ci.yml"
    )
    assert result.returncode == 0, result.stderr
    assert started == ["security.yml"]


def test_a_pull_request_run_does_not_cover_main(tmp_path):
    result, started = _run(
        tmp_path,
        "security.yml",
        FAKE_HAS_RUN="security.yml",
        FAKE_EVENT="pull_request",
    )
    assert result.returncode == 0, result.stderr
    assert started == ["security.yml"]


def test_dry_run_starts_nothing(tmp_path):
    result, started = _run(tmp_path, "unified-ci.yml", DRY_RUN="1", SHA=SHA)
    assert result.returncode == 0, result.stderr
    assert "would start one" in result.stdout
    assert started == []


def test_an_api_error_fails_instead_of_passing_as_covered(tmp_path):
    result, started = _run(tmp_path, "unified-ci.yml", FAKE_API_FAILS="1")
    assert result.returncode != 0
    assert started == []


def test_a_run_that_is_never_listed_warns_and_the_rest_still_start(tmp_path):
    result, started = _run(
        tmp_path, "unified-ci.yml", "security.yml", FAKE_NEVER_LISTED="1"
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("::warning::") == 2
    assert started == ["unified-ci.yml", "security.yml"]


def test_sha_is_refused_outside_a_dry_run(tmp_path):
    result, started = _run(tmp_path, "unified-ci.yml", SHA=SHA)
    assert result.returncode == 2
    assert started == []


def test_the_workflow_names_what_exists():
    """A renamed pipeline or a workflow without workflow_dispatch would make
    this silently never fire, or fail at the dispatch."""

    def load(name: str) -> dict:
        return yaml.safe_load((WORKFLOWS / name).read_text())

    # YAML 1.1 reads the bare key `on` as True.
    workflow = load("main-ci-after-merge.yml")
    assert workflow[True]["workflow_run"]["workflows"] == [
        load("unified-ci.yml")["name"]
    ]
    # Without these the dispatch is refused, or a PR's code runs with a write token.
    job = workflow["jobs"]["ensure-main-ci"]
    assert job["permissions"] == {"contents": "read", "actions": "write"}
    assert job["steps"][0]["with"]["ref"] == "main"
    command = workflow["jobs"]["ensure-main-ci"]["steps"][-1]["run"].split()
    assert command[:2] == ["bash", "scripts/ci/ensure_main_ci.sh"]
    assert command[2:] == ["unified-ci.yml", "security.yml"]
    for name in command[2:]:
        assert "workflow_dispatch" in load(name)[True]
