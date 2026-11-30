import datetime as dt
import sys
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/dianping-assistant/scripts"))
import environment_engine as e

class EnvironmentTest(unittest.TestCase):
    def c(self, mode="outdoor", hour=10, **kwargs):
        return e.scene_context(mode,dt.datetime(2026,11,30,hour,tzinfo=ZoneInfo("Asia/Shanghai")),39.8,116.5,**kwargs)
    def test_outdoor_sunny(self):
        c=self.c(meteo={"status":"model_data","direct_normal_irradiance":600})
        self.assertTrue(c["daylight"])
        self.assertEqual(c["direct_light"],"possible_subject_to_obstruction")
    def test_cloudy_rain(self):
        for code in (3,61):
            c=self.c(meteo={"status":"model_data","weather_code":code,"direct_normal_irradiance":20})
            self.assertEqual(c["direct_light"],"diffuse_only")
    def test_night(self):
        c=self.c(hour=21)
        self.assertIn("No sunlight",e.build_prompt(c))
        self.assertEqual(c["direct_light"],"no_direct_sun")
    def test_indoor_unknown(self):
        c=self.c("indoor",meteo={"status":"model_data","direct_normal_irradiance":600})
        self.assertIn("Unknown window orientation",e.build_prompt(c))
        self.assertEqual(c["direct_light"],"unknown")
    def test_indoor_window(self):
        c=self.c("indoor",window_bearing=180,curtain="open",meteo={"status":"model_data","direct_normal_irradiance":600})
        self.assertEqual(c["direct_light"],"possible_subject_to_obstruction")
        self.assertEqual(self.c("indoor",window_bearing=0,curtain="open")["direct_light"],"no_direct_sun")
        self.assertEqual(self.c("indoor",curtain="blackout")["direct_light"],"no_direct_sun")
    def test_source_priority(self):
        c=self.c("source",observation="night photo, warm lamp")
        self.assertIsNone(e.scene_context("source",observation="light from left")["timestamp"])
        self.assertIn("Never relight",e.build_prompt(c))
        self.assertEqual(c["direct_light"],"inherit_source")
    def test_studio(self):
        c=e.scene_context("studio",lamps=["softbox"])
        self.assertFalse(c["degraded"])
        self.assertIn("not current outdoor weather",e.build_prompt(c))
    def test_missing_metadata(self):
        c=e.scene_context("outdoor")
        self.assertTrue(c["degraded"])
        self.assertIsNone(c["sun"])
        self.assertIn("do not invent",e.build_prompt(c))
    def test_review(self):
        c=dict.fromkeys(e.CHECKS,True)
        self.assertTrue(e.validate_review(c))
        c["shadows"]=False
        self.assertFalse(e.validate_review(c))
        with self.assertRaises(ValueError): e.validate_review({"shadows":True})
    def test_invalid(self):
        with self.assertRaises(ValueError): e.scene_context("source")
        with self.assertRaises(ValueError): e.scene_context("outdoor",lat=100,lon=1)
        with self.assertRaises(ValueError): e.scene_context("outdoor",timestamp=dt.datetime.now())

    def test_venue_selfie_cli(self):
        import json
        import subprocess
        import tempfile
        engine = [sys.executable, e.__file__]
        for setting, hour, daylight in (("outdoor", 23, False), ("outdoor", 10, True), ("indoor", 23, False)):
            output = subprocess.check_output(engine + ["context", "--venue-selfie", setting,
                "--timezone", "Asia/Shanghai", "--latitude", "39.818095", "--longitude", "116.546085",
                "--time", f"2026-11-30T{hour}:20", "--offline"])
            context = json.loads(output)
            self.assertEqual(context["reference_role"], "venue_geometry")
            self.assertEqual(context["daylight"], daylight)
            self.assertIn("Relight", e.build_prompt(context))
        with tempfile.TemporaryDirectory() as tmp:
            target, review = Path(tmp)/"context.json", Path(tmp)/"review.json"
            target.write_bytes(output)
            checks = dict.fromkeys(e.CHECKS, True)
            checks.update(dict.fromkeys(("solar_shadows", "surface_reflections", "venue_geometry", "lamp_plausibility"), True))
            for observed, expected in ((False, 1), (True, 0)):
                checks["target_time"] = observed
                review.write_text(json.dumps(checks))
                result = subprocess.run(engine + ["review", "--context", target, "--file", review], capture_output=True)
                self.assertEqual(result.returncode, expected)
