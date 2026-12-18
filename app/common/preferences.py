"""Local appearance preferences for the desktop toolkit."""

import json
import os
from pathlib import Path

from app.common.theme import ACCENTS


def preferences_path():
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config")
    return base / "Survey Operations Toolkit" / "appearance.json"


def load_appearance(path=None):
    try:
        data = json.loads((path or preferences_path()).read_text(encoding="utf-8"))
        mode = data.get("mode", "System")
        accent = data.get("accent", "blue")
        return (mode if mode in ("System", "Light", "Dark") else "System",
                accent if accent in ACCENTS else "blue")
    except (OSError, ValueError, TypeError, AttributeError):
        return "System", "blue"


def save_appearance(mode, accent, path=None):
    destination = path or preferences_path()
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps({"mode": mode, "accent": accent}), encoding="utf-8")
        return True
    except OSError:
        return False
