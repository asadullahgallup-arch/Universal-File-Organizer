"""Locate the app's bundled brand assets in source and packaged builds."""

from pathlib import Path
import sys

WINDOWS_APP_ID = "MASoftware.SurveyOperationsToolkit"


def configure_windows_app_identity():
    """Group the running window with the toolkit's Windows shortcuts."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    try:
        set_app_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        set_app_id.argtypes = [wintypes.LPCWSTR]
        set_app_id.restype = ctypes.c_long
        set_app_id(WINDOWS_APP_ID)
    except (AttributeError, OSError):
        pass


def brand_asset(name):
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return root / "assets" / name
