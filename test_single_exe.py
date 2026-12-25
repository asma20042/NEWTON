import json
import unittest
from build_single_exe import verify_contents

class SingleExeTests(unittest.TestCase):
    def setUp(self):
        self.files = [
            "NEWTON.ico",
            "models\\vosk-model-small-en-us-0.15\\am\\final.mdl",
            "models/vosk-model-small-en-us-0.15/conf/model.conf",
            "models/vosk-model-small-en-us-0.15/graph/Gr.fst",
            "models/vosk-model-small-en-us-0.15/graph/HCLr.fst",
            "vosk/libvosk.dll", "_sounddevice_data/portaudio-binaries/libportaudio64bit.dll",
            "notices/LICENSE", "notices/THIRD-PARTY-NOTICES.md",
            "assets/phrases.json", "assets/FocusFont.ttf", "assets/FocusFont-LICENSE.txt",
            "assets/tray-off.ico","assets/tray-on.ico","assets/window-icon.png",
            *(f"assets/dock-{name}.png" for name in ("mic","full","auto","mood","tasks","focus","settings")),
        ]

    def test_valid_expected_entries(self):
        verify_contents(json.dumps(self.files))

    def test_removed_dependency_rejected(self):
        for entry in ("PIL/_imaging.pyd","pystray/_win32.py","pillow-13.0.0.dist-info/METADATA"):
            with self.assertRaises(RuntimeError):verify_contents(json.dumps(self.files+[entry]))

    def test_missing_model_rejected(self):
        with self.assertRaises(RuntimeError):
            verify_contents(json.dumps(self.files[:1]+self.files[2:]))

    def test_missing_vosk_rejected(self):
        with self.assertRaises(RuntimeError):
            verify_contents(json.dumps([x for x in self.files if "libvosk" not in x]))
