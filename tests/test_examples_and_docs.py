"""Tests for shipped example scenarios, quickstart README contracts, and VHS demo tape."""

from __future__ import annotations

from pathlib import Path

import pytest

from verdict.agent_interface.cli import execute_run
from verdict.core.models import Platform, UiNode
from verdict.device_driver.fake import FakeDeviceDriver
from verdict.scenario_engine.parser import parse_scenario

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("rel_path", "platform", "expected_package", "root_class"),
    [
        (
            "examples/android_smoke.yaml",
            Platform.ANDROID,
            "com.android.settings",
            "android.widget.FrameLayout",
        ),
        (
            "examples/ios_smoke.yaml",
            Platform.IOS,
            "com.apple.Preferences",
            "XCUIElementTypeWindow",
        ),
    ],
)
def test_smoke_examples_parse_and_execute_on_fake_driver(
    tmp_path: Path,
    rel_path: str,
    platform: Platform,
    expected_package: str,
    root_class: str,
) -> None:
    scenario_path = REPO_ROOT / rel_path
    spec = parse_scenario(scenario_path)
    assert spec.platforms == [platform]
    assert "smoke" in spec.tags

    driver = FakeDeviceDriver(
        platform=platform,
        evidence_dir=tmp_path / f"{platform.value}-evidence",
    )
    driver.set_hierarchy(UiNode(class_name=root_class))
    output_dir = tmp_path / f"{platform.value}-report"

    result = execute_run(
        scenario_path=scenario_path,
        variables={},
        output_dir=output_dir,
        formats=("json", "markdown", "html"),
        device=None,
        driver_factory=lambda _device: driver,
        platform=platform,
    )

    assert result.passed is True
    assert result.skipped is False
    assert driver.current_package == expected_package
    assert len(driver.screenshots_taken) == 1
    assert (output_dir / "report.json").is_file()
    assert (output_dir / "report.md").is_file()
    assert (output_dir / "report.html").is_file()


def test_smoke_examples_skip_wrong_platform_and_fail_on_missing_ui(tmp_path: Path) -> None:
    def _unexpected_driver(_device: str | None) -> FakeDeviceDriver:
        raise AssertionError("driver_factory should not be called for skipped platform")

    skipped_android_on_ios = execute_run(
        scenario_path=REPO_ROOT / "examples/android_smoke.yaml",
        variables={},
        output_dir=tmp_path / "skip-ios",
        formats=("json",),
        device=None,
        driver_factory=_unexpected_driver,
        platform=Platform.IOS,
    )
    assert skipped_android_on_ios.skipped is True
    assert skipped_android_on_ios.passed is False

    skipped_ios_on_android = execute_run(
        scenario_path=REPO_ROOT / "examples/ios_smoke.yaml",
        variables={},
        output_dir=tmp_path / "skip-android",
        formats=("json",),
        device=None,
        driver_factory=_unexpected_driver,
        platform=Platform.ANDROID,
    )
    assert skipped_ios_on_android.skipped is True
    assert skipped_ios_on_android.passed is False

    # Shorten wait_for timeout on a copy so missing-hierarchy failure runs fast in unit tests.
    empty_driver = FakeDeviceDriver(
        platform=Platform.ANDROID,
        evidence_dir=tmp_path / "empty-evidence",
    )
    android_spec = parse_scenario(REPO_ROOT / "examples/android_smoke.yaml")
    fast_spec_path = tmp_path / "android_smoke_fast_timeout.yaml"
    fast_text = (REPO_ROOT / "examples/android_smoke.yaml").read_text(encoding="utf-8").replace(
        f"timeout_ms: {android_spec.steps[1].timeout_ms}",
        "timeout_ms: 100",
    )
    fast_spec_path.write_text(fast_text, encoding="utf-8")

    failed_missing_ui = execute_run(
        scenario_path=fast_spec_path,
        variables={},
        output_dir=tmp_path / "fail-android",
        formats=("json",),
        device=None,
        driver_factory=lambda _device: empty_driver,
        platform=Platform.ANDROID,
    )
    assert failed_missing_ui.passed is False
    assert failed_missing_ui.skipped is False
