"""Repository hygiene checks for generic OSS examples and documentation links."""

from __future__ import annotations

import pathlib
import re

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

_FORBIDDEN_RE = re.compile(
    "|".join(
        [
            "Smar" + "Type",
            "smar" + "type",
            "Floris" + "ImeService",
            "agentic-testing-platform-" + "architecture",
            "from the " + "skill",
        ]
    )
)
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")


def _iter_public_files() -> list[pathlib.Path]:
    files: list[pathlib.Path] = [REPO_ROOT / "README.md"]
    for folder in ("src", "tests", "docs"):
        root = REPO_ROOT / folder
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or "superpowers" in path.parts:
                continue
            files.append(path)
    return files


def test_public_files_have_no_internal_identifiers() -> None:
    offending: list[str] = []
    for path in _iter_public_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        if _FORBIDDEN_RE.search(text):
            offending.append(str(path.relative_to(REPO_ROOT)))
    assert offending == []


def test_agents_md_preserves_verdict_checkout_rule() -> None:
    agents_md = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    expected = (
        "- `~/verdict` is the checkout that " + "Smar" + "Type agents run. Do not change its branch."
    )
    assert expected in agents_md


def test_markdown_relative_links_resolve() -> None:
    md_files = [REPO_ROOT / "README.md"] + [
        p
        for p in sorted((REPO_ROOT / "docs").rglob("*.md"))
        if "superpowers" not in p.parts
    ]
    broken: list[str] = []
    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        for match in _MD_LINK_RE.finditer(text):
            target = match.group(1)
            if "://" in target or target.startswith("mailto:"):
                continue
            resolved = (md_file.parent / target).resolve()
            if not resolved.exists():
                broken.append(f"{md_file.relative_to(REPO_ROOT)} -> {target}")
    assert broken == []
