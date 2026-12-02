import unittest
import tempfile
from pathlib import Path
from scripts.install import install
from scripts.doctor import report

ROOT = Path(__file__).resolve().parents[1]
class PackageTest(unittest.TestCase):
    def test_four_skills(self):
        skills = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 4)
        for f in skills:
            data = f.read_text(encoding="utf-8")
            self.assertTrue(data.startswith("---\n"))
            self.assertIn("name: " + f.parent.name, data)
            self.assertIn("description:", data)
            self.assertNotIn("libfile_", data)
    def test_install(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "skills"
            self.assertEqual(install(dest), 4)
            self.assertEqual(len(list(dest.glob("*/SKILL.md"))), 4)
            with self.assertRaises(FileExistsError):
                install(dest)
    def test_doctor(self):
        self.assertIn("AMAP_WEB_SERVICE_KEY", report())
    def test_no_private_assets(self):
        for f in (ROOT / "skills").rglob("*"):
            self.assertNotIn(f.suffix, {".webp", ".jpg", ".png", ".json"})
if __name__ == "__main__":
    unittest.main()
