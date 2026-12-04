import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import (
    SKILL_NAME,
    build_private_zip,
    build_public_zip,
    build_web_instructions,
    collect_overlay_entries,
    public_entries,
)

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_MODULES = (
    "review.md",
    "note.md",
    "venue.md",
    "resources.md",
    "visual.md",
    "environment.md",
    "watermark.md",
    "home-diary.md",
)
EXPECTED_SCRIPTS = (
    "amap_poi.py",
    "camera_direction.py",
    "environment_engine.py",
    "home_lighting.py",
    "home_workflow.py",
    "local_repair.py",
    "scene_review.py",
    "watermark_gate.py",
)
EXPECTED_PUBLIC_ENTRIES = sorted(
    [f"{SKILL_NAME}/SKILL.md"]
    + [f"{SKILL_NAME}/references/{name}" for name in EXPECTED_MODULES]
    + [f"{SKILL_NAME}/scripts/{name}" for name in EXPECTED_SCRIPTS]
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
            self.assertEqual(info["modules"], list(EXPECTED_MODULES))
            self.assertFalse(text.startswith("---\n"))
            self.assertNotIn("\nname: dianping-assistant\n", text)
            self.assertIn("# 大众点评助手", text)
            self.assertIn("# 居家心情笔记 / HOME Engine V4", text)
            self.assertIn("## 内联模块：references/review.md", text)
            self.assertIn("## 内联模块：references/home-diary.md", text)
            self.assertIn("不包含 `scripts/*.py`", text)
            self.assertIn("原生直出", text)
            self.assertIn("照常运行对应脚本门禁", text)
            self.assertNotIn("../", text)
        skill_md = (ROOT / "skills" / SKILL_NAME / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("原生直出", skill_md)
        self.assertIn("唯一判定依据", skill_md)
        watermark_md = (ROOT / "skills" / SKILL_NAME / "references" / "watermark.md").read_text(encoding="utf-8")
        self.assertIn("不得因局部修复脚本不可用而跳过", watermark_md)
        venue_md = (ROOT / "skills" / SKILL_NAME / "references" / "venue.md").read_text(encoding="utf-8")
        self.assertIn("不阻断 `references/visual.md`", venue_md)
        home_md = (ROOT / "skills" / SKILL_NAME / "references" / "home-diary.md").read_text(encoding="utf-8")
        self.assertIn("通用居家创意直出流程", home_md)
        self.assertIn("按实际原因分别披露", home_md)
        self.assertIn("仅缺脚本", home_md)
        self.assertIn("不得声称缺少固定住宅原图", home_md)
        review_md = (ROOT / "skills" / SKILL_NAME / "references" / "review.md").read_text(encoding="utf-8")
        self.assertNotIn("无脚本或网页端无法下载门店实拍", review_md)
        self.assertIn("符合 `references/visual.md` 第 2 节的网页直出或宿主无法下载真实门店照片条件", review_md)
        overview_md = (ROOT / "workflows" / "overview.md").read_text(encoding="utf-8")
        self.assertIn("For the fixed-home two-stage path only", overview_md)
        self.assertIn("skip the separate environment plate", overview_md)
        home_v4_md = (ROOT / "docs" / "home-engine-v4.md").read_text(encoding="utf-8")
        self.assertIn("never claim missing room originals when only scripts or", home_v4_md)
        env_md = (ROOT / "skills" / SKILL_NAME / "references" / "environment.md").read_text(encoding="utf-8")
        self.assertIn("双轨共用出图后目视验收与失败恢复", env_md)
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

    def test_private_overlay_rejects_duplicate_archive_paths(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Path(d) / "overlay"
            (overlay / "assets").mkdir(parents=True)
            (overlay / "portrait.webp").write_bytes(b"v1")
            (overlay / "assets" / "portrait.webp").write_bytes(b"v2")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                collect_overlay_entries(overlay)

    def test_private_overlay_rejects_overlapping_output_and_supports_repeat_runs(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            overlay = base / "overlay"
            overlay.mkdir()
            (overlay / "portrait.webp").write_bytes(b"img")
            with self.assertRaises(ValueError):
                build_private_zip(ROOT, overlay, overlay / "out.zip")

            nested_out = overlay / "dist"
            env = {k: v for k, v in os.environ.items() if k in ("PYTHONDONTWRITEBYTECODE", "PYTHONUTF8", "PATH", "SYSTEMROOT")}
            bad_proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/package.py"),
                    "--out-dir",
                    str(nested_out),
                    "--private-overlay",
                    str(overlay),
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_proc.returncode, 0)
            self.assertFalse((nested_out / f"{SKILL_NAME}.zip").exists())
            self.assertFalse((nested_out / f"{SKILL_NAME}-web-instructions.md").exists())

            separate_out = base / "dist"
            for _ in range(2):
                ok_proc = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts/package.py"),
                        "--out-dir",
                        str(separate_out),
                        "--private-overlay",
                        str(overlay),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)
            first_bytes = (separate_out / f"{SKILL_NAME}-private.zip").read_bytes()
            ok_again = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/package.py"),
                    "--out-dir",
                    str(separate_out),
                    "--private-overlay",
                    str(overlay),
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok_again.returncode, 0, ok_again.stderr)
            self.assertEqual((separate_out / f"{SKILL_NAME}-private.zip").read_bytes(), first_bytes)

    def test_private_overlay_rejects_credentials_and_unsupported_files(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            bad_cases = [
                (".env", "AMAP_WEB_SERVICE_KEY=secret\n"),
                ("dianping-private.json", '{"note":"ok"}'),
                ("api.key", "secret"),
                ("notes.txt", "plain text"),
                ("resource-config.json", '{"AMAP_WEB_SERVICE_KEY":"demo"}'),
            ]
            for idx, (filename, content) in enumerate(bad_cases):
                ov = base / f"bad-{idx}"
                ov.mkdir()
                (ov / filename).write_text(content, encoding="utf-8")
                with self.subTest(filename=filename):
                    with self.assertRaises(ValueError):
                        collect_overlay_entries(ov)

            good = base / "good"
            (good / "pets" / "PET-001").mkdir(parents=True)
            (good / "pets" / "PET-001" / "identity.jpeg").write_bytes(b"id")
            (good / "pets" / "PET-001" / "grooming.png").write_bytes(b"groom")
            entries = {arc for arc, _ in collect_overlay_entries(good)}
            self.assertEqual(
                entries,
                {
                    f"{SKILL_NAME}/assets/pets/PET-001/identity.jpeg",
                    f"{SKILL_NAME}/assets/pets/PET-001/grooming.png",
                },
            )

    def test_public_entries_skips_ds_store_and_rejects_stray_files(self):
        with tempfile.TemporaryDirectory() as d:
            fake_root = Path(d)
            shutil.copytree(ROOT / "skills", fake_root / "skills")
            ds_store = fake_root / "skills" / SKILL_NAME / ".DS_Store"
            ds_store.write_bytes(b"junk")
            entries = [arc for arc, _ in public_entries(fake_root)]
            self.assertEqual(entries, EXPECTED_PUBLIC_ENTRIES)
            (fake_root / "skills" / SKILL_NAME / "stray.tmp").write_text("bad", encoding="utf-8")
            with self.assertRaises(ValueError):
                public_entries(fake_root)

    def test_public_entries_rejects_missing_skill_md_and_extra_or_missing_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            missing_skill_md = base / "missing_skill_md"
            shutil.copytree(ROOT / "skills", missing_skill_md / "skills")
            (missing_skill_md / "skills" / SKILL_NAME / "SKILL.md").unlink()
            with self.assertRaisesRegex(ValueError, "SKILL.md"):
                public_entries(missing_skill_md)

            extra_script = base / "extra_script"
            shutil.copytree(ROOT / "skills", extra_script / "skills")
            (extra_script / "skills" / SKILL_NAME / "scripts" / "extra.py").write_text("x = 1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "EXPECTED_SCRIPTS"):
                public_entries(extra_script)

            missing_script = base / "missing_script"
            shutil.copytree(ROOT / "skills", missing_script / "skills")
            (missing_script / "skills" / SKILL_NAME / "scripts" / "amap_poi.py").unlink()
            with self.assertRaisesRegex(ValueError, "EXPECTED_SCRIPTS"):
                public_entries(missing_script)


if __name__ == "__main__":
    unittest.main()
