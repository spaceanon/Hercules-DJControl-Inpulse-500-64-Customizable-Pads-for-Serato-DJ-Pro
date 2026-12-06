"""Locate repository resources and their existing portable-package equivalents."""

from pathlib import Path
import sys


SOURCE_DIR = Path(__file__).resolve().parent
FROZEN = getattr(sys, "frozen", False)
PROJECT_ROOT = Path(sys.executable).resolve().parent.parent if FROZEN else SOURCE_DIR.parent
ASSETS_DIR = (SOURCE_DIR if FROZEN else PROJECT_ROOT) / "assets"
MAPPINGS_DIR = SOURCE_DIR if FROZEN else PROJECT_ROOT / "mappings"
HELP_PATH = (SOURCE_DIR if FROZEN else PROJECT_ROOT / "docs") / "INPULSE_EXTENDED_HELP_EN.md"
