"""The repository holds the tool and the design. It holds no book."""
from __future__ import annotations

import subprocess

import pytest

from conftest import ROOT


def tracked() -> list[str]:
    result = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                            check=False)
    if result.returncode != 0:
        pytest.skip("not a git repository")
    return result.stdout.split("\n")


def test_no_book_file_is_tracked():
    for name in tracked():
        assert not name.startswith(("source/", "build/")), name
        assert not name.lower().endswith((".epub", ".mobi", ".azw3")), name


def test_tracked_pdfs_are_only_documentation_pictures():
    for name in tracked():
        if name.lower().endswith(".pdf"):
            assert name.startswith("docs/"), name


def test_the_worm_series_file_holds_structure_only():
    """The file has names of arcs and numbers. A long line would be prose."""
    text = (ROOT / "series" / "worm.toml").read_text(encoding="utf-8")
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("#", '"Worm is', '"The text is', '"This', '"If you')):
            continue                      # comments and the notice that this project wrote
        assert len(stripped) < 120, stripped
