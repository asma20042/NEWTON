"""Regression checks for the original NEWTON icon; no Windows GUI required."""
import unittest
from unittest.mock import Mock, patch
from PIL import Image
import newton

class IconTests(unittest.TestCase):
    def test_icon_contains_standard_windows_sizes(self):
        with Image.open(newton.ICON_PATH) as icon:
            self.assertTrue({(16,16), (32,32), (48,48), (256,256)}
                            .issubset(icon.ico.sizes()))
            self.assertEqual(icon.ico.getimage((32,32)).mode, "RGBA")

    def test_windows_uses_native_icon(self):
        root = Mock()
        with patch.object(newton.sys, "platform", "win32"):
            newton.set_window_icon(root)
        root.iconbitmap.assert_any_call(default=str(newton.ICON_PATH))
        root.iconbitmap.assert_called_with(str(newton.ICON_PATH))
