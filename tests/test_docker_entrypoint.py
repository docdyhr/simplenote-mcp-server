"""The Docker entrypoint must keep stdout for the MCP protocol.

MCP's stdio transport reads every stdout line as a JSON-RPC message. The image's
entrypoint (``docker-entrypoint.sh``, copied to ``/app/entrypoint.sh``) prints which
launcher it picked before it ``exec``s the server; on stdout that banner reached the
client as a malformed message at every start. Both launch paths are driven here with
stub executables on a minimal ``PATH``, so no server or Python package is needed.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
ENTRYPOINT = REPO_ROOT / "docker-entrypoint.sh"
STUB_OUTPUT = '{"jsonrpc": "2.0", "stub": true}'
# Resolved once on the caller's PATH: the script runs with a minimal PATH below.
BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None, reason="the entrypoint is a bash script")


def _stub(bin_dir: Path, name: str) -> None:
    """Write an executable that prints one protocol-shaped line, as the server would."""
    path = bin_dir / name
    path.write_text(f"#!/bin/sh\necho '{STUB_OUTPUT}'\n")
    path.chmod(0o755)


def _run(bin_dir: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(BASH), str(ENTRYPOINT)],
        capture_output=True,
        text=True,
        timeout=10,
        env={"PATH": f"{bin_dir}:/usr/bin:/bin"},
        check=False,
    )


@pytest.mark.parametrize(
    ("stub_name", "banner"),
    [
        ("simplenote-mcp-server", "Using console script: simplenote-mcp-server"),
        ("python", "Using module execution: python -m simplenote_mcp"),
    ],
    ids=["console-script", "module-fallback"],
)
def test_launch_banner_goes_to_stderr(tmp_path: Path, stub_name: str, banner: str):
    _stub(tmp_path, stub_name)

    result = _run(tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stdout == STUB_OUTPUT + "\n", (
        "stdout must carry only the server's own output"
    )
    assert banner in result.stderr
