import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import (
    EXPECTED_SCRIPTS,
    MODULE_ORDER,
    SKILL_NAME,
    build_private_zip,
    build_public_zip,
    build_web_instructions,
    collect_overlay_entries,
    public_entries,
)

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PUBLIC_ENTRIES = sorted(
    [f"{SKILL_NAME}/SKILL.md"]
    + [f"{SKILL_NAME}/references/{name}" for name in MODULE_ORDER]
    + [f"{SKILL_NAME}/scripts/{name}" for name in EXPECTED_SCRIPTS]
)
# Current ceiling <= 80 KiB (81,920 B); target state after future slimming PR: <= 70 KiB (71,680 B).
WEB_INSTRUCTIONS_MAX_BYTES = 80 * 1024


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
            raw_bytes = out.read_bytes()
            self.assertEqual(info["modules"], list(MODULE_ORDER))
            self.assertFalse(text.startswith("---\n"))
            self.assertNotIn("\nname: dianping-assistant\n", text)
            self.assertIn("scripts/*.py", text)
            self.assertIn("原生直出", text)
            self.assertNotIn("../", text)
            self.assertGreater(len(raw_bytes), 0)
            self.assertLessEqual(len(raw_bytes), WEB_INSTRUCTIONS_MAX_BYTES)
            positions = []
            for name in MODULE_ORDER:
                heading = f"## 内联模块：references/{name}"
                pos = text.find(heading)
                self.assertGreaterEqual(pos, 0, f"Missing inline heading {heading}")
                positions.append(pos)
            self.assertEqual(positions, sorted(positions))

        skill_md = (ROOT / "skills" / SKILL_NAME / "SKILL.md").read_text(encoding="utf-8")
        usage_md = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
        skill_cmds = sorted(set(re.findall(r"(?<![a-zA-Z0-9_/-])(/[a-z]+)\b", skill_md)))
        usage_cmds = sorted(set(re.findall(r"^\|\s*(/[a-z]+)\s*\|", usage_md, re.M)))
        self.assertEqual(len(skill_cmds), 11)
        self.assertEqual(skill_cmds, usage_cmds)

        sec2_match = re.search(r"^## 二、.*?(?=^## |\Z)", skill_md, re.M | re.S)
        self.assertIsNotNone(sec2_match)
        sec2 = sec2_match.group(0)
        self.assertIn("可执行", sec2)
        self.assertIn("优先", sec2)
        self.assertIn("scripts/", sec2)
        self.assertIn("原生直出", sec2)

        env_md = (ROOT / "skills" / SKILL_NAME / "references" / "environment.md").read_text(encoding="utf-8")
        wm_md = (ROOT / "skills" / SKILL_NAME / "references" / "watermark.md").read_text(encoding="utf-8")
        for doc_name, doc_text in (("environment.md", env_md), ("watermark.md", wm_md)):
            self.assertIn("目视", doc_text, f"{doc_name} must require visual review")
            self.assertTrue("修复" in doc_text or "恢复" in doc_text, f"{doc_name} must describe bounded recovery")

        home_md = (ROOT / "skills" / SKILL_NAME / "references" / "home-diary.md").read_text(encoding="utf-8")
        for anchor in ("scripts/home_workflow.py", "profile.json", "layout.png", "固定住宅", "通用居家"):
            self.assertIn(anchor, home_md)

        venue_md = (ROOT / "skills" / SKILL_NAME / "references" / "venue.md").read_text(encoding="utf-8")
        self.assertIn("references/visual.md", venue_md)
        self.assertIn("AI 创意示意图·非实拍", venue_md)

        referenced_scripts = set()
        for name in MODULE_ORDER:
            ref_text = (ROOT / "skills" / SKILL_NAME / "references" / name).read_text(encoding="utf-8")
            scripts_here = set(re.findall(r"scripts/([a-z0-9_]+\.py)", ref_text))
            if scripts_here:
                referenced_scripts.update(scripts_here)
                self.assertTrue(
                    "原生直出" in ref_text or "无脚本" in ref_text,
                    f"Script-bearing reference {name} missing dual-track fallback section",
                )
        self.assertEqual(referenced_scripts, set(EXPECTED_SCRIPTS))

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

    def test_private_overlay_rejects_credential_value_patterns(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            bad_cases = [
                ("openai_style", "sk-" + "a" * 24, lambda s: {"note": s}),
                ("anthropic_style", "sk-ant-" + "b" * 24, lambda s: {"note": s}),
                ("github_pat", "ghp_" + "c" * 36, lambda s: {"items": [s]}),
                ("aws_key", "AKIA" + "01234567" + "89ABCDEF", lambda s: {"meta": {"val": s}}),
                ("google_key", "AIza" + "d" * 35, lambda s: {"meta": {"val": s}}),
                ("pem_key", "-----BEGIN " + "RSA PRIVATE KEY-----\nbody", lambda s: {"blob": s}),
                ("bearer", "Bearer " + "e" * 24, lambda s: {"header": s}),
                ("url_key", "https://restapi.amap.com/v5/place/text?key=" + "f" * 16, lambda s: {"url": s}),
                ("url_token", "https://example.com/img.png?access_token=" + "g" * 16, lambda s: {"url": s}),
            ]
            for label, secret_val, make_payload in bad_cases:
                ov = base / f"bad-{label}"
                ov.mkdir()
                (ov / "overlay.json").write_text(json.dumps(make_payload(secret_val)), encoding="utf-8")
                with self.subTest(label=label):
                    with self.assertRaises(ValueError) as ctx:
                        collect_overlay_entries(ov)
                    self.assertNotIn(secret_val, str(ctx.exception))

            benign = base / "benign"
            benign.mkdir()
            benign_payload = {
                "url": "https://example.com/images/o/001.jpg?width=800",
                "desc": "casual beige skirt with key pocket",
                "tags": ["token of style"],
                "rooms": {"living": {"windows": [180]}},
            }
            (benign / "meta.json").write_text(json.dumps(benign_payload), encoding="utf-8")
            entries = {arc for arc, _ in collect_overlay_entries(benign)}
            self.assertEqual(entries, {f"{SKILL_NAME}/assets/meta.json"})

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
