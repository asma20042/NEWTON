import io
import json
import queue
import stat
import sys
import tempfile
import threading
import time
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import newton
import setup_model as setup
import voice_service as voice

class SecurityTests(unittest.TestCase):
    def archive(self, extra=None, missing=False):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            for path in setup.REQUIRED[:-1] if missing else setup.REQUIRED:
                z.writestr(setup.NAME + "/" + path, b"model data")
            if extra:
                z.writestr(extra, b"bad")
        data.seek(0)
        return zipfile.ZipFile(data)

    def test_good_archive(self):
        with self.archive() as z:
            self.assertEqual(len(setup.validate_archive(z)), len(setup.REQUIRED))

    def test_extract_valid_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            wd=Path(tmp)
            with self.archive() as z, zipfile.ZipFile(wd/"m.zip","w") as output:
                for item in z.infolist():
                    output.writestr(item,z.read(item))
            self.assertTrue(setup.complete(setup.extract_model(wd/"m.zip",wd)))

    def test_model_hash_accepts_only_pinned_sha256(self):
        setup.require_archive_hash(setup.EXPECTED_SHA256)
        with self.assertRaises(ValueError):
            setup.require_archive_hash("0" * 64)

    def test_existing_model_content_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            archive = work / "model.zip"
            with self.archive() as z, zipfile.ZipFile(archive, "w") as output:
                for item in z.infolist():
                    output.writestr(item, z.read(item))
            target = setup.extract_model(archive, work)
            setup.verify_installed(archive, target)
            changed = target / setup.REQUIRED[0]
            changed.write_bytes(b"other data")
            with self.assertRaises(ValueError):
                setup.verify_installed(archive, target)

    def test_missing_model_files(self):
        with self.archive(missing=True) as z:
            with self.assertRaises(ValueError): setup.validate_archive(z)

    def test_path_traversal(self):
        for path in ("../escape",setup.NAME+"/../escape","/absolute",
                     setup.NAME+"/..\\escape",setup.NAME+"/a:stream",
                     setup.NAME+"/CON.txt",setup.NAME+"/file. ",
                     setup.NAME+"/a?b"):
            with self.subTest(path=path), self.archive(path) as z:
                with self.assertRaises(ValueError): setup.validate_archive(z)

    def test_symlink(self):
        symlink = zipfile.ZipInfo(setup.NAME+"/link")
        symlink.create_system=3
        symlink.external_attr=(stat.S_IFLNK | 0o777)<<16
        with self.archive(symlink) as z:
            with self.assertRaises(ValueError): setup.validate_archive(z)

    def test_case_collision(self):
        with self.archive(setup.NAME+"/AM/FINAL.MDL") as z:
            with self.assertRaises(ValueError): setup.validate_archive(z)

    def test_size_limit(self):
        with self.archive() as z, patch.object(setup,"MAX_EXTRACT",1):
            with self.assertRaises(ValueError): setup.validate_archive(z)

    def test_model_redirect_official_only(self):
        handler=setup.OfficialRedirect()
        for address in ("http://alphacephei.com/test","https://example.com/model.zip",
                        "https://alphacephei.com@evil.example/a"):
            with self.assertRaises(ValueError):
                handler.redirect_request(None,None,302,"",{},address)

    def test_settings_defaults_and_bounds(self):
        self.assertFalse(newton.DEFAULT_SETTINGS["local_ai"])
        valid=newton.sanitize_settings({"eye_size":99999,"glow":-56,"idle_seconds":0,"local_ai":"true"})
        self.assertEqual(valid["eye_size"],160)
        self.assertEqual(valid["glow"],0)
        self.assertEqual(valid["idle_seconds"],15)
        self.assertFalse(valid["local_ai"])

    def test_settings_file_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"settings.json"
            path.write_text("x"*17000)
            self.assertEqual(newton.load_settings(path),newton.DEFAULT_SETTINGS)
            newton.save_settings({"local_ai":True},path)
            self.assertTrue(newton.load_settings(path)["local_ai"])
            self.assertEqual(list(Path(tmp).glob("*.tmp")),[])

    def test_local_ai_no_redirect_or_proxy(self):
        ai=voice.LocalEmotionAI()
        self.assertEqual(voice.AI_URL,"http://127.0.0.1:11434")
        self.assertIsNone(voice.NoRedirect().redirect_request(None,None,302,"",{},"https://evil.example"))
        with self.assertRaises(ValueError): ai.request("https://evil.example")
        with patch.object(ai,"request",return_value={"models":[{"name":voice.AI_MODEL,"remote_host":"remote"}]}):
            self.assertFalse(ai.detect())

    def test_ai_output_allowlist(self):
        ai=voice.LocalEmotionAI(); ai.enabled=True
        safe=voice.Response("I heard you.","curious")
        with patch.object(ai,"request",return_value={"message":{"content":'{"reaction":"run powershell"}'}}):
            self.assertEqual(ai.classify("test",safe),safe)
        with patch.object(ai,"request",return_value={"message":{"content":'{"reaction":"playful"}'}}):
            self.assertEqual(ai.classify("test",safe).expression,"playful")

    def test_model_path_is_relative_to_source_not_working_directory(self):
        self.assertTrue(voice.MODEL_PATH.is_absolute())
        self.assertEqual(voice.MODEL_PATH, Path(voice.__file__).resolve().parent / "models" / "vosk-model-small-en-us-0.15")

    def test_model_argument_handles_unicode_project_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "NEWTON — تجريبي"
            target = project / "models" / "vosk-model-small-en-us-0.15"
            target.mkdir(parents=True)
            argument = voice.model_argument(target, project)
            self.assertTrue(argument.isascii())
            self.assertEqual((project / argument).resolve(), target.resolve())
            other = Path(tmp) / "unrelated"
            other.mkdir()
            # Do not silently select a model from a different working directory.
            self.assertEqual(voice.model_argument(target, other), str(target.resolve()))

    def test_mic_requires_opt_in_and_stops_when_locked(self):
        events=queue.Queue(); opened=threading.Event(); closed=threading.Event()
        unlocked=threading.Event(); unlocked.set()
        class Stream:
            def __init__(self,**kwargs): pass
            def start(self): opened.set()
            def close(self): closed.set()
        class AI:
            enabled=False
            def detect(self): raise AssertionError("Default mode must not connect to Ollama")
        sd=types.SimpleNamespace(query_devices=lambda *a:{"default_samplerate":16000},RawInputStream=Stream)
        def load_model(path):
            self.assertEqual(Path(path).resolve(), voice.MODEL_PATH.resolve())
            return object()
        log_levels = []
        vosk=types.SimpleNamespace(Model=load_model,KaldiRecognizer=lambda *a:object(),SetLogLevel=log_levels.append)
        with tempfile.TemporaryDirectory() as tmp, patch.object(voice,"MODEL_PATH",Path(tmp)), patch.dict(sys.modules,{"sounddevice":sd,"vosk":vosk}),patch.object(voice,"LocalEmotionAI",AI),patch.object(voice,"interactive_desktop",unlocked.is_set):
            service=voice.VoiceService(events)
            self.assertFalse(opened.is_set())
            self.assertFalse(service.use_local_ai)
            service.start()
            self.assertTrue(opened.wait(2))
            self.assertEqual(log_levels, [-1])
            self.assertFalse(service.start())
            unlocked.clear()
            self.assertTrue(closed.wait(2))
            service.thread.join(2)
            self.assertFalse(service.thread.is_alive())
            self.assertFalse(any(k=="error" for k,v in events.queue))

    def test_conversation_timeout_and_rewake(self):
        events = queue.Queue()
        opened = threading.Event()
        callbacks = []
        recognizers = []
        class Stream:
            def __init__(self, **kwargs): callbacks.append(kwargs["callback"])
            def start(self): opened.set()
            def close(self): pass
        class Recognizer:
            def __init__(self, *args):
                recognizers.append(len(args))
            def AcceptWaveform(self, block):
                self.text = block.decode("ascii")
                return True
            def Result(self):
                return json.dumps({"text": self.text})
        class AI:
            enabled = False
            def clear(self): pass
        class Laugh:
            def __init__(self, rate): pass
            def feed(self, block): return False
        sd = types.SimpleNamespace(query_devices=lambda *a: {"default_samplerate": 16000}, RawInputStream=Stream)
        vosk = types.SimpleNamespace(Model=lambda p: object(), KaldiRecognizer=Recognizer, SetLogLevel=lambda x: None)
        def wait_event(key, value, timeout=2):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                try:
                    item = events.get(timeout=max(.001, deadline-time.monotonic()))
                except queue.Empty:
                    break
                if item == (key, value):
                    return
                if item[0] == "error":
                    self.fail(str(item))
            self.fail("Missing event: " + repr((key, value)))
        with tempfile.TemporaryDirectory() as tmp, patch.object(voice, "MODEL_PATH", Path(tmp)), patch.dict(sys.modules, {"sounddevice": sd, "vosk": vosk}), patch.object(voice, "LocalEmotionAI", AI), patch.object(voice, "LaughDetector", Laugh), patch.object(voice, "interactive_desktop", return_value=True), patch.object(voice, "play_robot_sound"), patch.object(voice, "CONVERSATION_TIMEOUT", .5):
            service = voice.VoiceService(events)
            service.start()
            try:
                self.assertTrue(opened.wait(2))
                wait_event("mic", True)
                def send(text):
                    callbacks[0](text.encode("ascii"), 0, None, None)
                send("hey newton")
                wait_event("status", "Listening continuously")
                # Accepted conversational speech renews the inactivity deadline.
                time.sleep(.2)
                send("you are cute")
                wait_event("speech", "you are cute")
                renewed_at = time.monotonic()
                wait_event("reply", "Conversation paused. Say Hey Newton to resume.")
                self.assertGreaterEqual(time.monotonic() - renewed_at, .45)
                self.assertEqual(recognizers[-1], 3)
                send("you are cute")
                time.sleep(.2)
                self.assertFalse(any(k == "speech" for k, v in list(events.queue)))
                send("hey newton")
                wait_event("status", "Listening continuously")
                self.assertEqual(recognizers[-1], 2)
            finally:
                service.stop()
                service.thread.join(2)
            self.assertFalse(service.thread.is_alive())

    def test_ambient_policy(self):
        self.assertIsNone(newton.ambient_action("off",(100,1,True),False,None,None))
        self.assertIsNone(newton.ambient_action("charging",(100,1,False),False,None,None))
        self.assertEqual(newton.ambient_action("charging",(100,1,True),False,None,None),"enter")
        self.assertEqual(newton.ambient_action("charging",(0,2,True),True,1,None),"exit")

    def test_eye_allocation_bounded(self):
        if newton.Image is None: self.skipTest("Pillow not installed")
        eye=newton.render_eye(100000,100000,100000)
        self.assertLess(eye.width, 500)
        self.assertLess(eye.height, 700)

if __name__=="__main__": unittest.main()
