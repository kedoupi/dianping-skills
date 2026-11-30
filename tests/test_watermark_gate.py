import unittest
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("gate", Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts/watermark_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class WatermarkTest(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(gate.decide({"inspected": True, "marks": []})["action"], "PASS")
    def test_uninspected(self):
        self.assertEqual(gate.decide({})["action"], "INSPECT")
    def test_mixed(self):
        marks = [{"kind": k, "permission": p, "region": k} for k,p in [("overlay","remove"),("attribution","remove"),("provenance","remove"),("scene_text","remove"),("unknown","unknown")]]
        result = gate.decide({"inspected":True,"marks":marks})
        self.assertEqual(result["action"], "REPAIR")
        self.assertEqual(result["repair"], ["overlay"])
        self.assertEqual(len(result["preserve"]), 4)
    def test_no_permission(self):
        self.assertEqual(gate.decide({"inspected":True,"marks":[{"kind":"overlay","permission":"unknown","region":"bottom"}]})["action"], "PASS")
