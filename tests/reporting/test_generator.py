import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from verdict.core.models import AssertionResult, EvidenceRef, Timeline, TimelineEvent
from verdict.reporting.base import report_renderer_registry
from verdict.reporting.generator import ReportGenerator
from verdict.scenario_engine.runner import ScenarioResult


def test_generate_writes_one_file_per_format(tmp_path, fixed_result: ScenarioResult):
    generator = ReportGenerator(tmp_path)

    paths = generator.generate(fixed_result)

    assert set(paths) == {"json", "markdown", "html"}
    assert paths["json"] == tmp_path / "report.json"
    assert paths["markdown"] == tmp_path / "report.md"
    assert paths["html"] == tmp_path / "report.html"
    for path in paths.values():
        assert path.exists()


def test_generate_json_output_is_valid_json(tmp_path, fixed_result: ScenarioResult):
    generator = ReportGenerator(tmp_path)

    paths = generator.generate(fixed_result, formats=("json",))

    data = json.loads(paths["json"].read_text())
    assert data["passed"] is False
    assert data["timeline"]["scenario_name"] == "typo_correction"


def test_generate_respects_requested_formats_subset(tmp_path, fixed_result: ScenarioResult):
    generator = ReportGenerator(tmp_path)

    paths = generator.generate(fixed_result, formats=("markdown",))

    assert set(paths) == {"markdown"}
    assert not (tmp_path / "report.json").exists()


def test_generate_copies_existing_evidence_to_assets(tmp_path):
    raw_a = tmp_path / "raw_a"
    raw_b = tmp_path / "raw_b"
    raw_a.mkdir()
    raw_b.mkdir()

    shot = raw_a / "shot.png"
    shot.write_bytes(b"png-bytes")
    hierarchy_a = raw_a / "hierarchy.xml"
    hierarchy_a.write_text("<a/>")
    clip = raw_a / "clip.mp4"
    clip.write_bytes(b"mp4-bytes")
    hierarchy_b = raw_b / "hierarchy.xml"
    hierarchy_b.write_text("<b/>")
    assert_log = raw_b / "assertion.log"
    assert_log.write_text("log-line")

    result = ScenarioResult(
        passed=False,
        attempts=1,
        timeline=Timeline(
            run_id="run-portable",
            scenario_name="portable_assets",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[
                        EvidenceRef(kind="screenshot", path=shot),
                        EvidenceRef(kind="hierarchy", path=hierarchy_a),
                        EvidenceRef(kind="recording", path=clip),
                        EvidenceRef(kind="screenshot", path=shot),
                        EvidenceRef(kind="directory_note", path=raw_a),
                    ],
                ),
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, 0, 0, 1, tzinfo=UTC),
                    step_id="1:assert",
                    action="assert",
                    passed=False,
                    error="mismatch",
                    assertion_results=[
                        AssertionResult(
                            passed=False,
                            message="mismatch",
                            evidence_refs=[EvidenceRef(kind="log", path=assert_log)],
                        )
                    ],
                    evidence_refs=[EvidenceRef(kind="hierarchy", path=hierarchy_b)],
                ),
            ],
        ),
    )

    out_dir = tmp_path / "report_out"
    paths = ReportGenerator(out_dir).generate(result)

    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"png-bytes"
    assert (out_dir / "assets" / "1-hierarchy.xml").read_text() == "<a/>"
    assert (out_dir / "assets" / "2-clip.mp4").read_bytes() == b"mp4-bytes"
    assert (out_dir / "assets" / "3-hierarchy.xml").read_text() == "<b/>"
    assert (out_dir / "assets" / "4-assertion.log").read_text() == "log-line"
    assert sorted(p.name for p in (out_dir / "assets").iterdir()) == [
        "0-shot.png",
        "1-hierarchy.xml",
        "2-clip.mp4",
        "3-hierarchy.xml",
        "4-assertion.log",
    ]

    html = paths["html"].read_text()
    assert '<img src="assets/0-shot.png" alt="screenshot for 0:tap">' in html
    assert '<video src="assets/2-clip.mp4" controls></video>' in html
    assert '<a href="assets/1-hierarchy.xml">assets/1-hierarchy.xml</a>' in html
    assert '<a href="assets/3-hierarchy.xml">assets/3-hierarchy.xml</a>' in html
    assert '<a href="assets/4-assertion.log">assets/4-assertion.log</a>' in html
    assert str(shot) not in html
    assert str(raw_b) not in html

    md = paths["markdown"].read_text()
    assert "screenshot: `assets/0-shot.png`" in md
    assert "hierarchy: `assets/1-hierarchy.xml`" in md
    assert "recording: `assets/2-clip.mp4`" in md
    assert "hierarchy: `assets/3-hierarchy.xml`" in md
    assert "log: `assets/4-assertion.log`" in md
    assert str(shot) not in md

    data = json.loads(paths["json"].read_text())
    ev0_paths = [ref["path"] for ref in data["timeline"]["events"][0]["evidence_refs"]]
    assert ev0_paths == [
        "assets/0-shot.png",
        "assets/1-hierarchy.xml",
        "assets/2-clip.mp4",
        "assets/0-shot.png",
        raw_a.as_posix(),
    ]
    ev1 = data["timeline"]["events"][1]
    assert [ref["path"] for ref in ev1["evidence_refs"]] == ["assets/3-hierarchy.xml"]
    assert [ref["path"] for ref in ev1["assertion_results"][0]["evidence_refs"]] == [
        "assets/4-assertion.log"
    ]

    # Caller's ScenarioResult remains untouched.
    assert result.timeline.events[0].evidence_refs[0].path == shot
    assert result.timeline.events[1].assertion_results[0].evidence_refs[0].path == assert_log


def test_generate_keeps_missing_synthetic_paths_unchanged(tmp_path, fixed_result: ScenarioResult):
    paths = ReportGenerator(tmp_path).generate(fixed_result)

    assert not (tmp_path / "assets").exists()
    assert "/evidence/0-screenshot.png" in paths["html"].read_text()
    assert "/evidence/0-screenshot.png" in paths["markdown"].read_text()
    assert "/evidence/0-screenshot.png" in paths["json"].read_text()


def test_generate_reused_output_dir_prunes_stale_assets_and_handles_readonly_and_symlinks(tmp_path):
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    readonly_shot = src_dir / "next.png"
    readonly_shot.write_bytes(b"run1-bytes")
    os.chmod(readonly_shot, 0o444)
    stale_log = src_dir / "old.log"
    stale_log.write_text("old-log")

    def _make_result(refs: list[EvidenceRef], *, skipped: bool = False) -> ScenarioResult:
        events = (
            []
            if skipped
            else [
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=refs,
                )
            ]
        )
        return ScenarioResult(
            passed=not skipped,
            skipped=skipped,
            skip_reason="no device" if skipped else None,
            attempts=0 if skipped else 1,
            timeline=Timeline(run_id="r", scenario_name="s", events=events),
        )

    out_dir = tmp_path / "reused_report"
    try:
        ReportGenerator(out_dir).generate(
            _make_result(
                [
                    EvidenceRef(kind="screenshot", path=readonly_shot),
                    EvidenceRef(kind="log", path=stale_log),
                ]
            )
        )
        assert sorted(p.name for p in (out_dir / "assets").iterdir()) == [
            "0-next.png",
            "1-old.log",
        ]

        # Unknown format raises KeyError before mutating existing assets.
        fresh_log = src_dir / "fresh.log"
        fresh_log.write_text("fresh")
        with pytest.raises(KeyError):
            ReportGenerator(out_dir).generate(
                _make_result([EvidenceRef(kind="log", path=fresh_log)]),
                formats=("unknown_format",),
            )
        assert sorted(p.name for p in (out_dir / "assets").iterdir()) == [
            "0-next.png",
            "1-old.log",
        ]

        # Replace 0-next.png with a symlink to an external canary; next run must unlink, not overwrite canary.
        canary = tmp_path / "canary.png"
        canary.write_bytes(b"do-not-touch")
        (out_dir / "assets" / "0-next.png").unlink()
        (out_dir / "assets" / "0-next.png").symlink_to(canary)

        run2_shot = tmp_path / "src2" / "next.png"
        run2_shot.parent.mkdir()
        run2_shot.write_bytes(b"run2-bytes")

        ReportGenerator(out_dir).generate(
            _make_result([EvidenceRef(kind="screenshot", path=run2_shot)])
        )
        assert canary.read_bytes() == b"do-not-touch"
        assert not (out_dir / "assets" / "0-next.png").is_symlink()
        assert (out_dir / "assets" / "0-next.png").read_bytes() == b"run2-bytes"
        assert sorted(p.name for p in (out_dir / "assets").iterdir()) == ["0-next.png"]

        # Subsequent zero-evidence / SKIPPED run removes stale assets directory cleanly.
        ReportGenerator(out_dir).generate(_make_result([], skipped=True))
        assert not (out_dir / "assets").exists()
    finally:
        os.chmod(readonly_shot, 0o644)


def test_generate_preserves_existing_assets_and_hardlinks_outside_cwd(tmp_path):
    ext1 = tmp_path / "ext1" / "shot.png"
    ext1.parent.mkdir()
    ext1.write_bytes(b"first-shot")

    out_dir = tmp_path / "nested" / "report_out"
    assert out_dir.resolve() != Path.cwd().resolve()

    first = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r1",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=ext1)],
                )
            ],
        ),
    )
    ReportGenerator(out_dir).generate(first)
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"first-shot"

    ext2 = tmp_path / "ext2" / "shot.png"
    ext2.parent.mkdir()
    ext2.write_bytes(b"second-shot")

    hardlink_src = tmp_path / "ext2" / "linked.log"
    hardlink_src.write_text("hardlinked")
    os.link(hardlink_src, out_dir / "assets" / "2-linked.log")

    # External ext2 comes BEFORE existing relative assets/0-shot.png; must NOT overwrite 0-shot.png!
    second = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r2",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[
                        EvidenceRef(kind="screenshot", path=ext2),
                        EvidenceRef(kind="screenshot", path=Path("assets/0-shot.png")),
                        EvidenceRef(kind="log", path=hardlink_src),
                    ],
                )
            ],
        ),
    )
    paths = ReportGenerator(out_dir).generate(second)
    data = json.loads(paths["json"].read_text())
    refs = [r["path"] for r in data["timeline"]["events"][0]["evidence_refs"]]
    assert refs == ["assets/1-shot.png", "assets/0-shot.png", "assets/2-linked.log"]
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"first-shot"
    assert (out_dir / "assets" / "1-shot.png").read_bytes() == b"second-shot"
    assert (out_dir / "assets" / "2-linked.log").read_text() == "hardlinked"
    assert sorted(p.name for p in (out_dir / "assets").iterdir()) == [
        "0-shot.png",
        "1-shot.png",
        "2-linked.log",
    ]


def test_generate_resolves_external_file_symlink_in_output_assets_outside_cwd(tmp_path):
    ext_shot = tmp_path / "external" / "shot.png"
    ext_shot.parent.mkdir()
    ext_shot.write_bytes(b"external-bytes")

    out_dir = tmp_path / "nested" / "report_out"
    (out_dir / "assets").mkdir(parents=True)
    (out_dir / "assets" / "shot.png").symlink_to(ext_shot)

    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-sym-file",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=Path("assets/shot.png"))],
                )
            ],
        ),
    )

    paths = ReportGenerator(out_dir).generate(result, formats=("json",))
    data = json.loads(paths["json"].read_text())
    assert data["timeline"]["events"][0]["evidence_refs"][0]["path"] == "assets/0-shot.png"
    assert not (out_dir / "assets" / "shot.png").exists()
    assert not (out_dir / "assets" / "0-shot.png").is_symlink()
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"external-bytes"
    assert ext_shot.read_bytes() == b"external-bytes"


def test_generate_resolves_refs_before_replacing_symlinked_assets_dir(tmp_path):
    ext_assets = tmp_path / "external_assets"
    ext_assets.mkdir()
    ext_shot = ext_assets / "shot.png"
    ext_shot.write_bytes(b"from-symlinked-dir")

    out_dir = tmp_path / "nested" / "report_out"
    out_dir.mkdir(parents=True)
    (out_dir / "assets").symlink_to(ext_assets)

    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-sym-dir",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=Path("assets/shot.png"))],
                )
            ],
        ),
    )

    paths = ReportGenerator(out_dir).generate(result, formats=("json",))
    data = json.loads(paths["json"].read_text())
    assert data["timeline"]["events"][0]["evidence_refs"][0]["path"] == "assets/0-shot.png"
    assert not (out_dir / "assets").is_symlink()
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"from-symlinked-dir"
    assert ext_shot.read_bytes() == b"from-symlinked-dir"


def test_generate_caches_initial_resolutions_preventing_copy_shadowing(tmp_path, monkeypatch):
    cwd_dir = tmp_path / "cwd"
    (cwd_dir / "assets").mkdir(parents=True)
    (cwd_dir / "assets" / "0-shot.png").write_bytes(b"cwd-bytes")
    monkeypatch.chdir(cwd_dir)

    ext_shot = tmp_path / "ext" / "shot.png"
    ext_shot.parent.mkdir()
    ext_shot.write_bytes(b"ext-bytes")

    out_dir = tmp_path / "report_out"
    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-shadow",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[
                        EvidenceRef(kind="screenshot", path=ext_shot),
                        EvidenceRef(kind="screenshot", path=Path("assets/0-shot.png")),
                    ],
                )
            ],
        ),
    )

    paths = ReportGenerator(out_dir).generate(result, formats=("json",))
    data = json.loads(paths["json"].read_text())
    refs = [r["path"] for r in data["timeline"]["events"][0]["evidence_refs"]]
    assert refs == ["assets/0-shot.png", "assets/1-0-shot.png"]
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"ext-bytes"
    assert (out_dir / "assets" / "1-0-shot.png").read_bytes() == b"cwd-bytes"


def test_generate_removes_stale_unrequested_report_files_when_reusing_output_dir(tmp_path):
    shot1 = tmp_path / "src1" / "a.png"
    shot1.parent.mkdir()
    shot1.write_bytes(b"shot-1")
    shot2 = tmp_path / "src2" / "b.png"
    shot2.parent.mkdir()
    shot2.write_bytes(b"shot-2")

    def _res(run_id: str, shot: Path) -> ScenarioResult:
        return ScenarioResult(
            passed=True,
            attempts=1,
            timeline=Timeline(
                run_id=run_id,
                scenario_name="s",
                events=[
                    TimelineEvent(
                        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                        step_id="0:tap",
                        action="tap",
                        passed=True,
                        evidence_refs=[EvidenceRef(kind="screenshot", path=shot)],
                    )
                ],
            ),
        )

    out_dir = tmp_path / "reused"
    ReportGenerator(out_dir).generate(_res("r1", shot1))
    assert (out_dir / "report.html").exists()
    assert (out_dir / "report.md").exists()
    assert (out_dir / "report.json").exists()

    ReportGenerator(out_dir).generate(_res("r2", shot2), formats=("json",))
    assert (out_dir / "report.json").exists()
    assert not (out_dir / "report.html").exists()
    assert not (out_dir / "report.md").exists()
    assert sorted(p.name for p in (out_dir / "assets").iterdir()) == ["0-b.png"]


def test_generate_preserves_existing_bundle_when_renderer_raises(tmp_path):
    shot1 = tmp_path / "src1" / "first.png"
    shot1.parent.mkdir()
    shot1.write_bytes(b"first-bytes")
    shot2 = tmp_path / "src2" / "second.png"
    shot2.parent.mkdir()
    shot2.write_bytes(b"second-bytes")

    def _res(run_id: str, shot: Path) -> ScenarioResult:
        return ScenarioResult(
            passed=True,
            attempts=1,
            timeline=Timeline(
                run_id=run_id,
                scenario_name="s",
                events=[
                    TimelineEvent(
                        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                        step_id="0:tap",
                        action="tap",
                        passed=True,
                        evidence_refs=[EvidenceRef(kind="screenshot", path=shot)],
                    )
                ],
            ),
        )

    class _FailingRenderer:
        name = "failing_test"
        extension = "fail"

        def render(self, result: ScenarioResult) -> str:
            raise RuntimeError("render failed")

    out_dir = tmp_path / "atomic_out"
    ReportGenerator(out_dir).generate(_res("r1", shot1))
    orig_json = (out_dir / "report.json").read_text()
    orig_html = (out_dir / "report.html").read_text()

    report_renderer_registry.register("failing_test", _FailingRenderer)
    try:
        with pytest.raises(RuntimeError, match="render failed"):
            ReportGenerator(out_dir).generate(
                _res("r2", shot2),
                formats=("json", "failing_test"),
            )
    finally:
        report_renderer_registry._factories.pop("failing_test", None)

    assert (out_dir / "assets" / "0-first.png").read_bytes() == b"first-bytes"
    assert not (out_dir / "assets" / "0-second.png").exists()
    assert (out_dir / "report.json").read_text() == orig_json
    assert (out_dir / "report.html").read_text() == orig_html
    assert [p.name for p in out_dir.iterdir() if p.name.startswith(".verdict-stage-")] == []


def test_generate_replaces_stale_directory_matching_candidate_asset_name(tmp_path):
    shot = tmp_path / "src" / "shot.png"
    shot.parent.mkdir()
    shot.write_bytes(b"fresh-png")

    out_dir = tmp_path / "dir_collision_out"
    stale_subdir = out_dir / "assets" / "0-shot.png"
    stale_subdir.mkdir(parents=True)
    (stale_subdir / "nested.txt").write_text("stale")

    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-dir",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=shot)],
                )
            ],
        ),
    )

    ReportGenerator(out_dir).generate(result, formats=("json",))
    assert (out_dir / "assets" / "0-shot.png").is_file()
    assert (out_dir / "assets" / "0-shot.png").read_bytes() == b"fresh-png"


def test_generate_cleanup_does_not_initialize_unrequested_renderers(tmp_path):
    shot = tmp_path / "src" / "shot.png"
    shot.parent.mkdir()
    shot.write_bytes(b"png")

    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-lazy-renderer",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=shot)],
                )
            ],
        ),
    )

    out_dir = tmp_path / "unrequested_out"
    ReportGenerator(out_dir).generate(result, formats=("json", "html"))
    assert (out_dir / "report.html").exists()

    def _exploding_factory():
        raise RuntimeError("unrequested renderer should not initialize")

    report_renderer_registry.register("exploding_unrequested", _exploding_factory)
    try:
        ReportGenerator(out_dir).generate(result, formats=("json",))
    finally:
        report_renderer_registry._factories.pop("exploding_unrequested", None)

    assert (out_dir / "report.json").exists()
    assert not (out_dir / "report.html").exists()


def test_generate_preserves_unrelated_report_files_and_prunes_multidot_extensions(tmp_path):
    out_dir = tmp_path / "custom_ext_out"
    out_dir.mkdir()
    user_notes = out_dir / "report.txt"
    user_notes.write_text("keep-me")
    raw_shot = out_dir / "report.png"
    raw_shot.write_bytes(b"png-data")

    class _JunitRenderer:
        name = "junit_test"
        extension = "junit.xml"

        def render(self, result: ScenarioResult) -> str:
            return "<testsuite/>"

    result = ScenarioResult(
        passed=True,
        attempts=1,
        timeline=Timeline(
            run_id="r-ext",
            scenario_name="s",
            events=[
                TimelineEvent(
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                    step_id="0:tap",
                    action="tap",
                    passed=True,
                    evidence_refs=[EvidenceRef(kind="screenshot", path=raw_shot)],
                )
            ],
        ),
    )

    report_renderer_registry.register("junit_test", _JunitRenderer)
    try:
        ReportGenerator(out_dir).generate(result, formats=("json", "junit_test"))
        assert (out_dir / "report.junit.xml").exists()
        assert user_notes.read_text() == "keep-me"
        assert raw_shot.read_bytes() == b"png-data"

        ReportGenerator(out_dir).generate(result, formats=("json",))
    finally:
        report_renderer_registry._factories.pop("junit_test", None)

    assert (out_dir / "report.json").exists()
    assert not (out_dir / "report.junit.xml").exists()
    assert user_notes.read_text() == "keep-me"
    assert raw_shot.read_bytes() == b"png-data"


def test_generate_cleans_readonly_dirs_and_rolls_back_mid_staging_or_publish_errors(
    tmp_path, monkeypatch
):
    shot1 = tmp_path / "src" / "one.png"
    shot2 = tmp_path / "src" / "two.png"
    shot1.parent.mkdir()
    shot1.write_bytes(b"one")
    shot2.write_bytes(b"two")

    def _res(run_id: str, shots: list[Path]) -> ScenarioResult:
        return ScenarioResult(
            passed=True,
            attempts=1,
            timeline=Timeline(
                run_id=run_id,
                scenario_name="s",
                events=[
                    TimelineEvent(
                        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                        step_id="0:tap",
                        action="tap",
                        passed=True,
                        evidence_refs=[EvidenceRef(kind="screenshot", path=p) for p in shots],
                    )
                ],
            ),
        )

    out_dir = tmp_path / "rollback_out"
    ReportGenerator(out_dir).generate(_res("r1", [shot1]))

    # 1. Read-only (0o555) stale directory inside assets/ is unlocked and removed without leaking .verdict-stage-*.
    ro_dir = out_dir / "assets" / "readonly_sub"
    ro_dir.mkdir()
    (ro_dir / "locked.txt").write_text("locked")
    ro_dir.chmod(0o555)
    try:
        ReportGenerator(out_dir).generate(_res("r1", [shot1]))
        assert not ro_dir.exists()
        assert [p.name for p in out_dir.iterdir() if p.name.startswith(".verdict-stage-")] == []

        orig_json = (out_dir / "report.json").read_text()

        # 2. Mid-copy failure after mkdtemp() preserves published bundle and removes .verdict-stage-*.
        real_copyfile = shutil.copyfile
        calls = 0

        def _fail_second_copy(src, dst, *, follow_symlinks=True):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("disk full during copy")
            return real_copyfile(src, dst, follow_symlinks=follow_symlinks)

        with monkeypatch.context() as mp:
            mp.setattr(shutil, "copyfile", _fail_second_copy)
            with pytest.raises(OSError, match="disk full during copy"):
                ReportGenerator(out_dir).generate(_res("r2", [shot1, shot2]))

        assert (out_dir / "assets" / "0-one.png").read_bytes() == b"one"
        assert not (out_dir / "assets" / "1-two.png").exists()
        assert (out_dir / "report.json").read_text() == orig_json
        assert [p.name for p in out_dir.iterdir() if p.name.startswith(".verdict-stage-")] == []

        # 3. Mid-publish failure after moving old-assets rolls back assets/ and report.* cleanly.
        real_replace = Path.replace

        def _fail_on_html_publish(self: Path, target: Path) -> Path:
            if Path(target).name == "report.html" and self.name.endswith("-report.html"):
                raise OSError("Simulated publish failure")
            return real_replace(self, target)

        with monkeypatch.context() as mp:
            mp.setattr(Path, "replace", _fail_on_html_publish)
            with pytest.raises(OSError, match="Simulated publish failure"):
                ReportGenerator(out_dir).generate(_res("r3", [shot2]))

        assert (out_dir / "assets" / "0-one.png").read_bytes() == b"one"
        assert not (out_dir / "assets" / "0-two.png").exists()
        assert (out_dir / "report.json").read_text() == orig_json
        assert [p.name for p in out_dir.iterdir() if p.name.startswith(".verdict-stage-")] == []

        # 4. Mid-publish failure on a fresh output_dir leaves no partial report.json / report.md behind.
        fresh_dir = tmp_path / "fresh_out"
        with monkeypatch.context() as mp:
            mp.setattr(Path, "replace", _fail_on_html_publish)
            with pytest.raises(OSError, match="Simulated publish failure"):
                ReportGenerator(fresh_dir).generate(_res("r4", [shot1]))

        assert list(fresh_dir.iterdir()) == []
    finally:
        for p in out_dir.rglob("*"):
            if p.is_dir() and not p.is_symlink():
                p.chmod(0o700)
