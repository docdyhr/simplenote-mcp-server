"""Tests for scripts/ci/check_openai_api_key.sh (the eval gate's key check).

The script decides whether the LLM evaluations run. A present but expired
key used to start mcp-evals, which hangs after a 401 until the suite's
timeout fires (#1092), so a present key is now checked with GET /v1/models
first. These tests run the real script with real curl against a local HTTP
server standing in for the OpenAI endpoint.
"""

import http.server
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "ci" / "check_openai_api_key.sh"
GOOD_KEY = "sk-test-good-key"
EXPIRED_KEY = "sk-test-expired-key"

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("curl") is None,
    reason="needs bash and curl",
)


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


def _run(tmp_path, key, url):
    output = tmp_path / "github_output"
    output.touch()
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
    env["GITHUB_OUTPUT"] = str(output)
    env["OPENAI_MODELS_URL"] = url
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
    assert placeholder == "Evaluations skipped: OpenAI API key rejected (HTTP 401)\n"
    assert "::warning title=OpenAI API key rejected::" in result.stdout
    assert EXPIRED_KEY not in result.stdout + result.stderr


def test_forbidden_key_is_skipped(tmp_path, fake_openai):
    result, output, placeholder = _run(tmp_path, GOOD_KEY, f"{fake_openai}/status/403")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=false\n"
    assert placeholder == "Evaluations skipped: OpenAI API key rejected (HTTP 403)\n"


@pytest.mark.parametrize("code", [429, 500, 503])
def test_inconclusive_status_still_runs(tmp_path, fake_openai, code):
    result, output, placeholder = _run(
        tmp_path, GOOD_KEY, f"{fake_openai}/status/{code}"
    )
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    assert placeholder is None
    assert f"returned HTTP {code}" in result.stdout


def test_unreachable_endpoint_still_runs(tmp_path):
    # Port 9 (discard) on localhost: nothing listens, so curl fails to connect.
    result, output, placeholder = _run(tmp_path, GOOD_KEY, "http://127.0.0.1:9/")
    assert result.returncode == 0, result.stderr
    assert output == "has-api-key=true\n"
    assert placeholder is None
    assert "returned HTTP 000" in result.stdout


def test_placeholder_is_reported_as_skipped(tmp_path, fake_openai):
    """The rejected-key placeholder must read as "skipped" to the parser."""
    import importlib.util

    _run(tmp_path, EXPIRED_KEY, f"{fake_openai}/v1/models")
    spec = importlib.util.spec_from_file_location(
        "parse_eval_results", REPO_ROOT / "scripts" / "ci" / "parse_eval_results.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    content = (tmp_path / "evaluation-output.txt").read_text()
    assert content.startswith(module.SKIPPED_MARKER)
