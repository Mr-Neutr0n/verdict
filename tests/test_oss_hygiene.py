from __future__ import annotations

import importlib
import importlib.metadata
import subprocess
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
    assert "blank_issues_enabled" in config

    pr_template = (REPO_ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    assert "## Summary" in pr_template
    assert "## Test Plan" in pr_template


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

    build_job = rel["jobs"]["build"]
    build_commands = "\n".join(
        step.get("run", "") for step in build_job["steps"] if isinstance(step, dict)
    )
    assert "pyproject.toml" in build_commands
    assert "GITHUB_REF_NAME" in build_commands
    assert "python -m build" in build_commands

    publish_job = rel["jobs"]["publish"]
    assert publish_job["needs"] == "build"
    assert publish_job["environment"] == {"name": "pypi", "url": "https://pypi.org/p/verdict-mobile"}
    assert publish_job["permissions"] == {"id-token": "write", "contents": "read"}
    uses = [step.get("uses", "") for step in publish_job["steps"] if isinstance(step, dict)]
    assert any(u.startswith("pypa/gh-action-pypi-publish@") for u in uses)
