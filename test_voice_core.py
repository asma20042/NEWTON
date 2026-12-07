import unittest
from voice_core import CommandEngine
class VoiceTests(unittest.TestCase):
    def test_no_wake(self):
        self.assertIsNone(CommandEngine().handle("what time is it", 100))
    def test_wake_and_followup(self):
        e=CommandEngine()
        self.assertEqual(e.handle("hey newton", 100).expression, "listening")
        self.assertEqual(e.handle("smile", 104).expression, "happy")
        self.assertIsNone(e.handle("smile", 105))
    def test_timeout(self):
        e=CommandEngine();e.handle("hey newton",100)
        self.assertIsNone(e.handle("smile",111))
    def test_sleep_wake(self):
        e=CommandEngine()
        self.assertEqual(e.handle("hey newton go to sleep",100).expression,"sleeping")
        self.assertEqual(e.handle("hey newton wake up",101).expression,"happy")
    def test_mute(self):
        self.assertTrue(CommandEngine().handle("hey newton stop listening",100).mute)
    def test_unknown(self):
        self.assertIsNone(CommandEngine().handle("[unk] newton",100))
    def test_time(self):
        self.assertTrue(CommandEngine().handle("hey newton what time is it",100).text.startswith("It's "))
    def test_ignore_background_mentions(self):
        self.assertIsNone(CommandEngine().handle("I saw Newton",100))
if __name__=="__main__":unittest.main()
