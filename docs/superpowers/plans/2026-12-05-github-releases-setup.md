# GitHub Releases Setup Plan

## Abstract
Pushing a `v*` tag currently builds `verdict-mobile` distributions and publishes them to PyPI, but it does not publish a GitHub Release on the repository page.
This plan adds `.github/release.yml` for automated release note categories and extends `.github/workflows/release.yml` with a post-PyPI `github-release` job that attaches built distributions and marks PEP 440 pre-releases.
Users and contributors will see categorized release notes and downloadable wheel and sdist assets under GitHub Releases after each PyPI publication.

## Acceptance record
- **Goal:** Publish categorized GitHub Releases with attached `dist/*` distributions automatically after PyPI Trusted Publishing succeeds on `v*` tags.
- **Done when:**
  - [x] `.github/release.yml` configures GitHub auto-generated release note categories (including a `"*"` catch-all category) and excludes bot accounts from changelog entries.
  - [x] `.github/workflows/release.yml` keeps top-level `permissions: { contents: read }`, keeps `id-token: write` isolated to `publish`, and adds a `github-release` job (`needs: publish`, `runs-on: ubuntu-latest`, `permissions: { contents: write }`) without `actions/checkout`.
  - [x] `github-release` downloads `python-package-distributions` to `dist/`, passes `TAG`, `GH_TOKEN`, and `GH_REPO` through `env:` without `${{ ... }}` interpolation in `run:`, and runs `gh release create` with `dist/*`, `--verify-tag`, `--generate-notes`, and `--prerelease` for PEP 440 pre-release/dev tags.
  - [x] Unit and hygiene tests in `tests/test_oss_hygiene.py` and the full project test tier (`.venv/bin/ruff check .`, `.venv/bin/mypy src`, `.venv/bin/pytest -q`, `git --no-pager diff --check origin/main..HEAD`) pass.
- **Required evidence:** `.venv/bin/ruff check .`, `.venv/bin/mypy src`, `.venv/bin/pytest -q`, `git --no-pager diff --check origin/main..HEAD`; no device test (CI/release workflow and `.github/release.yml` change only; no Android or iOS runtime code changed).
- **Test matrix:** Compact test matrix below (`references/testing.md`).
- **Regression selection:** No permanent regression inventory file exists in the repository yet (explicit inventory gap recorded under `references/testing.md`); selected full existing unit, contract, and decoupling hygiene suite (`.venv/bin/pytest -q`), lint (`.venv/bin/ruff check .`), and strict type check (`.venv/bin/mypy src`), plus new workflow and release-note configuration tests in `tests/test_oss_hygiene.py`.
- **Size estimate:** `0` production lines in `src/` (~70 lines of `.github/release.yml` + `.github/workflows/release.yml` YAML configuration, plus tests in `tests/test_oss_hygiene.py`).
- **Milestone selection:** One proportionate PR against `main`.
- **Out of scope:** Changing Python package runtime code under `src/`, modifying PyPI Trusted Publishing environment settings, or cutting a `v*` git tag now.
- **Risky area:** none (`AGENTS.md` lists `None known`).
- **Stop conditions:**
  - Done: each unwaived "done when" item has evidence at the head commit, the PR is open, the checks pass at the head commit, and the review rounds stopped. Independent review coverage accounts for the final substantive content. No confirmed Critical or Important finding remains unresolved. All applicable required cases pass and no unwaived required coverage gaps remain.
  - Blocked: 3 failed fixes, missing access, or a product decision that the repository does not answer. Stop and report with the evidence.

### Compact test matrix

| Case | Requirement / risk | Required? | Setup / input | Expected result | Method | Test location | Status | Evidence | Tested identity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `.github/release.yml` defines valid release note categories (including `"*"` catch-all) and excludes bot authors from changelog entries | yes | Parse `.github/release.yml` with `yaml.safe_load` | `changelog.exclude.authors` excludes bot accounts (`dependabot[bot]`, `github-actions[bot]`, `renovate[bot]`); `changelog.categories` has non-empty titles/labels and ends with `"*"` catch-all | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (30 passed) | `divydvd-github-releases-setup` HEAD (Python 3.12, macOS) |
| T2 | `.github/workflows/release.yml` isolates job permissions and chains `github-release` after `publish` | yes | Parse `.github/workflows/release.yml` with `yaml.safe_load` | Top-level `permissions == {"contents": "read"}`; `id-token` absent from `build` and `github-release`; `publish` keeps `{"id-token": "write", "contents": "read"}`; `github-release` sets `needs == "publish"`, `runs-on == "ubuntu-latest"`, `permissions == {"contents": "write"}`, omits `actions/checkout`, and downloads `python-package-distributions` to `dist/` | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (30 passed) | `divydvd-github-releases-setup` HEAD (Python 3.12, macOS) |
| T3 | `github-release` prevents GitHub Actions expression injection in `run:` scripts | yes | Inspect raw `.github/workflows/release.yml` step `env` and `run` blocks | `TAG`, `GH_TOKEN`, and `GH_REPO` come from `env:`, and `run:` contains no `${{` expression | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (30 passed) | `divydvd-github-releases-setup` HEAD (Python 3.12, macOS) |
| T4 | `github-release` script attaches `dist/*` with `--verify-tag` and `--generate-notes`, marks PEP 440 pre-release/dev tags with `--prerelease`, and rejects invalid tags, empty `GH_REPO`, or empty `dist/` | yes | Execute the `github-release` Python script against a fake `gh` executable and temp `dist/` sdist + wheel across stable, post, pre-release, dev, invalid-tag, empty-`GH_REPO`, and empty-`dist/` inputs | Stable (`v0.1.0`, `v1.2.3.post1`, `v1.2.3-1`) omit `--prerelease`; PEP 440 pre/dev (`v0.1.0a1`, `v0.1.0b2`, `v0.1.0rc1`, `v0.1.0-rc.1`, `v0.1.0.dev1`, `v0.1.0.post1.dev2`, `v1!0.2.0a0`) pass `--prerelease`; invalid tags, empty `GH_REPO`, and empty `dist/` exit non-zero without calling `gh` | automated | `tests/test_oss_hygiene.py` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (30 passed) | `divydvd-github-releases-setup` HEAD (Python 3.12, macOS) |
| T5 | Full project lint, strict type check, unit/hygiene test suite, and whitespace check pass | yes | Worktree `.venv` against `origin/main` | `.venv/bin/ruff check .`, `.venv/bin/mypy src`, `.venv/bin/pytest -q`, and `git --no-pager diff --check origin/main..HEAD` all exit 0 | automated | `tests/`, `src/` | passed | `ruff check .` (0 issues), `mypy src` (43 files clean), `pytest -q` (874 passed, 1 skipped), `git diff --check` (0 issues) | `divydvd-github-releases-setup` HEAD (Python 3.12, macOS) |

- Category assessment:
  - `permissions and state changes` -> `T2`, `T3` (least-privilege `contents: read` at workflow level, `id-token: write` only in `publish`, `contents: write` only in `github-release`, no `actions/checkout` in write-privileged jobs, and `needs: publish` so GitHub Release runs only after PyPI publish succeeds).
  - `boundaries and invalid input` -> `T1`, `T3`, `T4` (PEP 440 final vs post vs alpha/beta/rc/dev tags, invalid tag rejection, empty `dist/` check, and no `${{ ... }}` expression interpolation in `run:`).
  - `existing consumers` / `migration and compatibility` -> `T2`, `T5` (existing `build` and `publish` jobs, artifact name `python-package-distributions`, and decoupling hygiene checks remain intact).
  - `concurrency and retries` -> covered by existing workflow-level `concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }` verified in `tests/test_oss_hygiene.py`.
  - `partial failure and recovery` -> `needs: publish` prevents publishing a GitHub Release when `build` or `publish` fails; `--verify-tag` aborts if the remote git tag is absent.
  - `UI, accessibility, and device` / `performance` -> excluded; this task changes only `.github/` release configuration and CI workflow YAML with no runtime UI, device driver, or hot-path execution changes.
- Owner waivers: none
- Required blockers: none
- Optional limits: Live end-to-end execution of `.github/workflows/release.yml` on GitHub Actions happens when the first `v*` release tag is pushed after PyPI Trusted Publisher setup; mitigated locally by executing the exact embedded Python scripts against controlled inputs (`T4`).
- Reassessment: Added `GH_REPO` non-empty guard check in `T4` during TDD refactor; all `T1`–`T5` checks passed.

## Conclusion
Next, follow TDD in `tests/test_oss_hygiene.py` (`RED` -> `GREEN` -> `REFACTOR`), run the full test tier, run `prepare-review-panel.mjs` and independent code review, and open a pull request against `main`.
No new owner decision is needed before PR creation because the owner already approved the design; owner approval is required before merging the PR.
The main risk is misclassifying PEP 440 pre-release tags or failing without `.git` when `actions/checkout` is omitted, which `T2` and `T4` test directly with `--repo` (`GH_REPO`) and real PEP 440 cases.
