# tests/

## Purpose

Primary, CI-wired pytest tree (`testpaths = tests` in `pytest.ini`) — 75 test files. All new tests go here, not in the legacy `simplenote_mcp/tests/` tree (see that folder's `AGENTS.md`).

## Ownership

- One `test_*.py` per source module/feature area (e.g. `test_cache.py`, `test_advanced_search.py`, `test_tool_handlers*.py`, `test_auth*.py`, `test_config.py`).
- `conftest.py` — shared fixtures, all autouse unless noted: `isolate_token_file_cache` (redirects the keychain token-cache path to `tmp_path`), `reset_write_budget`, `reset_config_cache`, plus non-autouse `mock_simplenote_client`, `simplenote_env_vars`, `server_context`, `authenticated_context`.
- `fixtures_rate_limit.py`, `fixtures_retry.py` — shared fixture modules for rate-limit/retry test scenarios.
- `unit/` — currently empty; `test_server_comprehensive.py.disabled` / `test_server_integration.py.disabled` at this level are intentionally disabled, not stale cruft to delete without checking why first.

## Local Contracts

- Run with `SIMPLENOTE_OFFLINE_MODE=true` — real Simplenote credentials must never be required to run this suite.
- `pytest.ini`'s `env` block (pytest-env) pins `SIMPLENOTE_WRITE_MODE=false` over the caller's environment, so the read-only default that the tool-list tests assert holds even in a shell that exports write mode (from a local `.env`, say). `D:SIMPLENOTE_OFFLINE_MODE=true` is only a default, so an explicit `SIMPLENOTE_OFFLINE_MODE=false` still runs the live integration tests. A test that needs write mode sets it with `patch.dict`, and `test_config.py::TestSuiteEnvironmentPins` fails if the pin stops applying.
- Keep every pytest key above the `[coverage:run]` header in `pytest.ini`: a section header ends `[pytest]`, and pytest never reads a key below it. The `[coverage:*]` sections there are inert too, since coverage.py reads `setup.cfg`.
- **`pytest.ini` is the active pytest config.** pytest ignores `[tool.pytest.ini_options]` in `pyproject.toml` and warns about it at startup (`configfile: pytest.ini (WARNING: ignoring pytest config in pyproject.toml…)`). Change markers, `addopts` and timeouts in `pytest.ini`.
- Coverage gate: `--cov-fail-under=75` (`pytest.ini` `addopts`).
- Markers available: `unit`, `integration`, `perf`, `performance`, `security`, `slow`, `flaky`, `timeout`, `asyncio` (`--strict-markers` enforced — unregistered markers fail collection). `network`, `auth` and `offline` appear only in pyproject's ignored section, so using them fails collection.
- Do not merge this tree's pytest invocation with `simplenote_mcp/tests/` — both mutate process-global singletons (see `simplenote_mcp/server/monitoring/AGENTS.md`) and only reset state for their own tests.
- Offline-mode mock client (`server.py::_build_offline_mock_client()`) keeps an in-memory store: `add_note` returns a note with a `mock-note-N` key that `get_note`/`update_note` round-trip, and each fresh client starts empty. The autouse `isolate_token_file_cache` fixture points `keychain._CACHE_DIR` at the test's `tmp_path`, so assert "nothing cached" by listing `tmp_path`.
- `test_tool_pin_parity.py` fails when pyproject's exact `ruff`/`mypy` pin differs from `requirements-lock.txt`, the pre-commit hook `rev:`, or a `<tool>==` pin in a workflow. Dependabot bumps only pyproject and the lock, so on a failing bot PR bump the hook `rev:` on that branch. Don't loosen the test.
- `test_packaging_metadata.py` fails when package metadata moves out of `pyproject.toml`'s `[project]` table (classifiers, license, anything but `version` in `setup.py`, any `[metadata]`/`[options]` in `setup.cfg`), where setuptools ignores it, or when `include-package-data = false` goes (the `.sh` dev scripts would then enter the wheel). Move the metadata back; don't loosen the test.
- `test_deploy_writable_home.py` fails when `docker-compose.yml`'s `read_only` service or the Helm chart (`readOnlyRootFilesystem`) has no writable mount at `HOME` (the Dockerfile's `ENV HOME`, or a `HOME` override in the service or ConfigMap), where the server creates `~/.simplenote_mcp` at import. A `ro` mode, `readOnly: true`, or a configMap or secret volume doesn't count. Restore the mount; don't loosen the test. It also fails if `read_only` or `readOnlyRootFilesystem` is dropped: then delete it along with the read-only root.

- `test_check_openai_api_key.py` runs `scripts/ci/check_openai_api_key.sh` with real curl against a local HTTP server standing in for `GET /v1/models`. A 401 must skip the evals, because mcp-evals hangs after an auth error (#1092); every other status must still run them. A curl shim on `PATH` checks that the key stays out of curl's argv, and the rejected-key reason is followed through `parse_eval_results.py` and `render_quality_gate_report.sh`. Point `OPENAI_MODELS_URL` at the stub; never let a test reach the real endpoint.

## Work Guidance

- New tool handler → add tests here, not in `simplenote_mcp/tests/`, per `simplenote_mcp/server/AGENTS.md`'s tool-handler pattern.
- Prefer existing fixtures (`mock_simplenote_client`, `authenticated_context`) over hand-rolled mocks; grep for the symbol's real import path before mocking — mock where it's *used*, not where it's defined.

## Verification

- `make test-fast` — `SIMPLENOTE_OFFLINE_MODE=true .venv/bin/pytest tests/ -x -q --timeout=30`

## Child DOX Index

None.
