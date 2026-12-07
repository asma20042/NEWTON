"""Regression tests for nonverbal reactions; no real microphone, sound or network."""
import io
import struct
import sys
import types
import unittest
import wave
from unittest.mock import patch, Mock

from voice_core import CommandEngine, Response
import voice_service as voice

class VoiceServiceTests(unittest.TestCase):
    def test_original_chirp_is_valid_pcm(self):
        with wave.open(io.BytesIO(voice.make_chirp(voice.ROBOT_SOUNDS["happy"])), "rb") as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getsampwidth(), 2)
            self.assertEqual(wav.getframerate(), voice.SAMPLE_RATE)
            self.assertGreater(wav.getnframes(), 1)
            self.assertLess(wav.getnframes(), 2 * voice.SAMPLE_RATE)
            samples = [v[0] for v in struct.iter_unpack("<h", wav.readframes(wav.getnframes()))]
            self.assertGreater(max(abs(x) for x in samples), 0)
            self.assertLess(max(abs(x) for x in samples), 10000)

    def test_robot_sounds_play_memory_wave_not_tts(self):
        fake = types.SimpleNamespace(PlaySound=Mock(), SND_MEMORY=4, SND_NODEFAULT=2)
        with patch.dict(sys.modules, {"winsound": fake}):
            voice.play_robot_sound(Response("Hehe!", "playful"))
        fake.PlaySound.assert_called_once()
        data, flags = fake.PlaySound.call_args.args
        self.assertTrue(data.startswith(b"RIFF"))
        self.assertEqual(flags, 6)

    def test_wake_aliases(self):
        for phrase in ("hey newton", "hi newton", "hello newton"):
            with self.subTest(phrase=phrase):
                response = voice.natural_response(CommandEngine(), phrase, False, 1.0)
                self.assertEqual(response.expression, "listening")

    def test_ignores_speech_in_standby(self):
        self.assertIsNone(voice.natural_response(CommandEngine(), "you are cute", False, 1.0))

    def test_conversation_reactions(self):
        for phrase, expected in (
            ("you are cute", "playful"),
            ("i am worried", "comfort"),
            ("i passed my exam", "excited"),
            ("wow", "surprised"),
        ):
            with self.subTest(phrase=phrase):
                response = voice.natural_response(CommandEngine(), phrase, True, 1.0)
                self.assertEqual(response.expression, expected)

    def test_stop_listening_is_mute_not_ai(self):
        response = voice.natural_response(CommandEngine(), "stop listening", True, 1.0)
        self.assertTrue(response.mute)
        self.assertFalse(voice.ai_eligible("stop listening", response))

    def test_optional_ai_not_used_for_simple_commands(self):
        engine = CommandEngine()
        response = voice.natural_response(engine, "hey newton smile", False, 1.0)
        self.assertFalse(voice.ai_eligible("hey newton smile", response))
        response = voice.natural_response(engine, "you are cute", True, 2.0)
        self.assertTrue(voice.ai_eligible("you are cute", response))

if __name__ == "__main__":
    unittest.main()
