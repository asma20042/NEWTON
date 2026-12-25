"""Local-only timed focus state, independent of the desktop and audio."""
from dataclasses import dataclass
import json, math, os, random, tempfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
PHRASES = tuple(json.loads((ASSETS / "phrases.json").read_text(encoding="utf-8")))
DATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "NEWTON" / "focus.json"
MAX_FILE = 128 * 1024
MAX_TASKS = 100

@dataclass
class Task:
    text: str
    seconds: int
    remaining: float
    done: bool = False
    elapsed: bool = False

def valid_duration(minutes):
    n = float(minutes)
    if not math.isfinite(n) or not .1 <= n <= 720:
        raise ValueError("Use 0.1 to 720 minutes.")
    return max(6, round(n * 60))

def read_state(path=DATA):
    try:
        if path.stat().st_size > MAX_FILE: return {}
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}

def atomic_store(value, path=DATA):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix="focus-", suffix=".tmp", delete=False) as f:
            tmp = Path(f.name)
            json.dump(value, f, ensure_ascii=False, allow_nan=False)
        os.replace(tmp, path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

class Focus:
    """States are idle, work, celebration. Clock is injected by the caller."""
    def __init__(self, raw=None, rng=None):
        raw = raw if isinstance(raw, dict) else {}
        self.tasks = []
        for v in raw.get("tasks", [])[:MAX_TASKS] if isinstance(raw.get("tasks"), list) else []:
            if not isinstance(v, dict): continue
            text, seconds = v.get("text"), v.get("seconds")
            if not isinstance(text, str) or not text.strip() or type(seconds) is not int or not 6 <= seconds <= 43200: continue
            rem = v.get("remaining", seconds)
            if type(rem) not in (int,float) or (type(rem) is float and not math.isfinite(rem)): rem = seconds
            rem = max(0, min(seconds, rem))
            self.tasks.append(Task(text[:160], seconds, rem, v.get("done") is True, v.get("elapsed") is True or rem == 0))
        self.rng = rng or random.Random()
        self.deck = raw.get("deck", [])
        self.last = raw.get("last", -1)
        if type(self.last) is not int or not -1 <= self.last < len(PHRASES): self.last = -1
        if not isinstance(self.deck, list) or len(self.deck) > len(PHRASES) or any(type(x) is not int or not 0<=x<len(PHRASES) for x in self.deck) or len(set(self.deck)) != len(self.deck) or self.last in self.deck: self.deck=[]
        self.deck = list(self.deck)
        self.presented = raw.get("presented") is True
        self.sound = raw.get("sound", True) is not False
        self.phase = "idle"; self.current = None; self.deadline = 0; self.started = 0
        self.celebration_started = 0
        self.phrase = ""

    def state(self, now=None):
        tasks = [vars(t).copy() for t in self.tasks]
        if self.phase == "work" and now is not None and self.current is not None:
            for t, v in zip(self.tasks,tasks):
                if t is self.current: v["remaining"] = self.remaining(now)
        return {"tasks":tasks,"deck":self.deck.copy(),"last":self.last,"presented":self.presented,"sound":self.sound}

    def add(self,text,minutes):
        text = text.strip()[:160]
        if not text: raise ValueError("Enter a task.")
        if len(self.tasks)>=MAX_TASKS: raise ValueError("Task limit reached.")
        seconds = valid_duration(minutes)
        self.tasks.append(Task(text,seconds,seconds))

    def next_task(self):
        return next((t for t in self.tasks if not t.done and not t.elapsed),None)

    def next_phrase(self):
        if not self.deck:
            self.deck=list(range(len(PHRASES))); self.rng.shuffle(self.deck)
            if self.deck[-1]==self.last: self.deck[0],self.deck[-1]=self.deck[-1],self.deck[0]
        if not self.presented and 0 in self.deck:
            i=self.deck.index(0);self.deck[i],self.deck[-1]=self.deck[-1],self.deck[i]
        self.last=self.deck.pop();self.presented=True;return PHRASES[self.last]

    def start(self,now):
        task=self.next_task()
        if task is None: self.phase="idle";self.current=None;return False
        self.current=task;self.phase="work";self.started=now;self.deadline=now+max(.01,task.remaining);self.phrase=self.next_phrase()
        return True

    def remaining(self,now):
        return max(0,self.deadline-now) if self.phase=="work" else 0

    def finish(self,now,checked=False):
        if self.phase!="work" or self.current is None:return False
        self.current.remaining=0;self.current.elapsed=True
        if checked:self.current.done=True
        self.current=None;self.phase="celebration";self.celebration_started=now
        return True

    def pause(self,now):
        if self.phase=="work" and self.current is not None:
            self.current.remaining=self.remaining(now)
            if self.current.remaining<=0:self.current.elapsed=True
        self.current=None;self.phase="idle"

    def reset(self,task):
        task.elapsed=False;task.done=False;task.remaining=task.seconds

    def check(self,task,done,now):
        if task is self.current and done:self.finish(now,True)
        else:
            task.done=bool(done)
            if not done:self.reset(task)

def clock_text(seconds):
    n=math.ceil(max(0,seconds)); h,m=divmod(n,3600);m,s=divmod(m,60)
    return f"{h:02}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"
