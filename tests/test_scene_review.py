import importlib.util
import tempfile
import unittest
from pathlib import Path

script = Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts/scene_review.py"
spec = importlib.util.spec_from_file_location("scene_review", script)
scene_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene_review)


class SceneReviewTest(unittest.TestCase):
    def test_interactions_and_stale_results(self):
        for object_name in ("flower", "broom", "pan", "book", "dog", "cup", "shirt", "mirror"):
            with self.subTest(object=object_name), tempfile.TemporaryDirectory() as folder:
                image = Path(folder) / "output"
                image.write_bytes(b"first")
                scene = {"subjects": {"hand": "skin", object_name: object_name},
                         "relations": [["hand", "touches", object_name]]}
                expected = scene_review.template(scene, image)
                actual = dict(expected, checks=dict.fromkeys(expected["checks"], True))
                self.assertTrue(scene_review.passed(expected, actual))
                image.write_bytes(b"repaired")
                self.assertFalse(scene_review.passed(scene_review.template(scene, image), actual))
                scene["subjects"]["table"] = "wood"
                self.assertFalse(scene_review.passed(scene_review.template(scene, image), actual))
                del actual["checks"][next(iter(actual["checks"]))]
                self.assertFalse(scene_review.passed(expected, actual))
