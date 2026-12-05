from __future__ import annotations

import importlib
import importlib.metadata
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def _pyproject() -> dict[str, object]:
    return tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_pyproject_declares_verdict_mobile_and_pypi_metadata() -> None:
    data = _pyproject()
    project = data["project"]
    assert isinstance(project, dict)

    assert project["name"] == "verdict-mobile"
    assert project["license"] == "MIT"
    assert project["authors"] == [{"name": "Divy Dwivedi"}]
    assert isinstance(project["keywords"], list) and len(project["keywords"]) >= 3
    classifiers = project["classifiers"]
    assert isinstance(classifiers, list)
    assert "License :: OSI Approved :: MIT License" in classifiers
    assert "Typing :: Typed" in classifiers
    assert "Programming Language :: Python :: 3.11" in classifiers
    assert "Programming Language :: Python :: 3.12" in classifiers
    assert "Programming Language :: Python :: 3.13" in classifiers

    urls = project["urls"]
    assert isinstance(urls, dict)
    for key in ("Homepage", "Repository", "Documentation", "Issues", "Funding"):
        assert key in urls and isinstance(urls[key], str) and urls[key].startswith("https://")
    assert urls["Funding"] == "https://github.com/sponsors/divydvd"

    assert project["scripts"] == {"verdict": "verdict.agent_interface.cli:main"}
    tool = data["tool"]
    assert isinstance(tool, dict)
    assert tool["hatch"]["build"]["targets"]["wheel"]["packages"] == ["src/verdict"]  # type: ignore[index]
    assert "docs/superpowers" in tool["hatch"]["build"]["targets"]["sdist"]["exclude"]  # type: ignore[index]


def test_installed_distribution_exposes_verdict_package_cli_and_py_typed() -> None:
    module = importlib.import_module("verdict")
    assert module.__file__ is not None
    py_typed = REPO_ROOT / "src" / "verdict" / "py.typed"
    assert py_typed.is_file()

    dist = importlib.metadata.distribution("verdict-mobile")
    assert dist.metadata["Name"] == "verdict-mobile"

    scripts = {
        ep.name: ep.value
        for ep in importlib.metadata.entry_points(group="console_scripts")
        if ep.dist is not None and ep.dist.name == "verdict-mobile"
    }
    assert scripts == {"verdict": "verdict.agent_interface.cli:main"}


@pytest.mark.skipif(not (REPO_ROOT / ".git").exists(), reason="requires a git checkout")
@pytest.mark.parametrize(
    "ignored_path",
    [
        ".idea/workspace.xml",
        "verdict-report/report.html",
        ".coverage.worker1",
        ".env",
        ".env.local",
    ],
)
def test_gitignore_ignores_ide_reports_coverage_and_env_files(ignored_path: str) -> None:
    proc = subprocess.run(
        ["git", "check-ignore", "-q", ignored_path],
        cwd=REPO_ROOT,
        check=False,
    )
    assert proc.returncode == 0, f"{ignored_path} should be ignored by .gitignore"


@pytest.mark.skipif(not (REPO_ROOT / ".git").exists(), reason="requires a git checkout")
def test_gitignore_does_not_ignore_package_files() -> None:
    proc = subprocess.run(
        ["git", "check-ignore", "-q", "src/verdict/py.typed"],
        cwd=REPO_ROOT,
        check=False,
    )
    assert proc.returncode == 1


def test_license_is_mit_for_divy_dwivedi() -> None:
    text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in text
    assert "Copyright (c) 2026 Divy Dwivedi" in text
    assert "Permission is hereby granted, free of charge" in text


def test_contributing_and_security_guides_exist_with_required_guidance() -> None:
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for snippet in ("pytest -q", "ruff check .", "mypy src", "--run-device"):
        assert snippet in contributing

    security = (REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8")
    assert "https://github.com/divydvd/verdict/security/advisories/new" in security


def test_funding_and_github_templates_are_valid() -> None:
    funding = yaml.safe_load((REPO_ROOT / ".github" / "FUNDING.yml").read_text(encoding="utf-8"))
    assert funding == {"github": ["divydvd"]}

    for template_name in ("bug_report.yml", "feature_request.yml"):
        path = REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / template_name
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        assert isinstance(data.get("name"), str) and data["name"]
        assert isinstance(data.get("description"), str) and data["description"]
        assert isinstance(data.get("body"), list) and len(data["body"]) >= 2

    config_path = REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert isinstance(config, dict)
    assert config["blank_issues_enabled"] is True

    bug_report_text = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").read_text(
        encoding="utf-8"
    )
    assert "verdict --version" not in bug_report_text
    assert "pip show verdict-mobile" in bug_report_text

    pr_template = (REPO_ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    assert "## Summary" in pr_template
    assert "## Test Plan" in pr_template
    for line in pr_template.splitlines():
        assert line == line.rstrip(), f"Trailing whitespace in PR template line: {line!r}"


def test_ci_workflow_runs_ruff_mypy_and_pytest_matrix() -> None:
    ci = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert isinstance(ci, dict)
    assert ci["permissions"] == {"contents": "read"}
    triggers = ci["on"]
    assert triggers["push"]["branches"] == ["main"]
    assert "pull_request" in triggers

    job = ci["jobs"]["test"]
    assert job["strategy"]["matrix"]["python-version"] == ["3.11", "3.12", "3.13"]
    run_commands = "\n".join(step.get("run", "") for step in job["steps"] if isinstance(step, dict))
    assert "ruff check ." in run_commands
    assert "mypy src" in run_commands
    assert "pytest -q" in run_commands


def test_release_workflow_uses_pypi_trusted_publishing_and_tag_guard() -> None:
    rel = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    )
    assert isinstance(rel, dict)
    assert rel["permissions"] == {"contents": "read"}
    assert rel["on"] == {"push": {"tags": ["v*"]}}
    assert rel["concurrency"]["cancel-in-progress"] is False

    build_job = rel["jobs"]["build"]
    assert "permissions" not in build_job or "id-token" not in build_job["permissions"]
    steps = [s for s in build_job["steps"] if isinstance(s, dict)]
    tag_step = next(s for s in steps if "Verify tag" in s.get("name", ""))
    raw_run = str(tag_step["run"])
    py_lines = raw_run.splitlines()[1:-1]
    py_code = "\n".join(py_lines)

    version = str(_pyproject()["project"]["version"])  # type: ignore[index]
    ok_proc = subprocess.run(
        [sys.executable, "-c", py_code],
        cwd=REPO_ROOT,
        env={**os.environ, "GITHUB_REF_NAME": f"v{version}"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok_proc.returncode == 0, ok_proc.stderr

    bad_proc = subprocess.run(
        [sys.executable, "-c", py_code],
        cwd=REPO_ROOT,
        env={**os.environ, "GITHUB_REF_NAME": "v999.0.0"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_proc.returncode != 0
    assert "does not match pyproject.toml version" in bad_proc.stderr

    upload_step = next(s for s in steps if str(s.get("uses", "")).startswith("actions/upload-artifact@"))
    publish_job = rel["jobs"]["publish"]
    assert publish_job["needs"] == "build"
    assert publish_job["environment"] == {"name": "pypi", "url": "https://pypi.org/p/verdict-mobile"}
    assert publish_job["permissions"] == {"id-token": "write", "contents": "read"}
    publish_steps = [s for s in publish_job["steps"] if isinstance(s, dict)]
    assert all("run" not in s for s in publish_steps)
    assert all(not str(s.get("uses", "")).startswith("actions/checkout") for s in publish_steps)
    download_step = next(
        s for s in publish_steps if str(s.get("uses", "")).startswith("actions/download-artifact@")
    )
    assert upload_step["with"]["name"] == download_step["with"]["name"]
    assert upload_step["with"]["path"] == download_step["with"]["path"]
    uses = [str(s.get("uses", "")) for s in publish_steps]
    assert any(u.startswith("pypa/gh-action-pypi-publish@") for u in uses)
