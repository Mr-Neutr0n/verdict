import json
from datetime import UTC, datetime

from verdict.core.models import AssertionResult, EvidenceRef, Timeline, TimelineEvent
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
    assert str(shot) not in html
    assert str(raw_b) not in html

    md = paths["markdown"].read_text()
    assert "screenshot: `assets/0-shot.png`" in md
    assert "hierarchy: `assets/1-hierarchy.xml`" in md
    assert "recording: `assets/2-clip.mp4`" in md
    assert "hierarchy: `assets/3-hierarchy.xml`" in md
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

