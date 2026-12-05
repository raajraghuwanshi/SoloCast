"""
Unit and integration tests for SoloCast HDMI.
"""
import unittest
import ctypes
from ctypes import wintypes
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solocast

class TestSoloCast(unittest.TestCase):
    def test_dwm_structures(self):
        props = solocast.DWM_THUMBNAIL_PROPERTIES()
        props.dwFlags = solocast.DWM_TNP_RECTDESTINATION | solocast.DWM_TNP_VISIBLE
        props.rcDestination = wintypes.RECT(0, 0, 1920, 1080)
        props.fVisible = True
        self.assertEqual(props.rcDestination.right, 1920)
        self.assertEqual(props.rcDestination.bottom, 1080)

    def test_app_categories(self):
        icon, cat = solocast.get_app_category_icon("chrome.exe", "Google Slides")
        self.assertEqual(cat, "Presentation")
        
        icon, cat = solocast.get_app_category_icon("chrome.exe", "Antigravity Chat")
        self.assertEqual(cat, "Browser")

        icon, cat = solocast.get_app_category_icon("POWERPNT.EXE", "Sales Deck.pptx")
        self.assertEqual(cat, "Presentation")

        icon, cat = solocast.get_app_category_icon("vlc.exe", "Intro Movie.mp4")
        self.assertEqual(cat, "Media / Video")

        icon, cat = solocast.get_app_category_icon("Code.exe", "solocast.py")
        self.assertEqual(cat, "Developer")

    def test_monitors_detection(self):
        monitors = solocast.get_monitors()
        self.assertGreaterEqual(len(monitors), 1)
        m = monitors[0]
        self.assertIn('handle', m)
        self.assertIn('device', m)
        self.assertIn('width', m)
        self.assertIn('height', m)
        self.assertGreater(m['width'], 0)
        self.assertGreater(m['height'], 0)

    def test_aspect_ratio_math(self):
        # Dest is 1920x1080 (16:9)
        # Source is 1000x1000 (1:1)
        dest_w, dest_h = 1920, 1080
        src_w, src_h = 1000, 1000
        scale = min(dest_w / src_w, dest_h / src_h)
        render_w = int(src_w * scale)
        render_h = int(src_h * scale)
        render_x = (dest_w - render_w) // 2
        render_y = (dest_h - render_h) // 2
        
        self.assertEqual(scale, 1.08)
        self.assertEqual(render_h, 1080)
        self.assertEqual(render_w, 1080)
        self.assertEqual(render_x, (1920 - 1080) // 2)
        self.assertEqual(render_y, 0)

if __name__ == "__main__":
    unittest.main()
