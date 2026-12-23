"""Shared helpers for the tests."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TINYTEX = Path.home() / "Library/TinyTeX/bin/universal-darwin"


def load_tool(name: str):
    """Load a script from bin/ as a module."""
    path = str(ROOT / "bin" / name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def has_tex() -> bool:
    return bool(shutil.which("lualatex") or (TINYTEX / "lualatex").exists())


needs_tex = pytest.mark.skipif(
    not (has_tex() and shutil.which("pdftotext") and shutil.which("qpdf")),
    reason="needs LuaLaTeX, poppler and qpdf")
