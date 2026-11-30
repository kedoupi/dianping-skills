import unittest
import importlib.util
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"skills/dianping-assistant/scripts/camera_direction.py"
s=importlib.util.spec_from_file_location("camera_direction",p)
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class CameraTest(unittest.TestCase):
    def test_table_low(self):
        self.assertEqual(m.select_camera("table","low")["mode"],"friend")
        self.assertEqual(m.select_camera("table","low")["gaze"],"off-camera")
    def test_entrance(self):
        self.assertEqual(m.select_camera("entrance")["mode"],"selfie")
    def test_explicit(self):
        self.assertEqual(m.select_camera("table","low",explicit="selfie")["mode"],"selfie")
    def test_cafe(self):
        self.assertEqual(m.select_camera("cafe")["mode"],"friend")
    def test_space(self):
        self.assertEqual(m.select_camera("table",room=False)["mode"],"selfie")
    def test_busy_limited(self):
        self.assertEqual(m.select_camera("table",activity="hands_busy",room=False)["mode"],"fixed")
