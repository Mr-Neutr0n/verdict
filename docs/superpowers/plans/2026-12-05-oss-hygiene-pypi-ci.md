# Open-Source Hygiene, PyPI Metadata, and CI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add open-source community files, `verdict-mobile` PyPI package metadata with `py.typed`, `.gitignore` rules, and GitHub Actions CI + Trusted Publishing workflows without breaking `import verdict` or the `verdict` CLI.

**Architecture:** Keep the runtime Python module under `src/verdict` and the `verdict` console script entry point intact while renaming the PyPI distribution in `pyproject.toml` to `verdict-mobile` and marking inline types with `src/verdict/py.typed`. Add standard GitHub community governance files (`LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/FUNDING.yml`, issue forms, and PR template) plus two GitHub Actions workflows (`ci.yml` for lint/type/unit checks and `release.yml` for PyPI OIDC Trusted Publishing on `v*` tags).

**Tech Stack:** Python 3.11+, Hatchling (`pyproject.toml`), Pytest, Ruff, Mypy, GitHub Actions, PyPI Trusted Publishing (`pypa/gh-action-pypi-publish@release/v1`).

**Spec:** Approved Milestone 1 design from session conversation (`2026-12-05`).

## Acceptance record
- **Goal:** Ship open-source governance files, `verdict-mobile` PyPI metadata + `py.typed`, updated `.gitignore` rules, and GitHub Actions CI + PyPI Trusted Publishing workflows while preserving `import verdict` and `verdict` CLI compatibility.
- **Done when:**
  - [x] MIT `LICENSE` (copyright Divy Dwivedi), `CONTRIBUTING.md`, `SECURITY.md`, `.github/FUNDING.yml` (`github: [divydvd]`), `.github/ISSUE_TEMPLATE/` (`bug_report.yml`, `feature_request.yml`, `config.yml`), and `.github/PULL_REQUEST_TEMPLATE.md` exist and are valid.
  - [x] `.gitignore` ignores `.idea/`, `verdict-report/`, `.coverage.*`, and `.env*` (confirmed via `git check-ignore`).
  - [x] `pyproject.toml` sets `[project] name = "verdict-mobile"` with `license`, `authors`, `classifiers`, `keywords`, and `[project.urls]` (including `Funding`), keeps `src/verdict` (`import verdict`) and `verdict = "verdict.agent_interface.cli:main"` unchanged, and ships `src/verdict/py.typed` inside built wheels.
  - [x] `.github/workflows/ci.yml` runs `ruff check .`, `mypy src`, and `pytest -q`, and `.github/workflows/release.yml` verifies tag/version parity, builds sdist + wheel, and publishes to PyPI via Trusted Publishing (`id-token: write`) on `v*` tags.
- **Required evidence:** `.venv/bin/ruff check .`, `.venv/bin/mypy src`, `.venv/bin/pytest -q`, `git diff --check`; no device test (no Android/iOS driver or device behavior changed).
- **Test matrix:** Compact test matrix below (`references/testing.md`).
- **Regression selection:** No permanent regression inventory exists in the repo yet (explicit inventory gap noted per `references/testing.md`); selected full project unit/contract suite (`.venv/bin/pytest -q`), static lint (`.venv/bin/ruff check .`), and strict type check (`.venv/bin/mypy src`) plus new packaging/workflow/hygiene tests in `tests/test_oss_hygiene.py`.
- **Size estimate:** ~130 lines of config/workflow/packaging metadata across 4 tasks (~0 lines of `src/` Python logic; 1 empty `src/verdict/py.typed` marker + `pyproject.toml` + `.github/workflows/*.yml`). Total assignment across M1+M2+M3 stays <= 400 production lines per PR.
- **Milestone selection:** Multi-milestone launch assignment split into 3 independent PRs against `main` under `references/milestones.md` (`M1` hygiene/PyPI/CI, `M2` de-couple internal references & portable reports, `M3` quickstart README, runnable examples & VHS demo). Each PR is independently safe and mergeable on `main`.
- **Out of scope:** Replacing `SmarType` / `bha.keys.smartype` / `FlorisImeService` references (`M2`), lazy-loading `verdict.domains.ime` (`M2`), portable HTML report `assets/` paths and `--allow-emulator` (`M2`), and rewriting `README.md` / adding `examples/` / `demo.tape` (`M3`).
- **Risky area:** none (`AGENTS.md` lists `None known`).
- **Stop conditions:**
  - Done: each unwaived "done when" item has evidence at the head commit, the PR is open, the checks pass at the head commit, and the review rounds stopped. Independent review coverage accounts for the final substantive content. No confirmed Critical or Important finding remains unresolved. All applicable required cases pass and no unwaived required coverage gaps remain.
  - Blocked: 3 failed fixes, missing access, or a product decision. Defer only blocked milestones and continue eligible independent milestones per `references/milestones.md`.

### Milestone record

| Milestone ID | Observable result | Acceptance checks / evidence | Dependencies / evidence | Branch / base / reason | Remaining behavior / compatibility limits | Status | Tested / reviewed identity | PR / next action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `M1` | OSS governance files, `verdict-mobile` PyPI metadata + `py.typed`, `.gitignore` updates, and CI + PyPI Trusted Publishing workflows | `T1`–`T6` in `tests/test_oss_hygiene.py`, `ruff`, `mypy`, `pytest -q`, `git diff --check` | None (`pyproject.toml`, `.gitignore`, `.github/`, `src/verdict/py.typed` do not depend on `M2` or `M3`) | `divydvd-oss-launch-prep` -> `main` (independent concern) | Internal example names and report paths addressed in `M2`; quickstart README and `examples/` in `M3` | ready for PR | `7e363c7` (panel reviewed at `70ed42a` + delta verified) | Open PR against `main` |
| `M2` | Generic `com.example.*` references across `src/`/`tests/`/`docs/`, lazy `verdict.domains.ime` CLI loading, portable `assets/` report paths, and `baseline --allow-emulator` | Unit + golden report tests, CLI lazy-import test, baseline emulator preflight test, `ruff`, `mypy`, `pytest -q` | Independent of `M1` on `main` (`src/` and `tests/` have zero overlap with `M1`) | Child worktree branch -> `main` | Quickstart `README.md` rewrite and `examples/` arrive in `M3` | planned | none | Spawn/run in isolated worktree after `M1` |
| `M3` | `examples/android_smoke.yaml` + `examples/ios_smoke.yaml`, 2-minute community `README.md`, `docs/assets/demo.tape`, and final launch checklist (`gh repo edit`) | Parser validation test on `examples/*.yaml`, `ruff`, `mypy`, `pytest -q`, `git diff --check` | Uses existing scenario YAML schema on `main`; reconcile `README.md` merge if `M2` merges first | Child worktree branch -> `main` | Live PyPI trusted publisher registration and `gh repo edit` remain owner post-merge steps | planned | none | Spawn/run in isolated worktree |

- Overall assignment: incomplete; `M1` in progress, `M2` and `M3` planned; final report includes launch checklist with exact `gh repo edit` command.

### Compact test matrix

| Case | Requirement / risk | Required? | Setup / input | Expected result | Method | Test location | Status | Evidence | Tested identity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `pyproject.toml` renames distribution to `verdict-mobile` without breaking `import verdict` or `verdict` CLI entry point | yes | Installed editable package + `importlib.metadata` inspection | `distribution("verdict-mobile")` resolves; `entry_points(group="console_scripts")` maps `verdict` -> `verdict.agent_interface.cli:main`; `import verdict` succeeds | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (13 passed) | `7e363c7` (Python 3.12.9, macOS) |
| T2 | PyPI metadata completeness (`license`, `authors`, `classifiers`, `keywords`, `[project.urls]` with `Funding`) and `src/verdict/py.typed` included in wheel target | yes | Parse `pyproject.toml` with `tomllib`, inspect `src/verdict/py.typed`, and build wheel with `pip wheel` | All required metadata fields non-empty, `Funding` URL points to GitHub Sponsors, `verdict/py.typed` and `LICENSE` included in `verdict_mobile-0.1.0-py3-none-any.whl`, `docs/superpowers` excluded from sdist | automated | `tests/test_oss_hygiene.py` + wheel zip verification | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` + `pip wheel --no-deps` | `7e363c7` (Python 3.12.9, macOS) |
| T3 | `.gitignore` ignores `.idea/`, `verdict-report/`, `.coverage.*`, and `.env*` without ignoring tracked source | yes | `git check-ignore` on `.idea/workspace.xml`, `verdict-report/report.html`, `.coverage.worker1`, `.env`, `.env.local`, and `src/verdict/py.typed` | Untracked local/IDE/report/env paths ignored; `src/verdict/py.typed` not ignored | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` | `7e363c7` (Python 3.12.9, macOS) |
| T4 | OSS community files (`LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/FUNDING.yml`, `.github/ISSUE_TEMPLATE/*.yml`, `.github/PULL_REQUEST_TEMPLATE.md`) exist and parse cleanly | yes | Parse YAML templates/funding with `yaml.safe_load`; inspect `LICENSE` for MIT + `Divy Dwivedi` | All files exist, YAML files are valid mappings with required keys, `FUNDING.yml` has `github: [divydvd]`, no unsupported CLI flag in bug template | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` | `7e363c7` (Python 3.12.9, macOS) |
| T5 | GitHub Actions `ci.yml` and `release.yml` parse as valid YAML and enforce `ruff check .`, `mypy src`, `pytest -q`, tag/version verification, and PyPI OIDC Trusted Publishing (`id-token: write`) | yes | Load `.github/workflows/ci.yml` and `.github/workflows/release.yml` via `yaml.safe_load` and execute tag-guard script with matching/mismatched tags | Workflows parse cleanly, `on` triggers match push/PR (`ci.yml`) and `v*` tags (`release.yml`), tag guard exits 0 on `v0.1.0` and non-zero on mismatch, concurrency serializes releases, and `pypa/gh-action-pypi-publish@release/v1` is configured | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` | `7e363c7` (Python 3.12.9, macOS) |
| T6 | Existing unit, contract, lint, and strict type checks remain green after distribution rename | yes | Full test tier in worktree `.venv` | `ruff check .`, `mypy src`, `pytest -q`, and `git diff --check origin/main..HEAD` exit 0 | automated | existing `tests/` + `ruff` + `mypy` | passed | `ruff` (0 issues), `mypy` (0 issues in 43 files), `pytest -q` (808 passed, 1 skipped), `git diff --check` (0 issues) | `7e363c7` (Python 3.12.9, macOS) |

- Category assessment:
  - `existing consumers` / `migration and compatibility` -> `T1`, `T2`, `T6` (renaming `[project] name` to `verdict-mobile` must keep `import verdict` and `verdict` CLI working and reinstall metadata cleanly).
  - `boundaries and invalid input` -> `T3`, `T4`, `T5` (YAML `on:` boolean key pitfall in GitHub Actions/Issue forms, `.env*` and `.coverage.*` glob boundaries, tag-to-`pyproject.toml` version mismatch guard in `release.yml`).
  - `permissions and state changes` -> `T5` (least-privilege `contents: read` at workflow level and `id-token: write` scoped only to the publish job).
  - `concurrency and retries`, `partial failure and recovery`, `UI, accessibility, and device`, `performance` -> excluded; Milestone 1 adds static package metadata, community docs, and CI/CD YAML with no runtime state, UI, or device execution changes.
- Owner waivers: none
- Required blockers: none
- Optional limits: Live PyPI OIDC upload on `release.yml` runs only when a `v*` tag is pushed after PyPI Trusted Publisher registration; post-merge launch checklist also covers enabling GitHub Discussions and Private Vulnerability Reporting (`gh api -X PUT repos/divydvd/verdict/private-vulnerability-reporting`). Mitigated by local sdist/wheel build check and static + tag-guard execution tests (`T5`).
- Reassessment: Post-review reassessment (`skeptic-judge` panel at `70ed42a`): added `release.yml` concurrency guard (`cancel-in-progress: false`), tag-guard execution test, `.git`-optional skip for sdist pytest runs, `docs/superpowers` sdist exclusion, `pip show verdict-mobile` in bug report template, `blank_issues_enabled: true`, and PR template trailing-whitespace fix.

## Global Constraints

- Keep `[project] name = "verdict-mobile"` in `pyproject.toml` while keeping `packages = ["src/verdict"]` (`import verdict`) and `[project.scripts] verdict = "verdict.agent_interface.cli:main"` unchanged.
- Requires Python `>=3.11`; `ruff` line length `100`; `mypy src` strict mode must pass.
- Never touch or switch the branch of `~/verdict`.
- Write prose in `CONTRIBUTING.md`, `SECURITY.md`, and templates clearly and concisely in line with ASD-STE100 rules.
- Keep PR production diff well below 400 lines.

## Review Focus

- Editable install metadata lookup after renaming `verdict` -> `verdict-mobile`: `importlib.metadata.distribution("verdict-mobile")` must succeed once reinstalled, while `import verdict` and console script `verdict` still resolve.
- PyYAML 1.1 `on:` key parsing in `.github/workflows/*.yml`: quote `"on"` or handle YAML keys cleanly so YAML parsers do not misread workflow triggers.
- Tag mismatch during release: pushing tag `v0.2.0` while `pyproject.toml` still says `0.1.0` must fail the `release.yml` build job before publishing to PyPI.
- `.gitignore` over-matching: `.coverage.*` and `.env*` must ignore local secrets and coverage shards without ignoring `src/` or `.github/` files.
- Wheel PEP 561 marker packaging: `src/verdict/py.typed` must sit inside `src/verdict/` so Hatchling includes it in wheel builds automatically.

---

### Task 1: Update `.gitignore`, `pyproject.toml` (`verdict-mobile`), and `src/verdict/py.typed`

**Files:**
- Modify: `.gitignore`
- Modify: `pyproject.toml`
- Create: `src/verdict/py.typed`
- Create: `tests/test_oss_hygiene.py`

**Interfaces:**
- Consumes: existing Hatchling config in `pyproject.toml`
- Produces: `verdict-mobile` distribution metadata, `src/verdict/py.typed`, and packaging/gitignore tests in `tests/test_oss_hygiene.py`

- [ ] **Step 1: Write failing tests in `tests/test_oss_hygiene.py` for `.gitignore`, `pyproject.toml` metadata, `import verdict`, CLI entry point, and `py.typed`**

Assert:
- `pyproject.toml` has `project.name == "verdict-mobile"`, `license == "MIT"`, `authors`, `keywords`, `classifiers`, `project.urls` containing `"Homepage"`, `"Repository"`, `"Issues"`, `"Funding"` (`"https://github.com/sponsors/divydvd"`), `project.scripts == {"verdict": "verdict.agent_interface.cli:main"}`, and `tool.hatch.build.targets.wheel.packages == ["src/verdict"]`.
- `(REPO_ROOT / "src/verdict/py.typed").is_file()`.
- `git check-ignore` ignores `.idea/workspace.xml`, `verdict-report/report.html`, `.coverage.worker1`, `.env`, and `.env.local`, and does not ignore `src/verdict/py.typed`.

- [ ] **Step 2: Run pytest on `tests/test_oss_hygiene.py` to confirm failure**

Run: `.venv/bin/pytest tests/test_oss_hygiene.py -q`
Expected: FAIL (`project.name` is `"verdict"`, missing metadata keys, missing `py.typed`, unignored paths).

- [ ] **Step 3: Update `.gitignore`, `pyproject.toml`, and create `src/verdict/py.typed`, then reinstall editable metadata**

- Add `.idea/`, `verdict-report/`, `.coverage.*`, and `.env*` to `.gitignore`.
- Update `pyproject.toml` with `name = "verdict-mobile"`, `license = "MIT"`, `authors = [{ name = "Divy Dwivedi" }]`, `keywords`, `classifiers` (MIT, Python 3.11/3.12/3.13, `Typing :: Typed`, `Topic :: Software Development :: Testing`), and `[project.urls]` (`Homepage`, `Repository`, `Documentation`, `Issues`, `Funding = "https://github.com/sponsors/divydvd"`).
- Create empty `src/verdict/py.typed`.
- Run `.venv/bin/pip install --no-deps -e .` so `.venv` metadata reflects `verdict-mobile`, and assert `importlib.metadata.distribution("verdict-mobile")` in `tests/test_oss_hygiene.py`.

- [ ] **Step 4: Run tests, lint, and type check**

Run: `.venv/bin/pytest tests/test_oss_hygiene.py -q && .venv/bin/mypy src && .venv/bin/ruff check .`
Expected: PASS

- [ ] **Step 5: Commit Task 1**

```bash
git add .gitignore pyproject.toml src/verdict/py.typed tests/test_oss_hygiene.py
git commit -m "build: configure verdict-mobile PyPI metadata, py.typed, and gitignore"
```

---

### Task 2: Add Open-Source Governance and Community Templates

**Files:**
- Create: `LICENSE`
- Create: `CONTRIBUTING.md`
- Create: `SECURITY.md`
- Create: `.github/FUNDING.yml`
- Create: `.github/ISSUE_TEMPLATE/bug_report.yml`
- Create: `.github/ISSUE_TEMPLATE/feature_request.yml`
- Create: `.github/ISSUE_TEMPLATE/config.yml`
- Create: `.github/PULL_REQUEST_TEMPLATE.md`
- Modify: `tests/test_oss_hygiene.py`

**Interfaces:**
- Consumes: repository root layout and commands from `AGENTS.md`
- Produces: GitHub community health files and validation tests in `tests/test_oss_hygiene.py`

- [ ] **Step 1: Add failing governance/template tests to `tests/test_oss_hygiene.py`**

Assert:
- `LICENSE` contains `"MIT License"` and `"Copyright (c) 2026 Divy Dwivedi"`.
- `CONTRIBUTING.md` documents `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `--run-device`.
- `SECURITY.md` links to private GitHub Security Advisories (`https://github.com/divydvd/verdict/security/advisories/new`).
- `.github/FUNDING.yml` parses via `yaml.safe_load` to `{"github": ["divydvd"]}`.
- `.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`, and `config.yml` parse as valid YAML with required GitHub Issue Form fields (`name`, `description`, `body` on forms; `blank_issues_enabled` on `config.yml`).
- `.github/PULL_REQUEST_TEMPLATE.md` exists and includes Summary and Test Plan sections.

- [ ] **Step 2: Run `tests/test_oss_hygiene.py` to confirm failure**

Run: `.venv/bin/pytest tests/test_oss_hygiene.py -q`
Expected: FAIL (`FileNotFoundError` / assertion failures).

- [ ] **Step 3: Create `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/FUNDING.yml`, `.github/ISSUE_TEMPLATE/*`, and `.github/PULL_REQUEST_TEMPLATE.md`**

Write concise ASD-STE100 compliant community docs and GitHub templates.

- [ ] **Step 4: Run `tests/test_oss_hygiene.py` and `git diff --check`**

Run: `.venv/bin/pytest tests/test_oss_hygiene.py -q && git diff --check`
Expected: PASS

- [ ] **Step 5: Commit Task 2**

```bash
git add LICENSE CONTRIBUTING.md SECURITY.md .github/FUNDING.yml .github/ISSUE_TEMPLATE .github/PULL_REQUEST_TEMPLATE.md tests/test_oss_hygiene.py
git commit -m "docs: add MIT license, community guides, funding, and GitHub templates"
```

---

### Task 3: Add GitHub Actions CI and PyPI Trusted Publishing Workflows

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.github/workflows/release.yml`
- Modify: `tests/test_oss_hygiene.py`

**Interfaces:**
- Consumes: `pyproject.toml` (`verdict-mobile` version and `[dev]` optional dependencies)
- Produces: `.github/workflows/ci.yml` and `.github/workflows/release.yml`

- [ ] **Step 1: Add failing workflow validation tests to `tests/test_oss_hygiene.py`**

Assert:
- `.github/workflows/ci.yml` parses with `yaml.safe_load`, triggers on `push` (`main`) and `pull_request`, sets `permissions: {"contents": "read"}`, tests Python `["3.11", "3.12", "3.13"]`, installs `".[dev]"`, and runs `ruff check .`, `mypy src`, and `pytest -q`.
- `.github/workflows/release.yml` parses with `yaml.safe_load`, triggers on tag push `v*`, runs checks + verifies `GITHUB_REF_NAME` tag matches `pyproject.toml` `[project].version`, builds sdist + wheel into `dist/`, and publishes in a dedicated job with `environment: pypi`, `permissions: {"id-token": "write", "contents": "read"}`, and `pypa/gh-action-pypi-publish@release/v1`.

- [ ] **Step 2: Run `tests/test_oss_hygiene.py` to verify failure**

Run: `.venv/bin/pytest tests/test_oss_hygiene.py -q`
Expected: FAIL (`ci.yml` and `release.yml` missing).

- [ ] **Step 3: Create `.github/workflows/ci.yml` and `.github/workflows/release.yml`**

Quote `"on":` in both YAML files so YAML 1.1 parsers (`PyYAML`) and GitHub Actions both read the key `"on"` cleanly. Include `concurrency` cancellation on `ci.yml`, pip caching on `actions/setup-python@v5`, `python -m build` artifact upload/download in `release.yml`, and a tag-vs-`pyproject.toml` version guard step.

- [ ] **Step 4: Run full test tier and verify wheel/sdist build cleanly**

Run: `.venv/bin/ruff check . && .venv/bin/mypy src && .venv/bin/pytest -q && git diff --check`
Expected: PASS

- [ ] **Step 5: Commit Task 3**

```bash
git add .github/workflows/ci.yml .github/workflows/release.yml tests/test_oss_hygiene.py
git commit -m "ci: add lint/type/test workflow and PyPI Trusted Publishing release workflow"
```
