# Changelog

All notable changes to the Simplenote MCP Server project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- Removed unused internal code (dead-code sweep) from the dev-only `scripts/` tooling: eight
  never-called functions, methods and constants. The shipped package does not change.

### Fixed

- **Merges made by GitHub Actions now get CI on `main`.** GitHub starts no push workflows for a
  merge made with `GITHUB_TOKEN`, so auto-merged Dependabot updates reached `main` with no CI run,
  no security scan and no new `latest` Docker image. `main-ci-after-merge.yml` now starts the
  pipeline and the scan when `main`'s HEAD has no run of them.

- **The Docker image no longer writes its launch banner to stdout.** `docker-entrypoint.sh`
  printed `Using console script: simplenote-mcp-server` (or the `python -m` fallback line) on
  stdout before starting the server, and MCP clients read it as a malformed protocol message:
  a JSON parse error in the client's log at every start. Both lines now go to stderr, and
  `tests/test_docker_entrypoint.py` checks that stdout carries only the server's output on both
  launch paths. The matching troubleshooting entry in `docs/installation.md` is removed.

### Changed

- **Dev tooling**: `ruff` 0.17.6 → 0.17.8 and `mypy` 2.4.1 → 2.5.0 at every pin site:
  `pyproject.toml`'s `dev`/`all` extras, the dev lock and the pre-commit hooks. Dependabot's
  #1144 and #1142 left the hooks behind, and the pin-parity test failed both. Neither tool
  reports anything new.

### CI

- **Dependency Review accepts Python-2.0.1**: `distlib` 0.4.5 declares this licence, a later
  revision of the already allowed Python-2.0, so the required check failed its Dependabot PR
  (#1146). `distlib` 0.4.4 → 0.4.5 in the dev lock comes with it.

## [1.18.9] - 2026-12-14

### Changed

- **Runtime-lock updates since 1.18.8**: the Docker image (`requirements-runtime-lock.txt`) gets
  `cryptography` 51.0.0 → 51.0.1 (#1125), `idna` 3.20 → 3.21 (#1123) and `opentelemetry-api`
  1.45.3 → 1.46.1 (#1126). None of them fixes a published advisory: OSV reports no
  vulnerability in the runtime lock of 1.18.8 (56 pins). `pyproject.toml` doesn't change, so a
  `pip install` from PyPI resolves the same as before.

### Security

- **The Docker image is rebuilt with Debian's fixed glibc.** The published `v1.18.8` image
  (amd64 and arm64) carries `libc6 2.41-12+deb13u5`, which has eight CVEs: CVE-2026-136270
  (high), CVE-2026-84243, CVE-2026-115819, CVE-2026-121757, CVE-2026-121758 and
  CVE-2026-124024 (medium), and CVE-2026-100290 and CVE-2026-126765 (low). Debian's `deb13u6`
  fixes them, and code scanning closed all eight on `main`'s image on 2026-12-10. This release's
  image is built with the daily cache key below, so its `apt-get upgrade` layer installs the
  fixed package. The PyPI package doesn't bundle glibc: a `pip install` runs on the host's C
  library, which only the host's own OS updates can fix.

### CI

- **The Docker build's `apt-get upgrade` cache now expires daily instead of weekly.**
  `reusable-docker-build.yml` passes `CACHE_DATE` as `%Y-%m-%d` (was `%Y-W%V`, from #830).
  With the weekly key, a cached upgrade layer kept `libc6 2.41-12+deb13u5` in the image for
  days after Debian shipped `deb13u6`, leaving eight glibc CVEs (one high) open in code
  scanning. The next build of `main` after this change picks up the fixed package.

- **The Evaluation Quality Gate and its npm tooling are removed.** On each pull request the
  gate ran the prompts in `evals/*.yaml` with mcp-evals against the server in offline mode,
  graded by OpenAI models. It was never a required check, and it duplicated what the pytest
  suites already test against the same mock. What it measured beyond them, whether a model
  picks the right tool from its description, a grader-scored run per PR measured noisily
  (#1020), and only with a paid `OPENAI_API_KEY`. Since that secret was removed, the gate
  skipped on every PR, the owner's included, while its log blamed "Dependabot/fork PR".
  Removed: `evaluation-quality-gate.yml`, `mcp-evaluations.yml` and their three reusable
  workflows, the three `.github/scripts` helpers that posted the gate's check and comments,
  `scripts/ci/` (the key pre-flight from #1092 among them), `scripts/run-evals.sh`,
  `scripts/run-evals-docker.sh`, `setup-dev-env-with-evals.sh`, `test-mcp-evals.sh`,
  `Dockerfile.eval`, `docker-compose.eval.yml`, `mcp-server-wrapper.ts`, `tsconfig.json`,
  `package.json`, `package-lock.json`, `evals/test-minimal.ts` and `evals/test-minimal.yaml`,
  `docs/development/evaluation-best-practices.md` and the two test files. Without the npm
  tree, the 7 dismissed advisories in it go too: `ai` (GHSA-rwvc-j5jr-mgvh), `zod`
  (GHSA-mrhx-c7xc-m3w5), `@opentelemetry/sdk-node` and `@opentelemetry/exporter-prometheus`
  (GHSA-q7rr-3cgh-j5r3), `@opentelemetry/propagator-jaeger` (GHSA-45rx-2jwx-cxfr),
  `@opentelemetry/core` (GHSA-8988-4f7v-96qf) and `@ai-sdk/provider-utils`
  (GHSA-866g-f22w-33x8). Dependabot closed them as fixed on 2026-12-09, when the manifest
  went. Dependabot's weekly npm job goes as well. The prompts stay in
  `evals/` as input for a pre-release check run with Claude; `evals/README.md` says how.
  Nothing that ships changes: the npm tree was never in the Docker image or the PyPI package.

### Documentation

- **`CLAUDE.md` is now the single line `@AGENTS.md`.** It said Claude Code reads `AGENTS.md`
  on its own, which it does not. The root `AGENTS.md` (175 → 131 lines) drops rules that CI,
  tests, child `AGENTS.md` files or the governed file itself already carry.

## [1.18.8] - 2026-12-08

### Changed

- **Dependency refresh (2026-11-29)**: the Docker image (`requirements-runtime-lock.txt`) gets
  `starlette` 1.9.0 → 1.10.0, `uvicorn` 0.54.0 → 0.55.0, `sse-starlette` 3.5.1 → 3.7.1,
  `httpx2`/`httpcore2` 2.16.0 → 2.16.2, `typer` 0.29.1 → 0.29.3, `python-multipart` 0.0.32 →
  0.0.34, `multidict` 7.1.0 → 7.2.1, `pycparser` 3.11 → 3.12 and `annotated-doc` 0.0.6 → 0.0.7.
  That is the same set a clean `pip install .` resolves today. The dev lock moves the same pins
  plus 27 others, including two docs-tooling majors: `pymdown-extensions` 12.3 → 13.1.2 and
  `watchdog` 6.0.0 → 7.1.1. Under both versions `mkdocs build` builds all 48 pages. Apart from
  asset hashes, two pages differ: pymdown-extensions 13 fixes garbled emphasis on the
  product-requirements page, and mkdocstrings-python 2.0.11 drops a hover title on exception names.
  The dev lock now pins `cloudpickle` 3.1.3, which `joblib` requires and the lock had left out.
  `package-lock.json` gets `npm update` within the existing ranges (24 dev-only entries).
  Held back: `python-dateutil` 4.0.0 (`pyproject.toml` caps it at `<4.0.0`), `mando` 0.8 (radon
  6.0.1 requires `<0.8`) and `httpx` 0.29.0 (starlette declares `httpx<0.29.0`). No advisory is
  patched or introduced: OSV reports the same 7 dismissed `mcp-evals` transitive findings on
  `main` and on this branch. Both locks still target Python 3.13 only. 17 more packages now need
  Python ≥3.11 (`pymdown-extensions` 13 needs ≥3.11.5), which doesn't change who can install the
  locks.
- **Runtime-lock updates since the refresh**: the Docker image also gets `cryptography` 50.0.2 →
  51.0.0 (#1114, which raises `pyproject.toml`'s cap from `<51.0.0` to `<52.0.0`),
  `opentelemetry-api` 1.45.2 → 1.45.3 (#1111), `pydantic` 2.14.3 → 2.14.4 with `pydantic_core`
  2.50.4 → 2.50.5 (#1095), `certifi` 2026.10.23 → 2026.11.20 (#1096) and `charset-normalizer`
  3.5.2 → 3.5.3 (#1098). None of them fixes a published advisory: OSV reports no vulnerability in
  the runtime lock of 1.18.7 or of this release (56 pins each). The dev lock now takes `httpx`
  0.29.0 (#1109), held back above: starlette caps `httpx<0.29.0` only in its `full` extra, which
  nothing here installs.

### Security

- **Minimum dependency versions raised past known advisories.** `pyproject.toml` allowed five
  runtime dependencies at versions with published advisories: `aiohttp>=3.9.0` (110 OSV
  records), `cryptography>=44.0.0` (12), `mcp>=2.0.0` (5), `starlette>=0.49.1` (10) and
  `urllib3>=2.6.3` (10, also in the `test` and `all` extras). The minimums are now the lowest
  release that fixes them all: `aiohttp>=3.14.4`, `cryptography>=50.0.0`, `mcp>=2.2.0`,
  `starlette>=1.3.1` and `urllib3>=2.8.0`. OSV reports no advisory against any of these, and
  each supports Python 3.10. The Docker image and a fresh `pip install` already resolved newer
  versions, so only installs pinned to old versions change. Both locks already meet the new
  minimums and don't change. A Python 3.10 environment at exactly these minimums
  (`uv pip compile --resolution lowest-direct`) passes the suite. The exception is
  `tests/test_cache_utils_advanced.py::TestCacheErrorRecovery::test_cache_sync_partial_failure`,
  which hangs on Python 3.10 at any dependency versions; CI tests only Python 3.13.

### CI

- **Dependabot auto-merge now calls the org workflow.** The `dependabot-auto-merge` job in `auto-merge.yml` and `reusable-dependabot-auto-merge.yml` are replaced by `dependabot-auto-merge.yml`, a thin caller of `docdyhr/.github/.github/workflows/dependabot-auto-merge.yml` at `v1.1.0` (pinned by commit SHA) on `pull_request`. Patch updates and minor updates of development dependencies get auto-merge; minor production updates now wait for review (the old job merged them); majors get the `needs-human` label. `ruff`, `cryptography`, `requests`, `urllib3` and `aiohttp` are held by whole package name (the old `contains()` test also held e.g. `types-requests`). It no longer approves the PR.
- The evaluation quality gate now checks that `OPENAI_API_KEY` is accepted before it starts mcp-evals (#1092).
  `scripts/ci/check_openai_api_key.sh` used to check only that the secret was set, so an expired key started the
  suite, mcp-evals hung after its first 401, and every code-touching PR waited out the ~10-minute timeout and
  showed a failed `run-evaluations` job. The script now calls `GET /v1/models` (20 s cap). A 401 skips the
  evaluations with a warning annotation, and the gate report now says "OpenAI API key rejected (HTTP 401)" instead
  of "not available to this run". Any other result still runs them: a 403 can be a restricted key that lacks only
  the models scope, and a network error, 429 or 5xx says nothing about the key. A key whose quota is used up still
  lists models, so it is not caught. A secret holding a quote, backslash or whitespace is skipped as malformed.
  The key goes to curl through its config on stdin, not argv, and the check run names the skip reason too.
  `tests/test_check_openai_api_key.py` covers each case against a local stub server.

## [1.18.7] - 2026-11-26

### Fixed

- Docker Compose and the Helm chart exited at startup in every release since 1.16.1. Both run
  the image with a read-only root filesystem (`read_only: true`, `readOnlyRootFilesystem: true`),
  and the server creates `~/.simplenote_mcp` at import, for its metrics, so it stopped with
  `OSError: [Errno 30] Read-only file system: '/home/mcp/.simplenote_mcp'`.
  `docker-compose.yml` now mounts a tmpfs at the image's `HOME`, `/home/mcp`, and the chart an
  emptyDir; the root stays read-only. With the 1.18.5 image in offline mode, main's Compose file
  exits with status 1 and that error, while the fixed one serves `/mcp` and passes the image's
  health check. A container run with the chart's read-only root, volumes and probes passes
  `/health` and `/ready`, and `helm lint`, `helm template` and `scripts/validate-helm.py` pass.
  `tests/test_deploy_writable_home.py` fails if either mount goes or turns read-only, and
  PyYAML, which it reads the files with, is now declared in the `test` and `all` extras. Plain
  `docker run`, whose root is writable, and the PyPI package were not affected.
- `docs/installation.md` was still a copy of the README from October 2025, and its instructions
  didn't all work. Its Docker quick start ran the image detached without `MCP_TRANSPORT=http`,
  so the server started on stdio, found stdin closed and exited at once, leaving nothing on port
  8000. It called the `latest` image tag the latest stable release, but `latest`, like `main`, is
  rebuilt from the `main` branch. And it never mentioned `SIMPLENOTE_WRITE_MODE`, without which
  every tool that writes is hidden. The page is now an installation guide: the Python package
  (pipx, uv, pip), Claude Desktop and Claude Code setup, Docker over stdio and HTTP, Compose,
  Helm with an existing Secret, a source install, install-time settings, upgrade, uninstall and
  troubleshooting. It documents the token lookup order (`SIMPLENOTE_TOKEN`, the token cache, the
  macOS Simplenote app's keychain entry, then password sign-in), that a token Simplenote rejects
  stays cached until you delete it, the `X.Y.Z` release tags, `MCP_HTTP_ALLOWED_HOSTS` values
  with their port, and that the package needs macOS or Linux, because
  `simplenote_mcp/server/logging.py` calls `os.getuid()` at import, which Windows' Python lacks.
  pipx, `uv tool install` and `uvx` (on Python 3.10 and 3.15), the image over stdio and HTTP,
  and the Compose file were run against the 1.18.5 release in offline mode, and the Helm
  commands were checked with `helm template`. The README's feature list, badges, tool table,
  eval results and development notes are gone from the page, so `docs/DOCUMENTATION_GUIDE.md`
  and `docs/ci-cd/documentation.md` no longer list its badges, and
  `docs/development/evaluation-best-practices.md`'s "Development Setup Guide" link now points
  at its source-install section.

## [1.18.6] - 2026-11-20

### Removed

- Smithery. The listing no longer exists: `smithery.ai/servers/docdyhr/simplenote-mcp-server`
  returns 404, as does the old `/server/@docdyhr/...` address, while other servers' pages load.
  So the one-click install (`npx -y @smithery/cli install @docdyhr/simplenote-mcp-server`) had
  nothing to install. The README and `docs/installation.md` drop that install option and the
  Smithery badge (Smithery's badge endpoint now returns 404 for every server), and
  `smithery.yaml`, the listing's config, is deleted. The PyPI, Docker and Helm install paths are
  unchanged.

### Security

- The README's opening paragraph, which PyPI also renders as the project description, linked
  "Claude Desktop" and "MCP Python SDK" to repositories under `github.com/johnsmith9982`. That
  GitHub account does not exist (the API returns 404 for the user and both repositories), so
  the name may be open to registration by anyone, who could then serve their own "Claude
  Desktop" or SDK from this project's front page. The links, also in `docs/installation.md`,
  now point to https://claude.ai/download and https://github.com/modelcontextprotocol/python-sdk.
  PyPI shows each release's own README, so the pages of 1.18.5 and earlier keep the old links.

### Fixed

- Docs pages frozen at v1.8.1. `docs/changelog.md` was a copy of the CHANGELOG last updated for
  1.8.1; it now renders the root `CHANGELOG.md` through `pymdownx.snippets`. `docs/installation.md`
  showed a static `version-1.8.1` badge, now PyPI's live version badge, and status badges for
  `ci.yml`, `code-quality.yml` and `docker-publish.yml`, workflows that no longer exist; it now
  shows `unified-ci.yml` and `security.yml`, as the README does.
- Docs that still presented removed workflows as current. `docs/ci-cd/documentation.md`'s badge
  inventory listed the `ci.yml`, `code-quality.yml` and `docker-publish.yml` badges as working,
  beside a `version-1.4.0` badge; it now points to the README's badge block and
  `scripts/validate-badges.py --readme <file>` instead of keeping a copy, its badge-check example
  names `unified-ci.yml`, and the page is marked as a May 2025 snapshot.
  `docs/development/linting-guide.md` named `code-quality.yml` and `ci.yml` as the linting
  workflows; it now names `unified-ci.yml` (Validate job) and `security.yml`. Dated reports
  elsewhere in `docs/` that describe those workflows are left as written.
- The README's coverage badge was a static "77%" linked to a local `htmlcov/` build that isn't in
  the repository; main measures 86%. It's now Codecov's live badge for `main`.
- Package metadata: no release ever published its classifiers. They were set only in `setup.py`,
  which setuptools ignores once `pyproject.toml` has a `[project]` table, so PyPI lists none for
  1.18.5; they now live in `[project].classifiers`. That list says
  `Development Status :: 5 - Production/Stable`, where the `setup.py` copy said `3 - Alpha`: the
  1.x line has followed semver since 1.0.0 (2025-04), and the README calls the Helm chart
  production-ready. It also adds `Typing :: Typed` for the `py.typed` marker the wheel ships.
  `project.license` moves from the deprecated
  `{text = "MIT"}` table to the SPDX expression `"MIT"` (PEP 639; setuptools stops accepting the
  table after 2027-02-18), and the build requirement rises from `setuptools>=42` to
  `setuptools>=77.0.3`, which accepts it (76.1.0 refuses it). `setup.py` is now a shim passing
  only the `version` the release tooling tracks. Its stale `install_requires` copy
  (`mcp[cli]>=1.10.0`) and `setup.cfg`'s `[metadata]`/`[options]` sections are gone, as are two
  `MANIFEST.in` excludes that matched nothing, so `python -m build` prints no warnings (1.18.5's
  build printed six distinct ones, 24 lines in all). The wheel and sdist hold the same files as
  1.18.5's. Apart from the version and the README text, the only METADATA changes are
  `License-Expression: MIT` replacing `License: MIT`, the eight classifiers, and a dropped
  `Dynamic: requires-python`. `tests/test_packaging_metadata.py` keeps the metadata in `[project]`.

## [1.18.5] - 2026-11-20

### Security
- **`opentelemetry-api` 1.45.1 → 1.45.2 in both lock files** (GHSA-mf5v-w3w3-f6cg, medium: denial
  of service through quadratic-time `traceparent` parsing; fixed in 1.45.2). It's a runtime
  dependency: `mcp` 2.3.0 requires `opentelemetry-api>=1.28.0`. The Docker image installs it from
  `requirements-runtime-lock.txt`, so the 1.18.4 images ship 1.45.1 and this release's images ship
  1.45.2. The PyPI package's own dependency ranges don't change: a new `pip install` already
  resolves 1.45.2, and an existing environment needs `pip install -U opentelemetry-api`.
- **`hono` 4.13.13 → 4.13.18 and `@hono/node-server` 2.1.5 → 2.1.8 in the npm eval tooling** clear
  five `hono` advisories (GHSA-46wx-v44x-9hh2, GHSA-4h7h-rv7c-7m2v, GHSA-4m76-xfj5-7975 and
  GHSA-h7mg-cq63-vhpq, medium; GHSA-3gg2-335m-rxc6, low; all fixed in 4.13.16) and two
  `@hono/node-server` ones (GHSA-jpvv-r467-5p4w and GHSA-qv5m-9pm6-hqp3, medium; fixed in 2.1.6).
  Both are dev dependencies that arrive via `@modelcontextprotocol/sdk`, and the npm tree isn't in
  the Docker image or the PyPI package.
- **`body-parser` 2.3.0 → 2.4.0 in the npm eval tooling** (GHSA-27r3-jxmh-p828, high: denial of
  service through trailing bytes after a compressed request body; fixed in 2.4.0). It is a dev
  dependency that arrives via `express` 5.3.0, which both `@modelcontextprotocol/sdk` and
  `mcp-evals` 2.0.1 require. Its `^2.3.0` range already admits 2.4.0, so only `package-lock.json`
  changes. The npm tree isn't in the published Docker image or the PyPI package. `npm audit` on the
  lock goes from 33 to 32 vulnerable packages. The `mcp-evals` 2.0.1 transitive findings remain, as
  does `zod` 3.25.76, which is fixed only in 4.x while its dependents require `zod ^3`.

### Changed
- **Dependency refresh**: besides `opentelemetry-api`, the Docker image's runtime lock moves
  `annotated-doc` 0.0.6, `anyio` 4.16.0, `certifi` 2026.10.23, `click` 8.5.1, `pydantic` 2.14.3 with
  `pydantic_core` 2.50.4, `sse-starlette` 3.5.1, `typing-inspection` 0.4.5 and `tzdata` 2026.6. The
  dev lock moves 23 pins, those 10 included. `pydantic` and `pydantic_core` move as a pair, because
  each `pydantic` release pins one exact `pydantic-core`: a Dependabot PR that paired 2.14.2 with
  the wrong core couldn't install (#1038), and #1053 replaced it. `ruff` 0.17.1 → 0.17.4 and `mypy`
  2.4.0 → 2.4.1 move at every pin site: `pyproject.toml`'s `dev`/`all` extras, the dev lock and the
  pre-commit hooks. The package's runtime dependency ranges in `pyproject.toml` are unchanged.

### Fixed
- **Running the server through the root `simplenote_mcp_server.py` shim always logged at DEBUG**:
  the shim set `LOG_LEVEL=DEBUG` before importing the server, which overrode any level set in the
  environment (`LOG_LEVEL`, `SIMPLENOTE_LOG_LEVEL`, `MCP_LOG_LEVEL`, `LOGLEVEL` or `DEBUG`). It no
  longer sets it, so the environment decides, with INFO as the default. README's Local Development
  section runs the server this way. The shim isn't in the PyPI package or the Docker image, so the
  `simplenote-mcp-server` command and the image were never affected.
- **The vendored `dependabot` skill misdescribed `[dependabot skip]`**: `.claude/skills/dependabot/SKILL.md`
  and `references/pr-commands.md` said the marker lets Dependabot "rebase over" commits you push to its
  branch. It actually lets Dependabot force-push over them, discarding them. Both lines now say so, matching
  the other docdyhr repos that vendor this skill, and `.claude/skills/README.md` declares the two lines as the
  only local difference from upstream `cb64ad1` until upstream fixes the wording.
- **The Helm docs pointed at a chart repository that doesn't exist**: the chart README and
  `docs/ci-cd/docker-setup.md` told readers to `helm repo add` a repository at
  `https://docdyhr.github.io/simplenote-mcp-server`. That URL returns 404, because the chart isn't
  published to any chart repository. Both now install from the chart in this repository
  (`./helm/simplenote-mcp-server`).
- **`pytest.ini`'s `env` block never applied, so two tool-list tests failed in a shell that exports
  `SIMPLENOTE_WRITE_MODE=true`**: the block sat below the `[coverage:run]` and `[coverage:report]`
  headers, which end the `[pytest]` section, so pytest-env never read it.
  `test_returns_tool_list_normally` and `test_handle_list_tools_full_coverage` assert the read-only
  default, so a shell that loads write mode from a local `.env` got all 30 tools and both tests
  failed, while CI, which leaves the variable unset, stayed green. The block now sits inside
  `[pytest]` and pins `SIMPLENOTE_WRITE_MODE=false`. `SIMPLENOTE_OFFLINE_MODE=true` is set only
  when the variable is unset, so an explicit `SIMPLENOTE_OFFLINE_MODE=false` still runs the live
  integration tests. A guard test in `tests/test_config.py` fails if the write-mode pin stops
  applying. The other pytest keys stranded below those headers (`asyncio_default_fixture_loop_scope`,
  the `timeout` keys and the `log_cli` keys) move into `[pytest]` too. `addopts` already passed the
  timeout and asyncio mode that matter. The `[coverage:*]` sections stay in `pytest.ini`, marked as
  inert: coverage.py reads `setup.cfg`.
- **The Codecov upload step's report path was ignored**: `reusable-python-test.yml` passed
  `file: ./coverage.xml`, but codecov-action v7 has a `files` input and no `file` input, so the
  setting was silently dropped. It now passes `files:`.

## [1.18.4] - 2026-10-28

### Security
- **`virtualenv` 21.14.7 → 21.14.12 in `requirements-lock.txt`** (GHSA-c978-59m8-c77v, high:
  generated POSIX console launchers interpret destination paths as shell syntax; GHSA-43mp-35q3-x3fq
  and GHSA-cw65-gx24-rc82, medium; all fixed in 21.14.9, published 2026-10-21). The fix is in the
  dev lock only: `virtualenv` comes in through `pre-commit` and isn't in the Docker image or the
  package's dependencies. In the npm eval tooling, `qs` 6.15.3 → 6.16.1 and `fast-uri` 3.1.7 → 3.1.9
  clear GHSA-4mjr-xmp4-gh2g, GHSA-x5fp-wj9c-mxmx and GHSA-hrr3-gc8f-f4qj. The `mcp-evals` 2.0.1
  transitive findings (`@opentelemetry/*`, `@ai-sdk/*`, `ai`) remain, because no fixed 2.x exists.

### Changed
- **`python-dateutil` 3.x is now allowed** (`>=2.8.0,<4.0.0`, previously `<3.0.0`). Both locks move to
  3.0.0 and gain its one new dependency, `tzdata` 2026.5: dateutil no longer bundles its own time zone
  database. 3.0 still supports Python 3.10, and 4.x will be the series that requires 3.11, which the
  `<4.0.0` cap keeps out. The release mostly rewrites `dateutil.tz`. The server only calls
  `dateutil.parser.parse(text, fuzzy=False)` (in `search/date_parser.py`), and 42 date strings
  (offsets, `Z`, named zones, past 2038, invalid input) parse identically under 2.9.0.post0 and 3.0.0.
- **Dependency refresh**: the Docker image (`requirements-runtime-lock.txt`) gets `starlette` 1.7.0 →
  1.9.0, `httpx2`/`httpcore2` 2.13.1 → 2.16.0, `rpds-py` 2026.6.3 → 2026.9.1 and `more-itertools`
  11.1.0 → 11.2.1, the same set a clean `pip install .` resolves today. The dev lock moves 30 pins.
  These include `ruff` 0.17.0 → 0.17.1, bumped in `pyproject.toml`'s `dev`/`all` extras and the
  pre-commit hook too, with the same zero findings and formatting as 0.17.0. They also include
  `pre-commit` 4.7.0, `pytest-mock` 3.17.0, and `rpds-py` 0.30.0 → 2026.9.1, which now matches the
  runtime lock. Held back: `mando` 0.8, since radon 6.0.1 requires `<0.8`. This refresh also held
  back `python-dateutil` 3.0.0 as a major needing its own review; it came in separately, in the entry
  above.
- **Both lock files now target Python 3.13 only**: 17 dev-lock pins and 5 runtime-lock pins need
  Python ≥3.11 (`main`'s runtime lock already had one, `rpds-py` 2026.6.3). So
  `pip install -r requirements*-lock.txt` and Docker builds with `PYTHON_VERSION=3.10` no longer
  work on 3.10. CI, Dependabot and the image default all use 3.13. Installs from PyPI or
  `pyproject.toml` on 3.10–3.12 are unaffected, because the resolver picks compatible versions
  (e.g. `starlette` 1.7.0 on 3.10). Both lock headers and `AGENTS.md` now say this.

### Fixed
- **The LLM evaluations never produced a result, and both eval workflows still showed green**:
  - *Evaluation Quality Gate*: it ran on Node 18, where `mcp-evals` 2.0.1 crashes on start
    (`ERR_REQUIRE_ESM`: it `require()`s `tsx`'s ES-module loader). This happened on every run since
    2026-10-20, the first day the key it checked was present. It also checked `ANTHROPIC_API_KEY`,
    although every `evals/*.yaml` uses `provider: openai`, and it never passed a key to the eval step.
    On top of that, `parse_eval_results.py` looked for "N passed … M failed" lines that `mcp-evals`
    never prints, so even a working run counted 0 tests. Each crash was reported as "PASSED (Below
    Threshold)".
  - The gate now runs on Node 24 with `npm ci` and `OPENAI_API_KEY`. It reads the grader's five 1–5
    ratings per eval, and an eval passes at a mean ≥ 3.5. When the grader's reply isn't plain JSON,
    `mcp-evals` substitutes all-zero ratings with "Error running evaluation: …". That eval is now
    reported as ungraded with that reason, never as a 0.0 score, and is left out of the pass rate,
    which counts graded evals only. In the first two real runs (2026-10-26) every graded eval passed
    (14 of 14). The 4 of 18 results that were ungraded would otherwise have capped the rate at 77.8%,
    and one more grader slip would have shown 66.7%, below the 70% threshold. The PR comment shows
    the rate's graded count, and the run's job summary lists each eval with its result or reason. A
    crash, a non-zero exit, zero evals or no graded evals now fails the run job instead of reporting
    a rate, and the PR comment gives the parser's reason (e.g. "no graded evals: all 9 are
    ungraded", or a timeout). A Dependabot
    or fork PR without the key is reported as skipped. `mcp-evals` hangs after any OpenAI error, so the run is now cut off a minute before the
    step timeout and reported as timed out. The gate also runs when its own workflows, scripts or the
    TypeScript wrapper change, and a newer push cancels a superseded run. The eval server now runs
    with `SIMPLENOTE_WRITE_MODE=true` (on the offline mock client): without it the server offered
    only its 9 read-only tools, so the create/update/delete evals couldn't pass. `package.json`'s
    `engines` now says Node ≥ 20.19.
  - *MCP Evaluations* passed `simplenote_mcp_server.py` to `mcp-evals`, which only loads JS/TS
    (`ERR_UNKNOWN_FILE_EXTENSION`), so it never ran either. It also re-ran the basic suite through
    `mclenhard/mcp-evals`, which installs `mcp-evals` unpinned. Its eval run, the
    `reusable-mcp-eval-run.yml` workflow and its two helper scripts are removed. The workflow, renamed
    *Eval File Check*, now only validates changed `evals/*.yaml` files, with Python and a pinned PyYAML
    and no longer installs `mcp-evals`. New tests in `tests/test_parse_eval_results.py`.

## [1.18.3] - 2026-10-21

### Security
- **`certifi` 2026.7.22 → 2026.10.19 (CRITICAL, GHSA-6q48-6c7w-9gw2)**: the old bundle trusts emSign
  root CAs whose intermediate CA keys were compromised. Bumped in `requirements-runtime-lock.txt` (the
  Docker image) and `requirements-lock.txt`. `certifi` has no dependencies, so nothing else moves.
  PyPI installs already resolve the fixed version. The v1.18.2 and v1.18.0 images carry the old
  bundle; the v1.18.3 image is the first with the fixed one.
- **Release vulnerability reports were always empty**: `generate_release_security_reports.py`
  ran `pip-audit -r pyproject.toml`, which fails because `pyproject.toml` isn't a requirements
  file. Any non-zero exit, including pip-audit's own "vulnerabilities found", was replaced with a
  "No vulnerabilities found" report. The summary also read a `vulnerabilities` key that pip-audit
  doesn't emit, so it said 0 even when a report existed. So every release's
  `vulnerability-report.*` and `vulnerability-summary.json` claimed a clean scan regardless of
  the dependencies. In an environment with `urllib3` 1.26.5, the old script reported 0
  vulnerabilities and exited 0. The script now audits the scanned environment directly, keeps
  pip-audit's report when it finds something, exits non-zero when a scan fails, and merges ids
  pip-audit lists twice. The new `tests/test_generate_release_security_reports.py` covers each
  of these cases.

### Fixed
- **Every release left its `release/vX.Y.Z` branch behind**: `release.yml` merges the release PR
  with `gh pr merge --auto --delete-branch`, but `gh` can't delete a branch that auto-merge merges
  later, and the repo doesn't auto-delete head branches. `release/v1.18.2` was still there
  (deleted 2026-10-21). The new `scripts/release/delete_merged_release_branch.sh` runs last in
  `release.yml` and `release-finish.yml`, marked `continue-on-error`. It deletes the branch only when
  its tip is the merged PR's head and no open PR uses it.
- **Offline mode wrote junk token files and failed background start-up**: with
  `SIMPLENOTE_OFFLINE_MODE=true` the client is a `MagicMock`, but `_test_simplenote_connection` still
  acquired and cached a token for it. `cache_token()` got the mock's username and token, built the
  filename from its repr, created it with `os.open(O_CREAT)`, then failed the write with `TypeError`.
  Each offline start therefore left a zero-byte `<MagicMock name='mock.username.replace().replace()'
  …>.token` file in `~/.config/simplenote-mcp/` (12 found) and logged a failed background cache
  initialization. Only the offline client now carries an explicit marker, and its connection test
  skips token acquisition. The keychain cache also refuses non-string or empty emails and tokens
  before touching the disk. New tests in `tests/test_offline_token_cache.py`.
- **Bandit ran without its config**: bandit doesn't read `[tool.bandit]` unless passed
  `-c pyproject.toml`, and the `security / Security` job, four scripts, `.claude-code-hooks.yaml` and
  three docs ran it bare. A bare run reports 455 LOW findings (437 in the legacy test tree), against
  0 with the config. The hooks file's "all checks" chain could never pass, because bandit exits 1
  on any finding. All of them now pass `-c pyproject.toml`. The unread `.bandit` YAML, which
  contradicted `[tool.bandit]`, is removed. `tests/test_bandit_config_usage.py` fails on any bare
  invocation.
- **Release SBOMs described the build runner, not the package**: the release build never
  installed the package before scanning, so the SBOMs listed `twine`, `build` and the scanners
  themselves but not `mcp` or `simplenote-mcp-server` (v1.18.1's had 77 components and no
  `mcp`). The build now installs the built wheel into a clean venv with an up-to-date pip, and
  the script scans that venv (`--python`) from its own interpreter, so the scanners stay out.
  Replayed against the `v1.18.2` tag, this gives 57 components and 0 known vulnerabilities.
- **The release tag could land on a later commit**: `release.yml` tagged `origin/main`'s HEAD
  after the release PR merged, so a PR merged in between would have got the tag. The new
  `scripts/release/tag_release_commit.sh` tags the release PR's merge commit, after checking that
  it is on `origin/main` and that its `VERSION` matches. `tests/test_tag_release_commit.py`
  covers the race and each refusal. On the same setup, the old step tagged the later commit.
- **Release build failed on the vendored agent skills**: #980's `.claude/skills/` has a LICENSE
  without a final newline and a doc example of a hardcoded PEM key header that
  `detect-private-key` flags. Nothing ran pre-commit over every file before the release build
  did, so v1.18.2's build job was the first to fail on it, and that release has no CI-generated
  security reports. pre-commit's global `exclude` now skips `.claude/skills/`, as ruff already
  does. The new `tests/test_precommit_exclude.py` checks that the pattern skips the vendored
  tree but still checks `.github/` (#944).

### Changed
- **The Validate job runs `pre-commit run --all-files`**, with the hook environments cached.
  Local commits only check the files they touch, so before this, failures in untouched or
  vendored files first surfaced in the release build, after the tag and GitHub release were
  public. The release build no longer runs pre-commit. A failed Validate already blocks merges,
  because `test / Test` and `security / Security` are never created.
- **`release.yml` waits up to 5.5 hours for its release PR to merge**, up from 15 minutes. The
  bot-opened PR's workflow runs need a human to approve them. On 2026-10-20 the approval came
  after the window closed, so the job failed before tagging and v1.18.2 had to be re-run.
- **The release build runs the report script from the workflow's own commit**, not from the
  release tag, so a rebuild of an older tag gets current tooling. The attach step uses
  `gh release upload --clobber`, which changes only the assets, never a release's notes or
  "latest" flag.

### Added
- **`release-finish.yml`**: a `workflow_dispatch` recovery path for a release `release.yml` didn't
  finish. It tags the merged `release/vX.Y.Z` PR's commit if the tag is missing, and creates the
  GitHub Release from the tag's CHANGELOG section if that is missing. Then it rebuilds the
  package and re-attaches the security reports, and optionally publishes the Docker image.
  Every step is safe to re-run, so it also regenerates reports for older releases.

### Removed
- **CI: the `claude-dependabot-merge.yml` and `claude-status-check.yml` callers.** Their header
  said the cross-repo orchestrator in `docdyhr/.github` owned their schedule, but it never
  dispatched them; it checks this repo itself every week. Dependabot PRs still merge through
  `auto-merge.yml`. Keep the `ANTHROPIC_API_KEY` secret: `evaluation-quality-gate.yml` uses it.

## [1.18.2] - 2026-10-20

### Security
- **Least-privilege tokens for six workflow jobs**: CodeQL (switched back on 2026-10-08 after
  sitting unconfigured since January) flagged six jobs with no `permissions:` block. This repo's
  default workflow token is write-scoped, so each ran with write access it never used. Five now
  get `permissions: {}`; `security.yml`'s job gets exactly the `contents: read` and
  `security-events: write` that the org `security-scan.yml@v1` reusable workflow declares.

### Changed
- **`tool_handlers.py` split into a `tool_handlers/` package**: the 3,165-line module is now
  ten domain modules (`notes`, `editing`, `search`, `tags`, `history`, `trash`, `publishing`,
  `vault`, `admin`) plus `base.py` and `registry.py`. The code moved verbatim; the only edit is
  a lazy registry import in `get_server_info` to avoid an import cycle.
  `from simplenote_mcp.server.tool_handlers import X` still works for every handler, the
  registry, the base class and the shared constants. Tests that patched helpers on the old
  module now patch the submodule that uses them (e.g. `tool_handlers.editing.date`).
- **Tool schemas and prompt templates moved out of `server.py`** (2,617 → 1,663 lines): every
  `types.Tool` definition now lives in `server/tool_schemas.py` (`build_read_tools`,
  `build_write_tools`, `build_fallback_tools`), and the prompt handlers in `server/prompts.py`.
  `handle_list_tools` still applies the write-mode filter and the error fallback, and
  `handle_list_prompts`/`handle_get_prompt` are still importable from `server.py`. The
  `list_tools`, `list_prompts` and `get_prompt` output is byte-identical to before.
  Resources, transports and the client singleton stay in `server.py`, because tests patch
  them there.
- **`tool_handlers/` is now type-checked**: the `mypy.ini` `ignore_errors` override carried over
  from the single-module layout is gone. It was hiding only 2 errors: `list_tags` sort keys
  typed as `object`. One annotation fixes both.
- **Agent skills vendored under `.claude/skills/`**: 9 skills from `github/awesome-copilot`
  (source commit `cb64ad1`), loaded by both Claude Code and Copilot. ruff excludes the
  directory. Their `github-release` and `conventional-commit` skills were left out, because they
  bypass this repo's release automation. Nothing under `.claude/` ships in the package or image.

### Removed
- **`.github/scripts/monitor-security-alerts.py` (dead code)**: nothing ran it (no workflow,
  Makefile target, or doc referenced it), and it was the source of two high CodeQL alerts for
  clear-text logging and storage of sensitive data. It only ever wrote secret *types*, not values.
- **`scripts/validate-version-pinning.py` (superseded)**: no workflow, Makefile target or hook
  ran it. It treated the pre-commit config as the source of truth, but Dependabot bumps
  `pyproject.toml`, so it would have accepted #971's drift.
  `tests/test_tool_pin_parity.py` replaces it in the required Test job.
  `docs/ci-cd/improvements-summary.md` now says so.
- **`.github/actions/setup-quality-tools/` (dead code)**: no workflow or action used this
  composite action, and its `ruff==0.15.5` / `mypy==1.17.1` pins had drifted from
  `pyproject.toml` (`ruff==0.17.0`, `mypy==2.4.0`). That made it a stale pin site for every
  ruff or mypy bump.

### Fixed
- **The release version bump deleted `pyproject.toml` comments**: `bump_version.sh` set the
  version with a `toml.load`/`toml.dumps` round-trip, which drops comments and reformats
  arrays. The first v1.18.2 release PR (#999, closed) deleted the comment under `[tool.ruff]`
  and rewrote `[".claude/skills"]` as `[ ".claude/skills",]`. The new
  `scripts/release/set_pyproject_version.py` rewrites only the `[project]` `version` line. The
  new `tests/test_set_pyproject_version.py` checks that a bump of the real `pyproject.toml`
  changes exactly one line, and runs `bump_version.sh` end to end.
- **Claude Status Check always reported secret scanning as "NOT CHECKED"**: the caller passes
  secrets to the shared `docdyhr/.github` workflow explicitly rather than with `secrets: inherit`,
  and it mapped only `ANTHROPIC_API_KEY` and `SLACK_WEBHOOK_URL`. The repo's
  `STATUS_CHECK_ALERTS_TOKEN` therefore never reached the workflow, even though `v1` declares
  it. The caller now maps it too, and the explicit least-privilege list stays. The caller also
  grants the read-only `actions`, `checks`, `statuses` and `vulnerability-alerts` scopes, whose
  absence made the shared check's CI, Issues and Dependabot sections come back HTTP 403 as N/A.
- **Threshold monitor shared and miscounted its state** (`monitoring/thresholds.py`):
  - Every default `PerformanceThresholdMonitor` shared the same `PerformanceThreshold` objects
    (a shallow `list.copy()`), so violations one monitor counted applied to all of them.
    Monitors now deep-copy the defaults. An explicit empty threshold list is now honoured
    instead of being replaced by the defaults.
  - `get_threshold_status()`, served at `GET /thresholds`, called the stateful `evaluate()`,
    so every poll counted as a check: two polls moved a counter from 0 to 2 and made real
    alerts fire sooner. It now uses a new side-effect-free `PerformanceThreshold.classify()`.
    A threshold's `status` is `"violation"` when the current reading breaches a limit, the
    message no longer claims a consecutive-violation count, and `consecutive_*` report the
    recorded counts. The consecutive-check gating applies to alerts only.
  - Regression alerts were never rate-limited: the cooldown was checked under
    `"<name>_regression"` but recorded under `"<name> (Regression)"`. Both now use the latter.
  - The "API Error Rate" threshold reads `api.success_rate` but was typed `ERROR_RATE`, where
    higher is worse. A success-rate drop raised no regression alert and an improvement raised
    one. It is now typed `API_SUCCESS_RATE`, so status and alert payloads report
    `metric_type: "api_success_rate"` for it. Its name, and so its alert and cooldown keys,
    are unchanged.
- **Error responses carried made-up resource IDs**: `handle_exception` took whatever word
  followed "ID", "note", "resource" or "tag" as the ID. "note not found" gave `"not"`, a
  tool's "Failed to move note to trash" gave `"to"`, and "Note ID is required" gave `"is"`.
  About 50 strings in the server matched this way. `with ID x` and quoted tokens (`tag 'work'`)
  now accept any token in the note-ID validator's charset (`[\w-]`). After a bare keyword, a
  token must contain a digit. Keywords must start a word, so "Simplenote API" no longer
  matches. Hex keys, hyphenated IDs and `with ID abc` are all extracted.
- **pydantic bumps could never pass the lock dry-run**: `pydantic` pins `pydantic-core` exactly
  (2.13.5 requires `pydantic-core==2.46.5`), but Dependabot ignored `pydantic-core`, so its
  pydantic PR (#950) bumped one pin of the pair and failed `test / Test` with
  `ResolutionImpossible`. Both lock files now carry `pydantic` 2.13.5 with `pydantic_core`
  2.46.5, the `pydantic-core` ignore is gone, and a `pydantic-stack` Dependabot group moves the
  pair in one PR, as `httpx2-stack` and `griffe-stack` already do.
- **pre-commit never checked `.github/`**: the global `exclude: ".git|.venv|..."` was an
  unanchored, unescaped regex, so `.git` (any character + "git") also matched `.github/`,
  `scripts/verify-github-status.py`, `.gitignore` and `.gitkeep`. That hid 63 tracked files from
  every hook, including `check-yaml` on the workflows. The pattern is now anchored to the
  directories it meant. The newly checked files only needed whitespace fixes: 6 missing final
  newlines and one whitespace-only line.
- **Releases never published a versioned Docker image**: Unified CI's Docker build runs only on
  PRs and pushes to `main`, never on tags, and `release.yml` pushes its tag with `GITHUB_TOKEN`,
  which can't trigger workflows. So Docker Hub and GHCR only ever got `latest`, `main` and
  date-SHA tags. Meanwhile the README advertises `vX.Y.Z` tags and the Helm chart's default
  `image.tag` points at one (`v1.18.0` and `v1.18.1` both returned 404). `release.yml` now runs a
  `docker-publish` job (new `docker-release.yml`) that builds the release tag and pushes `vX.Y.Z`
  and `X.Y.Z`. Dispatch `docker-release.yml` by hand to backfill an existing release.
- **Three ruff versions in use**: Dependabot's ruff 0.17.0 bump (#971) changed `pyproject.toml`
  and `requirements-lock.txt` only. The pre-commit hook stayed on 0.16.9, so the alignment from
  #917 was undone. The auto-fix workflow still installed 0.15.5, so its `ruff format` and
  `ruff check --fix` used a ruff two minor versions behind the one CI checks with. Both are
  now 0.17.0. Running 0.16.9 and 0.17.0 against the tree gave the same result: 195 enabled
  rules, 0 findings, 261 files already formatted.
- **Tool pins could drift again on the next bump**: the pre-commit mypy hook was still on
  1.20.2 while `pyproject.toml` pins `mypy==2.3.1`; it is now v2.3.1. The new
  `tests/test_tool_pin_parity.py` checks that every extra, `requirements-lock.txt`, the
  pre-commit hook `rev:` and any workflow `<tool>==` pin all match pyproject's exact ruff and
  mypy pins. It runs in the required Test job, so a Dependabot ruff or mypy bump now fails CI
  instead of auto-merging with the hook left behind. To fix one, bump the hook `rev:` named in
  the failure on the Dependabot branch. The auto-fix workflow no longer pins ruff itself: it
  reads the version from `requirements-lock.txt`. Run against the tree from before the
  previous fix, the test reports all three drifts.

### Dependencies
- `requirements-runtime-lock.txt` (what the Docker image installs): `mcp`/`mcp-types` 2.2.0 →
  2.3.0, `pydantic` 2.13.4 → 2.14.1 with `pydantic_core` 2.46.4 → 2.50.1, `multidict` 6.9.1 →
  7.1.0, `aiohttp` 3.14.3 → 3.14.5, `sse-starlette` 3.4.9 → 3.5.0, and 6 other routine updates.
  The runtime ranges in `pyproject.toml` are unchanged, so PyPI installs already resolved
  current versions. In the dev extras, `ruff` moved to 0.17.0 and `mypy` to 2.4.0.

### Tests
- **Full coverage for three under-tested modules**: `monitoring/thresholds.py` 27% → 100%,
  `error_helpers.py` 56% → 100%, `mcp_types_compat.py` 59% → 100% (new
  `tests/test_thresholds.py` and `tests/test_error_helpers.py`, extended
  `tests/test_mcp_types_compat.py`; total coverage 81.65% → 85.40%). The six bugs these tests
  exposed are fixed (see Fixed); their tests now run as regression tests.
- **`tests/AGENTS.md` named the wrong pytest config**: `pytest.ini` is the active config, and
  pytest ignores `[tool.pytest.ini_options]` in `pyproject.toml`. The `network`, `auth` and
  `offline` markers listed as available are not registered, so a test using them fails
  collection.

## [1.18.1] - 2026-10-08

### Fixed
- **Docker image flagged for urllib3 2.7.0 after the 2.8.0 bump**: code-scanning alerts #592–#594
  (CVE-2026-97687/97688/97689) opened right after #882 bumped urllib3 to 2.8.0. The urllib3 the
  server actually imports is 2.8.0. Trivy was reading the `urllib3==2.7.0` that pip 26.2.1 lists
  in its bundled `pip/_vendor/vendor.txt`, and no pip release yet bundles 2.8.0. The runtime
  stage now uninstalls pip, setuptools and wheel. These are build-time tools that nothing imports
  at runtime, and removing them removes all 33 packages Trivy detected inside them. A
  `linux/amd64` scan with no ignore file now finds no Python-package CVEs, so the four
  `.trivyignore` entries for pip-bundled setuptools/msgpack and pip itself (`CVE-2026-6357`,
  `CVE-2025-47273`, `CVE-2026-59890`, `GHSA-6v7p-g79w-8964`) are removed. `pip install` is no
  longer available inside the container.
- **Docker build `ResolutionImpossible` on `main`**: Dependabot PR #896 bumped `httpcore2` to
  2.13.1 in both lock files while `httpx2` stayed at 2.12.0, which pins `httpcore2==2.12.0`
  exactly — so `pip install -r requirements-runtime-lock.txt` failed in the Docker build, and
  every Dependabot PR rebased afterwards inherited the failure. Bumped `httpx2` to 2.13.1 (which
  requires `httpcore2==2.13.1`) in `requirements-runtime-lock.txt` and `requirements-lock.txt`.
  Added an `httpx2-stack` Dependabot group so the exact-pinned pair always moves in one PR (same
  break as #840/#842).
- **`requirements-lock.txt` was not installable**: two exact-pin conflicts had accumulated
  unnoticed, since CI installs from `pyproject.toml` and never resolves this file.
  `griffe` pins `griffecli`/`griffelib` to its own exact version, but the three have drifted
  apart since #785; Dependabot #914 then bumped `griffe` alone to 2.3.0. `radon==6.0.1` (its
  latest release) requires `mando<0.8`, but Dependabot #858 re-bumped `mando` to 0.8.2 after #769
  had downgraded it for this exact reason. Bumped `griffecli`/`griffelib` to 2.3.0 to match
  `griffe`, and restored `mando` to 0.7.1. Added a `griffe-stack` Dependabot group and a `mando>=0.8`
  ignore rule so neither conflict can come back. Also bumped `virtualenv` 21.7.5 → 21.14.1,
  because 21.7.5 caps `filelock<4` and blocked the `filelock` 4.x update. The fixed lock resolves
  cleanly on macOS and Linux (Python 3.13), and `pip check` finds no broken requirements.
- **Docker image went unpatched between cache misses**: the `apt-get upgrade` layer was cached
  indefinitely by the BuildKit GitHub Actions cache (`mode=max`), so OS security patches only
  reached the image when that cache happened to miss. Clearing it once fixed 6 unpatched
  `util-linux` CVEs. The build now passes the ISO year-week as a `CACHE_DATE` build-arg, which
  rebuilds that layer at least weekly and keeps the rest of the cache.
- **GitHub Release notes rendered as one line of literal `%0A`**:
  `scripts/release/generate_release_changelog.sh` %-escaped newlines the way the retired
  `::set-output` command expected, but values written to `$GITHUB_OUTPUT` are never decoded, so
  the v1.17.2–v1.17.5 release pages showed a single line (and `100%` became `100%25`). The script
  now writes a heredoc-delimited multiline output with a random delimiter;
  `tests/test_generate_release_changelog.py` covers it.
- **Dependabot auto-merge stranded PRs without any error**: the old poll-then-merge step could run
  `gh pr merge` before the required checks had registered, fail with "the base branch policy
  prohibits the merge", and swallow the failure, leaving approved PRs unmerged. It now enables
  native auto-merge (`gh pr merge --auto`), so GitHub itself waits for the required checks.

### Changed
- **Lock files are checked in CI**: the required `Test` job now runs `pip install --dry-run`
  against `requirements-lock.txt` and `requirements-runtime-lock.txt`, so a lock file that can't
  be resolved fails the PR that breaks it instead of surfacing later in the Docker build. The
  `ruff` pre-commit hook now matches the pinned `ruff` 0.16.9.
- **Dependency Review accepts MPL-2.0 and CNRI-Python**: `tqdm` (MPL-2.0 AND MIT) and `regex`
  (Apache-2.0 AND CNRI-Python) failed the license allow-list, which blocked their Dependabot
  updates.

### Dependencies
- `requirements-runtime-lock.txt` (what the Docker image installs): `mcp`/`mcp-types` 2.0.0 →
  2.2.0, `cryptography` 50.0.0 → 50.0.2, `urllib3` 2.7.0 → 2.8.0, `pyjwt` 2.13.0 → 2.15.1,
  `starlette` 1.6.0 → 1.7.0, `uvicorn` 0.52.1 → 0.54.0, `httpx2`/`httpcore2` 2.10.0 → 2.13.1, and
  12 other routine updates. The runtime ranges in `pyproject.toml` are unchanged, so PyPI installs
  already resolved current versions.

### Security
- **Dev-only npm advisories resolved**: `jsondiffpatch` XSS (GHSA-33vc-wfww-vjfv) via an
  `overrides` pin to `^0.7.2`, and `js-yaml` (high) and `hono` (medium) bumped in
  `package-lock.json`. All three are transitive dev dependencies of the npm eval tooling; nothing
  from `package.json` ships in the PyPI package or the Docker image.

## [1.18.0] - 2026-08-15

### Removed
- **`memory_monitor.py` (dead code)**: `MemoryMonitor` was never imported or instantiated
  anywhere in the server, CLI, or test suite (0% coverage since introduction). Confirmed via
  repo-wide grep before deletion; removed rather than tested, per the 2026-07-26 audit
  handoff's recommendation.

### Added
- **`session-handoff` MCP Prompt**: scaffolds the Session Continuity workflow — takes `project`
  (required) plus optional `status`/`next_steps`/`blockers`, and returns instructions to call
  `get_or_create_note` + `add_text` with the canonical `Status:`/`Next:`/`Blockers:` format used
  for cross-session handoff notes. 3 prompts total (was 2).
- **Vault — opt-in client-side note encryption**: Simplenote has no encryption at rest
  (Automattic's own docs confirm staff can technically read note content and recommend against
  storing sensitive data there). `create_note`/`update_note` now accept `encrypt: true`, and new
  `encrypt_note`/`decrypt_note` tools convert existing notes. Encrypted note bodies are AES-256-GCM
  ciphertext (`cryptography` library) from the moment they leave this server — only the note's
  title (first line) stays readable, so `get_or_create_note` and browsing keep working. Full
  design: `docs/security/encryption-design.md`.
  - New `simplenote_mcp/server/vault.py` module: key resolution via the `keyring` library (OS
    keychain), fetched once per process and cached in memory only — never written to disk in
    plaintext, never re-prompted per operation. `SIMPLENOTE_VAULT_KEY_FILE` env var for
    Docker/headless deployments with no OS keychain.
  - New `vault_status` tool: key availability, active key provider, count of encrypted notes.
  - Transparent decrypt-on-read in `get_note`/`search_notes`/`list_notes` when a key is available;
    `{"encrypted": true, "decryptable": false}` — never raw ciphertext — when it isn't. Read paths
    never provision a new key as a side effect.
  - Vault-note bodies are excluded from the word/title index and from the search engine's
    candidate set (both the cache path and the API-fallback path) — a documented v1 limitation,
    not a bug: encrypted content isn't full-text searchable, but the title still is.
  - Safety guards: `add_text`, `replace_section`, and `update_note` (without `encrypt=true`)
    refuse on Vault-encrypted notes with a structured `vault_encrypted_note` error rather than
    corrupt the encryption envelope or silently overwrite encrypted content with plaintext.
    `find_and_merge_duplicates` excludes encrypted notes from duplicate comparison.
  - New `DECRYPTION_FAILED`, `VAULT_KEY_UNAVAILABLE`, and `VAULT_ENCRYPTED_NOTE` error
    subcategories in `error_taxonomy.py`, reusing the existing `ServerError` structured-error
    infrastructure.
  - 27 registered tools → 30 (9 read + 21 write).

### Fixed
- **CI broken by an unpinned `mcp` major release**: `mcp[cli]>=1.10.0` had no upper bound, so a
  fresh `mcp` 2.0.0 release (which removes/renames the `Server.list_resources` decorator API this
  server registers `handle_list_resources` with) was picked up by CI's `Test`/`Local Test` jobs —
  both install from `pyproject.toml` directly rather than the pinned `requirements-lock.txt`
  (`mcp==1.28.1`) — breaking pytest collection entirely (38 errors) and failing the required
  `CI Status` check on `main`. Pinned to `mcp[cli]>=1.10.0,<2.0.0` as an immediate fix; migrating
  to the 2.0.0 API is tracked separately.
- **Every `npm run eval:*` suite was broken by a wrong Python interpreter**: `mcp-server-wrapper.ts`
  spawned the MCP server via bare `spawn("python3", ...)`, which resolves to whatever's first on
  PATH — Homebrew's or pyenv's global Python — not this project's `.venv`. Since the `mcp` package
  (and everything else the server imports) is only installed in `.venv`, every eval run crashed
  immediately with `ModuleNotFoundError: No module named 'mcp'` and the MCP client saw a bare
  "Connection closed". Now prefers `.venv/bin/python3` when present, falling back to `python3`
  for environments without a local venv (CI/Docker). The same class of bug existed in
  `setup-dev-env-with-evals.sh` (installed deps via bare `pip` with no venv created/activated) and
  `test-mcp-evals.sh` (ran bare `python3`) — both now create/activate `.venv` when present.
  `test-ci-locally.sh` now activates `.venv` too, but only when it exists: CI's own `local-test`
  job runs this exact script with no `.venv` (deps installed straight into the runner's Python,
  same as Docker), so an unconditional activation requirement broke that job — this is a no-op
  there, matching `test-mcp-evals.sh`'s pattern. `docker-entrypoint.sh` was left as-is: the Docker
  image installs dependencies straight into its own system Python with no venv, so bare `python`
  there is already correct.
- **Shutdown could log a spurious `asyncio.exceptions.InvalidStateError`**: `monitor_shutdown()`
  called `shutdown_future.set_result(None)` unconditionally once `shutdown_requested` flipped true.
  If the future had already been resolved or cancelled by the time the poll loop noticed (observed
  during SIGTERM teardown races), `set_result` raised `InvalidStateError('invalid state')` as an
  unretrieved task exception. Cosmetic only — the server still exited 0 — but now guarded with a
  `.done()` check before calling `set_result`.
- **`read_resource` crashed over the real MCP wire protocol**: `handle_read_resource` returned a
  pre-built `types.ReadResourceResult`, but the SDK's `@server.read_resource()` decorator expects
  the handler to return `str | bytes | Iterable[ReadResourceContents]` and wraps that into a
  `ReadResourceResult` itself. Because pydantic `BaseModel` defines `__iter__` (yielding
  `(field_name, value)` tuples for `.dict()`-style conversion), the decorator's `isinstance(...,
  Iterable)` check matched the returned `ReadResourceResult` too, then iterated it expecting
  resource-content objects and got `(field_name, value)` tuples instead — raising
  `'tuple' object has no attribute 'content'` on every real `read_resource` call. Every unit test
  for this handler called it directly, bypassing the decorator, so none of them exercised the
  actual dispatch path — only a live end-to-end run against a real MCP client caught it. Now
  returns `list[ReadResourceContents]` as the SDK expects; five tests across
  `tests/test_server_handlers.py`, `tests/test_server_advanced.py`,
  `tests/test_end_to_end_scenarios.py`, `tests/test_api_interaction.py`, and
  `tests/test_performance.py` updated to assert the corrected contract instead of the
  never-actually-working one.
- **MCP Resources silently dropped tags/dates/pagination metadata**: `handle_list_resources` and
  `handle_read_resource` computed this metadata and attached it via bare dynamic attributes
  (`resource.tags = ...`) that aren't part of the `Resource`/`TextResourceContents` schema — a
  spec-compliant client has no obligation to preserve unrecognized top-level fields. Now attached
  via the MCP spec's dedicated `_meta` extension field, the correct mechanism for this. The first
  resource in a `list_resources` page also now carries `pagination` in its `_meta`, fulfilling a
  contract the docstring already documented but the code never delivered. Tag/date info
  additionally folds into the human-readable `description` string for clients that only render
  that field.
- **Tag-space sanitization inconsistency**: `add_tags` and `remove_tags` called the shared
  `_parse_tags()` sanitizer and discarded its result, then rebuilt the tag list via a separate,
  unsanitized path — `add_tags(tags="my tag")` stored `"my tag"` verbatim while
  `create_note(tags="my tag")` stored `"my-tag"`. A tag added with a space could then never be
  removed via `remove_tags` using the same string, since it no longer matched the hyphenated
  stored form. `update_note` and `rename_tag` had their own separate, also-unsanitized or
  duplicate implementations. All tag-accepting tools — including `search_notes`'s `tags` filter —
  now route through the same `ToolHandlerBase._parse_tags()` sanitizer.
- **`search_notes` returned unbounded results**: the tool schema documents a default `limit` of
  20, but omitting `limit` returned every matching note with no cap. Now enforces the documented
  default (20) and a hard cap of 100, matching `list_notes`'s existing behavior.
- **Notes edited outside Claude were invisible to tag/word search**: notes arriving via
  `BackgroundSync` (e.g. edited in the native Simplenote app) updated the note cache but never
  rebuilt `_tag_index`/`_word_index`/`_title_index` — such notes were retrievable via `get_note`
  but invisible to `list_tags`, tag-filtered `search_notes`, `rename_tag`, and
  `find_untagged_notes`. `_process_sync_notes()` now routes through the same index maintenance
  the create/update tool-handler path uses.
- **Initial cache load skipped title/word indexing**: the non-blocking startup path sets
  `cache._initialized = True` before notes are loaded (by design, to avoid blocking server
  start), which defeats `NoteCache.initialize()`'s own re-entrancy guard — so the
  retry-hardened full initializer (the only code path that built the title/word index) silently
  no-opped, and only the tag index was ever built for notes from the initial background load.
  `_populate_cache_direct()` now builds the full tag/title/word index via the same
  `_build_all_indexes()` used by `initialize()`.
- **MCP tool errors were indistinguishable from success at the protocol level**: `handle_call_tool`
  and the shared handler error-formatting path (`ToolHandlerBase._format_error_response`) returned
  plain `TextContent`, which the MCP SDK's `call_tool()` decorator normalizes to `isError=False`
  regardless of the actual outcome — a client had to parse the JSON body to notice a tool call had
  failed. Both now return `CallToolResult(isError=True)`, which the SDK honors natively. Failed
  writes no longer consume the write budget.
- **Date-filtered search crashed on every ISO date and rejected every natural-language one**:
  security validation converted `from_date`/`to_date` to a `datetime` object before the search
  handler's own parser (which expects a string) ran on it, and only ISO-format strings survived
  validation to begin with. Also fixed `parse_natural_date` itself: it didn't actually handle the
  underscored aliases (`3_days_ago`, `last_monday`) the tool schema advertises as examples — only
  spaced variants (`3 days ago`) worked.
- **Docker/Helm deployments never actually served anything**: `MCP_TRANSPORT` defaults to `stdio`,
  but `docker-compose.yml`, `docker-compose.dev.yml`, and the Helm chart's `configMap` all exposed
  port 8000 without ever setting it to `http` — the documented container path was unreachable.
  HEALTHCHECK/liveness/readiness probes only checked that the package imports, not that the
  process was serving requests; replaced with real checks against `/health`/`/ready`. That
  surfaced a real, separate bug in the health endpoint itself while testing the fix in a live
  container: `/health` returned 503 for a merely "degraded" status (e.g. a low cache hit rate,
  completely normal right after startup or during a quiet period), not just a genuinely
  "unhealthy" one — wired to a Kubernetes `livenessProbe` (as this same change does), that would
  have caused restart loops on any lightly used server. Only genuine `unhealthy` checks fail the
  probe now.
- Restored `simplenote_mcp/tests/` (112 tests) to CI — deliberately as a separate pytest process
  from `tests/`, not merged into `testpaths`: both trees mutate the same process-global singletons
  (metrics collector, security validator), and each only resets them for its own tests, so
  collecting both into one `pytest` invocation let one tree corrupt the other's state (confirmed
  empirically). Fixed the bug behind most of the individual test failures in one place: the
  offline-mode mock Simplenote client returned static, contentless notes instead of storing and
  echoing back what was actually written, so nothing that round-tripped a note through create →
  retrieve/update could pass.
- `Config.validate()` existed and was comprehensive but was never called on any startup path —
  invalid configuration (a bad `MCP_TRANSPORT` value, missing credentials outside offline mode,
  etc.) now fails fast at startup with a clear message instead of surfacing later, less clearly,
  during client/cache initialization.
- **`release.yml`'s `Publish to PyPI` step could never succeed**, blocking every release from
  v1.17.1 through v1.17.4 from ever reaching PyPI: PyPI's Trusted Publisher for this project is
  registered against the separate `publish-pypi.yml` workflow, not `release.yml`, so its OIDC
  token exchange was always rejected with `invalid-publisher`. `release.yml` still tags, builds,
  and generates SBOM/vulnerability reports on every dispatch; publishing to PyPI is now solely
  `publish-pypi.yml`'s job (`gh workflow run publish-pypi.yml -f tag=vX.Y.Z`), which has the
  correct Trusted Publisher registration and has published successfully since 2026-04-30.
  (Also fixed separately: `cyclonedx-bom==7.0.0` + `pip-audit==2.7.3` had conflicting
  `cyclonedx-python-lib` requirements, failing the SBOM generation step itself before this bug
  was even reachable — pinned to `cyclonedx-bom==7.3.0` + `pip-audit==2.10.1`.)

### Changed
- Declared JSON schema for `tags` unified to `array<string>` across all tag-accepting tools
  (`create_note`, `update_note`, `add_tags`, `remove_tags`, `replace_tags`, `search_notes`);
  comma-separated strings are still accepted for backward compatibility.
- `SecurityValidator.validate_arguments()`'s tag count/length/character validation now applies
  to all 8 tag-accepting tools (`create_note`, `update_note`, `add_tags`, `remove_tags`,
  `replace_tags`, `get_or_create_note`, `bulk_tag`), not just 3.
- **Docker/Helm deployments now require `MCP_HTTP_AUTH_TOKEN`** to actually serve MCP requests
  (see Security below) — `docker-compose.yml`/`.dev.yml` and the Helm chart set
  `MCP_TRANSPORT=http`/`ENABLE_HTTP_ENDPOINT=true` and expect this to be provided; deployments
  relying on the old (non-functional) defaults need `MCP_HTTP_AUTH_TOKEN` set before upgrading.
- Production Docker image now installs only runtime dependencies
  (`requirements-runtime-lock.txt`, 54 packages, resolved from a clean `pip install .` with no
  extras) instead of the `.[all]` extra, which pulled bandit/mypy/ruff/pytest/pre-commit/twine and
  more into what ships. Verified via `pip list` in the built image.
- `setup.py`'s version and dependencies synced to match `pyproject.toml` (was reporting `1.12.0`
  with a 3-package list against the real `1.17.1`/10-package one); now checked by
  `check_version_consistency.py` alongside the other four version sources.

### Dependencies
- `cryptography` and `keyring` promoted from transitive (dev/publish tooling only) to direct
  runtime dependencies — both are actually imported by `vault.py` now. No new/unfamiliar package
  introduced; both already resolved in `requirements-lock.txt`.
- **Migrated to `mcp` Python SDK v2** (`mcp[cli]` bumped `>=1.10.0,<2.0.0` → `>=2.0.0,<3.0.0`).
  v2.0.0 removed the low-level `Server`'s decorator-based handler registration
  (`@server.list_resources()`/`.read_resource()`/`.list_tools()`/`.call_tool()`/`.list_prompts()`/
  `.get_prompt()`) in favor of constructor `on_*` callables. Added a thin protocol-adapter layer in
  `server.py` (`_on_list_resources`, `_on_read_resource`, `_on_list_tools`, `_on_call_tool`,
  `_on_list_prompts`, `_on_get_prompt`) so the existing `handle_*` functions — and every test
  exercising them — keep their pre-2.0 signatures unchanged. Also replaced the SDK's removed
  `server.request_context` contextvar property with a project-owned `_request_ctx_var` (used by
  `_resolve_client_id` for per-client rate limiting/write-budget identity), and fixed one
  production read of the now-snake_case `CallToolResult.is_error` field (was `.isError`, which mcp
  2.0 no longer exposes as a readable attribute — construction kwargs still accept the old
  camelCase alias, but attribute reads don't). `requirements-lock.txt` and
  `requirements-runtime-lock.txt` regenerated accordingly. See ROADMAP.md Phase 12.

### Security
- **`cryptography` bumped 49.0.0 → 50.0.0** (CVE-2026-69247, HIGH): PKCS7 `EnvelopedData`
  decryption exposed a Bleichenbacher oracle via distinguishable errors/timing. Not directly
  reachable through this project's own use of `cryptography` (`vault.py` only uses
  `AESGCM`/`InvalidTag`, not PKCS7), but fixed anyway since it's a direct runtime dependency.
  Verified via the full test suite (including all Vault/crypto tests) plus a local Trivy rescan
  of the built container image.
- Two Trivy container-scan findings (`CVE-2025-47273`, `CVE-2026-59890` — setuptools; and
  `GHSA-6v7p-g79w-8964` — msgpack) documented in `.trivyignore` as false positives: both version
  numbers (`setuptools==70.3.0`, `msgpack==1.1.2`) come from `pip`'s own internal
  `pip/_vendor/vendor.txt`, which pins versions `pip` vendors for its own bootstrapping (never
  imported by this project, never on the runtime import path since `pip` doesn't run after image
  build). Confirmed by building the image locally, inspecting the filesystem, and diffing
  `trivy image --format json` package attribution against the real, already-patched
  `setuptools==83.0.0` install.
- Reconciled the two divergent Bandit configs: `.bandit` and `.github/workflows/security.yml`'s
  `bandit_skip` no longer skip B105 (hardcoded-password-string) — `pyproject.toml [tool.bandit]`
  never did. Kept active so key-handling code (`vault.py`) is guarded against accidentally
  hardcoded secrets.
- **MCP HTTP transport had no authentication or DNS-rebinding protection**: `MCP_TRANSPORT=http`
  now refuses to start on any non-loopback `MCP_HTTP_HOST` unless `MCP_HTTP_AUTH_TOKEN` (a bearer
  token, checked via constant-time comparison) is set. Loopback binds remain token-free, matching
  stdio's local-process trust level. New `MCP_HTTP_ALLOWED_HOSTS`/`MCP_HTTP_ALLOWED_ORIGINS` enable
  DNS-rebinding protection for non-loopback binds. See README's Security section.
- **Tool call arguments — including full note content and search queries — were logged in full at
  INFO level** on every call, before Vault encryption ever touched them. INFO now logs only the
  tool name and argument count; a sanitized/truncated form (matching the redaction already used
  elsewhere for security-event logging) is available at DEBUG.
- **A corrupted Vault key could be silently overwritten with a brand-new one**: the key-file/
  keychain read helpers couldn't distinguish "not yet provisioned" from "exists but is unreadable,
  malformed, or the wrong length," so `get_or_create_vault_key()` would generate and persist a
  replacement key over a merely-corrupt existing one — permanently orphaning any notes already
  encrypted with the original. Now raises a distinct `VaultKeyCorruptedError` and never
  auto-replaces an existing key; `vault_status` reports the corruption in its response instead of
  crashing (it's the tool a user would run specifically to diagnose this).
- **Rate limiting and the write budget were effectively global, not per-client**: an outer
  `@rate_limit(60, 60)` decorator on `handle_call_tool` was structurally dead code — it wrapped a
  function reference the MCP SDK's actual request-dispatch path never calls through — and the live
  rate limiter always resolved every caller to the same `"default"` identifier, as did the write
  budget. Both now key off a real per-client identity: source IP for HTTP-transport callers, a
  fixed identifier for stdio (correct there, not a gap — one process is genuinely one client).
- Pinned all 25 third-party GitHub Actions (~76 call sites across 13 workflow files) from mutable
  version tags to immutable commit SHAs. `secrets: inherit` on the two Claude-powered
  reusable-workflow callers (Dependabot auto-merge, status check) narrowed to the specific two
  secrets they actually consume, confirmed against the reusable workflows' own declared interface,
  instead of implicitly handing them every secret this repo has configured.
- **`keychain.py`'s Simperium token cache had the same write-then-`chmod` TOCTOU window already
  fixed in `vault.py`**: `_write_file_cache` wrote the plaintext session token via `Path.write_text`
  (created with the process's default umask, often world-readable) and only restricted it to `0600`
  afterward. Now creates the file atomically at `0600` via `os.open`, matching the vault key file's
  pattern.
- **Health/metrics HTTP endpoint (`ENABLE_HTTP_ENDPOINT`) had no authentication option at all**,
  unlike the MCP HTTP transport which refuses to start non-loopback without a bearer token.
  `/health`, `/ready`, `/metrics`, and `/thresholds` would have been silently exposed to anyone who
  can reach the port if `HTTP_HOST` were ever set non-loopback. Added a new `HTTP_ENDPOINT_AUTH_TOKEN`
  bearer token, checked via constant-time comparison — the server now refuses to start with a
  non-loopback `HTTP_HOST` unless it's set, mirroring the MCP transport's own guard exactly. Loopback
  callers (including the container's own `exec`-based liveness/readiness probe below) are always
  trusted regardless of whether a token is configured, so this never breaks a local health check.
- **Several direct dependencies in `pyproject.toml` had no upper version bound** (`aiohttp`,
  `starlette`, `uvicorn`, `urllib3`, `requests`, `python-dateutil`, `cryptography`, `keyring`,
  `simplenote`) — the same unbounded-range pattern that let `mcp` 2.0.0 break CI before it was capped
  at `<2.0.0` in #751. All now capped at the next major version above what's currently locked.
- **Helm chart's liveness/readiness probes used `httpGet` against a `HTTP_HOST=127.0.0.1`-bound
  endpoint**: kubelet's `httpGet` probe connects to the Pod IP, not the pod's own loopback, so these
  probes would fail to connect as shipped — and "fixing" that the obvious way (`HTTP_HOST=0.0.0.0`)
  would have exposed the unauthenticated monitoring endpoint above outside the pod. Switched both
  probes to `exec`, running the same Python one-liner already used by the Dockerfile's own
  `HEALTHCHECK` and `docker-compose.yml`'s healthcheck, so the check runs from inside the container
  against its own loopback instead.
- **`requirements-lock.txt` could not actually be installed** — a fresh `pip install -r
  requirements-lock.txt` failed with `ResolutionImpossible` on two independent stale transitive
  pins, both introduced by routine (non-security) Dependabot bumps that never re-checked a sibling
  package's constraint: `wheel-filename==2.1.0` vs. `check-wheel-contents==0.6.3`'s
  `wheel-filename~=1.1` (#319), and `mando==0.8.2` vs. `radon==6.0.1`'s `mando<0.8,>=0.6` (#338).
  `check-wheel-contents` turned out to be unused anywhere in the repo (no workflow/script/Makefile
  references it, and it has had no release since 0.6.3) — removed. `radon` is actively used
  (`scripts/quality/check_complexity.py`, the pre-commit complexity hook) — kept, with `mando`
  downgraded back to `0.7.1` to satisfy it. Verified with a clean `pip install -r
  requirements-lock.txt` (no conflicts) and `pip check` (no broken requirements) in a real venv.
- PR #769 review fixes (Sourcery + Codex): the Helm chart's `exec` probes and `configMap.data`'s
  `HTTP_PORT` hardcoded `8080` independently of `monitoring.port` — overriding `monitoring.port`
  alone would silently desync the probes and the server's actual bind port from each other. `HTTP_PORT`
  is now derived from `monitoring.port` in `templates/configmap.yaml`, and both probes are built in
  `templates/deployment.yaml` from the same value. The new `HTTP_ENDPOINT_AUTH_TOKEN` `secretKeyRef`
  is now `optional: true`, so upgrading a release whose `externalSecrets`-managed Secret predates this
  key doesn't leave the pod stuck in `CreateContainerConfigError`. `keychain.py`'s atomic `os.open`
  fix only sets `0600` when it *creates* a new file — a pre-existing file (e.g. from before that fix)
  kept whatever permissions it already had; added an unconditional `os.fchmod` before writing to
  self-heal that case too. `_is_authorized` now logs a warning (client address only, never the
  token/header) on rejected requests. `WWW-Authenticate` now includes a `realm` per RFC 6750.
- 2026-08-11 code quality/security audit remediation (12 findings):
  `release.yml`/`auto-fix.yml` workflow_dispatch inputs and computed version strings now pass
  through `env:` with validation (enum/regex checks) before reaching `run:` scripts, closing a
  script-injection vector. Added `.github/CODEOWNERS`. Bandit is now blocking in pre-commit (was
  `--exit-zero`) — required adding the missing `-c pyproject.toml` flag too, since without it
  bandit ignored `[tool.bandit]`'s `exclude_dirs`/`skips` entirely and would have scanned the
  legacy `simplenote_mcp/tests/` tree (documented two intentional `except: pass` blocks in
  `logging.py` with `# nosec B110` so they don't now block commits). `ruff-pre-commit` pinned to
  `v0.16.1` to match `pyproject.toml`. Removed `dependabot.yml`'s stale `mcp` major-version ignore
  rule (the v2 SDK migration it was blocking on shipped in #785). `auto-merge.yml`'s Dependabot
  auto-merge now skips PRs touching `cryptography`/`requests`/`urllib3`/`aiohttp`, falling through
  to manual review regardless of patch/minor classification. `main` branch protection now requires
  the `Test`, `Security`, and `Dependency Review` status checks (previously none were configured —
  any CI failure could still be merged). `.trivyignore` rebuilt from a fresh local scan of the
  actual amd64 image (matching the CI runner architecture): the base image moved from Debian 12
  to Debian 13 since it was last reviewed, most old CVE IDs still reproduced and were kept, a
  handful that no longer reproduce were dropped. Also discovered CI's Trivy step already runs with
  `ignore-unfixed: true`, so unfixed CVEs are excluded from the gate regardless of this file — the
  only load-bearing entries are the setuptools/msgpack ones (both have real fixes available).
  Dockerfile's production stage no longer copies the builder's entire `/usr/local/bin` (which
  pulled in `pip`, `wheel`, `typer`, `uvicorn`, `keyring`, `jsonschema`, `pygmentize`, and other
  build-time-only CLI tools) — now copies only the `simplenote-mcp-server` entry-point script.
  Moved `tests/test_server_{comprehensive,integration}.py.disabled` into `tests/disabled/` with a
  README explaining why (predate the mcp v2 migration; not collected by pytest either way).
  Checked `mypy.ini`/`setup.cfg` against `.gitignore` — neither is actually ignored, so the
  handoff's claim they were tracked-but-gitignored didn't hold up; left untouched.

### Docs
- `SECURITY.md` corrected: removed false "encryption at rest" and "memory protection" claims
  (Simplenote itself has no encryption at rest — see the new Data Protection section), refreshed
  the stale version-support table and aspirational quarterly-pentest/annual-audit language to
  reflect this being a solo-maintained open-source project. Updated again once Vault shipped to
  describe it accurately (what it protects, what it doesn't).
- `ROADMAP.md`/`TODO.md` refreshed to the current tool count (30) and version, with Phase 8
  (correctness hardening) and Phase 9 (Vault) marked shipped and Phase 10 (companion architecture
  layer) as the remaining item.
- `ROADMAP.md`/`TODO.md`: documented the outcome of the `simplenote://recent` auto-context
  resource spike — investigated and decided against building it. MCP Resources in Claude Desktop
  are user-attached, not auto-loaded into a conversation at session start, so a curated resource
  wouldn't deliver the "automatic" value the idea was chasing. The existing tool-based path
  (`search_notes`/`get_or_create_note`, now paired with the `session-handoff` prompt) already
  solves proactive context-pulling, since tools — unlike resources — are always available for the
  model to call on its own initiative.
- New `docs/security/encryption-design.md`: full Vault threat model, envelope format, key
  management design, and documented limitations.
- `LIVE_TESTING.md` extended with a Vault section (`vault_status`, `encrypt_note`, `decrypt_note`,
  verifying encrypted bodies never leak into search results or snippets).
- `LIVE_TESTING.md`: added a new "MCP Resources & Prompts — Companion Architecture" section, and
  recorded automated pass results (2026-07-13, 35/35 checks) for both it and the Vault section via
  the new `simplenote_mcp/scripts/live_test_redesign.py` harness, which drives the real server
  subprocess over the actual MCP stdio protocol rather than mocking the Simplenote client.
  `README.md`'s test count corrected (1284 → 1289) and `ROADMAP.md`/`SECURITY.md` wording updated
  now that Phases 8-10 are merged rather than pending.

## [1.17.1] - 2026-06-24

### Fixed
- **macOS keychain auth** — `_test_simplenote_connection` now resolves the Simperium token via a
  three-step priority chain: (1) `SIMPLENOTE_TOKEN` env var, (2) the token cached in the macOS
  keychain by the Simplenote desktop app (`security find-generic-password -s chalk-bump-f49`),
  (3) the classic `auth.simperium.com` password endpoint. Steps 1 and 2 completely bypass the
  decommissioned `auth.simperium.com` endpoint that has been returning connection timeouts /
  `token: None` since mid-2025. The Simperium data API (`api.simperium.com`) remains fully
  operational; only the password-auth endpoint is gone.
- Auth failure now surfaces as a clear `AuthenticationError` at startup instead of a cryptic
  `TypeError: expected string or bytes-like object, got 'NoneType'` 75 seconds later deep inside
  urllib's `putheader()`. `_test_simplenote_connection` explicitly calls `authenticate()` and
  raises `AuthenticationError` when the token is `None` or authentication throws.
- `get_note` and `get_note_versions` now return a clean `not_found` error when the Simplenote
  token is `None` (auth failed), instead of leaking the same `TypeError` through the API fallback
  path. Previously both tools crashed when called against an empty cache with bad credentials.
- `get_server_info` debug payload now includes `authenticated` (bool), `cache_healthy` (bool), and
  `last_sync_error` (string or null) so callers can distinguish a healthy empty account from a
  broken-auth state that reports `cache_initialized: true` with `note_count: 0`.
- Log pattern monitor no longer re-processes prior-session log content on startup. The monitor now
  seeks to the current end of each log file when it starts, eliminating a cascade of false-positive
  security alerts (`sql_injection_attempt`, `xss_attempt`, `path_traversal_attempt`,
  `suspicious_user_agent`, `rate_limit_exceeded`) that were triggered every time the server
  restarted because old alert messages matched the very patterns being watched.
- Last authentication error is tracked in module state and cleared on successful auth, so
  `get_server_info` always reflects the current auth state.

## [1.17.0] - 2026-06-22

### Added
- MCP tool annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) on all
  27 tools so MCP clients can display confirmation UIs for destructive operations
- `SIMPLENOTE_WRITE_MODE` env var (default `false`): write tools are hidden from `list_tools` and
  blocked in `call_tool` unless explicitly enabled, preventing accidental mutations
- Per-session write budget (`SIMPLENOTE_WRITE_BUDGET`, default 20 ops / 60 s rolling window) with a
  human-readable error when exhausted, preventing LLM runaway write loops
- `list_notes` tool: browse recent notes filtered by tag and limit without requiring a search query;
  annotated `readOnlyHint=true`
- Content-shrink guard in `update_note`: refuses to replace a note ≥ 200 chars when new content is
  < 20 % of the original, surfacing `suspicious_shrink` so the LLM can recover gracefully
- No-op detection in `restore_version`: uses cache to detect when the target version matches current
  content and skips the write, returning `no_op=true` without consuming write budget

### Fixed
- Log monitor feedback loop causing up to 2.4 M-line log spam (#585)
- Event loop not closed after use in `log_monitor` background thread
- Makefile `test` and `test-fast` targets pinned to `.venv/bin/pytest`; flaky timing assertion
  loosened to reduce intermittent CI failures

### Dependencies
- mypy upgraded from 1.20.2 to 2.1.0 (major version)
- cryptography upgraded from 48.0.0 to 49.0.0
- mcp (production), starlette, uvicorn, aiohttp, certifi, idna, ruff, pydantic-settings, typer,
  pytest, anyio, and many more updated to latest releases

## [1.16.1] - 2026-05-11

### Fixed
- Three Claude Desktop deployment errors resolved: `psutil.cpu_percent()` called with renamed keyword
  argument (`interval` → positional), security alerter writing to a relative path that fails under
  read-only CWD (`/`), and opaque `TypeError` when Simplenote auth token is `None` (now raises a
  clear `AuthenticationError`)
- Silent note eviction during server start-up: `cache.initialize()` now calls `_evict_if_needed()`
  after loading all notes, preventing data loss when note count exceeds `CACHE_MAX_SIZE`
- `CACHE_MAX_SIZE` default raised from 1 000 to 10 000 to cover most users without extra configuration
- `search_notes` blocking the asyncio event loop: it is now `async` and runs the search engine in a
  thread-pool executor with a 30 s timeout, preventing Boolean AND queries (and other slow searches)
  from permanently hanging the server under Claude Desktop's MCP timeout
- `search_notes` returning far fewer results than expected when using short query terms (e.g. "test"
  missed notes containing "testing"): the word-index pre-filter now uses substring matching, consistent
  with the search engine's `_content_contains()` behaviour

### Tests
- Added real-engine integration tests for `search_notes` (`test_search_integration.py`): six pytest
  tests exercise the full async executor path against an in-memory `NoteCache` fixture (no live
  credentials required), guarding against the production `TypeError: object list can't be used in
  'await' expression` regression, Boolean AND correctness, OR union semantics, substring pre-filter
  inflection matching, 5-second performance bound, and result-set stability
- Fixed `ImportError` in `test_server_capabilities.py` caused by missing public aliases
  (`handle_call_tool`, `handle_list_tools`, `handle_read_resource`) in `test_helpers.py`; aliases
  now forward to the existing `helper_*` functions

## [1.16.0] - 2026-04-28

### Added
- `permanent_delete_note` tool: irreversibly destroy a single note; requires `confirm=true` to execute; returns a dry-run description when `confirm=false` (default) — operation cannot be undone
- `empty_trash` tool: permanently delete all trashed notes in one operation; defaults to `dry_run=true` (lists trashed notes without deleting); requires `dry_run=false` AND `confirm=true` to execute — operation cannot be undone

### Fixed
- `list_tags` returning empty results after startup: `_populate_cache_direct` now calls `_build_tag_index` when loading tagged notes, fixing the issue where `_tag_index` stayed empty because `cache.initialize()` short-circuited on the eagerly-set `_initialized=True` flag (closes #507)
- `log_monitor` background thread exceptions now logged instead of silently swallowed
- Incomplete URL sanitization in `alerting.py` (CodeQL `py/incomplete-url-substring-sanitization`)
- All remaining CodeQL Python findings resolved (`py/empty-except`, `py/import-and-import-from`, wrong-number-of-arguments in integration tests)
- Stale config cache leaking `offline_mode=False` between test runs

### Security
- `cryptography` bumped 46.0.7 → 47.0.0
- Container CVE scan hardened: `ignore-unfixed: true` added to Trivy action; `.trivyignore` added for five CVEs with no available Debian package fix (glibc CVE-2025-4802, linux-pam CVE-2025-6020, perl CVE-2023-31484, sqlite CVE-2025-6965, zlib CVE-2023-45853)
- pip-audit false positive CVE-2026-3219 suppressed (affects CI runner's `pip` tool, not a project dependency)

## [1.15.0] - 2026-04-14

### Added
- `publish_note` tool: publish a note to a public URL by setting the `published` system tag via `update_note`; returns `public_url`; idempotent if already published
- `unpublish_note` tool: remove a note from public access by clearing the `published` system tag; no-op if not published

### Fixed
- Broken `DOCKER_README.md` symlink replaced with real file (symlink target was deleted in doc cleanup, breaking the Docker Hub description CI step)

## [1.14.0] - 2026-04-13

### Added
- `get_server_info` tool: returns server name, version, author, registered tool count, and a debug block (Python version, platform, cache status, sync interval, log level, offline mode)

### Fixed
- `log_monitor._process_log_file`: eliminated unawaited coroutine RuntimeWarning on Python 3.13+ by replacing `run_coroutine_threadsafe` with `loop.run_until_complete()` in background thread context

### Changed
- Python runtime upgraded to 3.13.13 (pyenv); CI `PYTHON_VERSION` updated to match
- Search relevance scoring model documented in `search/engine.py:_calculate_relevance()`

### Removed
- 48 stale historical docs (planning drafts, completed-work summaries, evaluation reports from 2025) superseded by root ROADMAP.md and TODO.md

## [1.13.0] - 2026-04-12

### Added
- `add_text` tool: append a text block to an existing note without fetching the full note first
- `list_tags` tool: list all tags with note counts, sortable by name or count
- `get_note_versions` tool: retrieve version history for a note (up to 10 versions with previews)
- `restore_version` tool: restore a note to a specific historical version
- `rename_tag` tool: rename a tag across all notes atomically, with `dry_run` preview support
- `get_or_create_note` tool: find an existing note by title or create it atomically to avoid duplicates
- `append_to_daily_note` tool: append a timestamped entry to today's daily note, creating it if needed
- `replace_section` tool: replace the content of a named Markdown section without touching other sections
- `find_untagged_notes` tool: list notes with no tags for housekeeping, with configurable limit
- `bulk_tag` tool: add, remove, or set tags on multiple notes in a single operation
- `restore_note` tool: un-trash a deleted note (reverses `delete_note`)
- Tag sanitization: spaces in tags are replaced with hyphens at input time
- `search_notes` supports `pinned`, `created_after`, and `modified_after` filter parameters

### Changed
- Default `SNIPPET_MAX_LENGTH` increased from 100 to 300 characters for richer search result context
- `ResourceNotFoundError` now includes `resource_id` in all tool handlers for better error tracing
- `_parse_tags()` moved to `ToolHandlerBase` so all handlers can use consistent tag parsing
- Tool descriptions updated across all tools with use-vs-alternatives guidance

### Fixed
- `AddTagsHandler`, `RemoveTagsHandler`, `ReplaceTagsHandler` responses now include `tags_added`, `tags_removed`, `tags_now` fields for auditability

## [1.12.1] - 2026-04-08

### Fixed
- Replace deprecated `asyncio.get_event_loop()` with `asyncio.get_running_loop()` across
  `cache.py`, `security.py`, `middleware.py`, `memory_monitor.py`, `log_monitor.py`, and
  `server.py` — eliminates `DeprecationWarning` on Python 3.10+
- Fix memory leak in `SecurityValidator`: `failed_validation_attempts` buckets now capped
  at 500 entries per event type, preventing unbounded growth in long-running servers
- Fix order-dependent test flake in `test_log_monitoring.py` via `reset_log_monitor()`
  singleton reset in `setup_method`
- Fix 4 vacuous `assert True` assertions in `test_phase2_integration.py` with real checks
- Fix isolated test state for all `TestAuthorizationBoundaries` classes — global
  `note_cache` and `simplenote_client` singletons now reset before each test
- Fix `TestConfigSingleton` isolation: add `setup_method` to reset `_config` before tests
- Fix mixed import style in `test_server_advanced.py` (code scanning alert)

### Security
- Memory leak in `SecurityValidator.failed_validation_attempts` patched — unbounded
  accumulation could be exploited to exhaust server memory under sustained load

### Dependencies
- `mcp`: 1.26.0 → 1.27.0
- `aiohttp`: 3.13.4 → 3.13.5
- `requests`: 2.33.0 → 2.33.1
- `uvicorn`: 0.42.0 → 0.43.0
- `pydantic-core`: 2.44.0 → 2.45.0
- `more-itertools`: 10.8.0 → 11.0.1
- `marshmallow`: 4.2.3 → 4.3.0
- `mypy`: 1.19.1 → 1.20.0 (dev)
- `ruff`: 0.15.8 → 0.15.9 (dev)
- `pip-audit`: 2.9.0 → 2.10.0 (dev)
- `click`, `regex`, `charset-normalizer`, `pymdown-extensions`, `pydantic-core` updated

### Internal
- Add `pytest-randomly` to test dependencies; CI uses `--randomly-seed=$GITHUB_RUN_ID`
  for reproducible randomised test ordering
- Harden coverage threshold to 75% hard-fail (was 65% warn-only)
- Add `tests/test_server_handlers.py`: 26 focused tests covering `get_simplenote_client`,
  PID file management, signal handlers, `handle_list_tools` exception fallback,
  `handle_call_tool` unknown-tool and `ServerError` paths, `handle_list_prompts`,
  `handle_get_prompt` (all 3 branches), and `handle_read_resource` invalid-URI /
  cache-miss / not-found paths

## [1.11.0] - 2026-02-25

### 🚀 Minor Release: New Tools, Dependency Refresh, and CI/CD Improvements

This release adds powerful new note management tools, a comprehensive dependency refresh, and resolves CI/CD pipeline failures.

### Added
- **🔍 Fuzzy search** — New `fuzzy_search_notes` tool using thefuzz for approximate string matching
- **📅 Natural language date parsing** — New `search_notes_by_date` tool with human-friendly date expressions (e.g. "last week", "yesterday")
- **📤 Note export** — New `export_notes` tool for bulk export in Markdown, plain text, or JSON formats
- **🔁 Duplicate detection** — New `find_duplicate_notes` tool to identify near-duplicate content across the note collection

### Fixed
- Resolved CI/CD pipeline failures caused by VERSION file corruption
- Added missing `python-dateutil` production dependency to `pyproject.toml`
- Resolved 3 CodeQL code scanning alerts
- Resolved mypy duplicate module detection and untyped import errors
- Addressed additional security review findings

### Dependencies
- 50+ dependency updates via Dependabot including:
  - cryptography: 46.0.3 → 46.0.5 (security fix)
  - nltk: 3.9.1 → 3.9.3 (security fix — GHSA-7p94-766c-hgjp)
  - ruff: 0.14.14 → 0.15.1
  - pydantic-core: 2.33.2 → 2.41.5
  - uvicorn: 0.35.0 → 0.40.0
  - typer: 0.19.1 → 0.23.1
  - setuptools: 80.9.0 → 82.0.0
  - cyclonedx-python-lib: 9.1.0 → 11.6.0
  - psutil: 6.1.1 → 7.2.2
  - pycparser: 2.22 → 3.0
  - coverage: 7.13.1 → 7.13.4
  - pre-commit: 4.2.0 → 4.5.1
  - platformdirs: 4.4.0 → 4.9.1
  - starlette, httpx-sse, packaging, pluggy, pyjwt and many more

### CI/CD
- Removed deprecated `safety` tool from security scanning workflow; fully replaced by `pip-audit`
- Updated pinned ruff version to `0.15.1` in `security.yml` and `auto-fix.yml` workflows, matching `pyproject.toml`
- Performance test threshold adjusted from `0.2s` to `0.5s` for 500-item listings to prevent flaky failures on slower CI runners

### Quality Assurance
- All 975 tests passing with 74% code coverage
- Zero linting errors (Ruff)
- Zero type checking errors (mypy)
- Zero open security alerts (CodeQL, Bandit, pip-audit)
- All CI/CD pipelines passing

## [1.10.1] - 2026-01-26

### 🔧 Patch Release: Security Fixes and Code Quality Improvements

This patch release resolves all CodeQL security alerts and improves code quality through cyclic import fixes.

### Security
- **Resolved all CodeQL code scanning alerts** (0 open alerts)
  - Fixed `py/cyclic-import` issues between error handling modules
  - Fixed `py/repeated-import` patterns across test files
  - Fixed `py/empty-except` patterns with proper documentation
  - Fixed `py/unnecessary-pass` and `py/unused-local-variable` findings
- **Docker image security improvements**
  - Added `apt-get upgrade` to apply security patches in base image
  - Pinned setuptools>=78.1.1 for jaraco.context CVE fix
- **Dismissed infrastructure CVEs** (no upstream fixes available)
  - glibc CVEs in Debian base image (CVE-2026-0861, CVE-2026-0915, CVE-2025-15281)
  - Vendored wheel CVE in setuptools (CVE-2026-24049)

### Fixed
- Resolved cyclic import between `errors.py` and `error_taxonomy.py` by moving `DEFAULT_RESOLUTION_STEPS` to `error_codes.py`
- Fixed CI/CD pipeline failures related to CodeQL and safety package compatibility
- Replaced `safety` with `pip-audit` for dependency vulnerability scanning

### Dependencies
- 47+ dependency updates via Dependabot including:
  - starlette: 0.50.0 → 0.52.1
  - coverage: 7.11.0 → 7.13.1
  - pytest: 8.4.2 → 9.0.2
  - ruff: 0.14.10 → 0.14.14
  - bandit: 1.8.6 → 1.9.3
  - mcp: Updated to latest version
  - cryptography: Updated to 46.0.3

### Quality Assurance
- All 850 tests passing with 73% code coverage
- Zero linting errors (Ruff)
- Zero type checking errors (mypy)
- Zero open security alerts
- All CI/CD pipelines passing

## [1.10.0] - 2026-01-08

### 🔒 Security Release: Critical Vulnerability Fixes and Maintenance Updates

This release addresses a critical security vulnerability in urllib3 and includes comprehensive dependency updates from the past two months.

### Security
- **🔒 Critical**: Fixed CVE-2026-21441 in urllib3 dependency
  - Upgraded urllib3 from 2.6.2 to >=2.6.3
  - Addresses decompression bomb vulnerability in streaming API
  - Prevents excessive resource consumption from malicious servers
  - No known vulnerabilities remaining in dependencies
- Maintained security posture with zero high/critical Bandit findings in production code
- All credentials properly managed via environment variables (no hardcoded secrets)

### Dependencies
- Comprehensive dependency updates via Dependabot (20+ packages)
  - certifi: 2025.11.12 → 2026.1.4
  - filelock: 3.20.1 → 3.20.2
  - sse-starlette: 3.0.4 → 3.1.2
  - coverage: 7.13.0 → 7.13.1
  - psutil: 7.1.3 → 7.2.1
  - pyparsing: 3.2.5 → 3.3.1
  - typer: 0.20.0 → 0.21.0
  - uvicorn: 0.38.0 → 0.40.0
  - python-multipart: 0.0.20 → 0.0.21
  - pre-commit: 4.5.0 → 4.5.1
  - mypy: 1.19.0 → 1.19.1
  - ruff: 0.14.9 → 0.14.10
  - nodeenv: 1.9.1 → 1.10.0
  - mcp[cli]: Updated to latest version

### Fixed
- CI/CD: Restored DOCKER_README.md symlink for Docker Hub description
- CI/CD: Improved handling of disabled auto-merge in Dependabot workflow
- Types: Added missing type hints to http_endpoints.py
- CI/CD: Resolved workflow issues and improved GitHub Actions configuration
- CI/CD: Updated GitHub Actions dependencies (upload-artifact v5→v6, download-artifact v3→v4, cache v4→v5)

### Quality Assurance
- All 831 tests passing with 73% code coverage
- Zero linting errors (Ruff)
- Zero type checking errors (mypy)
- Zero high/critical security issues (Bandit, pip-audit)
- Comprehensive security review completed

## [1.9.0] - 2025-10-28

### 🎉 Major Release: Production-Ready with Critical Performance Fix

This release marks a significant milestone with **98% startup performance improvement** and comprehensive project health enhancements. The server is now **fully production-ready** for Claude Desktop integration.

### Fixed
- **🚀 Critical**: Resolved Claude Desktop timeout by making cache initialization truly async
  - Run blocking Simplenote API calls in thread pool executor to avoid blocking event loop
  - **Reduced server startup time from 55+ seconds to < 1 second** (98% improvement)
  - Fixed `anyio.BrokenResourceError` during shutdown
  - Fixed unawaited coroutine warnings in log monitor
  - Allow graceful operation with empty cache during background loading
  - See `CLAUDE_DESKTOP_TIMEOUT_FIX.md` for detailed technical analysis

### Added
- **📚 Complete documentation suite**
  - Comprehensive CHANGELOG.md with full version history
  - Production validation guide (`TESTING_CLAUDE_DESKTOP.md`)
  - User feedback collection templates
  - GitHub issue templates for bug reports and feature requests
  - Discussion templates for community engagement
  - Detailed project review and health metrics documentation
- **🔧 Code quality improvements**
  - Phase 1 refactoring complete: Reduced high-complexity functions by 21%
  - Cache module complexity reduced from CC 33 to < 10 (100% improvement)
  - Maintainability Index improved from 12.7 to 16.2 (+28%)
  - Extracted 23 helper methods for better code organization
  - See `REFACTORING_PHASE1_COMPLETE.md` for details
- **📊 Enhanced monitoring and metrics**
  - Automated complexity analysis script (`scripts/quality/check_complexity.py`)
  - Performance benchmarking for startup time validation
  - Comprehensive project review documentation

### Changed
- **✨ Project health status**
  - Zero open issues maintained
  - Zero open pull requests maintained
  - Zero diagnostic errors in codebase
  - All 756 tests passing with 69.64% coverage
  - CI/CD pipeline running at 100% success rate
- **📦 Documentation improvements**
  - Updated README with v1.9.0 highlights
  - Enhanced troubleshooting guides
  - Added production deployment best practices
  - Improved contributor guidelines

### Performance
- **Startup time**: 55+ seconds → < 1 second (98% improvement)
- **Test coverage**: Maintained at 69.64% (670 tests)
- **Code complexity**: Functions CC ≥ 15 reduced from 28 to 22 (-21%)
- **Docker image size**: 346MB (optimized multi-stage build)

### Security
- Zero high/critical vulnerabilities
- All security scans passing (Bandit, Safety, CodeQL, Trivy)
- Enhanced input validation and rate limiting
- Regular automated security updates via Dependabot

### Documentation
- Complete version history in CHANGELOG.md
- Production validation guide
- User feedback collection process
- Issue and discussion templates
- Comprehensive project review (Grade A+)

## [1.8.1] - 2025-10-26

### Added
- Comprehensive quality automation and project improvements
- Added comprehensive cache coverage tests (14% → 83% coverage for cache module)
- Test performance script for startup validation
- Enhanced documentation for troubleshooting

### Changed
- Updated TODO.md with 2025-10-20 maintenance actions
- Upgraded actions/setup-node from v5 to v6 in CI/CD workflows

### Fixed
- Corrected Python 3.14 site-packages path in Docker builds

### Dependencies
- Upgraded MCP library from 1.14.0 to 1.18.0
- Upgraded Ruff from 0.14.0 to 0.14.1
- Upgraded pytest from 8.4.1 to 8.4.2
- Upgraded pytest-asyncio from 1.1.0 to 1.2.0
- Upgraded pytest-cov from 6.2.1 to 7.0.0
- Upgraded mypy from 1.18.1 to 1.18.2
- Upgraded coverage from 7.8.2 to 7.11.0
- Multiple dependency updates via Dependabot (pydantic, uvicorn, idna, etc.)

## [1.8.0] - 2025-10-19

### Changed
- Major dependency refresh to latest stable versions
- Improved metrics collection and monitoring

### Dependencies
- Updated multiple production and development dependencies to latest versions

## [1.7.0] - 2025-10-14

### Added
- CodeQL security analysis integration
- Enhanced CI/CD pipeline with security scanning
- Improved Docker multi-stage builds

### Fixed
- Resolved CodeQL and Trivy scanner failures in CI
- Fixed integration test failures in CI offline mode
- Updated workflow badge references in README
- Installed build package for CI and local testing

### Changed
- Upgraded Docker base image to Python 3.14-slim
- Upgraded GitHub Actions dependencies

## [1.6.0] - 2025-09

### Added
- MCP evaluations framework integration
- Comprehensive test suite with 700+ tests
- Performance monitoring and metrics collection
- Security hardening with multiple scanning tools
- HTTP endpoints for health and metrics
- Advanced search with boolean operators
- Tag filtering and pagination support

### Changed
- Improved cache performance with background synchronization
- Enhanced error handling and taxonomy
- Better logging and diagnostics

### Security
- Added Bandit security scanning
- Added pip-audit vulnerability scanning
- Added Trivy container scanning
- Implemented rate limiting and DoS protection
- Enhanced input validation and sanitization

## [1.5.0] - 2025-08

### Added
- Docker and Kubernetes deployment support
- Helm charts for production deployments
- Background cache synchronization
- Rate limiting middleware
- Security monitoring and alerting

### Changed
- Refactored server architecture for better modularity
- Improved error handling with custom error taxonomy
- Enhanced documentation with deployment guides

## [1.4.0] - 2025-07

### Added
- MCP protocol 2024-11-05 support
- Prompts capability for note templates
- Resources capability for note listing
- Tools capability for note management
- Basic caching implementation

### Changed
- Migrated to MCP Python SDK 1.0+
- Updated authentication to use environment variables
- Improved note search functionality

## [1.3.0] - 2025-06

### Added
- Tag management support
- Note filtering by tags
- Pagination for note lists

### Changed
- Improved note content parsing
- Better error messages

## [1.2.0] - 2025-05

### Added
- Note update functionality
- Note deletion (trash) functionality
- Search query support

### Changed
- Enhanced note listing with sorting
- Improved connection handling

## [1.1.0] - 2025-04

### Added
- Note creation capability
- Basic note listing
- Initial MCP integration

### Changed
- Refactored to use Simplenote Python library
- Improved logging

## [1.0.0] - 2025-03

### Added
- Initial release
- Basic Simplenote authentication
- Read-only note access
- Simple MCP server implementation

---

## Version History Summary

- **1.11.0** (Current) - 🚀 New tools (fuzzy search, date search, export, duplicates), dependency refresh, CI/CD fixes
- **1.10.1** - 🔒 Security fixes, CodeQL alerts resolved, dependency updates
- **1.10.0** - 🔒 Critical urllib3 CVE fix, comprehensive dependency updates
- **1.9.0** - 🎉 Production-ready release with 98% startup performance improvement
- **1.8.1** - Quality improvements, dependency updates, Claude Desktop fix preparation
- **1.8.0** - Major dependency refresh
- **1.7.0** - Security enhancements, CI/CD improvements
- **1.6.0** - Comprehensive testing, monitoring, advanced features
- **1.5.0** - Docker/Kubernetes support, production features
- **1.4.0** - Full MCP protocol implementation
- **1.3.0** - Tag management
- **1.2.0** - Note editing capabilities
- **1.1.0** - Note creation
- **1.0.0** - Initial release

[1.15.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.14.0...v1.15.0
[1.14.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.13.0...v1.14.0
[1.13.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.12.1...v1.13.0
[1.12.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.12.0...v1.12.1
[1.12.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.11.0...v1.12.0
[1.11.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.10.1...v1.11.0
[1.10.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.9.0...v1.10.0
[1.9.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.8.1...v1.9.0
[1.12.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.12.0...v1.12.1
[1.12.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.10.1...v1.12.0
[1.10.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.9.0...v1.10.0
[1.9.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.8.1...v1.9.0
[Unreleased]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.9...HEAD
[1.18.9]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.8...v1.18.9
[1.18.8]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.7...v1.18.8
[1.18.7]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.6...v1.18.7
[1.18.6]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.5...v1.18.6
[1.18.5]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.4...v1.18.5
[1.18.4]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.3...v1.18.4
[1.18.3]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.2...v1.18.3
[1.18.2]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.1...v1.18.2
[1.18.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.18.0...v1.18.1
[1.18.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.17.5...v1.18.0
[1.17.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.16.1...v1.17.0
[1.16.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.16.0...v1.16.1
[1.16.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.15.0...v1.16.0
[1.8.1]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/docdyhr/simplenote-mcp-server/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/docdyhr/simplenote-mcp-server/releases/tag/v1.0.0
