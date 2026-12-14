# simplenote-mcp-server

MCP server connecting Simplenote to Claude Desktop and other MCP clients. Python ≥3.10, package root `simplenote_mcp/`.

## Commands

```bash
pip install -e ".[dev,test,all]"
pre-commit install
make test-fast      # tests/, the primary CI-wired tree
make test-legacy    # simplenote_mcp/tests/, a separate pytest process on purpose (see the Makefile)
```

Each Bash call is a fresh shell: run `.venv/bin/<tool>`, because a bare `pytest`/`ruff`/`mypy`/`bandit` resolves through the pyenv shim to the global environment.

## Local Contracts

- **`setup.py` stays a one-line `setup(version=...)` shim**: the release scripts rewrite it with sed.
- **Package metadata lives only in `pyproject.toml`'s `[project]` table.** Leave out `license-files`: the Docker build context excludes LICENSE, and a pattern that matches nothing becomes a setuptools error after 2027-02-18. After a packaging change, `python -m build` prints no warnings (from the Docker builder's files, only `README.md cannot be found`), and the wheel's `METADATA` and file list differ from main's only where intended.
- **Releases are manual**: `release.yml` runs only on `workflow_dispatch`; merging a PR to `main` never cuts a release.
- **The runtime Docker image has no pip, setuptools or wheel** (the final stage uninstalls them). Install runtime dependencies in the builder stage from `requirements-runtime-lock.txt`, and add nothing after the uninstall that needs pip, setuptools or `pkg_resources`: that brings back the Trivy findings from their vendored packages (#937). Check a Dockerfile change with a local `linux/amd64` build and `trivy image`.
- **Both lock files target Python 3.13**, not the `requires-python` floor: several pins need ≥3.11, so installs on 3.10–3.12 go through `pyproject.toml`. Don't hold lock pins back for 3.10; dropping 3.10 means raising `requires-python` in its own PR.
- **A read-only root needs writable `/tmp`, `simplenote_mcp/logs/` and `HOME`**: import writes logs and `~/.simplenote_mcp/logs/metrics`, startup writes PID files to the temp directory, and without a writable `HOME` the server exits at import with `Read-only file system`. `docker-compose.yml` and the Helm chart mount all three (`HOME` is `/home/mcp`); keep them.
- **No credentials, tokens, or Simplenote account data** in any AGENTS.md, doc, script output, or committed fixture, ever.
- **`docs/changelog.md` includes the root `CHANGELOG.md`** (`pymdownx.snippets`): edit only the root file.

## Verification

- `make test-fast` and `make test-legacy` (both must pass; never in one pytest invocation)
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- `.venv/bin/mypy simplenote_mcp`
- `.venv/bin/bandit -c pyproject.toml -r simplenote_mcp` (always `-c`: bandit doesn't read `[tool.bandit]` on its own)
- `.venv/bin/python scripts/quality/check_version_consistency.py`

---

## DOX framework

- DOX is highly performant AGENTS.md hierarchy installed here
- Agent must follow DOX instructions across any edits

### Core Contract

- AGENTS.md files are binding work contracts for their subtrees
- Work products, source materials, instructions, records, assets, and durable docs must stay understandable from the nearest applicable AGENTS.md plus every parent AGENTS.md above it

### Read Before Editing

1. Read the root AGENTS.md
2. Identify every file or folder you expect to touch
3. Walk from the repository root to each target path
4. Read every AGENTS.md found along each route
5. If a parent AGENTS.md lists a child AGENTS.md whose scope contains the path, read that child and continue from there
6. Use the nearest AGENTS.md as the local contract and parent docs for repo-wide rules
7. If docs conflict, the closer doc controls local work details, but no child doc may weaken DOX

Do not rely on memory. Re-read the applicable DOX chain in the current session before editing.

### Update After Editing

Every meaningful change requires a DOX pass before the task is done.

Update the closest owning AGENTS.md when a change affects:

- purpose, scope, ownership, or responsibilities
- durable structure, contracts, workflows, or operating rules
- required inputs, outputs, permissions, constraints, side effects, or artifacts
- user preferences about behavior, communication, process, organization, or quality
- AGENTS.md creation, deletion, move, rename, or index contents

Update parent docs when parent-level structure, ownership, workflow, or child index changes. Update child docs when parent changes alter local rules. Remove stale or contradictory text immediately. Small edits that do not change behavior or contracts may leave docs unchanged, but the DOX pass still must happen.

### Hierarchy

- Root AGENTS.md is the DOX rail: project-wide instructions, global preferences, durable workflow rules, and the top-level Child DOX Index
- Child AGENTS.md files own domain-specific instructions and their own Child DOX Index
- Each parent explains what its direct children cover and what stays owned by the parent
- The closer a doc is to the work, the more specific and practical it must be

### Child Doc Shape

- Create a child AGENTS.md when a folder becomes a durable boundary with its own purpose, rules, responsibilities, workflow, materials, or quality standards
- Work Guidance must reflect the current standards of the project or user instructions; if there are no specific standards or instructions yet, leave it empty
- Verification must reflect an existing check; if no verification framework exists yet, leave it empty and update it when one exists

Default section order:

- Purpose
- Ownership
- Local Contracts
- Work Guidance
- Verification
- Child DOX Index

### Style

- Keep docs concise, current, and operational
- Document stable contracts, not diary entries
- Put broad rules in parent docs and concrete details in child docs
- Prefer direct bullets with explicit names
- Do not duplicate rules across many files unless each scope needs a local version
- Delete stale notes instead of explaining history
- Trim obvious statements, repeated rules, misplaced detail, and warnings for risks that no longer exist

### Closeout

1. Re-check changed paths against the DOX chain
2. Update nearest owning docs and any affected parents or children
3. Refresh every affected Child DOX Index
4. Remove stale or contradictory text
5. Run existing verification when relevant
6. Report any docs intentionally left unchanged and why

### User Preferences

- Never bump versions manually; the release workflow (`workflow_dispatch` only) owns version bumps.
- Never include `[skip ci]` in commits.
- Always run the full test suite (both trees) after source changes; do not mark work done with failing tests.

### Child DOX Index

- `simplenote_mcp/server/AGENTS.md` — core server package: protocol handlers, tool registry, cache, security, credentials, vault encryption
- `simplenote_mcp/server/tool_handlers/AGENTS.md` — per-tool handler classes, grouped by domain, and the dispatch registry
- `simplenote_mcp/server/search/AGENTS.md` — query parser and boolean/fuzzy/date search engine
- `simplenote_mcp/server/monitoring/AGENTS.md` — metrics collection and alerting thresholds
- `simplenote_mcp/scripts/AGENTS.md` — runtime diagnostics scripts shipped inside the package
- `simplenote_mcp/tests/AGENTS.md` — legacy pytest tree (112 tests, separate invocation)
- `tests/AGENTS.md` — primary CI-wired pytest tree
- `scripts/AGENTS.md` — CI/quality/release tooling (not shipped)
- `helm/AGENTS.md` — Helm chart for Kubernetes deployment
- `.github/workflows/AGENTS.md` — CI/CD pipeline definitions
- `.claude/skills/AGENTS.md` — vendored agent skills (Claude Code + Copilot); edit via upstream, not in place (one declared correction, see its README)
