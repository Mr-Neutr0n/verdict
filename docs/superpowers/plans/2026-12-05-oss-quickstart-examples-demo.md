# OSS Quickstart README, Runnable Examples, and Demo Tape Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

## Abstract

New open-source contributors and users currently see an internal README that lacks runnable example scenarios, PyPI install steps, and a clear roadmap table.
This plan adds runnable Android and iOS smoke scenarios (`examples/android_smoke.yaml`, `examples/ios_smoke.yaml`), rewrites `README.md` as a 2-minute community quickstart, and adds a Charmbracelet VHS script (`docs/assets/demo.tape`) with automated pytest verification in `tests/test_examples_and_docs.py`.
Users can understand, install, and run Verdict in two minutes without internal dogfood references.

**Goal:** Deliver runnable Android and iOS smoke examples, a 2-minute community quickstart `README.md`, a VHS demo script `docs/assets/demo.tape`, and deterministic pytest checks in `tests/test_examples_and_docs.py`.

**Architecture:** All additions sit above the existing `verdict` CLI, `ScenarioSpec` parser, `FakeDeviceDriver`, and `assertion_registry` without changing `src/` runtime behavior. `tests/test_examples_and_docs.py` executes the shipped YAML scenarios through `verdict.agent_interface.cli.execute_run` on `FakeDeviceDriver` and validates README snippets, CLI flags, links, and VHS directives against the live Click command tree and repository files.

**Tech Stack:** Python 3.11+, PyYAML, Pydantic v2, Click, pytest, Charmbracelet VHS tape format, Mermaid diagrams.

**Spec:** Owner-approved Milestone 3 design from parent session `4ad548fc-7948-4a14-a0e8-bb00c9cbb696` (OSS community launch preparation).

## Acceptance record
- **Goal:** Give community users runnable Android and iOS smoke examples, an honest 2-minute quickstart `README.md` without internal dogfood names, and a reproducible `docs/assets/demo.tape` recording script.
- **Done when:**
  - [x] `examples/android_smoke.yaml` (`platforms: [android]`, `com.android.settings`) and `examples/ios_smoke.yaml` (`platforms: [ios]`, `com.apple.Preferences`) parse cleanly via `parse_scenario` and execute to `PASSED` on `FakeDeviceDriver` (and `SKIPPED` on the opposite platform).
  - [x] `README.md` provides a 1-line hook, badges (`ci.yml`, PyPI `verdict-mobile`, Python `3.11+`, MIT license, GitHub Sponsors `divydvd`), `uvx --from verdict-mobile verdict --help` and `pip install verdict-mobile` / `pip install "verdict-mobile[ios]"` install instructions, a `verdict-mobile` vs `verdict` / `import verdict` naming note, a 2-minute quickstart running both smoke examples, concise `baseline`/`restore` and `## iOS device tests` (`doctor ios`) sections, a Mermaid architecture diagram, an honest Shipped vs Roadmap table (marking Phase 2 LLM assertions / performance / regression planner and Phase 3 MCP server as `Roadmap`), an IME custom-keyboard section using generic `com.example.keyboard/.ExampleImeService` and `Example Keyboard`, Contributing/Security/Sponsors links, and zero internal dogfood product, package, or IME identifiers.
  - [x] `docs/assets/demo.tape` contains valid Charmbracelet VHS directives demonstrating `verdict --help`, inspecting `examples/android_smoke.yaml`, and running `verdict run examples/android_smoke.yaml`.
  - [x] `tests/test_examples_and_docs.py` verifies example parsing and `FakeDeviceDriver` execution, README code/CLI/section contracts and zero internal references, and VHS tape syntax and referenced paths/commands.
  - [x] `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` pass at the head commit.
- **Required evidence:** `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD`; no device test: `AGENTS.md` runs tests against `FakeDeviceDriver` without a phone unless the owner approves `--run-device`, and this milestone changes only examples, documentation, and unit tests (`0` `src/` lines).
- **Test matrix:** Saved below before implementation under `references/testing.md`.
- **Regression selection:** Explicit inventory gap: `docs/testing/regression-matrix.md` is not yet configured in this repository (establishing a repo-wide inventory is outside Milestone 3 scope). Selected core and affected-area checks from `AGENTS.md`: `.venv/bin/pytest -q` (covering `tests/scenario_engine/`, `tests/assertions/`, `tests/agent_interface/`, `tests/domains/ime/`, and new `tests/test_examples_and_docs.py`), `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD`. No existing test references require updates.
- **Size estimate:** Task 1: `0` production lines (`examples/*.yaml` + tests); Task 2: `0` production lines (`README.md` + tests); Task 3: `0` production lines (`docs/assets/demo.tape` + tests). Total PR production lines under `src/`: `0` (well within the `<= 400` production-line limit).
- **Milestone selection:** Milestone 3 (`M3`) of the 3-milestone OSS launch assignment; independent PR against `main` with zero file overlap with Milestone 1 (governance, PyPI metadata, CI workflows) or Milestone 2 (`src/`/`docs/` internal reference cleanup and portable HTML reports).
- **Out of scope:** Implementing Phase 2 LLM assertions, performance collectors, or regression planner; implementing Phase 3 MCP server; editing `src/` modules; running live `--run-device` scenarios on physical phones; executing `gh repo edit` directly (provided as an exact launch checklist command in the final report).
- **Risky area:** none (`AGENTS.md` lists `None known.`).
- **Stop conditions:**
  - Done: each unwaived "done when" item has evidence at the head commit, the PR is open, the checks pass at the head commit, and the review rounds stopped. Independent review coverage accounts for the final substantive content, or a harmless-edit exemption has a recorded reason. No confirmed Critical or Important finding remains unresolved. All applicable required cases pass (except any required test case explicitly marked waived by a direct typed owner chat message with its raw status and unverified risk recorded) and no unwaived required coverage gaps remain. A case marked not applicable needs a source or requirements reference and a recorded reason; it is not a pass.
  - Blocked: 3 failed fixes, missing access, no device for an unwaived device check, or a product decision. Normally, stop and report with the evidence. For an approved multi-milestone assignment, use `references/milestones.md`: defer the blocked milestone and its actual dependents, then continue only eligible independent work. During confirmed active absence mode, also apply the absence reference. Stop when no eligible work remains. Global safety stops and three failed fixes still require a stop.

### Milestone record

| Milestone ID | Observable result | Acceptance checks / evidence | Dependencies / evidence | Branch / base / reason | Remaining behavior / compatibility limits | Status | Tested / reviewed identity | PR / next action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M3 | Runnable `examples/android_smoke.yaml` and `examples/ios_smoke.yaml`, rewritten 2-minute quickstart `README.md`, `docs/assets/demo.tape`, and `tests/test_examples_and_docs.py` | T1–T6 + `pytest -q`, `ruff check .`, `mypy src`, `git diff --check` | None: touches only `examples/`, `README.md`, `docs/assets/demo.tape`, `tests/test_examples_and_docs.py`, and this plan file; uses existing `ScenarioSpec`, `cli.main`, and `FakeDeviceDriver` on `origin/main` | `divydvd-oss-quickstart-examples-demo` -> `main`; independent of M1 (`pyproject.toml`, `.github/`, governance docs) and M2 (`src/`, `docs/` decoupling) | PyPI `verdict-mobile` install commands resolve after M1 merges and v0.1.0 is published; `CONTRIBUTING.md`, `SECURITY.md`, and `LICENSE` links resolve on `main` once M1 merges | reviewed, ready to publish | `9de7a1b` | Open PR against `main` |

- Overall assignment: incomplete; Milestone 1 (governance, PyPI metadata, CI workflows) and Milestone 2 (internal name decoupling and portable reports) run in parallel sessions, and the owner executes the `gh repo edit` launch checklist after review and merge.

### Compact test matrix

| Case | Requirement / risk | Required? | Setup / input | Expected result | Method | Test location | Status | Evidence | Tested identity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `examples/android_smoke.yaml` and `examples/ios_smoke.yaml` parse and execute cleanly on `FakeDeviceDriver` | yes | `FakeDeviceDriver` configured with platform root node (`android.widget.FrameLayout` / `XCUIElementTypeWindow`), executed via `cli.execute_run` | `result.passed is True`, expected system Settings package launched, screenshot captured, JSON/MD/HTML reports written | unit/integration test | `tests/test_examples_and_docs.py::test_smoke_examples_parse_and_execute_on_fake_driver` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`2 passed` parametrized cases) | `9de7a1b` |
| T2 | Smoke scenarios enforce platform targeting and fail when expected UI hierarchy is absent | yes | Cross-platform `cli.execute_run` (`android_smoke` on `ios`, `ios_smoke` on `android`) and empty-hierarchy `FakeDeviceDriver` on both Android and iOS | Cross-platform run returns `SKIPPED` (`result.skipped is True`); empty hierarchy returns `FAILED` (`result.passed is False`) with failure evidence captured inside `tmp_path` | unit test | `tests/test_examples_and_docs.py::test_smoke_examples_skip_wrong_platform_and_fail_on_missing_ui` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`1 passed`) | `9de7a1b` |
| T3 | `README.md` contains required quickstart sections, honest Shipped vs Roadmap statuses, preserved `## iOS device tests` anchor, valid links, and zero internal dogfood strings | yes | Read `README.md`, `examples/*.yaml`, and `docs/assets/demo.tape`; check headings, Shipped/Roadmap table rows, local `docs/`/`examples/` links, and hex-decoded forbidden internal product/package/IME tokens | All required sections/links exist, Phase 2 & Phase 3 items are marked `Roadmap`, `## iOS device tests` exists for `AGENTS.md`, and zero forbidden tokens appear | unit test | `tests/test_examples_and_docs.py::test_readme_has_quickstart_sections_honest_roadmap_and_valid_links` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`1 passed`) | `9de7a1b` |
| T4 | `README.md` YAML snippets and `verdict` CLI invocations match live schema and Click options | yes | Extract fenced `yaml` and `bash` blocks from `README.md`; validate YAML blocks with `ScenarioSpec` / `StepSpec` and validate `verdict ...` commands against `cli.main` options (rejecting nonexistent flags like `--version`) | Every YAML snippet validates cleanly and every `verdict` subcommand/option exists on `cli.main` | unit test | `tests/test_examples_and_docs.py::test_readme_yaml_and_cli_examples_match_live_interfaces` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`1 passed`) | `9de7a1b` |
| T5 | `docs/assets/demo.tape` uses valid Charmbracelet VHS directives, references existing files, and invokes valid `verdict` CLI commands | yes | Parse non-comment lines in `docs/assets/demo.tape`; check VHS grammar (`Output`, `Require`, `Set`, `Type`, `Enter`, `Sleep`), referenced repo paths, `verdict` CLI args, and zero internal tokens | All lines are valid VHS commands, `examples/android_smoke.yaml` exists, `verdict --help` and `verdict run ...` parse against `cli.main`, and zero forbidden tokens appear | unit test | `tests/test_examples_and_docs.py::test_demo_tape_uses_valid_vhs_directives_and_cli_commands` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`1 passed`) | `9de7a1b` |
| T6 | Full repository verification tier (`pytest`, `ruff`, `mypy`, `git diff --check`) passes without regressions | yes | Clean committed branch state | `pytest -q` passes, `ruff check .` exits 0, `mypy src` exits 0, `git diff --check` exits 0 | test/lint/typecheck suite | `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, `git diff --check` | passed | `829 passed, 1 skipped`, `ruff` clean, `mypy` clean (`43` files), `git diff --check` clean | `9de7a1b` |
| T7 | Live physical Android/iOS device execution of `examples/android_smoke.yaml` and `examples/ios_smoke.yaml` | optional (`AGENTS.md` forbids `--run-device` without explicit owner approval; `0` driver changes) | Physical Android phone + USB-connected iPhone with WDA signing | Both built-in Settings smoke scenarios pass on hardware | manual/device run | `verdict run examples/android_smoke.yaml` / `verdict run examples/ios_smoke.yaml --platform ios` | not run | none | none |

- Category assessment:
  - boundaries and invalid input -> `T2`, `T4`, `T5` (wrong platform, missing UI hierarchy, invalid CLI flags/YAML fields, malformed VHS lines).
  - existing consumers -> `T3`, `T4`, `T6` (`AGENTS.md` reference to `## iOS device tests`, `cli.execute_run`, `parse_scenario`, `StepSpec`, `FakeDeviceDriver`).
  - UI, accessibility, and device -> `T1`, `T2` use locale-independent class selectors (`android.widget.FrameLayout`, `XCUIElementTypeWindow`); live hardware run is optional (`T7`) under `AGENTS.md` `--run-device` policy.
  - permissions and state changes -> excluded: Milestone 3 adds read-only docs, static smoke YAML files, a VHS script, and unit tests with no permission or device-state code changes.
  - concurrency and retries -> excluded: no concurrent code or retry logic changes.
  - partial failure and recovery -> covered at scenario level by `evidence.on_failure` validation in `T1`/`T2`; no recovery code modified.
  - migration and compatibility -> `T3` preserves `## iOS device tests` referenced by `AGENTS.md` and documents `verdict-mobile` (PyPI) vs `verdict` (CLI / Python import).
  - performance -> excluded: no runtime code path changed; `latency_under` assertions in smoke YAML exercise existing measurement.
- Owner waivers: none.
- Required blockers: none.
- Optional limits: `T7` live hardware smoke execution is not run because `AGENTS.md` prohibits `--run-device` without explicit owner approval; remaining risk is low because both smoke scenarios use built-in OS Settings identifiers (`com.android.settings`, `com.apple.Preferences`) and root container class names (`android.widget.FrameLayout`, `XCUIElementTypeWindow`).
- Reassessment: after Step-5 `panel` review at `4d41162` (original `T1`–`T6` pass identity `b2550a3`), commit `9de7a1b` extended `T2` to exercise `examples/ios_smoke.yaml` on an empty hierarchy inside `tmp_path` and updated `T3` to decode forbidden internal tokens from hex and verify Android driver / `baseline` notes (`0` findings in focused `single` review). Round-1 GitHub Copilot PR review fixes (`aaa14f5`) added a `git clone` checkout check in `T3` and rejected `--app` on `examples/ios_smoke.yaml` in `T4`. After PRs `#27` and `#29` merged into `origin/main` (`e0f7489`), merge commit `9060d4a` and follow-up review fix documented `[--allow-emulator]`, `uvx` quickstart usage, Simulator-ready `doctor ios`/`run` commands plus `ios-capabilities.json` setup, and accurate `verdict baseline` `BLOCKED` rollback behavior in `README.md` (checked by `T3` and `T4`).

## Global Constraints

- Write at least 80% of prose in `README.md`, comments, plan notes, and PR text in ASD-STE100 Simplified Technical English (short sentences, active voice, imperative instructions, clear articles).
- Include zero occurrences (case-insensitive) of internal dogfood product, package, or IME identifiers across `README.md`, `examples/*.yaml`, and `docs/assets/demo.tape`; use `com.example.app`, `com.example.keyboard/.ExampleImeService`, and `Example Keyboard`.
- Do not reference nonexistent CLI options such as `verdict --version`; use `verdict --help`.
- Preserve the `## iOS device tests` section heading in `README.md` because `AGENTS.md` points directly to `"iOS device tests"`.
- Never touch or switch branches in `~/verdict`, and never pass `--run-device`.

## Review Focus

1. Running `examples/android_smoke.yaml` on `--platform ios` (or `examples/ios_smoke.yaml` on `--platform android`) must return `SKIPPED` cleanly rather than launching the wrong OS package (`T2`).
2. Smoke scenarios must use locale-independent structural selectors (`android.widget.FrameLayout`, `XCUIElementTypeWindow`) so non-English devices pass while an empty hierarchy still fails deterministically (`T1`, `T2`).
3. CLI commands in `README.md` and `docs/assets/demo.tape` must match real `verdict.agent_interface.cli.main` subcommands and options so users never hit `No such option` (`T4`, `T5`).
4. Public docs, examples, and the VHS tape must contain zero internal dogfood product, package, or IME identifiers (`T3`, `T5`).
5. The Shipped vs Roadmap table must mark Phase 2 (LLM assertions, performance engine, regression planner) and Phase 3 (MCP server) as `Roadmap`, not `Shipped` (`T3`).

---

### Task 1: Add Android and iOS Runnable Smoke Examples

**Files:**
- Create: `examples/android_smoke.yaml`
- Create: `examples/ios_smoke.yaml`
- Create: `tests/test_examples_and_docs.py`

**Interfaces:**
- Consumes: `verdict.scenario_engine.parser.parse_scenario`, `verdict.agent_interface.cli.execute_run`, `verdict.device_driver.fake.FakeDeviceDriver`, `verdict.core.models.{Platform, UiNode}`
- Produces: `examples/android_smoke.yaml`, `examples/ios_smoke.yaml`, and `REPO_ROOT` + smoke tests in `tests/test_examples_and_docs.py`

- [x] **Step 1: Write the failing smoke-example tests in `tests/test_examples_and_docs.py`**

Create `tests/test_examples_and_docs.py` with:
- `test_smoke_examples_parse_and_execute_on_fake_driver(tmp_path: Path) -> None`: parametrised over `("examples/android_smoke.yaml", Platform.ANDROID, "com.android.settings", "android.widget.FrameLayout")` and `("examples/ios_smoke.yaml", Platform.IOS, "com.apple.Preferences", "XCUIElementTypeWindow")`. Asserts `parse_scenario` returns `platforms == [platform]`, `cli.execute_run` with a `FakeDeviceDriver` seeded with `UiNode(class_name=root_class)` returns `result.passed is True`, `driver.current_package == expected_package`, `len(driver.screenshots_taken) == 1`, and `report.json`, `report.md`, and `report.html` exist in `output_dir`.
- `test_smoke_examples_skip_wrong_platform_and_fail_on_missing_ui(tmp_path: Path) -> None`: asserts `cli.execute_run` on the opposite platform returns `result.skipped is True` and `result.passed is False` without invoking `driver_factory`, and running on the matching platform with an empty `FakeDeviceDriver` (`root=None`) returns `result.passed is False` and `result.skipped is False`.

- [x] **Step 2: Run pytest to verify the new tests fail (RED)**

Run: `.venv/bin/pytest tests/test_examples_and_docs.py -q`
Expected: FAIL (`FileNotFoundError` for `examples/android_smoke.yaml` and `examples/ios_smoke.yaml`)

- [x] **Step 3: Create `examples/android_smoke.yaml` and `examples/ios_smoke.yaml`**

- `examples/android_smoke.yaml`: `name: android-settings-smoke`, `platforms: [android]`, `tags: [smoke, android]`, `evidence: {on_failure: [screenshot, hierarchy, logcat]}`, steps: `launch` (`com.android.settings`), `wait_for` (`{class_name: android.widget.FrameLayout}`, `timeout_ms: 5000`), `assert` `latency_under` (`{ms: 10000}`), `assert` `screenshot_captured`, `assert` `app_did_not_crash` (`{package: com.android.settings}`).
- `examples/ios_smoke.yaml`: `name: ios-settings-smoke`, `platforms: [ios]`, `tags: [smoke, ios]`, `evidence: {on_failure: [screenshot, hierarchy]}`, steps: `launch` (`com.apple.Preferences`), `wait_for` (`{class_name: XCUIElementTypeWindow}`, `timeout_ms: 10000`), `assert` `latency_under` (`{ms: 15000}`), `assert` `screenshot_captured`.

- [x] **Step 4: Run pytest and ruff to verify Task 1 passes (GREEN)**

Run: `.venv/bin/pytest tests/test_examples_and_docs.py -q && .venv/bin/ruff check tests/test_examples_and_docs.py`
Expected: PASS (`3 passed`) and `All checks passed!`

- [x] **Step 5: Commit Task 1**

```bash
git add examples/android_smoke.yaml examples/ios_smoke.yaml tests/test_examples_and_docs.py docs/superpowers/plans/2026-12-05-oss-quickstart-examples-demo.md
git commit -m "feat(examples): add runnable Android and iOS smoke scenarios"
```

---

### Task 2: Rewrite `README.md` for a 2-Minute Community Quickstart

**Files:**
- Modify: `README.md`
- Modify: `tests/test_examples_and_docs.py`

**Interfaces:**
- Consumes: `examples/android_smoke.yaml`, `examples/ios_smoke.yaml`, `verdict.agent_interface.cli.main`, `verdict.scenario_engine.schema.{ScenarioSpec, StepSpec}`, `verdict.domains.ime`
- Produces: Community-ready `README.md` and `test_readme_has_quickstart_sections_honest_roadmap_and_valid_links` + `test_readme_yaml_and_cli_examples_match_live_interfaces` in `tests/test_examples_and_docs.py`

- [x] **Step 1: Write failing README contract and snippet validation tests in `tests/test_examples_and_docs.py`**

Add two tests to `tests/test_examples_and_docs.py`:
- `test_readme_has_quickstart_sections_honest_roadmap_and_valid_links() -> None`:
  - Checks zero case-insensitive matches of internal dogfood product, package, or IME tokens in `README.md` and `examples/*.yaml`.
  - Checks badges (`actions/workflows/ci.yml`, `pypi/v/verdict-mobile`, `3.11`, `MIT`, `sponsors/divydvd`).
  - Checks install commands (`uvx --from verdict-mobile verdict --help`, `pip install verdict-mobile`, `pip install "verdict-mobile[ios]"`), naming clarification (`verdict-mobile`, `verdict`, `import verdict`), quickstart references to `examples/android_smoke.yaml` and `examples/ios_smoke.yaml`, ````mermaid` block, `## iOS device tests` heading, IME section (`select_keyboard`, `com.example.keyboard/.ExampleImeService`, `Example Keyboard`), and governance/sponsor links (`CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `https://github.com/sponsors/divydvd`).
  - Parses Markdown table rows under `## Shipped vs Roadmap` and verifies Phase 1 / Android / iOS / baseline-restore / IME / reports rows are marked `Shipped` while LLM assertions, performance / regression planner, and MCP server rows are marked `Roadmap`.
  - Extracts relative file/directory links in `README.md` (excluding Milestone 1's `CONTRIBUTING.md`, `SECURITY.md`, and `LICENSE` when absent before M1 merges, while verifying them if present) and asserts every linked path in `docs/` and `examples/` exists in the repository.
- `test_readme_yaml_and_cli_examples_match_live_interfaces() -> None`:
  - Extracts every ` ```yaml ` code block in `README.md`, parses with `yaml.safe_load`, and validates mappings with `ScenarioSpec.model_validate` and lists with `[StepSpec.model_validate(item) for item in data]` (with `verdict.domains.ime` imported).
  - Extracts every `verdict ...` command line from ` ```bash ` code blocks in `README.md` (normalizing `uvx --from verdict-mobile verdict ...` to `verdict ...`, stripping inline comments/line continuations), and verifies subcommands and `--flag` names exist on the corresponding `click.Command` in `cli.main` (catching nonexistent options like `--version`).

- [x] **Step 2: Run pytest to verify the new README tests fail against the old `README.md` (RED)**

Run: `.venv/bin/pytest tests/test_examples_and_docs.py -q`
Expected: FAIL (forbidden internal token present in old `README.md` and missing quickstart/badges/mermaid/roadmap sections)

- [x] **Step 3: Rewrite `README.md` in ASD-STE100 style**

Update `README.md` with:
1. Title, sharp 1-line hook, and 5 badges (CI `ci.yml`, PyPI `verdict-mobile`, Python `3.11+`, License `MIT`, GitHub Sponsors `divydvd`).
2. `## Install` — zero-setup `uvx --from verdict-mobile verdict --help`, `pip install verdict-mobile`, optional iOS extra `pip install "verdict-mobile[ios]"`, and clear note that the PyPI distribution is `verdict-mobile`, the CLI command is `verdict`, and the Python module is `import verdict`.
3. `## 2-minute quickstart` — run `examples/android_smoke.yaml` on Android and `examples/ios_smoke.yaml` on iOS, inspect `verdict-report/report.{json,md,html}`, and view a minimal custom scenario YAML example (`com.example.app`). Mention `docs/assets/demo.tape` for terminal recording.
4. `## Architecture` — Mermaid flowchart (`Scenario YAML -> Parser & Runner -> DeviceDriver (Android uiautomator2 / iOS Appium / FakeDeviceDriver) -> Evidence & Assertions -> JSON / Markdown / HTML Reports`) + links to `docs/architecture.md`, `docs/implementation-plan.md`, and `docs/adr/`.
5. `## Shipped vs Roadmap` — honest Markdown table marking Phase 1 Scenario Engine, Android `uiautomator2` driver, iOS Appium XCUITest driver + `verdict doctor ios`, Android `verdict baseline` / `verdict restore`, IME domain plugin (`verdict.domains.ime`), and JSON/Markdown/HTML reporting as **Shipped**, and Phase 2 LLM assertions, Phase 2 performance engine & deterministic regression planner, and Phase 3 MCP server as **Roadmap**.
6. `## Custom keyboard (IME) testing` — `select_keyboard` and `domains/ime` actions/assertions (`type_keys`, `trigger_autocorrect`, `select_suggestion`, `swipe_type`, `keyboard_visible`, `text_inserted`, `autocorrect_applied`) with `com.example.keyboard/.ExampleImeService`, `Example Keyboard`, and link to `docs/ime-selector-contract.md`.
7. `## Android baseline and restore` — concise `verdict baseline com.example.app.debug --packages-prefix com.example.app --dir "$EVIDENCE"` and `verdict restore com.example.app.debug --dir "$EVIDENCE" --result PASS` usage and exit codes.
8. `## iOS device tests` — preserves the exact heading referenced by `AGENTS.md`, documenting `verdict doctor ios`, `verdict run ... --platform ios`, `--device`, `--appium-url`, `--app`, `--capability`, `--capabilities-file`, and exit codes `0`/`1`/`2`/`3` using `com.example.app=/path/to/Example.app`.
9. `## Development, contributing, and support` — local `.venv` setup and `pytest`/`ruff`/`mypy` commands, `--run-device` safety note, links to `CONTRIBUTING.md`, `SECURITY.md`, and `LICENSE`, and GitHub Sponsors link (`https://github.com/sponsors/divydvd`).

- [x] **Step 4: Run pytest and ruff to verify Task 2 passes (GREEN)**

Run: `.venv/bin/pytest tests/test_examples_and_docs.py -q && .venv/bin/ruff check tests/test_examples_and_docs.py`
Expected: PASS (`5 passed`) and `All checks passed!`

- [x] **Step 5: Commit Task 2**

```bash
git add README.md tests/test_examples_and_docs.py
git commit -m "docs(readme): rewrite README as a 2-minute community quickstart"
```

---

### Task 3: Add Charmbracelet VHS Demo Script (`docs/assets/demo.tape`)

**Files:**
- Create: `docs/assets/demo.tape`
- Modify: `tests/test_examples_and_docs.py`

**Interfaces:**
- Consumes: `examples/android_smoke.yaml`, `verdict.agent_interface.cli.main`
- Produces: `docs/assets/demo.tape` and `test_demo_tape_uses_valid_vhs_directives_and_cli_commands` in `tests/test_examples_and_docs.py`

- [x] **Step 1: Write the failing VHS tape test in `tests/test_examples_and_docs.py`**

Add `test_demo_tape_uses_valid_vhs_directives_and_cli_commands() -> None`:
- Reads `docs/assets/demo.tape` and asserts zero case-insensitive matches of internal dogfood product, package, or IME tokens.
- Validates every non-empty, non-comment line matches a supported VHS directive (`Output <path>`, `Require <bin>`, `Set <Setting> <Value>`, `Type "<cmd>"`, `Enter`, `Sleep <duration>ms|s`).
- Asserts `Output docs/assets/demo.gif` and `Require verdict` are present.
- Extracts every `Type "..."` command: verifies `verdict --help`, `cat examples/android_smoke.yaml` (and checks that `examples/android_smoke.yaml` exists), and `verdict run examples/android_smoke.yaml ...` are present, and validates every `verdict` invocation's subcommand and options against `cli.main`.

- [x] **Step 2: Run pytest to verify the VHS tape test fails (RED)**

Run: `.venv/bin/pytest tests/test_examples_and_docs.py -q`
Expected: FAIL (`FileNotFoundError` for `docs/assets/demo.tape`)

- [x] **Step 3: Create `docs/assets/demo.tape`**

Write `docs/assets/demo.tape` with `Output docs/assets/demo.gif`, `Require verdict`, terminal `Set` geometry/font/speed directives, and `Type` + `Enter` + `Sleep` steps showing `verdict --help`, `cat examples/android_smoke.yaml`, and `verdict run examples/android_smoke.yaml --output-dir verdict-report`.

- [x] **Step 4: Run full project test tier (GREEN)**

Run: `.venv/bin/pytest -q && .venv/bin/ruff check . && .venv/bin/mypy src && git --no-pager diff --check origin/main..HEAD`
Expected: all tests pass (`829 passed, 1 skipped`), `ruff` clean, `mypy` clean, `git diff --check` clean.

- [x] **Step 5: Commit Task 3**

```bash
git add docs/assets/demo.tape tests/test_examples_and_docs.py
git commit -m "docs(demo): add Charmbracelet VHS demo tape script"
```

## Conclusion

This plan keeps Milestone 3 to zero `src/` production lines and zero file conflicts with Milestones 1 and 2 while testing every example scenario, README snippet, CLI flag, and VHS command against live Verdict interfaces.
Next step: execute Tasks 1–3 inline with TDD (`executing-plans`), update the test matrix with head-commit evidence, and run the independent `dev-loop` Step-5 review before pushing and opening the PR against `main`.
No owner decision is needed before implementation because the design is already approved and no risky areas are touched; the main risk is stale CLI flags or internal names in documentation, which `T3`–`T5` catch automatically.
