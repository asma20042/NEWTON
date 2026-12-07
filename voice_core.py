"""Voice command logic, isolated from microphone and desktop UI."""
import re
from dataclasses import dataclass
from datetime import datetime

WAKE = re.compile(r"^(?:(?:hey|okay|ok)\s+)?newton(?:\s+|$)")
GRAMMAR = [
    "hey newton", "newton", "okay newton", "hey newton hello", "hey newton what time is it",
    "hey newton how are you", "hey newton who are you", "hey newton go to sleep",
    "hey newton wake up", "hey newton smile", "hey newton thank you", "hey newton stop listening",
    "hello", "hi", "what time is it", "what is the time", "how are you",
    "who are you", "what is your name", "go to sleep", "sleep", "wake up", "smile",
    "thank you", "stop listening", "[unk]",
]

@dataclass(frozen=True)
class Response:
    text: str
    expression: str = "idle"
    mute: bool = False

class CommandEngine:
    def __init__(self):
        self.armed_until = -1.0

    def handle(self, text: str, now: float) -> Response | None:
        text = " ".join(re.findall(r"[a-z]+", text.lower()))
        if not text or "unk" in text.split():
            return None
        match = WAKE.match(text)
        if match:
            text = text[match.end():].strip()
            self.armed_until = now + 10
            if not text:
                return Response("I'm here. What can I do for you?", "listening")
        elif now > self.armed_until:
            return None
        self.armed_until = -1
        if text in ("hello", "hi"):
            return Response("Hello! It's nice to hear you.", "happy")
        if text in ("what time is it", "what is the time"):
            return Response("It's " + datetime.now().strftime("%I:%M %p").lstrip("0") + ".")
        if text == "how are you":
            return Response("I'm doing well. Ready when you need me.", "happy")
        if text in ("who are you", "what is your name"):
            return Response("I'm Newton, your private desktop companion.")
        if text in ("go to sleep", "sleep"):
            return Response("Good night. Say hey Newton to wake me.", "sleeping")
        if text == "wake up":
            return Response("I'm awake!", "happy")
        if text == "smile":
            return Response("Of course!", "happy")
        if text == "thank you":
            return Response("You're welcome.", "happy")
        if text == "stop listening":
            return Response("Microphone off.", "idle", True)
        return Response("I don't know that command yet. Try asking for the time.")
