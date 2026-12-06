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

    prose_without_fences = re.sub(r"```.*?```", "", readme_text, flags=re.DOTALL)
    heading_slugs = {
        re.sub(r"[^\w\s-]", "", heading.strip().lower()).replace(" ", "-")
        for heading in re.findall(r"^#{1,6}\s+(.+)$", prose_without_fences, flags=re.MULTILINE)
    }
    for _label, link in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", readme_text):
        if link.startswith("#"):
            assert link[1:] in heading_slugs, f"Broken heading anchor in README.md: {link!r}"
            continue
        if link.startswith(("http://", "https://", "mailto:")):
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


def _read_gif_subblocks(data: bytes, pos: int) -> tuple[int, int]:
    """Advance past a sequence of GIF data sub-blocks terminated by 0x00."""
    total_payload = 0
    while True:
        if pos >= len(data):
            raise ValueError("Truncated GIF sub-block stream")
        block_len = data[pos]
        pos += 1
        if block_len == 0:
            return pos, total_payload
        if pos + block_len > len(data):
            raise ValueError("Truncated GIF sub-block payload")
        total_payload += block_len
        pos += block_len


def _parse_gif_structure(data: bytes) -> tuple[int, int, int]:
    """Validate GIF87a/GIF89a block structure and return (width, height, frame_count)."""
    if len(data) < 14 or data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("Invalid GIF header")

    width = int.from_bytes(data[6:8], "little")
    height = int.from_bytes(data[8:10], "little")
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid logical screen dimensions: {width}x{height}")

    packed = data[10]
    pos = 13
    if packed & 0x80:
        gct_bytes = 3 * (1 << ((packed & 0x07) + 1))
        if pos + gct_bytes > len(data):
            raise ValueError("Truncated Global Color Table")
        pos += gct_bytes

    frame_count = 0
    while pos < len(data):
        sentinel = data[pos]
        pos += 1
        if sentinel == 0x3B:
            if pos != len(data):
                raise ValueError("Unexpected trailing bytes after GIF trailer")
            if frame_count == 0:
                raise ValueError("GIF contains zero image frames")
            return width, height, frame_count

        if sentinel == 0x21:
            if pos >= len(data):
                raise ValueError("Truncated GIF extension header")
            ext_label = data[pos]
            pos += 1
            if ext_label == 0xF9:
                # Graphic Control Extension must have a 4-byte block and 0x00 terminator.
                if pos + 6 > len(data) or data[pos] != 4 or data[pos + 5] != 0:
                    raise ValueError("Malformed Graphic Control Extension")
                pos += 6
            else:
                pos, _ = _read_gif_subblocks(data, pos)
            continue

        if sentinel == 0x2C:
            if pos + 9 > len(data):
                raise ValueError("Truncated Image Descriptor")
            left = int.from_bytes(data[pos : pos + 2], "little")
            top = int.from_bytes(data[pos + 2 : pos + 4], "little")
            img_w = int.from_bytes(data[pos + 4 : pos + 6], "little")
            img_h = int.from_bytes(data[pos + 6 : pos + 8], "little")
            img_packed = data[pos + 8]
            pos += 9
            if img_w <= 0 or img_h <= 0 or left + img_w > width or top + img_h > height:
                raise ValueError("Image Descriptor out of logical screen bounds")
            if img_packed & 0x80:
                lct_bytes = 3 * (1 << ((img_packed & 0x07) + 1))
                if pos + lct_bytes > len(data):
                    raise ValueError("Truncated Local Color Table")
                pos += lct_bytes
            if pos >= len(data):
                raise ValueError("Missing LZW minimum code size")
            lzw_min_code_size = data[pos]
            pos += 1
            if not (2 <= lzw_min_code_size <= 8):
                raise ValueError(f"Invalid LZW minimum code size: {lzw_min_code_size}")
            pos, payload_bytes = _read_gif_subblocks(data, pos)
            if payload_bytes == 0:
                raise ValueError("Empty LZW image data block")
            frame_count += 1
            continue

        raise ValueError(f"Unknown GIF block introducer: 0x{sentinel:02X}")

    raise ValueError("Missing GIF trailer 0x3B")


def test_parse_gif_structure_rejects_spoofed_or_malformed_streams() -> None:
    # Minimal valid 1x1 1-frame GIF89a with a 2-color Global Color Table.
    header_and_gct = (
        b"GIF89a"
        + (1).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + bytes([0x80, 0x00, 0x00])
        + b"\x00\x00\x00\xff\xff\xff"
    )
    one_frame = (
        b"\x2c"
        + (0).to_bytes(2, "little")
        + (0).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + (1).to_bytes(2, "little")
        + b"\x00\x02\x02\x4c\x01\x00"
    )
    comment_payload = b"\x21\xf9\x04" * 10
    spoofed_comment = b"\x21\xfe" + bytes([len(comment_payload)]) + comment_payload + b"\x00"
    single_frame_with_spoofed_gce = header_and_gct + spoofed_comment + one_frame + b"\x3b"

    assert _parse_gif_structure(single_frame_with_spoofed_gce) == (1, 1, 1)

    for malformed in (
        b"NOTGIF",
        header_and_gct + b"\x3b",  # zero image frames
        header_and_gct + one_frame,  # missing trailer
        header_and_gct + one_frame + b"\x3b\x00",  # trailing bytes after trailer
        header_and_gct + one_frame[:-2] + b"\x3b",  # truncated sub-block
    ):
        with pytest.raises(ValueError):
            _parse_gif_structure(malformed)


def test_demo_gif_asset_is_valid_and_embedded_below_badges() -> None:
    gif_path = REPO_ROOT / "docs/assets/demo.gif"
    assert gif_path.is_file(), "Expected rendered terminal demo at docs/assets/demo.gif"

    gif_bytes = gif_path.read_bytes()
    assert len(gif_bytes) > 10_000, "Expected non-trivial animated GIF payload"

    width, height, frame_count = _parse_gif_structure(gif_bytes)
    assert (width, height) == (1000, 620), f"Unexpected GIF dimensions: {width}x{height}"
    assert frame_count >= 10, f"Expected multi-frame animated GIF, got {frame_count} frame(s)"

    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    embed_snippet = "![Verdict terminal demo](docs/assets/demo.gif)"
    bmc_badge_snippet = (
        "[![Buy Me a Coffee](https://img.shields.io/badge/"
        "Buy%20Me%20a%20Coffee-%245-FFDD00?logo=buy-me-a-coffee&logoColor=black)]"
        "(https://buymeacoffee.com/divydwivedi)"
    )
    assert embed_snippet in readme_text
    assert bmc_badge_snippet in readme_text
    sponsors_idx = readme_text.index("https://github.com/sponsors/divydvd")
    bmc_badge_idx = readme_text.index(bmc_badge_snippet)
    embed_idx = readme_text.index(embed_snippet)
    install_idx = readme_text.index("## Install")
    assert sponsors_idx < bmc_badge_idx < embed_idx < install_idx, (
        "Expected Buy Me a Coffee badge after Sponsors badge and demo GIF below badges"
    )


def test_readme_support_and_sponsorship_section_lists_badges_tiers_and_supporters() -> None:
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "## Support and sponsorship" in readme_text
    support_section = readme_text.split("## Support and sponsorship", 1)[1]
    assert "\n## " not in support_section, (
        "Expected ## Support and sponsorship to be the bottom top-level section of README.md"
    )

    assert re.search(
        r"\[!\[GitHub Sponsors\]\([^\)]+\)\]\(https://github\.com/sponsors/divydvd\)",
        support_section,
    )
    assert re.search(
        r"\[!\[Buy Me a Coffee\]\([^\)]+\)\]\(https://buymeacoffee\.com/divydwivedi\)",
        support_section,
    )

    tier_rows = [
        line
        for line in support_section.splitlines()
        if line.strip().startswith("|") and "---" not in line
    ]
    assert len(tier_rows) == 4, "Expected header plus 3 sponsorship tier rows"
    parsed_tiers = {}
    for row in tier_rows[1:]:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        assert len(cells) == 4, f"Expected 4 columns in sponsorship tier row: {row!r}"
        parsed_tiers[cells[0]] = (cells[1], cells[2], cells[3])

    assert {tier: price for tier, (price, _, _) in parsed_tiers.items()} == {
        "**Buy me a coffee**": "`$5` one-time (`1` coffee)",
        "**Community Supporter**": "`$5 / month`",
        "**Featured Backer**": "`$15 / month` or `$15` (`3` coffees)",
    }
    assert "https://buymeacoffee.com/divydwivedi" in parsed_tiers["**Buy me a coffee**"][1]
    assert "https://github.com/sponsors/divydvd" in parsed_tiers["**Buy me a coffee**"][1]
    assert "https://github.com/sponsors/divydvd" in parsed_tiers["**Community Supporter**"][1]
    assert "https://github.com/sponsors/divydvd" in parsed_tiers["**Featured Backer**"][1]
    assert "https://buymeacoffee.com/divydwivedi" in parsed_tiers["**Featured Backer**"][1]

    assert "### Supporters" in support_section
    supporters_subsection = support_section.split("### Supporters", 1)[1]
    assert "Featured Backer" in supporters_subsection
