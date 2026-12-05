# Open-Source Decoupling and Portable Reports Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

## Abstract

`verdict` still contains internal product names, eager domain imports, absolute `/tmp` report evidence paths, and a hard block on Android emulators. This plan replaces internal product names with generic examples, lazy-loads `verdict.domains.ime` during `verdict run`, copies local report evidence into relative `assets/` paths, and adds `--allow-emulator` to `verdict baseline` and `verdict restore`. After these changes, community users can run `verdict` on generic apps and emulators and share self-contained report folders.

**Goal:** Remove internal product coupling from `verdict`, make generated reports portable via relative `assets/` paths, lazy-load the IME domain plugin (`verdict.domains.ime`), and support `--allow-emulator` in `baseline` and `restore`.

**Architecture:** `execute_run()` loads and idempotently registers `verdict.domains.ime` at runtime instead of top-level CLI import time. `ReportGenerator.generate()` copies existing local evidence files into `<output_dir>/assets/<index>-<name>` and rewrites `EvidenceRef.path` (an evidence file reference) on a copied `ScenarioResult` while leaving synthetic non-existent fixture paths unchanged. `Baseline` (the saved pre-test device snapshot) persists `allow_emulator: bool = False` so both `verdict baseline --allow-emulator` and `verdict restore` honor emulator opt-in.

**Tech Stack:** Python 3.12, Click, Pydantic v2, Jinja2, pytest, ruff, mypy.

**Spec:** Owner-approved Milestone 2 specification from coordinator session `4ad548fc-7948-4a14-a0e8-bb00c9cbb696`.

---

## Acceptance Record

- **Goal:** Prepare Milestone 2 of the `verdict` open-source launch by removing internal product and skill references, lazy-loading `verdict.domains.ime`, bundling local report evidence under relative `assets/` paths, and adding `--allow-emulator` to `baseline` and `restore`.
- **Done when:**
  - `SmarType`, `bha.keys.smartype`, `FlorisImeService`, `smartype-device-test`, and `"from the skill"` do not appear in `src/`, `tests/`, `README.md`, or `docs/` (excluding historical plan notes in `docs/superpowers/plans/`), while `AGENTS.md` keeps the `~/verdict` checkout rule.
  - Broken links to `agentic-testing-platform-architecture.md` in `docs/implementation-plan.md` and `docs/adr/README.md` point to `architecture.md`, and owner-specific prose in `docs/` is generalized.
  - Importing `verdict.agent_interface.cli` in a fresh Python process does not import `verdict.domains.ime`; calling `execute_run()` loads and registers `verdict.domains.ime` before `parse_scenario()`.
  - `ReportGenerator.generate()` copies existing local evidence files into `<output_dir>/assets/` with collision-safe names, rewrites `EvidenceRef.path` to relative `assets/...` paths in `report.html`, `report.md`, and `report.json` without mutating the caller's `ScenarioResult`, and leaves non-existent synthetic paths unchanged.
  - `preflight(..., allow_emulator=False)` blocks `emulator-*` serials by default and allows them when `allow_emulator=True`; `verdict baseline --allow-emulator` and `verdict restore [--allow-emulator]` support Android emulators and persist `allow_emulator` in `baseline.json`.
- **Required evidence:**
  - Unit tests: `.venv/bin/pytest -q` -> all tests pass at `HEAD`.
  - Lint: `.venv/bin/ruff check .` -> clean at `HEAD`.
  - Type check: `.venv/bin/mypy src` -> clean at `HEAD`.
  - Whitespace and diff check: `git --no-pager diff --check origin/main..HEAD` -> clean at `HEAD`.
  - Subprocess lazy-import check: `.venv/bin/python -c "import sys, verdict.agent_interface.cli; assert 'verdict.domains.ime' not in sys.modules"` -> exit 0 at `HEAD`.
  - Flow-doc drift scan: `node /Users/divydwivedi/.copilot/installed-plugins/dev-loop/dev-loop/skills/flow-docs/scripts/scan-flow-drift.mjs --changed-from origin/main --json` -> `unupdatedImpactedDocs` empty at `HEAD`.
  - Independent code review of `origin/main...HEAD` completed with zero unresolved Critical or Important findings.
- **Risky area:** no (`AGENTS.md` lists `None known`).
- **Size estimate:** ~135 changed production lines across 4 tasks (`Task 1`: ~40, `Task 2`: ~30, `Task 3`: ~50, `Task 4`: ~15). Single PR to `main` (well below the 400-line ceiling).
- **Stop conditions:**
  - Stop and report `blocked` after 3 failed fix attempts on the same fault.
  - Never read or modify `/Users/divydwivedi/verdict` (`~/verdict`).
  - Do not run `--run-device` tests without owner approval.

---

## Global Constraints

- Keep production code changes at or below 400 lines (`src/` only; tests and docs do not count).
- Preserve `AGENTS.md` line 23 verbatim: ``- `~/verdict` is the checkout that SmarType agents run. Do not change its branch.``
- Never read or touch `~/verdict`; work only in this isolated worktree.
- Preserve existing synthetic golden report fixtures in `tests/reporting/golden/*` when `EvidenceRef.path` does not exist on disk.
- Keep `Baseline` backward-compatible with existing `baseline.json` files that omit `allow_emulator` (`allow_emulator: bool = False`).
- Write prose, doc updates, commit summaries, and PR text in ASD-STE100 Simplified Technical English.

## Review Focus

1. Test isolation resets `assertion_registry` after `verdict.domains.ime` is already cached in `sys.modules` — `execute_run()` must call an idempotent `verdict.domains.ime.register()` helper so IME actions and assertions stay available on subsequent runs.
2. Two different steps produce local evidence files with the same basename (for example `/tmp/a/hierarchy.xml` and `/tmp/b/hierarchy.xml`), or two refs point to the exact same local file — `ReportGenerator` must give distinct files distinct indexed names (`assets/0-hierarchy.xml`, `assets/1-hierarchy.xml`) while reusing the same asset path for identical resolved source files.
3. Evidence references inside `TimelineEvent.assertion_results[*].evidence_refs` (not only `TimelineEvent.evidence_refs`) point to local files — `ReportGenerator` must bundle and rewrite both locations without mutating the caller's `ScenarioResult`.
4. `EvidenceRef.path` points to a directory (such as `.` or `/tmp`) or a non-existent synthetic path (`/evidence/0-screenshot.png`) — `ReportGenerator` must check `is_file()` so directories and synthetic paths are never copied.
5. An older `baseline.json` recorded without `allow_emulator` is loaded by `load_baseline()`, or a baseline recorded with `verdict baseline --allow-emulator` is restored via `verdict restore` without repeating `--allow-emulator` — `Baseline.allow_emulator` defaults to `False` and `execute_restore()` checks `allow_emulator or baseline.allow_emulator`.

---

## Test Matrix

| ID | Feature / flow | Phase | Requirement / behavior | Layer | Mode | Setup / state | Action | Expected | Automated ref | Required | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M2-01 | CLI lazy IME import | happy | Importing `verdict.agent_interface.cli` does not load `verdict.domains.ime` | integration | subprocess | Fresh Python interpreter | Import `verdict.agent_interface.cli` and inspect `sys.modules` | `'verdict.domains.ime' not in sys.modules` | `tests/agent_interface/test_cli.py::test_importing_cli_does_not_import_ime_domain` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-02 | CLI lazy IME registration | edge / recovery | `execute_run()` loads and idempotently re-registers IME actions and assertions even after registry reset | integration | fake | `FakeDeviceDriver` with keyboard node; cleared IME action and assertion entries | Call `cli.execute_run()` on scenario using `trigger_autocorrect` and `keyboard_visible` | Scenario passes and registers IME handlers without duplicate-registration errors | `tests/agent_interface/test_cli.py::test_execute_run_lazy_loads_ime_domain` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-03 | CLI restore error text | negative / error | Restore failure message omits internal skill names | unit | fake | `FakePhone` that raises `AdbError` on `pm install` | Run `verdict restore ...` via `CliRunner` | Exit code 2; output has `BLOCKED: the restore stopped; finish recovery manually:` and no `skill` or `smartype` text | `tests/agent_interface/test_cli.py::test_restore_command_blocks_when_adb_fails` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-04 | Emulator preflight guard | negative / error | `preflight()` blocks `emulator-*` by default and allows it when `allow_emulator=True` | unit | fake | `FakePhone(devices_list=[("emulator-5554", "device")])` | Call `preflight(adb, None)` and `preflight(adb, None, allow_emulator=True)` | Default raises `BlockedError` matching `emulator`; `allow_emulator=True` returns `None` | `tests/device_state/test_baseline.py::test_preflight_allows_emulator_when_enabled` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-05 | Emulator baseline & restore CLI | happy / state | `--allow-emulator` persists in `baseline.json` and lets `restore` run on `emulator-*` | integration | fake | `FakePhone` on `emulator-5554` | Run `verdict baseline --allow-emulator` then `verdict restore` | Both exit 0; `baseline.json` stores `"allow_emulator": true`; legacy JSON without field defaults to `False` | `tests/agent_interface/test_cli.py::test_cli_baseline_and_restore_allow_emulator` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-06 | Portable report assets | happy / edge | Existing local evidence files stage and publish atomically to `<output_dir>/assets/`, roll back on mid-staging/publish failure, unlock read-only dirs, and prune only known stale report extensions without initializing unrequested renderers | unit | real-fs | Temp files in external dir, reused output dir, read-only (`0o555`) dirs/files, symlinks/hardlinks, symlinked `assets/` dir, stale colliding subdir, multi-dot/unrelated `report.*`, mid-copy/mid-publish faults, and assertion-level ref | Call `ReportGenerator(out_dir).generate(result)` | Files staged and published to `out_dir/assets/`; failed render/copy/publish preserves prior bundle without `.verdict-stage-*` leaks; unrelated `report.txt`/`report.png` preserved; stale `report.<ext>` pruned; HTML/MD/JSON use `assets/...`; caller `result` is not mutated | `tests/reporting/test_generator.py::test_generate_copies_existing_evidence_to_assets`, `test_generate_reused_output_dir_prunes_stale_assets_and_handles_readonly_and_symlinks`, `test_generate_preserves_existing_assets_and_hardlinks_outside_cwd`, `test_generate_resolves_external_file_symlink_in_output_assets_outside_cwd`, `test_generate_resolves_refs_before_replacing_symlinked_assets_dir`, `test_generate_caches_initial_resolutions_preventing_copy_shadowing`, `test_generate_removes_stale_unrequested_report_files_when_reusing_output_dir`, `test_generate_preserves_existing_bundle_when_renderer_raises`, `test_generate_replaces_stale_directory_matching_candidate_asset_name`, `test_generate_cleanup_does_not_initialize_unrequested_renderers`, `test_generate_preserves_unrelated_report_files_and_prunes_multidot_extensions`, `test_generate_cleans_readonly_dirs_and_rolls_back_mid_staging_or_publish_errors` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-07 | Synthetic report paths | regression | Non-existent synthetic evidence paths stay unchanged and golden files match | unit | fixture | `fixed_result` with `/evidence/0-screenshot.png` | Call `ReportGenerator(tmp_path).generate(fixed_result)` | Golden HTML, MD, and JSON tests pass unchanged; `assets/` is not created | `tests/reporting/test_generator.py::test_generate_keeps_missing_synthetic_paths_unchanged`, `tests/reporting/test_renderers.py` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |
| M2-08 | OSS decoupling & doc links | regression | Public source, tests, README, and docs contain generic examples and valid `architecture.md` links | static + unit | suite | Full repository checkout | Run `pytest`, `ruff`, `mypy`, and hygiene checks | Zero internal identifiers outside `AGENTS.md` rule and plan file; all relative Markdown links resolve | `tests/test_decoupling_hygiene.py` | required | passed | `.venv/bin/pytest -q` (844 passed, 1 skipped) |

---

### Task 1: Lazy-Load `verdict.domains.ime` and Remove Internal Skill Strings

**Files:**
- Modify: `src/verdict/domains/ime/__init__.py`
- Modify: `src/verdict/domains/ime/actions.py`
- Modify: `src/verdict/domains/ime/assertions.py`
- Modify: `src/verdict/agent_interface/cli.py`
- Modify: `src/verdict/device_state/baseline.py`
- Modify: `src/verdict/device_state/restore.py`
- Test: `tests/agent_interface/test_cli.py`

**Interfaces:**
- Consumes: `register_action`, `_REQUIRED_FIELDS` (`verdict.scenario_engine.schema`); `register_action_handler`, `_ACTIONS` (`verdict.scenario_engine.runner`); `assertion_registry` (`verdict.assertions.base`).
- Produces: `verdict.domains.ime.register() -> None`, `verdict.domains.ime.actions.register_ime_actions() -> None`, `verdict.domains.ime.assertions.register_ime_assertions() -> None`.

- [ ] **Step 1: Write failing tests for lazy CLI import, idempotent IME registration, and generic restore error message**

Add to `tests/agent_interface/test_cli.py`:
```python
def test_importing_cli_does_not_import_ime_domain():
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, verdict.agent_interface.cli; "
            "assert 'verdict.domains.ime' not in sys.modules",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_execute_run_lazy_loads_ime_domain(tmp_path):
    assertion_registry._factories.pop("keyboard_visible", None)
    spec = {
        "name": "ime-lazy-load",
        "steps": [
            {"action": "trigger_autocorrect"},
            {"action": "assert", "assertion": "keyboard_visible"},
        ],
    }
    scenario_path = tmp_path / "ime.yaml"
    scenario_path.write_text(yaml.safe_dump(spec))
    driver = FakeDeviceDriver()
    driver.set_hierarchy(UiNode(resource_id="keyboard_root", visible=True))

    result = cli.execute_run(
        scenario_path,
        {},
        tmp_path / "out",
        ("json",),
        device=None,
        driver_factory=lambda serial: driver,
    )

    assert result.passed is True
```
Also update `test_restore_command_exits_2_when_restore_stops` in `tests/agent_interface/test_cli.py` to assert `"from the skill" not in result.output`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/agent_interface/test_cli.py -k "does_not_import_ime_domain or lazy_loads_ime_domain or exits_2_when_restore_stops" -v`
Expected: FAIL (`verdict.domains.ime` is present in `sys.modules` on CLI import, `keyboard_visible` missing after pop, and `"from the skill"` present in output).

- [ ] **Step 3: Implement idempotent IME domain registration, lazy import in `execute_run()`, and clean internal skill text**

1. In `src/verdict/domains/ime/actions.py`, wrap registrations in `register_ime_actions() -> None` (checking `_REQUIRED_FIELDS` and `_ACTIONS` before registering) and call `register_ime_actions()` at module import time.
2. In `src/verdict/domains/ime/assertions.py`, wrap registrations in `register_ime_assertions() -> None` (checking `set(assertion_registry.list())` before registering) and call `register_ime_assertions()` at module import time.
3. In `src/verdict/domains/ime/__init__.py`, define `register() -> None` that calls `actions.register_ime_actions()` and `assertions.register_ime_assertions()`.
4. In `src/verdict/agent_interface/cli.py`, remove top-level `import verdict.domains.ime`; inside `execute_run()`, call `importlib.import_module("verdict.domains.ime").register()` before `parse_scenario(scenario_path, variables)`. Replace `"the restore stopped; finish it by hand from the skill: {exc}"` with `"the restore stopped; finish recovery manually: {exc}"`.
5. In `src/verdict/device_state/baseline.py` and `src/verdict/device_state/restore.py`, remove `SmarType's smartype-device-test skill` and `with one owner decision` from module docstrings.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/agent_interface/test_cli.py tests/domains/ime -q`
Expected: PASS

- [ ] **Step 5: Commit Task 1**

```bash
git add src/verdict/domains/ime/__init__.py src/verdict/domains/ime/actions.py src/verdict/domains/ime/assertions.py src/verdict/agent_interface/cli.py src/verdict/device_state/baseline.py src/verdict/device_state/restore.py tests/agent_interface/test_cli.py
git commit -m "refactor(cli): lazy-load IME domain and remove internal skill references"
```

---

### Task 2: Add `--allow-emulator` to `baseline` and `restore`

**Files:**
- Modify: `src/verdict/device_state/baseline.py`
- Modify: `src/verdict/agent_interface/cli.py`
- Test: `tests/device_state/test_baseline.py`
- Test: `tests/agent_interface/test_cli.py`

**Interfaces:**
- Consumes: `Adb`, `BlockedError` (`verdict.device_state.baseline`).
- Produces:
  - `Baseline.allow_emulator: bool = False`
  - `preflight(adb: Adb, serial: str | None, check_lock: bool = True, allow_emulator: bool = False) -> None`
  - `take_baseline(adb: Adb, package: str, prefix: str, folder: Path, allow_emulator: bool = False) -> Baseline`
  - `execute_baseline(..., allow_emulator: bool = False) -> tuple[Baseline, Path]`
  - `execute_restore(..., allow_emulator: bool = False) -> RestoreReport`
  - CLI `--allow-emulator` flag on `verdict baseline` and `verdict restore`.

- [ ] **Step 1: Write failing unit and CLI tests for `--allow-emulator`**

Add to `tests/device_state/test_baseline.py`:
```python
def test_preflight_allows_emulator_when_enabled():
    phone = FakePhone(devices_list=[("emulator-5554", "device")])
    preflight(phone.adb(), None, allow_emulator=True)


def test_take_baseline_persists_allow_emulator_and_defaults_false(outside_folder):
    phone = FakePhone(devices_list=[("emulator-5554", "device")])
    baseline = take_baseline(phone.adb(), TARGET, PLAY, outside_folder, allow_emulator=True)
    assert baseline.allow_emulator is True
    saved = json.loads((outside_folder / "baseline.json").read_text())
    assert saved["allow_emulator"] is True
    del saved["allow_emulator"]
    legacy = Baseline.model_validate(saved)
    assert legacy.allow_emulator is False
```
Add `test_cli_baseline_and_restore_allow_emulator` in `tests/agent_interface/test_cli.py` exercising:
1. `verdict baseline <pkg> --dir <dir>` on `emulator-5554` -> exits 2 (`BLOCKED`).
2. `verdict baseline <pkg> --dir <dir> --allow-emulator` on `emulator-5554` -> exits 0 and persists `allow_emulator: true`.
3. `verdict restore <pkg> --dir <dir> --result PASS` on `emulator-5554` (without repeating `--allow-emulator`) -> exits 0 because `baseline.allow_emulator` is `True`.
4. `verdict restore <pkg> --dir <dir2> --result PASS --allow-emulator` when `baseline.allow_emulator` is `False` -> exits 0 because CLI `--allow-emulator` overrides it.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/device_state/test_baseline.py tests/agent_interface/test_cli.py -k "allow_emulator" -v`
Expected: FAIL (`TypeError: preflight() got an unexpected keyword argument 'allow_emulator'`).

- [ ] **Step 3: Implement `allow_emulator` in `baseline.py` and `cli.py`**

1. Add `allow_emulator: bool = False` to `Baseline` in `src/verdict/device_state/baseline.py`.
2. Update `preflight(adb: Adb, serial: str | None, check_lock: bool = True, allow_emulator: bool = False) -> None`: raise `BlockedError("the connected device is an emulator; pass --allow-emulator or use a physical phone")` when `found_serial.startswith("emulator-") and not allow_emulator`.
3. Update `take_baseline(..., allow_emulator: bool = False) -> Baseline` to store `allow_emulator=allow_emulator` on `Baseline`.
4. Add `allow_emulator: bool = False` to `execute_baseline` and `execute_restore` (passing `allow_emulator=allow_emulator or baseline.allow_emulator` in `execute_restore`), and wire `@click.option("--allow-emulator", is_flag=True, ...)` on `baseline` and `restore_command` in `src/verdict/agent_interface/cli.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/device_state tests/agent_interface/test_cli.py -q`
Expected: PASS

- [ ] **Step 5: Commit Task 2**

```bash
git add src/verdict/device_state/baseline.py src/verdict/agent_interface/cli.py tests/device_state/test_baseline.py tests/agent_interface/test_cli.py
git commit -m "feat(device-state): add --allow-emulator to baseline and restore"
```

---

### Task 3: Copy Local Evidence into Relative `assets/` Paths in `ReportGenerator`

**Files:**
- Modify: `src/verdict/reporting/generator.py`
- Modify: `src/verdict/reporting/templates/report.html.j2`
- Modify: `src/verdict/reporting/renderers/markdown.py`
- Test: `tests/reporting/test_generator.py`

**Interfaces:**
- Consumes: `ScenarioResult` (`verdict.scenario_engine.runner`), `EvidenceRef`, `AssertionResult`, `TimelineEvent`, `Timeline` (`verdict.core.models`).
- Produces: `ReportGenerator.generate(result: ScenarioResult, formats: tuple[str, ...] = DEFAULT_FORMATS) -> dict[str, Path]` writing copied files under `<output_dir>/assets/<index>-<filename>` and relative `Path("assets/...")` entries in all rendered reports.

- [ ] **Step 1: Write failing tests for portable `assets/` copying, collision safety, assertion-level refs, immutability, and synthetic path preservation**

Add to `tests/reporting/test_generator.py`:
- `test_generate_copies_existing_evidence_to_assets`: creates real files in `tmp_path / "raw_a"` (`shot.png`, `hierarchy.xml`, `clip.mp4`) and `tmp_path / "raw_b"` (`hierarchy.xml`), attaches them to `event.evidence_refs` (including a duplicate ref to `shot.png` and a directory path `tmp_path / "raw_a"`) and `event.assertion_results[0].evidence_refs`, generates all 3 formats into `tmp_path / "report_out"`, and asserts:
  - `(out_dir / "assets" / "0-shot.png").read_bytes() == b"png-bytes"`
  - `(out_dir / "assets" / "1-hierarchy.xml").read_text() == "<a/>"`
  - `(out_dir / "assets" / "2-clip.mp4").read_bytes() == b"mp4-bytes"`
  - `(out_dir / "assets" / "3-hierarchy.xml").read_text() == "<b/>"`
  - `report.html` contains `<img src="assets/0-shot.png"`, `<video src="assets/2-clip.mp4" controls>`, `<a href="assets/1-hierarchy.xml">assets/1-hierarchy.xml</a>`, `<a href="assets/3-hierarchy.xml">assets/3-hierarchy.xml</a>`, and does not contain `str(tmp_path / "raw_a")` or `str(tmp_path / "raw_b")` for file refs.
  - `report.md` and `report.json` use `assets/0-shot.png`, `assets/1-hierarchy.xml`, `assets/2-clip.mp4`, `assets/3-hierarchy.xml` (including inside `assertion_results[0]["evidence_refs"]`).
  - Caller's original `result.timeline.events[0].evidence_refs[0].path` still equals `tmp_path / "raw_a" / "shot.png"`.
- `test_generate_keeps_missing_synthetic_paths_unchanged`: runs `ReportGenerator(tmp_path).generate(fixed_result)` and asserts `not (tmp_path / "assets").exists()` and `"/evidence/0-screenshot.png"` is in `report.html`, `report.md`, and `report.json`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/reporting/test_generator.py -v`
Expected: FAIL (`(out_dir / "assets" / "0-shot.png")` does not exist; `report.html` still contains absolute temp paths).

- [ ] **Step 3: Implement `_bundle_evidence()` in `ReportGenerator` and POSIX path formatting in templates**

1. In `src/verdict/reporting/generator.py`, add `_bundle_evidence(self, result: ScenarioResult) -> ScenarioResult`:
   - Walk `result.timeline.events` in order; for each event, rewrite `event.evidence_refs` and `assertion_result.evidence_refs` via a shared `rewrite_ref(ref: EvidenceRef) -> EvidenceRef` closure.
   - If `not ref.path.is_file()`, return `ref` unchanged.
   - Resolve `src = ref.path.resolve()`; if `src` was already copied in this `generate()` call, reuse its `Path("assets") / dest_name`.
   - Otherwise pick collision-safe `dest_name = f"{index}-{ref.path.name}"`, create `self.output_dir / "assets"`, copy with `shutil.copy2(src, dest)` when `dest.resolve() != src`, and return `ref.model_copy(update={"path": Path("assets") / dest_name})`.
   - Return a copied `ScenarioResult` via `model_copy(update=...)` without mutating `result`.
   - In `generate()`, return `{}` early after creating `self.output_dir` if `not formats`; otherwise bundle once and pass the bundled `ScenarioResult` to every renderer.
2. In `src/verdict/reporting/templates/report.html.j2` and `src/verdict/reporting/renderers/markdown.py`, format `ref.path.as_posix()` so relative paths always use forward slashes.

- [ ] **Step 4: Run reporting tests to verify they pass**

Run: `.venv/bin/pytest tests/reporting -q`
Expected: PASS (including golden renderer tests).

- [ ] **Step 5: Commit Task 3**

```bash
git add src/verdict/reporting/generator.py src/verdict/reporting/templates/report.html.j2 src/verdict/reporting/renderers/markdown.py tests/reporting/test_generator.py
git commit -m "feat(reporting): bundle local evidence into relative assets paths"
```

---

### Task 4: Generalize Product Identifiers, Comments, Fixtures, Docs, and Broken Links

**Files:**
- Modify: `src/verdict/domains/ime/selectors.py`
- Modify: `src/verdict/domains/ime/actions.py`
- Modify: `src/verdict/domains/ime/assertions.py`
- Modify: `src/verdict/device_driver/android.py`
- Modify: `src/verdict/device_driver/ios_keyboard.py`
- Modify: `src/verdict/scenario_engine/runner.py`
- Modify: `tests/agent_interface/test_cli.py`
- Modify: `tests/agent_interface/test_cli_ios.py`
- Modify: `tests/assertions/test_generic.py`
- Modify: `tests/device_driver/fixtures/xcuitest_source.xml`
- Modify: `tests/device_driver/test_android_hierarchy.py`
- Modify: `tests/device_driver/test_android_select_keyboard.py`
- Modify: `tests/device_driver/test_android_tap_settle.py`
- Modify: `tests/device_driver/test_driver_contract.py`
- Modify: `tests/device_driver/test_fake.py`
- Modify: `tests/device_driver/test_ios_appium.py`
- Modify: `tests/device_driver/test_ios_keyboard.py`
- Modify: `tests/device_state/fake_adb.py`
- Modify: `tests/device_state/test_baseline.py`
- Modify: `tests/device_state/test_restore.py`
- Modify: `tests/scenario_engine/test_parser.py`
- Modify: `tests/scenario_engine/test_runner.py`
- Modify: `tests/scenario_engine/test_select_keyboard.py`
- Modify: `README.md`
- Modify: `docs/ime-selector-contract.md`
- Modify: `docs/implementation-plan.md`
- Modify: `docs/architecture.md`
- Modify: `docs/adr/README.md`
- Modify: `docs/adr/0001-standalone-repository.md`
- Modify: `docs/adr/0004-llm-verification-supplemental.md`
- Modify: `docs/adr/0006-planning-is-external.md`
- Modify: `docs/adr/0009-ios-driver-appium-xcuitest.md`
- Modify: `docs/adr/0010-keyboard-selection-capability.md`
- Modify: `docs/flows/field-text-verification.md`
- Modify: `docs/flows/INDEX.md`

**Interfaces:**
- Consumes: Existing public APIs; no runtime signatures change in this task.
- Produces: Generic example identifiers (`com.example.app`, `com.example.keyboard`, `com.example.keyboard/.ExampleImeService`, `com.example.keyboard.debug/com.example.keyboard.ExampleImeService`, `Example Keyboard`, `ExampleApp.app`), fixed `architecture.md` links, updated `README.md` documenting `--allow-emulator` and portable `assets/`, and verified flow docs.

- [ ] **Step 1: Verify current identifier count before replacement**

Run: `python3 -c 'import pathlib, re; pat = re.compile(r"SmarType|smartype|FlorisImeService|agentic-testing-platform-architecture"); hits = [str(p) for base in ("src", "tests", "docs", "README.md") for p in ([pathlib.Path(base)] if pathlib.Path(base).is_file() else pathlib.Path(base).rglob("*")) if p.is_file() and "__pycache__" not in p.parts and "superpowers" not in p.parts and pat.search(p.read_text(errors="ignore"))]; print(len(hits)); assert len(hits) > 0'`
Expected: Prints a positive count of files still containing internal references or broken links.

- [ ] **Step 2: Replace internal identifiers in `src/`, `tests/`, `README.md`, and `docs/`, and update flow doc metadata**

1. In `src/`: generalize docstrings and comments in `selectors.py`, `actions.py`, `assertions.py`, `android.py`, `ios_keyboard.py`, and `runner.py` (`com.example.keyboard.debug/com.example.keyboard.ExampleImeService`, `"Example Keyboard, English"`, generic Android IME/Compose comments without `SmarType` or `CLAUDE.md`).
2. In `tests/`: replace `bha.keys.smartype.debug` -> `com.example.keyboard.debug`, `bha.keys.smartype` -> `com.example.keyboard` (or `com.example.app` for generic app launch/install tests), `FlorisImeService` -> `ExampleImeService`, `SmarType.app` -> `ExampleApp.app`, and `"SmarType"` -> `"Example Keyboard"` (or `"ExampleApp"` in `xcuitest_source.xml` and `test_ios_appium.py`).
3. In `README.md` and `docs/`:
   - Replace `SmarType`, `bha.keys.smartype`, `FlorisImeService`, and `smartype-test` with generic `com.example.app` / `com.example.keyboard` / `Example Keyboard` / `verdict` examples.
   - Document `--allow-emulator` in `README.md` ("Device-test baseline") and mention `assets/` portability under `verdict run`.
   - Fix `[architecture.md](agentic-testing-platform-architecture.md)` -> `[architecture.md](architecture.md)` in `docs/implementation-plan.md` and `../agentic-testing-platform-architecture.md` -> `../architecture.md` in `docs/adr/README.md`.
   - Generalize owner-specific phrasing (`The owner asked...` / `The owner wants...`) in `docs/implementation-plan.md` and `docs/adr/0009-ios-driver-appium-xcuitest.md`.
   - Update `docs/flows/field-text-verification.md` (fix repo-root-relative paths in `Key files` / `Tests` and set `Last verified: 2026-12-05`) and `docs/flows/INDEX.md` (`Last verified`: `2026-12-05`) since `runner.py`, `assertions.py`, and `test_generic.py` are touched.
   - Keep `AGENTS.md` line 23 unchanged.

- [ ] **Step 3: Verify zero remaining internal references or broken links, and run full checks**

Run:
1. `python3 -c 'import pathlib, re; pat = re.compile(r"SmarType|smartype|FlorisImeService|agentic-testing-platform-architecture|from the skill"); hits = [str(p) for base in ("src", "tests", "docs", "README.md") for p in ([pathlib.Path(base)] if pathlib.Path(base).is_file() else pathlib.Path(base).rglob("*")) if p.is_file() and "__pycache__" not in p.parts and "superpowers" not in p.parts and pat.search(p.read_text(errors="ignore"))]; assert hits == [], hits'`
2. `.venv/bin/pytest -q && .venv/bin/ruff check . && .venv/bin/mypy src`
Expected: Zero hits and all three checks pass.

- [ ] **Step 4: Commit Task 4**

```bash
git add src tests README.md docs
git commit -m "docs,test: replace internal product references and fix architecture links"
```

---

## Conclusion

Next, I will execute Tasks 1 through 4 inline with `executing-plans` and `test-driven-development`, run the flow-drift check and independent subagent code review against `origin/main`, and open the pull request to `main`. No new owner decision is required because the Milestone 2 design is approved and no risky areas are touched. The main risk is breaking golden report snapshots or registry isolation during lazy IME loading, which Tasks 1 and 3 test directly.
