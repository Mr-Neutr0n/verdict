# Add Buy Me a Coffee and Sponsorship Tiers Plan

## Abstract

`divydvd/verdict` currently lists only GitHub Sponsors in `.github/FUNDING.yml` and `README.md`, with no Buy Me a Coffee link or sponsorship tier table.
This plan adds `buy_me_a_coffee: divydwivedi` to `.github/FUNDING.yml`, adds the clickable Buy Me a Coffee badge and `## Support and sponsorship` tier and `### Supporters` section to `README.md`, and adds offline contract tests in `tests/test_oss_hygiene.py` and `tests/test_examples_and_docs.py`.
Visitors see both funding platforms in GitHub's Sponsor modal and in `README.md`, with accurate `$5` and `$15` tier details and zero hardware access.

## Acceptance record
- **Goal:** Add Buy Me a Coffee (`divydwivedi`) and verified sponsorship tiers (`$5` one-time / `1` coffee, `$5 / month`, and `$15 / month` or `3` coffees) to `.github/FUNDING.yml` and `README.md` with offline regression tests.
- **Done when:**
  - [x] `.github/FUNDING.yml` parses via `yaml.safe_load` to `{"github": ["divydvd"], "buy_me_a_coffee": "divydwivedi"}` so GitHub's Sponsor button modal shows both GitHub Sponsors and Buy Me a Coffee.
  - [x] `README.md` includes the clickable Buy Me a Coffee badge (`[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%245-FFDD00?logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/divydwivedi)`) in the top badge row right after the GitHub Sponsors badge and above `![Verdict terminal demo](docs/assets/demo.gif)`.
  - [x] `README.md` includes a `## Support and sponsorship` section at the bottom with clickable GitHub Sponsors and Buy Me a Coffee badges, the 3 pricing tiers (`$5` one-time / `1` coffee **Buy me a coffee**, `$5 / month` **Community Supporter**, and `$15 / month` or `3` coffees **Featured Backer**), and a `### Supporters` placeholder subsection.
  - [x] Offline regression tests in `tests/test_oss_hygiene.py` and `tests/test_examples_and_docs.py` verify `.github/FUNDING.yml`, top badge order, `## Support and sponsorship` badges/tiers/`### Supporters`, and internal `#` heading anchors.
  - [x] `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` pass at the head commit without touching any connected device or running `adb`.
- **Required evidence:** `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD`; no device test: `AGENTS.md` forbids `--run-device` without explicit owner approval, a personal Android phone (`faf44f04`) is connected over USB without device-test authorization, and `0` lines under `src/` change.
- **Test matrix:** Saved below before implementation under `references/testing.md`.
- **Regression selection:** Explicit inventory gap: `docs/testing/regression-matrix.md` is not yet configured in this repository. Selected core and affected-area checks from `AGENTS.md`: `.venv/bin/pytest -q` (including `tests/test_oss_hygiene.py` and `tests/test_examples_and_docs.py`), `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD`. Updated `test_funding_and_github_templates_are_valid` in `tests/test_oss_hygiene.py` to include `buy_me_a_coffee`.
- **Size estimate:** Task 1: `0` production lines (`tests/test_oss_hygiene.py`, `tests/test_examples_and_docs.py`); Task 2: `0` production lines under `src/` (`1` config line in `.github/FUNDING.yml` + ~20 documentation lines in `README.md`). Total PR production lines under `src/`: `0` (within the `<= 400` production-line limit).
- **Milestone selection:** One focused PR based on `main`.
- **Out of scope:** Changing `src/` runtime modules; changing `[project.urls] Funding` in `pyproject.toml`; running `--run-device`, `adb`, or `uiautomator2` commands.
- **Risky area:** none (`AGENTS.md` lists `None known.`).
- **Stop conditions:**
  - Done: each unwaived "done when" item has evidence at the head commit, the PR is open, the checks pass at the head commit, and the review rounds stopped. Independent review coverage accounts for the final substantive content, or a harmless-edit exemption has a recorded reason. No confirmed Critical or Important finding remains unresolved. All applicable required cases pass (except any required test case explicitly marked waived by a direct typed owner chat message with its raw status and unverified risk recorded) and no unwaived required coverage gaps remain. A case marked not applicable needs a source or requirements reference and a recorded reason; it is not a pass.
  - Blocked: 3 failed fixes, missing access, no device for an unwaived device check, or a product decision. Normally, stop and report with the evidence. For an approved multi-milestone assignment, use `references/milestones.md`: defer the blocked milestone and its actual dependents, then continue only eligible independent work. During confirmed active absence mode, also apply the absence reference. Stop when no eligible work remains. Global safety stops and three failed fixes still require a stop.

### Compact test matrix

| Case | Requirement / risk | Required? | Setup / input | Expected result | Method | Test location | Status | Evidence | Tested identity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `.github/FUNDING.yml` configures both GitHub Sponsors (`divydvd`) and Buy Me a Coffee (`divydwivedi`) using valid GitHub `FUNDING.yml` types | yes | Parse `.github/FUNDING.yml` with `yaml.safe_load` | Mapping equals `{"github": ["divydvd"], "buy_me_a_coffee": "divydwivedi"}` (`buy_me_a_coffee` is a single username slug string, not a list or URL) | unit test | `tests/test_oss_hygiene.py::test_funding_and_github_templates_are_valid` | passed | `.venv/bin/pytest tests/test_oss_hygiene.py -q` (`24 passed`) | branch head commit (macOS, Python 3.12) |
| T2 | Top `README.md` badge row places the clickable Buy Me a Coffee badge right after GitHub Sponsors and above `docs/assets/demo.gif` | yes | Read `README.md` and check badge snippet indices | `[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-%245-FFDD00?logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/divydwivedi)` appears after the GitHub Sponsors badge and before `![Verdict terminal demo](docs/assets/demo.gif)` and `## Install` | unit test | `tests/test_examples_and_docs.py::test_demo_gif_asset_is_valid_and_embedded_below_badges` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`15 passed`) | branch head commit (macOS, Python 3.12) |
| T3 | `README.md` `## Support and sponsorship` section includes clickable GitHub Sponsors and Buy Me a Coffee badges, the 3 verified tiers (`$5` one-time / `1` coffee, `$5 / month`, `$15 / month` or `3` coffees), `### Supporters`, and valid `#` anchors | yes | Parse `## Support and sponsorship` section, table rows, links, and heading slugs in `README.md` | Section is the bottom top-level `##` section, contains clickable `https://github.com/sponsors/divydvd` and `https://buymeacoffee.com/divydwivedi` badges, 3 tier rows (`Buy me a coffee`, `Community Supporter`, `Featured Backer`) with exact prices and coffee counts, `### Supporters` placeholder, zero forbidden internal tokens, and valid `#` anchor targets | unit test | `tests/test_examples_and_docs.py::test_readme_support_and_sponsorship_section_lists_badges_tiers_and_supporters` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`15 passed`) | branch head commit (macOS, Python 3.12) |
| T4 | Full offline verification tier passes at head commit without touching USB hardware | yes | Run repository test, lint, typecheck, and whitespace checks without `--run-device` | `.venv/bin/pytest -q` (with `tests/conftest.py` `adb`/`uiautomator2` guard active), `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` all exit 0 | test/lint/typecheck suite | repository test tier | passed | `883 passed, 1 skipped`, `ruff` clean, `mypy` clean (`43` files), `git diff --check` clean | branch head commit (macOS, Python 3.12) |

- Category assessment:
  - boundaries and invalid input -> `T1` enforces GitHub's `FUNDING.yml` schema where `buy_me_a_coffee` must be a bare string slug rather than a list or full URL; `T3` validates internal `#` fragment links against GitHub heading slugs.
  - permissions and state changes -> `T4` runs strictly offline with `tests/conftest.py` blocking `adb` and `uiautomator2.connect` so the connected USB phone (`faf44f04`) is never touched.
  - existing consumers -> `T2`, `T3`, `T4` preserve all existing `README.md`, `pyproject.toml`, and GitHub workflow/template contracts in `tests/test_examples_and_docs.py` and `tests/test_oss_hygiene.py`.
  - UI, accessibility, and device -> `T2` and `T3` provide clear image alt text (`GitHub Sponsors`, `Buy Me a Coffee`) on all Markdown badges; device checks are excluded because no mobile driver or runtime code changes.
  - concurrency and retries -> excluded: static repository metadata and documentation changes with no concurrent execution.
  - partial failure and recovery -> excluded: declarative `.github/FUNDING.yml` and `README.md` edits with no stateful I/O.
  - migration and compatibility -> excluded: additive funding metadata and documentation with no CLI, YAML schema, or package API changes.
  - performance -> excluded: static Markdown and YAML text only.
- Owner waivers: none.
- Required blockers: none.
- Optional limits: GitHub's live Sponsor button modal rendering on `github.com/divydvd/verdict` updates after merge to `main`; mitigated by `T1` schema validation against GitHub's documented `FUNDING.yml` keys.
- Reassessment: Step-5 `single-reviewer` review at `a25c41d` returned `0` findings. In Round 1 on PR #36 (`#discussion_r4816180789`), `copilot-pull-request-reviewer` noted that substring checks in `T3` (`"$5" in row` and `"3" in row`) could pass on mutated prices or coffee counts such as `$50` or `30` coffees; replaced substring checks in `tests/test_examples_and_docs.py` with exact cell parsing for tier names, complete price cells, and platform links.

## Tasks

1. **Task 1 (RED):** Update `test_funding_and_github_templates_are_valid` in `tests/test_oss_hygiene.py` and add top-badge order + `test_readme_support_and_sponsorship_section_lists_badges_tiers_and_supporters` + `#` anchor validation in `tests/test_examples_and_docs.py`. Run `.venv/bin/pytest tests/test_oss_hygiene.py tests/test_examples_and_docs.py -q` and confirm RED failures.
2. **Task 2 (GREEN):** Update `.github/FUNDING.yml` and `README.md` with `buy_me_a_coffee: divydwivedi`, the top Buy Me a Coffee badge, `## Support and sponsorship` tier table, and `### Supporters` placeholder. Run `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` to confirm GREEN.

## Conclusion

Next, run Task 1 (RED tests) and Task 2 (`.github/FUNDING.yml` and `README.md` updates), then run the independent agent review panel and full offline verification before opening the PR.
No owner decision is needed because the Buy Me a Coffee slug (`divydwivedi`), GitHub Sponsors tiers, badge format, and offline safety rules are confirmed in the request.
The main risk is a malformed `FUNDING.yml` value (such as a URL or array for `buy_me_a_coffee`) or broken Markdown badge/anchor syntax, which `T1`–`T3` catch offline.
