from __future__ import annotations

import importlib
import importlib.metadata
import json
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
    assert funding == {
        "github": ["divydvd"],
        "buy_me_a_coffee": "divydwivedi",
    }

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


def _extract_inline_python(step: dict[str, object]) -> str:
    lines = str(step["run"]).strip().splitlines()
    assert lines[0].startswith(("python - <<'PY'", "python3 - <<'PY'"))
    assert lines[-1] == "PY"
    return "\n".join(lines[1:-1])


def _write_fake_gh(bin_dir: Path, capture_file: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    gh_path = bin_dir / "gh"
    gh_path.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        f"Path({str(capture_file)!r}).write_text(\n"
        "    json.dumps({\n"
        '        "argv": sys.argv[1:],\n'
        '        "gh_token": os.environ.get("GH_TOKEN"),\n'
        '        "gh_repo": os.environ.get("GH_REPO"),\n'
        "    }),\n"
        '    encoding="utf-8",\n'
        ")\n",
        encoding="utf-8",
    )
    gh_path.chmod(0o755)


def test_github_release_notes_config_defines_categories_and_excludes_bots() -> None:
    release_cfg = yaml.safe_load(
        (REPO_ROOT / ".github" / "release.yml").read_text(encoding="utf-8")
    )
    assert isinstance(release_cfg, dict)
    changelog = release_cfg["changelog"]
    assert isinstance(changelog, dict)

    exclude = changelog["exclude"]
    assert isinstance(exclude, dict)
    authors = exclude["authors"]
    assert isinstance(authors, list)
    for bot in ("dependabot[bot]", "github-actions[bot]", "renovate[bot]"):
        assert bot in authors
    labels = exclude["labels"]
    assert isinstance(labels, list) and "ignore-for-release" in labels

    categories = changelog["categories"]
    assert isinstance(categories, list) and len(categories) >= 4
    for category in categories:
        assert isinstance(category, dict)
        assert isinstance(category.get("title"), str) and category["title"].strip()
        cat_labels = category.get("labels")
        assert isinstance(cat_labels, list) and all(
            isinstance(label, str) and label.strip() for label in cat_labels
        )
    assert categories[-1]["labels"] == ["*"]


def test_release_workflow_github_release_job_isolates_permissions_and_avoids_injection() -> None:
    rel = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    )
    assert rel["permissions"] == {"contents": "read"}
    assert rel["jobs"]["publish"]["permissions"] == {"id-token": "write", "contents": "read"}

    build_steps = [s for s in rel["jobs"]["build"]["steps"] if isinstance(s, dict)]
    upload_step = next(
        s for s in build_steps if str(s.get("uses", "")).startswith("actions/upload-artifact@")
    )

    gh_job = rel["jobs"]["github-release"]
    assert gh_job["needs"] == "publish"
    assert gh_job["runs-on"] == "ubuntu-latest"
    assert gh_job["permissions"] == {"contents": "write"}
    assert "environment" not in gh_job

    gh_steps = [s for s in gh_job["steps"] if isinstance(s, dict)]
    assert all(not str(s.get("uses", "")).startswith("actions/checkout") for s in gh_steps)

    download_step = next(
        s for s in gh_steps if str(s.get("uses", "")).startswith("actions/download-artifact@")
    )
    assert download_step["with"]["name"] == upload_step["with"]["name"]
    assert download_step["with"]["path"] == upload_step["with"]["path"] == "dist/"

    run_steps = [s for s in gh_steps if "run" in s]
    assert len(run_steps) == 1
    release_step = run_steps[0]
    assert "${{" not in str(release_step["run"])
    assert release_step["env"] == {
        "GH_TOKEN": "${{ github.token }}",
        "GH_REPO": "${{ github.repository }}",
        "TAG": "${{ github.ref_name }}",
    }


def _run_github_release_script(
    tmp_path: Path,
    *,
    tag: str = "v0.1.0",
    gh_repo: str = "divydvd/verdict",
    create_assets: bool = True,
) -> tuple[subprocess.CompletedProcess[str], Path]:
    rel = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    )
    gh_steps = [s for s in rel["jobs"]["github-release"]["steps"] if isinstance(s, dict)]
    py_code = _extract_inline_python(next(s for s in gh_steps if "run" in s))

    capture_file = tmp_path / "gh_call.json"
    bin_dir = tmp_path / "bin"
    _write_fake_gh(bin_dir, capture_file)

    work_dir = tmp_path / "work"
    dist_dir = work_dir / "dist"
    dist_dir.mkdir(parents=True)
    if create_assets:
        (dist_dir / "verdict_mobile-0.1.0-py3-none-any.whl").write_bytes(b"wheel")
        (dist_dir / "verdict_mobile-0.1.0.tar.gz").write_bytes(b"sdist")

    proc = subprocess.run(
        [sys.executable, "-c", py_code],
        cwd=work_dir,
        env={
            **os.environ,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "GH_TOKEN": "test-gh-token",
            "GH_REPO": gh_repo,
            "TAG": tag,
        },
        capture_output=True,
        text=True,
        check=False,
    )
    return proc, capture_file


@pytest.mark.parametrize(
    ("tag", "expect_prerelease"),
    [
        ("v0.1.0", False),
        ("v1.2.3.post1", False),
        ("v1.2.3-1", False),
        ("v0.1.0a1", True),
        ("v0.1.0b2", True),
        ("v0.1.0rc1", True),
        ("v0.1.0-rc.1", True),
        ("v0.1.0.dev1", True),
        ("v0.1.0.post1.dev2", True),
        ("v1!0.2.0a0", True),
    ],
)
def test_release_workflow_github_release_script_publishes_assets_and_marks_prereleases(
    tmp_path: Path,
    tag: str,
    expect_prerelease: bool,
) -> None:
    proc, capture_file = _run_github_release_script(tmp_path, tag=tag)
    assert proc.returncode == 0, proc.stderr

    recorded = json.loads(capture_file.read_text(encoding="utf-8"))
    expected_argv = [
        "release",
        "create",
        tag,
        "dist/verdict_mobile-0.1.0-py3-none-any.whl",
        "dist/verdict_mobile-0.1.0.tar.gz",
        "--repo",
        "divydvd/verdict",
        "--verify-tag",
        "--generate-notes",
    ]
    if expect_prerelease:
        expected_argv.append("--prerelease")
    assert recorded == {
        "argv": expected_argv,
        "gh_token": "test-gh-token",
        "gh_repo": "divydvd/verdict",
    }


@pytest.mark.parametrize("bad_tag", ["0.1.0", "--draft", "v0.1.0+local1", "vnot-a-version"])
def test_release_workflow_github_release_script_rejects_invalid_tags(
    tmp_path: Path,
    bad_tag: str,
) -> None:
    proc, capture_file = _run_github_release_script(tmp_path, tag=bad_tag)
    assert proc.returncode != 0
    assert not capture_file.exists()


def test_release_workflow_github_release_script_rejects_empty_repo_or_dist(
    tmp_path: Path,
) -> None:
    empty_repo_proc, empty_repo_capture = _run_github_release_script(
        tmp_path / "empty_repo",
        gh_repo="",
    )
    assert empty_repo_proc.returncode != 0
    assert not empty_repo_capture.exists()

    empty_dist_proc, empty_dist_capture = _run_github_release_script(
        tmp_path / "empty_dist",
        create_assets=False,
    )
    assert empty_dist_proc.returncode != 0
    assert not empty_dist_capture.exists()
