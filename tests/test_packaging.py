import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import (
    MODULE_ORDER,
    SKILL_NAME,
    build_private_zip,
    build_public_zip,
    build_web_instructions,
    collect_overlay_entries,
)

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PUBLIC_ENTRIES = sorted(
    [f"{SKILL_NAME}/SKILL.md"]
    + [f"{SKILL_NAME}/references/{name}" for name in MODULE_ORDER]
    + [
        f"{SKILL_NAME}/scripts/{name}"
        for name in (
            "amap_poi.py",
            "camera_direction.py",
            "environment_engine.py",
            "home_lighting.py",
            "home_workflow.py",
            "local_repair.py",
            "scene_review.py",
            "watermark_gate.py",
        )
    ]
)


class PackagingTest(unittest.TestCase):
    def test_build_public_zip_deterministic_and_clean(self):
        with tempfile.TemporaryDirectory() as d:
            zip_a = Path(d) / "a.zip"
            zip_b = Path(d) / "b.zip"
            info = build_public_zip(ROOT, zip_a)
            build_public_zip(ROOT, zip_b)
            self.assertEqual(info["count"], 17)
            self.assertEqual(zip_a.read_bytes(), zip_b.read_bytes())
            with zipfile.ZipFile(zip_a) as zf:
                names = sorted(zf.namelist())
            self.assertEqual(names, EXPECTED_PUBLIC_ENTRIES)
            for name in names:
                self.assertFalse(name.endswith((".webp", ".jpg", ".png", ".json", ".pyc")))
                self.assertNotIn("__pycache__", name)
                self.assertNotIn(".DS_Store", name)
        with self.assertRaises(ValueError):
            build_public_zip(ROOT, ROOT / "skills" / "bad.zip")

    def test_build_private_zip_and_guardrails(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            overlay = base / "overlay"
            (overlay / "home").mkdir(parents=True)
            (overlay / "assets").mkdir()
            (overlay / "__pycache__").mkdir()
            (overlay / "portrait.webp").write_bytes(b"img")
            (overlay / "home" / "profile.json").write_text('{"id":"demo"}', encoding="utf-8")
            (overlay / "assets" / "costumes.json").write_text("[]", encoding="utf-8")
            (overlay / ".DS_Store").write_bytes(b"junk")
            (overlay / "__pycache__" / "temp.pyc").write_bytes(b"pyc")

            out_zip = base / "private.zip"
            info = build_private_zip(ROOT, overlay, out_zip)
            self.assertEqual(info["public_count"], 17)
            self.assertEqual(info["private_count"], 3)
            self.assertEqual(info["count"], 20)
            with zipfile.ZipFile(out_zip) as zf:
                names = set(zf.namelist())
            self.assertTrue(set(EXPECTED_PUBLIC_ENTRIES).issubset(names))
            self.assertIn(f"{SKILL_NAME}/assets/portrait.webp", names)
            self.assertIn(f"{SKILL_NAME}/assets/home/profile.json", names)
            self.assertIn(f"{SKILL_NAME}/assets/costumes.json", names)
            self.assertFalse(any("__pycache__" in n or ".DS_Store" in n or n.endswith(".pyc") for n in names))
            self.assertFalse((ROOT / "skills" / SKILL_NAME / "assets").exists())

            with self.assertRaises(ValueError):
                collect_overlay_entries(base / "does-not-exist")

            outside = base / "secret.txt"
            outside.write_text("do-not-leak", encoding="utf-8")
            escape_overlay = base / "escape_overlay"
            escape_overlay.mkdir()
            try:
                os.symlink(outside, escape_overlay / "leak.txt")
            except OSError:
                pass
            else:
                with self.assertRaises(ValueError):
                    collect_overlay_entries(escape_overlay)

    def test_build_web_instructions(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "web.md"
            info = build_web_instructions(ROOT, out)
            text = out.read_text(encoding="utf-8")
            self.assertEqual(info["modules"], list(MODULE_ORDER))
            self.assertFalse(text.startswith("---\n"))
            self.assertNotIn("\nname: dianping-assistant\n", text)
            self.assertIn("# 大众点评助手", text)
            self.assertIn("# 居家心情笔记 / HOME Engine V4", text)
            self.assertNotIn("../", text)
        with self.assertRaises(ValueError):
            build_web_instructions(ROOT, ROOT / "skills" / "bad.md")

    def test_package_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out_dir = Path(d) / "dist"
            env = {k: v for k, v in os.environ.items() if k in ("PYTHONDONTWRITEBYTECODE", "PYTHONUTF8", "PATH", "SYSTEMROOT")}
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/package.py"), "--out-dir", str(out_dir)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["public_zip"]["count"], 17)
            self.assertEqual(len(payload["web_instructions"]["modules"]), 8)
            self.assertTrue((out_dir / f"{SKILL_NAME}.zip").is_file())
            self.assertTrue((out_dir / f"{SKILL_NAME}-web-instructions.md").is_file())


if __name__ == "__main__":
    unittest.main()
