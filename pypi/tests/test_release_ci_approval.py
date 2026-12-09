"""Require the release App and keep release PR CI read-only."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml


def test_release_app_is_required_and_ci_remains_read_only() -> None:
    """The planner needs the release App and never checks out or runs PR code."""
    root = Path(__file__).resolve().parents[2]
    ci_bytes = (root / ".github/workflows/ci.yml").read_bytes()
    ci = yaml.safe_load(ci_bytes)
    assert ci["permissions"] == {"contents": "read"}
    assert b"secrets." not in ci_bytes
    assert all(
        not job.get("permissions") and not job.get("environment")
        for job in ci["jobs"].values()
    )
    content = (root / ".github/workflows/release.yml").read_text(encoding="utf-8")
    workflow = yaml.safe_load(content)
    assert workflow["env"]["RELEASE_IDENTITY"] == "app"
    planner = workflow["jobs"]["release-please"]
    assert planner["permissions"] == {
        "contents": "write",
        "pull-requests": "write",
    }
    assert not any("checkout@" in step.get("uses", "") for step in planner["steps"])
    assert planner["environment"] == "main"
    assert planner["steps"][0]["id"] == "app-token"
    assert planner["steps"][0]["if"] == "env.RELEASE_IDENTITY == 'app'"
    gate = planner["steps"][1]
    assert gate["name"] == "Require the release identity"
    assert "if" not in gate
    assert gate["env"]["APP_TOKEN"] == "${{ steps.app-token.outputs.token }}"
    assert 'case "$RELEASE_IDENTITY" in' in gate["run"]
    assert "::error::release App not configured" in gate["run"]
    release = planner["steps"][2]
    assert release["id"] == "release"
    assert release["with"]["token"] == "${{ steps.app-token.outputs.token }}"
    assert len(planner["steps"]) == 3
    assert "/approve" not in content and "gh workflow run" not in content
    assert "merge" not in gate["run"] and "/reviews" not in gate["run"]


@pytest.mark.parametrize(
    ("identity", "app_token", "passes"),
    [("app", "fixture-token", True), ("app", "", False), ("other", "x", False)],
)
def test_missing_release_app_fails_the_planner(
    identity: str, app_token: str, passes: bool
) -> None:
    """Execute the real identity gate: a missing App token stops the job."""
    bash = (
        str(Path(os.environ["PROGRAMFILES"]) / "Git/bin/bash.exe")
        if os.name == "nt"
        else shutil.which("bash")
    )
    if not bash:
        pytest.skip("Bash is unavailable")
    root = Path(__file__).resolve().parents[2]
    workflow = yaml.safe_load(
        (root / ".github/workflows/release.yml").read_text(encoding="utf-8")
    )
    gate = workflow["jobs"]["release-please"]["steps"][1]
    result = subprocess.run(
        [bash, "-c", gate["run"]],
        env={
            **os.environ,
            "RELEASE_IDENTITY": identity,
            "APP_TOKEN": app_token,
            "PAT": "",
        },
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert (result.returncode == 0) == passes, result.stdout
    if identity == "app" and not passes:
        assert "::error::release App not configured" in result.stdout


@pytest.mark.parametrize(
    "case",
    [
        "match",
        "source-moved",
        "workflow-moved",
        "malformed-source",
        "malformed-workflow",
        "ordinary",
    ],
)
def test_dispatch_guard_rejects_branch_races_before_package_execution(
    case: str,
) -> None:
    """Execute the actual workflow guard, including an optional ordinary dispatch."""
    bash = (
        str(Path(os.environ["PROGRAMFILES"]) / "Git/bin/bash.exe")
        if os.name == "nt"
        else shutil.which("bash")
    )
    if not bash:
        pytest.skip("Bash is unavailable")
    root = Path(__file__).resolve().parents[2]
    workflow = yaml.safe_load((root / ".github/workflows/ci.yml").read_text())
    script = workflow["jobs"]["check"]["steps"][1]["run"]
    source = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    expected = {
        "source-moved": "b" * 40,
        "malformed-source": "not-a-sha",
        "ordinary": "",
    }.get(case, source)
    expected_workflow = {
        "workflow-moved": "c" * 40,
        "malformed-workflow": "not-a-sha",
    }.get(case, "a" * 40)
    result = subprocess.run(
        [bash, "-c", script],
        env={
            **os.environ,
            "EXPECTED_SHA": expected,
            "EXPECTED_WORKFLOW_SHA": expected_workflow,
            "GITHUB_SHA": "a" * 40,
        },
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert (result.returncode == 0) == (case in {"match", "ordinary"})
