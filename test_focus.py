import json, math, random, tempfile, unittest
from pathlib import Path
from focus_core import Focus, PHRASES, clock_text, valid_duration, read_state, atomic_store
from graphics_native import png_dimensions, ASSETS

class FocusTests(unittest.TestCase):
    def test_phrase_set_and_punctuation(self):
        self.assertEqual(len(PHRASES),490)
        self.assertEqual(len({p.casefold() for p in PHRASES}),490)
        self.assertTrue(all(p.replace(" ","").isalpha() for p in PHRASES))

    def test_deck_across_reopen(self):
        m=Focus(rng=random.Random(4));seen=[m.next_phrase() for _ in range(200)]
        self.assertEqual(seen[0],"FOCUS");m=Focus(m.state(),random.Random(5))
        seen.extend(m.next_phrase() for _ in range(290))
        self.assertEqual(set(seen),set(PHRASES));self.assertEqual(len(seen),len(set(seen)))
        self.assertNotEqual(m.next_phrase(),seen[-1])

    def test_timed_advance_not_false_completion(self):
        m=Focus();m.add("first",.1);m.add("second",.2)
        self.assertTrue(m.start(0));self.assertEqual(clock_text(m.remaining(0)),"00:06")
        self.assertEqual(m.remaining(6),0);self.assertTrue(m.finish(6))
        self.assertTrue(m.tasks[0].elapsed);self.assertFalse(m.tasks[0].done)
        self.assertEqual(m.phase,"celebration");self.assertTrue(m.start(13.7));self.assertEqual(m.current.text,"second")
        self.assertEqual(clock_text(m.remaining(13.7)),"00:12")
        self.assertTrue(m.finish(25.7));self.assertFalse(m.start(33.4));self.assertEqual(m.phase,"idle")

    def test_pause_and_resume(self):
        m=Focus();m.add("study",1);m.start(100);m.pause(113)
        self.assertEqual(m.tasks[0].remaining,47);m.start(200)
        self.assertEqual(clock_text(m.remaining(200)),"00:47")
        m.pause(247);self.assertTrue(m.tasks[0].elapsed)

    def test_manual_completion(self):
        m=Focus();m.add("study",1);m.start(0);m.check(m.current,True,4)
        self.assertEqual(m.phase,"celebration");self.assertTrue(m.tasks[0].done)
        m.reset(m.tasks[0]);self.assertEqual(m.tasks[0].remaining,60);self.assertFalse(m.tasks[0].elapsed)

    def test_invalid_duration(self):
        for n in ["", "nan", "inf", -1,0,721]:
            with self.assertRaises(ValueError):valid_duration(n)
        self.assertEqual(valid_duration(.1),6);self.assertEqual(valid_duration(720),43200)

    def test_invalid_state_bounded(self):
        raw={"tasks":[{"text":"x","seconds":6,"remaining":10**500},{"text":"y","seconds":6,"remaining":float("nan")},{"text":"bad","seconds":-1}],"deck":[1,1],"last":1}
        m=Focus(raw);self.assertEqual(len(m.tasks),2);self.assertEqual(m.tasks[0].remaining,6);self.assertEqual(m.deck,[])

    def test_atomic_storage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"focus.json";m=Focus();m.add("study",25);m.start(100)
            atomic_store(m.state(110),p);loaded=Focus(read_state(p));self.assertEqual(loaded.tasks[0].remaining,1490)
            p.write_text("{");self.assertEqual(read_state(p),{})
            p.write_text("x"*140000);self.assertEqual(read_state(p),{})

    def test_dock_rasters(self):
        for n in ("mic","full","auto","mood","tasks","focus","settings"):
            self.assertEqual(png_dimensions(ASSETS/f"dock-{n}.png"),(42,42))

if __name__=="__main__":unittest.main()
