"""Automated native UI smoke test. No audio capture, no network, no user data."""
import time
import sys
import queue
from tray_native import NativeTray
from unittest.mock import patch
import tkinter as tk
import focus_ui

def run(Newton, module):
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *e:errors.append(e)
    app=None
    with patch.object(module,"load_settings",return_value=module.DEFAULT_SETTINGS.copy()), \
         patch.object(module,"interactive_desktop",return_value=True), \
         patch.object(focus_ui,"read_state",return_value={}), \
         patch.object(focus_ui,"atomic_store"), \
         patch.object(Newton,"start_tray"):
        try:
            app=Newton(root)
            root.update()
            u=app.focus_ui
            u.model.sound=False
            u.model.add("First test",.1);u.model.add("Second test",.2)
            u.tasks_window();root.update();assert u.window is not None
            u.window.destroy();u.window=None
            u.start();root.update();assert u.active and app.full
            u.last_phrase_at=time.monotonic()-2
            u.draw(time.monotonic());root.update_idletasks()
            assert app.canvas.find_withtag("focus")
            if sys.platform=="win32":
                assert any("cormorant garamond" in f.actual("family").casefold() for f,_ in u.fonts.values()),"Bundled font unavailable"
            u.model.finish(time.monotonic()-3.9)
            u.draw(time.monotonic());root.update_idletasks()
            assert len(app.canvas.find_withtag("focus"))>=3
            u.model.celebration_started=time.monotonic()-8
            u.tick(time.monotonic());assert u.model.current.text=="Second test"
            u.pause();root.update();assert not u.active
            assert not app.voice_active and not app.voice_starting
            assert not errors,errors
        finally:
            if app is not None:app.close()
            else:root.destroy()
    if sys.platform=="win32":
        # Verify the replacement native notification icon, without microphone access.
        events=queue.Queue();tray=NativeTray(events)
        try:
            assert tray.start()
            assert events.get(timeout=8)=="ready","Native notification icon unavailable"
            tray.set_mic(False)
        finally:
            tray.stop()
            if tray.thread:tray.thread.join(5)
        assert tray.thread and not tray.thread.is_alive(),"Native notification thread did not close"
