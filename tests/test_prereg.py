"""Preregistration freeze and ancestry checks."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_prereg_exists_and_is_committed():
    path = ROOT / "docs" / "preregistration.md"
    assert path.exists()
    tracked = subprocess.check_output(
        ["git", "ls-files", "--error-unmatch", "docs/preregistration.md"],
        cwd=ROOT,
        text=True,
    )
    assert tracked.strip() == "docs/preregistration.md"


def test_prereg_predates_run():
    manifest = ROOT / "artifacts" / "smoke" / "manifest.json"
    assert manifest.exists()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    sha = data["prereg_sha"]
    assert sha
    subprocess.check_call(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=ROOT)
    subprocess.check_call(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=ROOT)


def test_prereg_contains_n():
    text = (ROOT / "docs" / "preregistration.md").read_text(encoding="utf-8")
    assert "15,600" in text
    assert "H1" in text and "H2" in text and "H3" in text
    assert "20261129" in text
