"""Regression checks for the original NEWTON icon; no Windows GUI required."""
import unittest
from unittest.mock import Mock, patch
from graphics_native import ico_sizes, png_dimensions, ASSETS
import newton

class IconTests(unittest.TestCase):
    def test_icon_contains_standard_windows_sizes(self):
        self.assertTrue({(16,16),(32,32),(48,48),(256,256)}.issubset(ico_sizes(newton.ICON_PATH)))
        self.assertEqual(png_dimensions(ASSETS/"window-icon.png"),(256,256))

    def test_windows_uses_native_icon(self):
        root = Mock()
        with patch.object(newton.sys, "platform", "win32"):
            newton.set_window_icon(root)
        root.iconbitmap.assert_any_call(default=str(newton.ICON_PATH))
        root.iconbitmap.assert_called_with(str(newton.ICON_PATH))
