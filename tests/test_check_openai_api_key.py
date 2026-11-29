"""Tests for scripts/ci/check_openai_api_key.sh (the eval gate's key check).

The script decides whether the LLM evaluations run. A present but expired
key used to start mcp-evals, which hangs after a 401 until the suite's
timeout fires (#1092), so a present key is now checked with GET /v1/models
first. These tests run the real script with real curl against a local HTTP
server standing in for the OpenAI endpoint, and follow a rejected key's
skip reason through parse_eval_results.py and render_quality_gate_report.sh.
"""

import http.server
import importlib.util
import json
import os
import shutil
import socket
import stat
import subprocess
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CI_DIR = REPO_ROOT / "scripts" / "ci"
SCRIPT = CI_DIR / "check_openai_api_key.sh"
RENDERER = CI_DIR / "render_quality_gate_report.sh"
GOOD_KEY = "sk-test-good-key"
EXPIRED_KEY = "sk-test-expired-key"
BASE_PATH = "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"
REJECTED_REASON = "OpenAI API key rejected (HTTP 401)"

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("curl") is None,
    reason="needs bash and curl",
)


def _load_parser():
    spec = importlib.util.spec_from_file_location(
        "parse_eval_results", CI_DIR / "parse_eval_results.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeOpenAI(http.server.BaseHTTPRequestHandler):
    """Answer /v1/models: 200 for GOOD_KEY, 401 for any other bearer token.

    Paths under /status/<code> return that code, for the inconclusive cases.
    """

    seen_auth: list[str] = []

    def do_GET(self):  # noqa: N802 (http.server API)
        auth = self.headers.get("Authorization", "")
        type(self).seen_auth.append(auth)
        if self.path.startswith("/status/"):
            code = int(self.path.rsplit("/", 1)[1])
        else:
            code = 200 if auth == f"Bearer {GOOD_KEY}" else 401
        self.send_response(code)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, format, *args):  # noqa: A002 (http.server API)
        """Keep the test output quiet."""


@pytest.fixture
def fake_openai():
    _FakeOpenAI.seen_auth = []
    server = http.server.HTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def _run(tmp_path, key, url, path=BASE_PATH):
    output = tmp_path / "github_output"
    output.touch()
    env = {"PATH": path, "GITHUB_OUTPUT": str(output), "OPENAI_MODELS_URL": url}
    if key is not None:
        env["OPENAI_API_KEY"] = key
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    placeholder = tmp_path / "evaluation-output.txt"
    return (
        result,
        output.read_text(),
        placeholder.read_text() if placeholder.exists() else None,
    )


def test_missing_key_skips_without_calling_the_api(tmp_path, fake_openai):
    result, output, placeholder = _run(tmp_path, None, f"{fake_openai}/v1/models")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=false\n"
    assert placeholder == "Evaluations skipped: API key not available\n"
    assert _FakeOpenAI.seen_auth == []


def test_accepted_key_runs_the_evaluations(tmp_path, fake_openai):
    result, output, placeholder = _run(tmp_path, GOOD_KEY, f"{fake_openai}/v1/models")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    assert placeholder is None
    assert _FakeOpenAI.seen_auth == [f"Bearer {GOOD_KEY}"]


def test_rejected_key_is_skipped_with_a_warning(tmp_path, fake_openai):
    """#1092: an expired key must not start mcp-evals, which would hang."""
    result, output, placeholder = _run(
        tmp_path, EXPIRED_KEY, f"{fake_openai}/v1/models"
    )
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=false\n"
    assert placeholder == f"Evaluations skipped: {REJECTED_REASON}\n"
    assert "::warning title=OpenAI API key rejected::" in result.stdout
    assert EXPIRED_KEY not in result.stdout + result.stderr


@pytest.mark.parametrize("code", [403, 429, 500, 503])
def test_inconclusive_status_still_runs(tmp_path, fake_openai, code):
    """403 can be a restricted key without the models scope: not a skip."""
    result, output, placeholder = _run(
        tmp_path, GOOD_KEY, f"{fake_openai}/status/{code}"
    )
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    assert placeholder is None
    assert f"returned HTTP {code}" in result.stdout


def test_unreachable_endpoint_still_runs(tmp_path):
    # A port that was just bound and released: nothing listens on it.
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    result, output, placeholder = _run(tmp_path, GOOD_KEY, f"http://127.0.0.1:{port}/")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    assert placeholder is None
    assert "returned HTTP 000" in result.stdout
    assert "curl:" in result.stderr  # --show-error names the cause


def test_key_is_not_passed_on_curls_command_line(tmp_path, fake_openai):
    """The header goes through curl's config on stdin, never argv."""
    shim_dir = tmp_path / "shim"
    shim_dir.mkdir()
    argv_log = tmp_path / "curl-argv.txt"
    real_curl = shutil.which("curl", path=BASE_PATH)
    assert real_curl
    shim = shim_dir / "curl"
    shim.write_text(
        f'#!/bin/bash\nprintf "%s\\n" "$@" > "{argv_log}"\nexec "{real_curl}" "$@"\n'
    )
    shim.chmod(shim.stat().st_mode | stat.S_IXUSR)
    result, output, _ = _run(
        tmp_path,
        GOOD_KEY,
        f"{fake_openai}/v1/models",
        path=f"{shim_dir}{os.pathsep}{BASE_PATH}",
    )
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    argv = argv_log.read_text()
    assert "--config" in argv
    assert GOOD_KEY not in argv
    assert _FakeOpenAI.seen_auth == [f"Bearer {GOOD_KEY}"]


def test_rejected_reason_reaches_the_parser(tmp_path, fake_openai):
    parser = _load_parser()
    _run(tmp_path, EXPIRED_KEY, f"{fake_openai}/v1/models")
    content = (tmp_path / "evaluation-output.txt").read_text()
    r = parser.parse_evaluation_results(content, exit_code="")
    assert r["status"] == "skipped"
    assert r["error"] == REJECTED_REASON


def test_routine_no_key_skip_has_no_reason():
    parser = _load_parser()
    r = parser.parse_evaluation_results(
        "Evaluations skipped: API key not available\n", exit_code=""
    )
    assert r["status"] == "skipped"
    assert r["error"] is None


def _render(tmp_path, error_reason):
    output = tmp_path / "github_output"
    output.touch()
    env = {
        "PATH": BASE_PATH,
        "GITHUB_OUTPUT": str(output),
        "STATUS": "skipped",
        "PASS_RATE": "0",
        "QUALITY_GATE_PASSED": "false",
        "RUN_RESULT": "success",
        "FAIL_THRESHOLD": "70",
        "EVALUATION_SUITE": "basic",
        "ERROR_REASON": error_reason,
    }
    result = subprocess.run(
        ["bash", str(RENDERER)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return (tmp_path / "quality-gate-report.md").read_text()


def test_report_names_a_rejected_key(tmp_path):
    report = _render(tmp_path, REJECTED_REASON)
    assert f"**Skipped** - {REJECTED_REASON}." in report
    assert "is not available to this run" not in report


def test_report_keeps_the_no_key_wording(tmp_path):
    report = _render(tmp_path, "")
    assert "`OPENAI_API_KEY` is not available to this run." in report


@pytest.mark.parametrize(
    "key", ['"sk-quoted"', "sk-two\nlines", "sk-a b", "sk-back\\slash"]
)
def test_malformed_key_is_skipped_without_calling_the_api(tmp_path, fake_openai, key):
    """A quote, backslash or whitespace would corrupt curl's config line."""
    result, output, placeholder = _run(tmp_path, key, f"{fake_openai}/v1/models")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=false\n"
    assert placeholder is not None
    assert placeholder.startswith("Evaluations skipped: OpenAI API key malformed")
    assert _FakeOpenAI.seen_auth == []
    assert key not in result.stdout + result.stderr


def test_bare_skip_marker_does_not_crash_the_parser():
    parser = _load_parser()
    r = parser.parse_evaluation_results("Evaluations skipped:", exit_code="")
    assert r["status"] == "skipped"
    assert r["error"] is None


CHECK_SCRIPT = REPO_ROOT / ".github" / "scripts" / "create-quality-gate-check.js"
_NODE_DRIVER = """
const script = require(process.argv[1]);
const github = {rest: {checks: {create: async (p) => console.log(JSON.stringify(p))}}};
script({github, context: {repo: {owner: "o", repo: "r"}, sha: "abc"}});
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        (REJECTED_REASON, REJECTED_REASON),
        ("", "OPENAI_API_KEY is not available to this run"),
    ],
)
def test_check_run_summary_names_the_skip_reason(reason, expected):
    env = {
        "PATH": BASE_PATH,
        "STATUS": "skipped",
        "ERROR_REASON": reason,
        "PASS_RATE": "0",
    }
    node = shutil.which("node")
    assert node
    env["PATH"] = f"{Path(node).parent}{os.pathsep}{BASE_PATH}"
    result = subprocess.run(
        ["node", "-e", _NODE_DRIVER, str(CHECK_SCRIPT)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)["output"]["summary"]
    assert summary.startswith(expected)
    if reason:
        assert "not available" not in summary
