import tempfile
import unittest
from pathlib import Path

from app.common.preferences import load_appearance, save_appearance
from app.common.theme import COLORS, apply_accent


class AppearanceTests(unittest.TestCase):
    def tearDown(self):
        apply_accent("blue")

    def test_accent_changes_shared_palette(self):
        apply_accent("blue")
        blue = COLORS["primary"]
        apply_accent("green")
        self.assertNotEqual(COLORS["primary"], blue)
        apply_accent("dark-blue")
        self.assertNotEqual(COLORS["primary"], blue)
        apply_accent("blue")
        self.assertEqual(COLORS["primary"], blue)

    def test_preferences_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "appearance.json"
            self.assertEqual(load_appearance(path), ("System", "blue"))
            self.assertTrue(save_appearance("Dark", "green", path))
            self.assertEqual(load_appearance(path), ("Dark", "green"))
            path.write_text("invalid", encoding="utf-8")
            self.assertEqual(load_appearance(path), ("System", "blue"))
