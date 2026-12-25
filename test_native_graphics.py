import unittest, time
from graphics_native import render_eye, ico_sizes, ASSETS, png_dimensions
from tray_native import NativeTray,MENU
import queue
class NativeGraphicsTests(unittest.TestCase):
    def test_eye_pixels_and_dimensions(self):
        for w,h in ((1,1),(26,52),(51,102),(100,200),(180,400),(100000,100000)):
            r=render_eye(w,h,100)
            self.assertEqual(len(r.rgb),r.width*r.height*3)
            self.assertLess(r.width,500);self.assertLess(r.height,700)
            gray=r.rgb[::3]
            self.assertEqual(gray,gray[::-1])
            self.assertGreater(max(gray),0)
            self.assertTrue(r.ppm().startswith(b"P6\n"))
    def test_fade_and_glow(self):
        full=render_eye(50,100,100,16)
        fade=render_eye(50,100,100,8)
        black=render_eye(50,100,100,0)
        self.assertEqual(max(full.rgb),255);self.assertIn(max(fade.rgb),(127,128))
        self.assertEqual(max(black.rgb),0)
        no_glow=render_eye(50,100,0)
        self.assertGreater(sum(full.rgb),sum(no_glow.rgb))
    def test_dock_png_and_tray_icons(self):
        self.assertEqual(png_dimensions(ASSETS/"window-icon.png"),(256,256))
        for name in ("off","on"):
            self.assertIn((32,32),ico_sizes(ASSETS/f"tray-{name}.ico"))
        self.assertNotEqual((ASSETS/"tray-off.ico").read_bytes(),(ASSETS/"tray-on.ico").read_bytes())
    def test_notification_actions(self):
        actions={action for _,action in MENU}
        self.assertEqual(actions,{"show","hide","tasks","settings","charging","idle","off","mute","quit"})
        tray=NativeTray(queue.Queue());tray.set_mic(True);self.assertTrue(tray.mic);tray.stop();self.assertTrue(tray.stopping.is_set())
if __name__=="__main__":unittest.main()
