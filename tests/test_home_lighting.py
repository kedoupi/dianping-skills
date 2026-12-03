import datetime as dt
import importlib.util
from pathlib import Path
from zoneinfo import ZoneInfo
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts/home_lighting.py"
spec = importlib.util.spec_from_file_location("home_lighting", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class LightingTest(unittest.TestCase):
    def context(self, hour, room="living", curtain="open", lamps=(), door=False, weather=None):
        t = dt.datetime(2026,11,30,hour,tzinfo=ZoneInfo("Asia/Shanghai"))
        return m.context(t,39.8,116.5,room,curtain,lamps,door,weather or {"status":"test_fixture","direct_normal_irradiance":500})
    def test_solar(self):
        morning,noon,night = [self.context(h)["sun"] for h in (9,12,21)]
        self.assertTrue(90 < morning["azimuth_deg"] < 180)
        self.assertTrue(20 < noon["elevation_deg"] < 35)
        self.assertLess(night["elevation_deg"],0)
    def test_window_projection(self):
        self.assertEqual(self.context(12)["direct_light"],"possible_subject_to_external_obstruction")
        self.assertEqual(self.context(12,curtain="blackout")["direct_light"],"blocked_or_diffused")
        self.assertFalse(self.context(12,curtain="blackout")["diffuse_window_light_possible"])
        self.assertEqual(self.context(12,curtain="sheer")["direct_light"],"blocked_or_diffused")
    def test_windowless_rooms(self):
        for r in ("bathroom","wardrobe","dining"):
            x=self.context(12,room=r,door=True)
            self.assertFalse(x["diffuse_window_light_possible"])
            self.assertTrue(x["indirect_door_light_possible"])
            self.assertEqual(x["direct_light"],"blocked_or_diffused")
    def test_night(self):
        x=self.context(21,room="bedroom",lamps=("bedside",))
        self.assertFalse(x["daylight"])
        self.assertEqual([l["id"] for l in x["active_lamps"]],["bedside"])
    def test_invalid_lamp(self):
        with self.assertRaises(ValueError): self.context(12,lamps=("not_real",))
    def test_unknown_weather(self):
        x=self.context(12,weather={"status":"unavailable"})
        self.assertEqual(x["direct_light"],"geometrically_possible_weather_unknown")
    def test_orientation_override(self):
        t=dt.datetime(2026,11,30,9,tzinfo=ZoneInfo("Asia/Shanghai"))
        rooms={**m.ROOMS,"living":{**m.ROOMS["living"],"windows":[0]}}
        x=m.context(t,39.8,116.5,"living","open",[],False,{"status":"test_fixture","direct_normal_irradiance":500},rooms)
        self.assertEqual(x["direct_light"],"blocked_or_diffused")
    def test_weather_failure(self):
        with patch("environment_engine.urlopen",side_effect=OSError("offline")):
            x=m.weather(dt.datetime(2026,11,30,12,tzinfo=ZoneInfo("Asia/Shanghai")),39.8,116.5,"Asia/Shanghai")
        self.assertEqual(x["status"],"unavailable")
