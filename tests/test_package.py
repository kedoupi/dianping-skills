import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scripts.doctor import report
from scripts.install import LEGACY_SKILLS, find_legacy_skills, install
from scripts.sync_manifest import manifest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "dianping-assistant"
EXPECTED_REFS = {
    "environment.md",
    "home-diary.md",
    "note.md",
    "resources.md",
    "review.md",
    "venue.md",
    "visual.md",
    "watermark.md",
}
EXPECTED_SCRIPTS = {
    "amap_poi.py",
    "camera_direction.py",
    "environment_engine.py",
    "home_lighting.py",
    "home_workflow.py",
    "local_repair.py",
    "scene_review.py",
    "watermark_gate.py",
}


class PackageTest(unittest.TestCase):
    def test_single_unified_skill(self):
        skills = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual([f.parent.name for f in skills], ["dianping-assistant"])
        data = skills[0].read_text(encoding="utf-8")
        self.assertTrue(data.startswith("---\n"))
        self.assertIn("name: dianping-assistant", data)
        self.assertIn("description:", data)
        self.assertNotIn("libfile_", data)

    def test_install(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "skills"
            dest.mkdir()
            for name in LEGACY_SKILLS:
                (dest / name).mkdir()
            self.assertEqual(install(dest), 1)
            self.assertEqual([p.parent.name for p in dest.glob("*/SKILL.md")], ["dianping-assistant"])
            self.assertEqual(find_legacy_skills(dest), list(LEGACY_SKILLS))
            for name in LEGACY_SKILLS:
                self.assertTrue((dest / name).is_dir())
            with self.assertRaises(FileExistsError):
                install(dest)

    def test_install_cli_with_all_four_legacy_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "skills"
            for name in ("dianping-assistant", *LEGACY_SKILLS):
                folder = dest / name
                folder.mkdir(parents=True)
                (folder / "marker.txt").write_text(name, encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k in ("PYTHONDONTWRITEBYTECODE", "PATH", "SYSTEMROOT")}
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/install.py"), "--target", str(dest)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Existing skills not modified: dianping-assistant", proc.stderr)
            self.assertIn("legacy skill folders left untouched", proc.stderr)
            for name in LEGACY_SKILLS:
                self.assertIn(name, proc.stderr)
                self.assertEqual((dest / name / "marker.txt").read_text(encoding="utf-8"), name)
            self.assertEqual((dest / "dianping-assistant" / "marker.txt").read_text(encoding="utf-8"), "dianping-assistant")

    def test_doc_links_and_skill_paths(self):
        doc_files = [
            ROOT / "AGENTS.md",
            ROOT / "README.md",
            ROOT / "README.en.md",
            ROOT / "README.zh-CN.md",
            ROOT / "workflows" / "overview.md",
            *(
                p
                for p in sorted((ROOT / "docs").rglob("*.md"))
                if (ROOT / "docs" / "assets") not in p.parents
            ),
        ]
        for md in doc_files:
            text = md.read_text(encoding="utf-8")
            for raw_target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                target = raw_target.strip().split()[0].strip("<>")
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                path_part = target.split("#", 1)[0]
                if not path_part:
                    continue
                resolved = (md.parent / path_part).resolve()
                self.assertTrue(resolved.exists(), f"Broken doc link {raw_target!r} in {md.relative_to(ROOT)}")
            for raw_skill_path in re.findall(r"(?<![a-zA-Z0-9_/-])(?<!\]\()(skills/[a-zA-Z0-9_./-]+)", text):
                rel = raw_skill_path.rstrip("./")
                if rel.startswith("skills/dianping-assistant/assets"):
                    continue
                self.assertTrue((ROOT / rel).exists(), f"Missing path {raw_skill_path!r} in {md.relative_to(ROOT)}")

    def test_doctor(self):
        self.assertIn("AMAP_WEB_SERVICE_KEY", report())

    def test_no_private_assets(self):
        for f in (ROOT / "skills").rglob("*"):
            self.assertNotIn(f.suffix, {".webp", ".jpg", ".png", ".json"})

    def test_no_broken_or_cross_skill_references(self):
        for md in sorted(SKILL_DIR.rglob("*.md")):
            text = md.read_text(encoding="utf-8")
            self.assertNotIn("../", text, f"Unexpected cross-skill path in {md}")
            for ref in re.findall(r"(?:references|scripts)/[a-zA-Z0-9_.-]*[a-zA-Z0-9_-]", text):
                self.assertTrue((SKILL_DIR / ref).is_file(), f"Missing {ref} referenced in {md}")

    def test_no_cross_skill_python_imports(self):
        for py in sorted((SKILL_DIR / "scripts").glob("*.py")):
            text = py.read_text(encoding="utf-8")
            self.assertNotIn("parents[2]", text, f"Unexpected parent traversal in {py}")
            for legacy in LEGACY_SKILLS:
                self.assertNotIn(legacy, text, f"Legacy skill name {legacy} in {py}")

    def test_manifest_self_contained(self):
        entries = set(manifest(ROOT))
        expected = (
            {"skills/dianping-assistant/SKILL.md"}
            | {f"skills/dianping-assistant/references/{name}" for name in EXPECTED_REFS}
            | {f"skills/dianping-assistant/scripts/{name}" for name in EXPECTED_SCRIPTS}
        )
        self.assertEqual(entries, expected)


if __name__ == "__main__":
    unittest.main()
