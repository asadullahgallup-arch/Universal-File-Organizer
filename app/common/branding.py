"""Locate the app's bundled brand assets in source and packaged builds."""

from pathlib import Path
import sys


def brand_asset(name):
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return root / "assets" / name
