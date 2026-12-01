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

class DeliveryTest(unittest.TestCase):
    def test_review_must_match_selected_image(self):
        import hashlib
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            image = Path(root) / "candidate"
            image.write_bytes(b"clean")
            record = {"inspected": True, "marks": [],
                      "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                      "clean_regions": dict.fromkeys(gate.REGIONS, True)}
            self.assertEqual(gate.delivery(record, image)["action"], "DELIVER")
            record["clean_regions"]["bottom_right"] = False
            self.assertEqual(gate.delivery(record, image)["action"], "HOLD")
            record["clean_regions"]["bottom_right"] = True
            image.write_bytes(b"stale watermarked candidate")
            self.assertEqual(gate.delivery(record, image)["action"], "HOLD")

    def test_required_marks_are_deliverable_but_others_hold(self):
        import hashlib
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            image = Path(root) / "candidate"
            image.write_bytes(b"image")

            def action(kind, permission):
                return gate.delivery({
                    "inspected": True,
                    "marks": [{"kind": kind, "permission": permission, "region": "bottom_right"}],
                    "sha256": hashlib.sha256(b"image").hexdigest(),
                    "clean_regions": dict.fromkeys(gate.REGIONS, True)}, image)["action"]

            for kind in ("attribution", "provenance"):
                self.assertEqual(action(kind, "preserve"), "DELIVER")
                for permission in ("remove", "unknown", None):
                    self.assertEqual(action(kind, permission), "HOLD")
            self.assertEqual(action("scene_text", "preserve"), "DELIVER")
            for kind in ("overlay", "unknown"):
                for permission in ("remove", "unknown", "preserve"):
                    self.assertEqual(action(kind, permission), "HOLD")
