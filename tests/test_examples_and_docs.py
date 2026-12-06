"""Tests for shipped example scenarios, quickstart README contracts, and VHS demo tape."""

from __future__ import annotations

import re
import shlex
from functools import partial
from pathlib import Path

import click
import pytest
import yaml

import verdict.domains.ime  # noqa: F401
from verdict.agent_interface.cli import execute_run
from verdict.agent_interface.cli import main as cli_main
from verdict.assertions.base import assertion_registry
from verdict.core.models import Platform, UiNode
from verdict.device_driver.fake import FakeDeviceDriver
from verdict.scenario_engine.parser import parse_scenario
from verdict.scenario_engine.runner import run_scenario
from verdict.scenario_engine.schema import ScenarioSpec, StepSpec

REPO_ROOT = Path(__file__).resolve().parents[1]
# Hex-encoded lowercase internal tokens so literal product/package identifiers
# never appear in repository source or test files.
FORBIDDEN_INTERNAL_TOKENS = tuple(
    bytes.fromhex(token_hex).decode("ascii")
    for token_hex in (
        "6268612e6b657973",
        "736d617274797065",
        "666c6f726973696d6573657276696365",
    )
)
# Governance files added by Milestone 1 in parallel; checked for presence as links
# in README.md and verified on disk whenever present.
M1_GOVERNANCE_FILES = frozenset({"CONTRIBUTING.md", "SECURITY.md", "LICENSE"})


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


def test_smoke_examples_skip_wrong_platform_and_fail_on_missing_ui(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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

    for rel_path, platform, expected_logs in (
        ("examples/android_smoke.yaml", Platform.ANDROID, 1),
        ("examples/ios_smoke.yaml", Platform.IOS, 0),
    ):
        collector_dir = tmp_path / f"collector-{platform.value}"
        driver_dir = tmp_path / f"driver-{platform.value}"
        monkeypatch.setattr(
            "verdict.agent_interface.cli.run_scenario",
            partial(run_scenario, evidence_dir=collector_dir),
        )
        empty_driver = FakeDeviceDriver(platform=platform, evidence_dir=driver_dir)

        failed_missing_ui = execute_run(
            scenario_path=REPO_ROOT / rel_path,
            variables={},
            output_dir=tmp_path / f"fail-{platform.value}",
            formats=("json",),
            device=None,
            driver_factory=lambda _device, drv=empty_driver: drv,
            platform=platform,
        )
        assert failed_missing_ui.passed is False
        assert failed_missing_ui.skipped is False
        assert (collector_dir / "hierarchy-1.xml").is_file()
        assert len(empty_driver.screenshots_taken) == 1
        assert len(empty_driver.logs_collected) == expected_logs


def _option_flags(cmd: click.Command) -> set[str]:
    flags = {"--help"}
    for param in cmd.params:
        if isinstance(param, click.Option):
            flags.update(param.opts)
            flags.update(param.secondary_opts)
    return flags


def _assert_valid_verdict_cli_tokens(tokens: list[str]) -> None:
    """Verify a tokenized `verdict ...` invocation uses real subcommands and flags."""
    if tokens[:3] == ["uvx", "--from", "verdict-mobile"]:
        tokens = tokens[3:]
    assert tokens and tokens[0] == "verdict", f"Expected verdict command, got: {tokens!r}"

    current: click.Command = cli_main
    idx = 1
    while idx < len(tokens) and isinstance(current, click.Group):
        token = tokens[idx]
        if token.startswith("-"):
            break
        sub = current.commands.get(token)
        assert sub is not None, f"Unknown subcommand {token!r} in {tokens!r}"
        current = sub
        idx += 1

    valid_flags = _option_flags(current)
    for raw in tokens[idx:]:
        cleaned = raw.strip("[]")
        if not cleaned.startswith("-") or cleaned == "-":
            continue
        flag = cleaned.split("=", 1)[0]
        assert flag in valid_flags, (
            f"Unknown option {flag!r} for `{current.name}` in {tokens!r}; "
            f"valid options: {sorted(valid_flags)}"
        )


def _find_forbidden_internal_token(text: str) -> str | None:
    lowered = text.lower()
    for forbidden in FORBIDDEN_INTERNAL_TOKENS:
        if forbidden in lowered:
            return forbidden
    return None


def test_readme_has_quickstart_sections_honest_roadmap_and_valid_links() -> None:
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    example_files = sorted((REPO_ROOT / "examples").glob("*.yaml"))
    assert len(example_files) >= 2
    for target in (REPO_ROOT / "README.md", *example_files):
        matched = _find_forbidden_internal_token(target.read_text(encoding="utf-8"))
        assert matched is None, f"Found forbidden token {matched!r} in {target}"

    for synthetic_probe in FORBIDDEN_INTERNAL_TOKENS:
        assert _find_forbidden_internal_token(f"pkg={synthetic_probe.upper()}") == synthetic_probe

    for required_snippet in (
        "actions/workflows/ci.yml",
        "pypi/v/verdict-mobile",
        "3.11",
        "MIT",
        "https://github.com/sponsors/divydvd",
        "uvx --from verdict-mobile verdict --help",
        "pip install verdict-mobile",
        'pip install "verdict-mobile[ios]"',
        "import verdict",
        "examples/android_smoke.yaml",
        "examples/ios_smoke.yaml",
        "```mermaid",
        "## Shipped vs Roadmap",
        "## iOS device tests",
        "select_keyboard",
        "com.example.keyboard/.ExampleImeService",
        "Example Keyboard",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "LICENSE",
    ):
        assert required_snippet in readme_text, f"Missing {required_snippet!r} in README.md"

    roadmap_section = readme_text.split("## Shipped vs Roadmap", 1)[1].split("\n## ", 1)[0]
    table_rows = [
        line
        for line in roadmap_section.splitlines()
        if line.strip().startswith("|") and "---" not in line
    ]
    assert len(table_rows) >= 8, "Expected header plus shipped and roadmap rows"

    shipped_rows = [row.lower() for row in table_rows[1:] if "shipped" in row.lower()]
    roadmap_rows = [row.lower() for row in table_rows[1:] if "roadmap" in row.lower()]
    android_shipped_rows = [row for row in shipped_rows if "uiautomator2" in row]
    assert len(android_shipped_rows) == 1
    assert "clipboard" not in android_shipped_rows[0]
    assert any("android" in row for row in shipped_rows)
    assert any("ios" in row for row in shipped_rows)
    assert any("ime" in row for row in shipped_rows)
    assert any("llm" in row for row in roadmap_rows)
    assert any("mcp" in row for row in roadmap_rows)
    assert any("performance" in row or "regression" in row for row in roadmap_rows)

    quickstart_section = readme_text.split("## 2-minute quickstart", 1)[1].split(
        "\n## ",
        1,
    )[0]
    assert "git clone https://github.com/divydvd/verdict.git" in quickstart_section
    assert quickstart_section.index("git clone") < quickstart_section.index(
        "verdict run examples/android_smoke.yaml",
    )
    assert "uvx --from verdict-mobile" in quickstart_section
    assert "--capabilities-file" not in quickstart_section

    baseline_section = readme_text.split("## Android baseline and restore", 1)[1].split(
        "\n## ",
        1,
    )[0]
    assert "until `select_keyboard` or `verdict restore` runs" in baseline_section
    assert baseline_section.count("[--allow-emulator]") >= 2
    assert "rejected by default" in baseline_section
    assert "with the phone left unchanged" not in baseline_section
    assert "restores the previous keyboard" in baseline_section

    ios_section = readme_text.split("## iOS device tests", 1)[1].split("\n## ", 1)[0]
    assert '"appium:xcodeOrgId"' in ios_section

    for _label, link in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", readme_text):
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        rel_target = link.split("#", 1)[0]
        if not rel_target:
            continue
        if rel_target in M1_GOVERNANCE_FILES and not (REPO_ROOT / rel_target).exists():
            continue
        assert (REPO_ROOT / rel_target).exists(), f"Broken relative link in README.md: {link!r}"


def test_readme_yaml_and_cli_examples_match_live_interfaces() -> None:
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    yaml_blocks = re.findall(r"```yaml\n(.*?)```", readme_text, flags=re.DOTALL)
    assert len(yaml_blocks) >= 2, "Expected scenario and IME YAML examples in README.md"
    for block in yaml_blocks:
        parsed = yaml.safe_load(block)
        if isinstance(parsed, dict):
            spec = ScenarioSpec.model_validate(parsed)
            steps = spec.steps
        elif isinstance(parsed, list):
            steps = [StepSpec.model_validate(item) for item in parsed]
        else:
            raise TypeError(f"Unexpected YAML root type in README.md: {type(parsed)!r}")

        for step in steps:
            if step.action == "assert":
                assert step.assertion is not None
                assertion_registry.get(step.assertion, **step.args)

    bash_blocks = re.findall(r"```bash\n(.*?)```", readme_text, flags=re.DOTALL)
    verdict_commands_checked = 0
    for block in bash_blocks:
        continued = re.sub(r"\\\n\s*", " ", block)
        for raw_line in continued.splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            if line.startswith(("verdict ", "uvx --from verdict-mobile verdict")):
                cli_tokens = shlex.split(line)
                _assert_valid_verdict_cli_tokens(cli_tokens)
                if "examples/ios_smoke.yaml" in cli_tokens:
                    assert "--app" not in cli_tokens, (
                        "ios_smoke.yaml runs com.apple.Preferences without clear_data; "
                        "--app with a placeholder path fails _parse_app before driver creation"
                    )
                verdict_commands_checked += 1

    assert verdict_commands_checked >= 5, "Expected at least 5 verdict CLI examples in README.md"


_VHS_LINE_RE = re.compile(
    r"^(?:"
    r"Output\s+\S+"
    r"|Require\s+\S+"
    r"|Set\s+(?:Shell|FontSize|Width|Height|Padding|TypingSpeed|Theme|Framerate|PlaybackSpeed)\s+.+"
    r"|Type\s+\"[^\"]+\""
    r"|Enter"
    r"|Sleep\s+\d+(?:\.\d+)?(?:ms|s)"
    r")$"
)


def test_demo_tape_uses_valid_vhs_directives_and_cli_commands() -> None:
    tape_path = REPO_ROOT / "docs/assets/demo.tape"
    tape_text = tape_path.read_text(encoding="utf-8")

    matched = _find_forbidden_internal_token(tape_text)
    assert matched is None, f"Found forbidden token {matched!r} in {tape_path}"

    directives: list[str] = []
    typed_commands: list[str] = []
    for lineno, raw_line in enumerate(tape_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        assert _VHS_LINE_RE.match(line), f"Invalid VHS directive at line {lineno}: {raw_line!r}"
        directives.append(line)
        if line.startswith('Type "') and line.endswith('"'):
            typed_commands.append(line[len('Type "') : -1])

    assert "Output docs/assets/demo.gif" in directives
    assert "Require verdict" in directives
    assert "verdict --help" in typed_commands
    assert "cat examples/android_smoke.yaml" in typed_commands
    assert any(cmd.startswith("verdict run examples/android_smoke.yaml") for cmd in typed_commands)

    for cmd in typed_commands:
        tokens = shlex.split(cmd)
        if tokens and tokens[0] == "cat":
            for arg in tokens[1:]:
                if not arg.startswith("-"):
                    assert (REPO_ROOT / arg).is_file(), f"Missing file referenced in tape: {arg!r}"
        elif tokens and tokens[0] == "verdict":
            _assert_valid_verdict_cli_tokens(tokens)
            if len(tokens) >= 3 and tokens[1] == "run":
                assert (REPO_ROOT / tokens[2]).is_file(), (
                    f"Missing scenario referenced in tape: {tokens[2]!r}"
                )


def test_demo_gif_asset_is_valid_and_embedded_below_badges() -> None:
    gif_path = REPO_ROOT / "docs/assets/demo.gif"
    assert gif_path.is_file(), "Expected rendered terminal demo at docs/assets/demo.gif"

    gif_bytes = gif_path.read_bytes()
    assert len(gif_bytes) > 10_000, "Expected non-trivial animated GIF payload"
    assert gif_bytes[:6] in (b"GIF87a", b"GIF89a"), f"Invalid GIF header: {gif_bytes[:6]!r}"
    assert gif_bytes[-1] == 0x3B, "Expected GIF trailer byte 0x3B"

    width = int.from_bytes(gif_bytes[6:8], "little")
    height = int.from_bytes(gif_bytes[8:10], "little")
    assert (width, height) == (1000, 620), f"Unexpected GIF dimensions: {width}x{height}"
    assert gif_bytes.count(b"\x21\xf9\x04") >= 10, "Expected multi-frame animated GIF"

    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    embed_snippet = "![Verdict terminal demo](docs/assets/demo.gif)"
    assert embed_snippet in readme_text
    sponsors_idx = readme_text.index("https://github.com/sponsors/divydvd")
    embed_idx = readme_text.index(embed_snippet)
    install_idx = readme_text.index("## Install")
    assert sponsors_idx < embed_idx < install_idx, (
        "Expected demo GIF embed right below the badges and before ## Install"
    )

