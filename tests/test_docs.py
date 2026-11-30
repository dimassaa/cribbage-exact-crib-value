"""Documentation gate: no placeholders, every referenced figure exists.

Prose numbers are deliberately not parsed here; the traceability table in
docs/results.md is the authority for those.  This test catches the two failures
a reader would see immediately: a draft marker left in a committed document,
and a figure link to a file that was never committed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from conftest import FINAL, ROOT

DOCS = ("README.md", "ARTICLE.md", "docs/results.md")
PLACEHOLDERS = ("{{", "}}", "TODO", "TBD", "FIXME", "Placeholder", "placeholder")
FIGURE_RE = re.compile(r"artifacts/figures/(fig\d{2}_[a-z0-9_]+\.png)")


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_docs_have_no_placeholders():
    for name in DOCS:
        text = _text(name)
        for marker in PLACEHOLDERS:
            assert marker not in text, f"{name} still contains {marker!r}"


def test_no_perfect_discard_claim():
    text = (_text("README.md") + _text("ARTICLE.md")).lower()
    assert "perfect discard" not in text
    abstract = _text("ARTICLE.md").split("## 1. Introduction")[0].lower()
    assert "perfect discard" not in abstract
    # The clairvoyance caveat must be present in both documents.
    assert "clairvoyant" in _text("README.md").lower()
    assert "clairvoyant" in _text("ARTICLE.md").lower()


def test_referenced_figures_exist_and_all_figures_are_referenced():
    referenced: set[str] = set()
    for name in DOCS:
        for filename in FIGURE_RE.findall(_text(name)):
            path = ROOT / "artifacts" / "figures" / filename
            assert path.exists(), f"{name} references missing {filename}"
            referenced.add(filename)

    committed = {p.name for p in (FINAL / "figures").glob("fig*.png")}
    assert len(committed) == 7
    assert committed <= referenced, sorted(committed - referenced)


def test_readme_links_exist():
    text = _text("README.md")
    for target in (
        "ARTICLE.md",
        "docs/preregistration.md",
        "docs/results.md",
        "docs/references.md",
        "LICENSE",
    ):
        assert target in text, target
        assert (ROOT / target).exists(), target


def _norm(text: str) -> str:
    """Fold the typographic minus used in prose into ASCII for comparison."""
    return text.replace("\u2212", "-").replace("\u2013", "-")


def test_prose_headline_matches_summary():
    """A prose number may not drift from the committed summary (C1 regression)."""
    headline = json.loads(
        (FINAL / "summaries" / "headline.json").read_text(encoding="utf-8")
    )
    texts = {name: _norm(_text(name)) for name in DOCS}
    for name in ("A_plus_B", "T", "A", "B", "C"):
        literal = f"{float(headline[name]):.6f}"
        for doc, text in texts.items():
            assert literal in text, f"{doc} is missing {name}={literal}"
    interval = (
        f"[{float(headline['A_plus_B_ci_lo']):.6f}, "
        f"{float(headline['A_plus_B_ci_hi']):.6f}]"
    )
    for doc, text in texts.items():
        assert interval in text, f"{doc} is missing the A+B interval {interval}"
    for key in ("model_bound", "model_resolution", "discard_null_bound"):
        literal = f"{float(headline[key]):.6f}"
        for doc in ("README.md", "ARTICLE.md"):
            assert literal in texts[doc], f"{doc} is missing {key}={literal}"


def test_results_traceability_covers_headline_keys():
    text = _text("docs/results.md")
    for key in (
        "headline `T`",
        "`A`",
        "`B`",
        "`C`",
        "`A + B`",
        "`I`",
        "`C/T`",
        "pimc_gap",
        "model_bound",
        "win rate",
        "seat role",
        "Martin value",
        "P7 fixture",
        "timings",
    ):
        assert key in text, key
