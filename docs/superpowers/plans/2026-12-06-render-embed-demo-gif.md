# Render and Embed Verdict Terminal Demo GIF Plan

## Abstract

`README.md` currently describes `docs/assets/demo.tape` in prose, so visitors cannot see Verdict run before they install it.
This plan renders `docs/assets/demo.gif` offline from `docs/assets/demo.tape` with Charmbracelet `vhs` against `FakeDeviceDriver`, embeds the GIF below the badges in `README.md`, and adds automated asset and placement checks in `tests/test_examples_and_docs.py`.
Visitors see a crisp terminal recording of `verdict --help`, `cat examples/android_smoke.yaml`, and `verdict run` at the top of `README.md` with zero hardware contact.

## Acceptance record
- **Goal:** Render a crisp, offline terminal demo GIF (`docs/assets/demo.gif`) from `docs/assets/demo.tape` without touching any connected phone or `adb`, and embed it right below the badges in `README.md`.
- **Done when:**
  - [x] `docs/assets/demo.gif` is rendered from `docs/assets/demo.tape` using `vhs` (`2.0.0`) and `ffmpeg` via an offline `FakeDeviceDriver` `PATH` shim that blocks `adb` and real device connections, with any temporary `verdict-report` directory removed afterward.
  - [x] `docs/assets/demo.gif` is a valid animated GIF (`GIF89a`, `1000x620`, non-empty, multi-frame, ending with `0x3B`) with readable terminal output for `verdict --help`, `cat examples/android_smoke.yaml`, and `verdict run examples/android_smoke.yaml --output-dir verdict-report`, and zero personal data or internal dogfood tokens.
  - [x] `README.md` embeds `![Verdict terminal demo](docs/assets/demo.gif)` near the top right below the badges and above `## Install`.
  - [x] `tests/test_examples_and_docs.py` verifies `docs/assets/demo.gif` binary validity, dimensions, animation frames, and top-of-README placement.
  - [x] `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` pass at the head commit.
- **Required evidence:** `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, `git --no-pager diff --check origin/main..HEAD`, and visual frame inspection of `docs/assets/demo.gif`; no device test: `AGENTS.md` forbids `--run-device` without explicit owner approval, a personal Android phone is connected over USB and must not be touched, and `0` lines under `src/` change.
- **Test matrix:** Saved below before implementation under `references/testing.md`.
- **Regression selection:** Explicit inventory gap: `docs/testing/regression-matrix.md` is not yet configured in this repository. Selected core and affected-area checks from `AGENTS.md`: `.venv/bin/pytest -q` (including `tests/test_examples_and_docs.py`), `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD`. No existing test references require updates.
- **Size estimate:** Task 1: `0` production lines (`tests/test_examples_and_docs.py`); Task 2: `0` production lines (`docs/assets/demo.gif`, `README.md`, and `docs/assets/demo.tape` if adjusted). Total PR production lines under `src/`: `0` (within the `<= 400` production-line limit).
- **Milestone selection:** One focused PR based on `main`.
- **Out of scope:** Modifying `src/` runtime modules; connecting to physical Android or iOS devices or running `adb`.
- **Risky area:** none (`AGENTS.md` lists `None known.`).
- **Stop conditions:**
  - Done: each unwaived "done when" item has evidence at the head commit, the PR is open, the checks pass at the head commit, and the review rounds stopped. Independent review coverage accounts for the final substantive content, or a harmless-edit exemption has a recorded reason. No confirmed Critical or Important finding remains unresolved. All applicable required cases pass (except any required test case explicitly marked waived by a direct typed owner chat message with its raw status and unverified risk recorded) and no unwaived required coverage gaps remain. A case marked not applicable needs a source or requirements reference and a recorded reason; it is not a pass.
  - Blocked: 3 failed fixes, missing access, no device for an unwaived device check, or a product decision. Normally, stop and report with the evidence. For an approved multi-milestone assignment, use `references/milestones.md`: defer the blocked milestone and its actual dependents, then continue only eligible independent work. During confirmed active absence mode, also apply the absence reference. Stop when no eligible work remains. Global safety stops and three failed fixes still require a stop.

### Compact test matrix

| Case | Requirement / risk | Required? | Setup / input | Expected result | Method | Test location | Status | Evidence | Tested identity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `docs/assets/demo.gif` exists and is a valid non-empty animated `1000x620` GIF | yes | Parse `docs/assets/demo.gif` block structure | Valid `GIF87a`/`GIF89a` header, logical screen size `1000x620`, size `> 10_000` bytes (`124_950` bytes), valid color tables, extensions, image descriptors, non-empty LZW sub-blocks, `316` decoded image frames (`>= 10`), and exact `0x3B` trailer at EOF | unit test | `tests/test_examples_and_docs.py::test_demo_gif_asset_is_valid_and_embedded_below_badges` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`8 passed`) | Round-1 fix commit (macOS, Python 3.12) |
| T2 | `README.md` embeds `![Verdict terminal demo](docs/assets/demo.gif)` right below the badges and before `## Install` | yes | Read `README.md` | `![Verdict terminal demo](docs/assets/demo.gif)` appears after the Sponsors badge and before `## Install`, and all existing README/tape contract checks continue to pass | unit test | `tests/test_examples_and_docs.py::test_demo_gif_asset_is_valid_and_embedded_below_badges` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`8 passed`) | Round-1 fix commit (macOS, Python 3.12) |
| T3 | Offline `vhs` rendering never touches the USB-connected Android phone or `adb`, and rendered frames are crisp and free of personal data | yes | Temporary `PATH` shim outside repo overriding `verdict` with `FakeDeviceDriver` + subprocess `adb` blocker and a fail-closed `adb` stub; extract PNG frames with `ffmpeg` and inspect visually | `vhs docs/assets/demo.tape` exits 0 offline, `adb` is never invoked, extracted frames (`frame_01.png`–`frame_06.png`) show crisp `verdict --help`, `cat examples/android_smoke.yaml`, and `android-settings-smoke: PASSED (1 attempt(s))` with zero personal or internal identifiers, and temporary `verdict-report` is removed | integration + visual check | `vhs docs/assets/demo.tape` + `ffmpeg` frame inspection | passed | `vhs 2.0.0` exit 0 (`docs/assets/demo.gif`, `124_950` bytes), `adb_called` absent, 6 extracted frames verified | `5716712` (`vhs 2.0.0`, `ffmpeg 9.1`) |
| T4 | Full repository verification tier passes at head commit | yes | Clean committed branch state | `.venv/bin/pytest -q`, `.venv/bin/ruff check .`, `.venv/bin/mypy src`, and `git --no-pager diff --check origin/main..HEAD` all exit 0 | test/lint/typecheck suite | repository test tier | passed | `882 passed, 1 skipped`, `ruff` clean, `mypy` clean (`43` files), `git diff --check` clean | Round-1 fix commit (macOS, Python 3.12) |
| T5 | GIF block parser rejects spoofed comment patterns and malformed streams | yes | Single-frame GIF with 10 `\x21\xf9\x04` sequences in a comment extension, plus zero-frame, missing-trailer, trailing-byte, and truncated-sub-block inputs | Single-frame spoofed GIF reports `1` frame; malformed inputs raise `ValueError` | unit test | `tests/test_examples_and_docs.py::test_parse_gif_structure_rejects_spoofed_or_malformed_streams` | passed | `.venv/bin/pytest tests/test_examples_and_docs.py -q` (`8 passed`) | Round-1 fix commit (macOS, Python 3.12) |

- Category assessment:
  - boundaries and invalid input -> `T1` checks binary GIF header, dimensions, frame count, non-trivial byte length, and trailer byte so an empty or truncated file fails.
  - permissions and state changes -> `T3` enforces a fail-closed `adb` stub and `uiautomator2` guard in the temporary `PATH` shim so the connected USB phone cannot be touched.
  - partial failure and recovery -> `T3` removes temporary shim and `verdict-report` directories after rendering so untracked artifacts do not remain.
  - existing consumers -> `T2`, `T4` preserve all existing `README.md` and `docs/assets/demo.tape` tests in `tests/test_examples_and_docs.py`.
  - UI, accessibility, and device -> `T2` includes descriptive alt text (`Verdict terminal demo`); `T3` verifies readable font rendering across start, middle, and final frames.
  - concurrency and retries -> excluded: static documentation asset generation with no concurrent runtime changes.
  - migration and compatibility -> excluded: additive documentation image asset with no CLI or schema changes.
  - performance -> `T1` and `T3` keep GIF dimensions at `1000x620` and compact file size for fast README loading.
- Owner waivers: none.
- Required blockers: none.
- Optional limits: none.
- Reassessment: Step-5 `single-reviewer` review at `5716712` found `F-1` (extra blank line at EOF in `tests/test_examples_and_docs.py` causing `git diff --check` exit 2) and `F-2` (exact GIF size `124_950` bytes and commit identity in `T1`–`T4`), both fixed in `5dea0ac`. In Round 1 on PR #33, `copilot-pull-request-reviewer` noted (`#discussion_r4815453368`) that counting raw `\x21\xf9\x04` byte occurrences could let a comment-spoofed single-frame or malformed GIF pass. Replaced byte-pattern counting with `_parse_gif_structure` plus `T5` negative/boundary tests, and ran focused independent review and Step-6 verification on the updated head commit.

## Tasks

1. **Task 1 (RED):** Add `test_demo_gif_asset_is_valid_and_embedded_below_badges` in `tests/test_examples_and_docs.py` and run `.venv/bin/pytest tests/test_examples_and_docs.py -q` to confirm RED failure (`docs/assets/demo.gif` missing).
2. **Task 2 (GREEN):** Render `docs/assets/demo.gif` from `docs/assets/demo.tape` using `/opt/homebrew/bin/vhs` with a temporary offline `FakeDeviceDriver` `PATH` shim and `adb` blocker, inspect extracted frames for clarity and privacy, delete temporary `verdict-report/` and shim files, embed `![Verdict terminal demo](docs/assets/demo.gif)` below the badges in `README.md`, and verify all tests pass.

## Conclusion

Next, execute Task 1 (RED test) and Task 2 (offline VHS render, frame verification, and README embed), followed by independent agent review and full test-tier verification before opening the PR.
No owner decision is needed because the asset path, offline `FakeDeviceDriver` safety constraint, and README placement are specified in the request.
The main risk is accidental `adb` access or local prompt leakage during `vhs` recording, which the fail-closed `adb` shim, `FakeDeviceDriver` wrapper, and visual frame check prevent.
