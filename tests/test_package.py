import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath

from scripts.doctor import report
from scripts.install import LEGACY_SKILLS, find_legacy_skills, install
from scripts.package import EXPECTED_SCRIPTS, MODULE_ORDER
from scripts.sync_manifest import manifest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "dianping-assistant"
FORBIDDEN_DIRS = {"private", "project_sources", "output", "dist"}
FORBIDDEN_FILENAMES = {
    "dianping-private.json",
    "credentials.json",
    "secrets.json",
    "resource-config.json",
    "profile.json",
    "costumes.json",
    "expressions.json",
}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks"}
IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".bmp",
    ".tif",
    ".tiff",
    ".avif",
    ".heic",
    ".svg",
}


def _clean_env():
    env = {
        k: v
        for k, v in os.environ.items()
        if k in ("PYTHONDONTWRITEBYTECODE", "PYTHONUTF8", "PATH", "SYSTEMROOT")
    }
    env["PYTHONUTF8"] = "1"
    return env


def _find_private_repo_violations(tracked_paths, assets_readme_text):
    """Return repo-policy violations across tracked paths; complements owner review and gitleaks."""
    cases_marker = "## Owner-authorized development cases"
    cases_section = (
        assets_readme_text.split(cases_marker, 1)[1]
        if cases_marker in assets_readme_text
        else ""
    )
    violations = []
    for raw in tracked_paths:
        rel = raw.strip()
        if not rel:
            continue
        p = PurePosixPath(rel)
        parts_low = [part.lower() for part in p.parts]
        name_low = p.name.lower()
        suffix_low = p.suffix.lower()

        if any(part in FORBIDDEN_DIRS for part in parts_low):
            violations.append(f"forbidden directory in {rel}")
            continue
        if name_low == ".env" or (name_low.startswith(".env.") and name_low != ".env.example"):
            violations.append(f"forbidden env file {rel}")
            continue
        if (
            name_low in FORBIDDEN_FILENAMES
            or name_low.endswith("-dianping-private.json")
            or suffix_low in FORBIDDEN_SUFFIXES
            or re.search(
                r"(?:^|[._-])(?:secrets?|credentials?|private[-_]config|dianping-private)(?:$|[._-])",
                name_low,
            )
        ):
            violations.append(f"forbidden private/credential file {rel}")
            continue
        if parts_low[0] == "skills" and suffix_low in {".webp", ".jpg", ".jpeg", ".png", ".gif", ".json", ".pyc"}:
            violations.append(f"forbidden binary/json inside skills/: {rel}")
            continue
        if suffix_low in IMAGE_SUFFIXES:
            if not rel.startswith("docs/assets/"):
                violations.append(f"image outside docs/assets/: {rel}")
                continue
            name_pat = re.compile(rf"(?<![A-Za-z0-9_.-]){re.escape(p.name)}(?![A-Za-z0-9_.-])")
            if not name_pat.search(assets_readme_text):
                violations.append(f"unregistered image in docs/assets/README.md: {rel}")
                continue
            if rel.startswith("docs/assets/cases/") and (
                "cases/" not in cases_section or not name_pat.search(cases_section)
            ):
                violations.append(f"missing owner-authorized cases/ disclosure in docs/assets/README.md for {rel}")
    return violations


def _parse_skill_frontmatter(text):
    if not text.startswith("---\n"):
        raise ValueError("Missing opening frontmatter delimiter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("Missing closing frontmatter delimiter")
    block = text[4:end]
    fields = {}
    for raw_line in block.splitlines():
        if not raw_line.strip():
            raise ValueError("Blank line inside frontmatter")
        if ":" not in raw_line:
            raise ValueError(f"Malformed frontmatter line: {raw_line!r}")
        key, val = raw_line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if not key or not val:
            raise ValueError(f"Empty frontmatter key or value: {raw_line!r}")
        if key in fields:
            raise ValueError(f"Duplicate frontmatter key: {key!r}")
        fields[key] = val
    return fields


def _extract_argparse_flags(py_path):
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    flags = set()
    loop_vars = {}

    class Visitor(ast.NodeVisitor):
        def visit_For(self, node):
            if isinstance(node.target, ast.Name) and isinstance(node.iter, (ast.Tuple, ast.List)):
                vals = [e.value for e in node.iter.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
                if len(vals) == len(node.iter.elts):
                    loop_vars[node.target.id] = vals
                    self.generic_visit(node)
                    loop_vars.pop(node.target.id, None)
                    return
            self.generic_visit(node)

        def visit_Call(self, node):
            if isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.startswith("--"):
                        flags.add(arg.value)
                    elif (
                        isinstance(arg, ast.BinOp)
                        and isinstance(arg.op, ast.Add)
                        and isinstance(arg.left, ast.Constant)
                        and arg.left.value == "--"
                        and isinstance(arg.right, ast.Name)
                        and arg.right.id in loop_vars
                    ):
                        for val in loop_vars[arg.right.id]:
                            flags.add("--" + val)
            self.generic_visit(node)

    Visitor().visit(tree)
    return flags


def _extract_string_collection(py_path, const_name):
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == const_name:
                    if isinstance(node.value, (ast.Tuple, ast.List, ast.Set)):
                        return [
                            e.value
                            for e in node.value.elts
                            if isinstance(e, ast.Constant) and isinstance(e.value, str)
                        ]
    raise AssertionError(f"Constant {const_name} not found in {py_path}")


def _extract_tuple_containing(py_path, sentinel):
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Tuple):
            vals = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if len(vals) == len(node.elts) and sentinel in vals:
                return vals
    raise AssertionError(f"Tuple containing {sentinel!r} not found in {py_path}")


class PackageTest(unittest.TestCase):
    def test_single_unified_skill(self):
        skills = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual([f.parent.name for f in skills], ["dianping-assistant"])
        data = skills[0].read_text(encoding="utf-8")
        self.assertTrue(data.startswith("---\n"))
        self.assertIn("name: dianping-assistant", data)
        self.assertIn("description:", data)
        self.assertNotIn("libfile_", data)

    def test_public_skill_inventory_contract(self):
        self.assertEqual(
            MODULE_ORDER,
            (
                "review.md",
                "note.md",
                "venue.md",
                "resources.md",
                "visual.md",
                "environment.md",
                "watermark.md",
                "home-diary.md",
            ),
        )
        self.assertEqual(
            EXPECTED_SCRIPTS,
            (
                "amap_poi.py",
                "camera_direction.py",
                "environment_engine.py",
                "home_lighting.py",
                "home_workflow.py",
                "local_repair.py",
                "scene_review.py",
                "watermark_gate.py",
            ),
        )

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
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/install.py"), "--target", str(dest)],
                env=_clean_env(),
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
            ROOT / "CONTRIBUTING.md",
            ROOT / "SECURITY.md",
            ROOT / "CHANGELOG.md",
            ROOT / "workflows" / "overview.md",
            *sorted((ROOT / "docs").rglob("*.md")),
            *sorted((ROOT / "skills").rglob("*.md")),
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

        agents_text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        bare_paths = re.findall(
            r"(?<![a-zA-Z0-9_./-])((?:docs|scripts|skills|workflows|\.github)/[a-zA-Z0-9_./-]+)",
            agents_text,
        )
        self.assertGreater(len(bare_paths), 0)
        for raw_path in bare_paths:
            rel = raw_path.rstrip(".,;:)")
            self.assertTrue((ROOT / rel).exists(), f"Missing bare path {raw_path!r} in AGENTS.md")

    def test_claude_md_pointer_and_skill_frontmatter(self):
        self.assertEqual((ROOT / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        fm = _parse_skill_frontmatter(skill_text)
        self.assertEqual(fm.get("name"), "dianping-assistant")
        desc = fm.get("description", "")
        self.assertGreater(len(desc), 0)
        self.assertLessEqual(len(desc), 200)
        self.assertLessEqual(len(desc.encode("utf-8")), 600)

        sec5_match = re.search(r"^## 五、.*?(?=^## |\Z)", skill_text, re.M | re.S)
        self.assertIsNotNone(sec5_match)
        sec5 = sec5_match.group(0)
        for name in MODULE_ORDER:
            self.assertIn(f"references/{name}", sec5, f"Missing references/{name} in SKILL.md section 五")

        for bad_fm in (
            "name: test\n---\nbody\n",
            "---\nname: test\nbody\n",
            "---\nname: test\nname: dup\n---\nbody\n",
            "---\nname: \n---\nbody\n",
            "---\nmalformed line\n---\nbody\n",
        ):
            with self.assertRaises(ValueError):
                _parse_skill_frontmatter(bad_fm)

    def test_readme_sync_structure(self):
        zh_cn = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
        self.assertIn("(README.md)", zh_cn)
        self.assertIn("(README.en.md)", zh_cn)
        self.assertEqual(re.findall(r"^##\s+", zh_cn, re.M), [])
        self.assertLessEqual(len(zh_cn.splitlines()), 20)

        zh = (ROOT / "README.md").read_text(encoding="utf-8")
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        self.assertIn("(README.en.md)", zh)
        self.assertIn("(README.md)", en)
        self.assertGreaterEqual(len(re.findall(r"^##\s+", zh, re.M)), 5)
        self.assertGreaterEqual(len(re.findall(r"^##\s+", en, re.M)), 5)

        img_re = r"docs/assets/[a-zA-Z0-9_./-]+\.(?:jpg|jpeg|png|webp)"
        zh_imgs = set(re.findall(img_re, zh))
        en_imgs = set(re.findall(img_re, en))
        self.assertGreater(len(zh_imgs), 0)
        self.assertEqual(zh_imgs, en_imgs)

        for cmd in ("npx skills add kedoupi/dianping-skills --skill dianping-assistant", "python3 scripts/package.py"):
            self.assertIn(cmd, zh)
            self.assertIn(cmd, en)

        zh_links = {t.split("#", 1)[0] for t in re.findall(r"\[[^\]]+\]\(([^)]+)\)", zh) if not t.startswith(("http", "#"))}
        en_links = {t.split("#", 1)[0] for t in re.findall(r"\[[^\]]+\]\(([^)]+)\)", en) if not t.startswith(("http", "#"))}
        shared_canonical = {
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "LICENSE",
            "docs/README.md",
            "docs/assets/README.md",
            "docs/compatibility.md",
            "docs/configuration.md",
            "docs/environment-engine.md",
            "docs/examples.md",
            "docs/getting-started.md",
            "docs/skills/README.md",
            "docs/usage.md",
            "skills/dianping-assistant/references/environment.md",
        }
        self.assertTrue(shared_canonical.issubset(zh_links))
        self.assertTrue(shared_canonical.issubset(en_links))

    def test_reference_cli_flags_and_json_fields_match_scripts(self):
        """Verify documented CLI flags and JSON check fields against script ASTs.

        Note: scene_review.py GLOBAL/SUBJECT/CONTACT keys are template-generated outputs, while
        environment.md documents the user-supplied input schema ("subjects", "relations").
        """
        script_flags = {}
        for s in EXPECTED_SCRIPTS:
            flags = _extract_argparse_flags(SKILL_DIR / "scripts" / s)
            self.assertGreater(len(flags), 0, f"Expected argparse flags in {s}")
            script_flags[s] = flags

        self.assertNotIn("--nonexistent-flag", script_flags["amap_poi.py"])

        for mod in MODULE_ORDER:
            ref_text = (SKILL_DIR / "references" / mod).read_text(encoding="utf-8")
            mentioned_scripts = sorted(set(re.findall(r"scripts/([a-z0-9_]+\.py)", ref_text)))
            mentioned_flags = sorted(set(re.findall(r"(?<![a-zA-Z0-9-])(--[a-z][a-z0-9-]*)", ref_text)))
            allowed_flags = set()
            for s in mentioned_scripts:
                allowed_flags |= script_flags[s]
            for flag in mentioned_flags:
                self.assertIn(flag, allowed_flags, f"Unknown flag {flag} in references/{mod}")
            for match in re.finditer(r"scripts/([a-z0-9_]+\.py)([^`\n]*)", ref_text):
                script_name, cmd_tail = match.group(1), match.group(2)
                self.assertIn(script_name, script_flags, f"Unknown script {script_name} in references/{mod}")
                for flag in re.findall(r"(?<![a-zA-Z0-9-])(--[a-z][a-z0-9-]*)", cmd_tail):
                    self.assertIn(
                        flag,
                        script_flags[script_name],
                        f"Flag {flag} does not belong to {script_name} in references/{mod}",
                    )

        env_md = (SKILL_DIR / "references" / "environment.md").read_text(encoding="utf-8")
        for field in _extract_string_collection(SKILL_DIR / "scripts" / "environment_engine.py", "CHECKS"):
            self.assertIn(f"`{field}`", env_md)
        for field in _extract_tuple_containing(SKILL_DIR / "scripts" / "environment_engine.py", "target_time"):
            self.assertIn(f"`{field}`", env_md)
        for const in ("GLOBAL", "SUBJECT", "CONTACT"):
            self.assertGreater(len(_extract_string_collection(SKILL_DIR / "scripts" / "scene_review.py", const)), 0)
        self.assertIn('"subjects"', env_md)
        self.assertIn('"relations"', env_md)

        home_md = (SKILL_DIR / "references" / "home-diary.md").read_text(encoding="utf-8")
        for const in ("ENV_CHECKS", "FINAL_CHECKS"):
            for field in _extract_string_collection(SKILL_DIR / "scripts" / "home_workflow.py", const):
                self.assertIn(f"`{field}`", home_md)

        wm_src = (SKILL_DIR / "scripts" / "watermark_gate.py").read_text(encoding="utf-8")
        wm_ast_strings = {
            n.value for n in ast.walk(ast.parse(wm_src)) if isinstance(n, ast.Constant) and isinstance(n.value, str)
        }
        wm_md = (SKILL_DIR / "references" / "watermark.md").read_text(encoding="utf-8")
        for region in _extract_string_collection(SKILL_DIR / "scripts" / "watermark_gate.py", "REGIONS"):
            self.assertIn(region, wm_md)
        for token in (
            "inspected",
            "marks",
            "clean_regions",
            "sha256",
            "kind",
            "permission",
            "region",
            "DELIVER",
            "overlay",
            "remove",
            "scene_text",
        ):
            self.assertIn(token, wm_ast_strings)
            self.assertIn(token, wm_md)

    def test_doctor(self):
        self.assertIn("AMAP_WEB_SERVICE_KEY", report())

    def test_no_private_assets(self):
        for f in (ROOT / "skills").rglob("*"):
            self.assertNotIn(f.suffix, {".webp", ".jpg", ".png", ".json"})

        tracked_raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        tracked = [p for p in tracked_raw.decode("utf-8").split("\0") if p]
        assets_readme = (ROOT / "docs" / "assets" / "README.md").read_text(encoding="utf-8")
        violations = _find_private_repo_violations(tracked, assets_readme)
        self.assertEqual(violations, [], f"Private/unregistered asset violations: {violations}")

        gitignore_lines = {
            line.strip()
            for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for required_ignore in ("private/", "project_sources/", ".env", "!.env.example"):
            self.assertIn(required_ignore, gitignore_lines)

    def test_private_repo_gate_rejects_forbidden_paths(self):
        assets_readme = (ROOT / "docs" / "assets" / "README.md").read_text(encoding="utf-8")
        bad_paths = [
            "private/secret.txt",
            "project_sources/portrait.webp",
            ".env",
            ".env.local",
            "01-dianping-private.json",
            "secrets.json",
            "private_config.json",
            "certs/server.pem",
            "certs/client.p12",
            "certs/dev.key",
            "docs/unregistered.png",
            "docs/assets/unregistered.jpg",
            "docs/assets/cases/unlisted.jpg",
            "skills/dianping-assistant/x.png",
        ]
        for bad in bad_paths:
            with self.subTest(bad=bad):
                self.assertGreater(len(_find_private_repo_violations([bad], assets_readme)), 0)

        clean_paths = [".env.example", "SECURITY.md", "docs/assets/review-demo.jpg", "docs/assets/cases/home-daylight-comparison.jpg"]
        self.assertEqual(_find_private_repo_violations(clean_paths, assets_readme), [])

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
            | {f"skills/dianping-assistant/references/{name}" for name in MODULE_ORDER}
            | {f"skills/dianping-assistant/scripts/{name}" for name in EXPECTED_SCRIPTS}
        )
        self.assertEqual(entries, expected)

    def test_sync_manifest_verify_cli(self):
        env = _clean_env()
        script = str(ROOT / "scripts/sync_manifest.py")
        expected_ok = {
            "ok": True,
            "expected_count": 17,
            "matched_count": 17,
            "missing": [],
            "mismatched": [],
            "extra_count": 0,
            "extra_categories": {},
            "read_errors": 0,
        }
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            installed = base / "private-plugin-marker-dir"
            shutil.copytree(SKILL_DIR, installed)
            (installed / "assets" / "home").mkdir(parents=True)
            (installed / "assets" / "portrait.webp").write_bytes(b"img")
            (installed / "assets" / "home" / "profile.json").write_text("{}", encoding="utf-8")
            (installed / "__pycache__").mkdir()
            (installed / "__pycache__" / "temp.pyc").write_bytes(b"pyc")
            (installed / ".DS_Store").write_bytes(b"junk")
            (installed / ".claude-plugin").mkdir()
            (installed / ".claude-plugin" / "plugin.json").write_text('{"name":"private"}', encoding="utf-8")
            (installed / ".claude-plugin" / "marketplace.json").write_text('{"plugins":[]}', encoding="utf-8")
            (installed / "plugin.json").write_text('{"name":"private"}', encoding="utf-8")
            (installed / "manifest.json").write_text('{"version":"1"}', encoding="utf-8")

            proc_ok = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)
            self.assertNotIn("private-plugin-marker-dir", proc_ok.stdout + proc_ok.stderr)
            self.assertEqual(json.loads(proc_ok.stdout), expected_ok)

            parent = base / "private-parent-marker"
            shutil.copytree(installed, parent / "dianping-assistant")
            proc_parent = subprocess.run([sys.executable, script, "--verify", str(parent)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_parent.returncode, 0, proc_parent.stderr)
            self.assertNotIn("private-parent-marker", proc_parent.stdout + proc_parent.stderr)
            self.assertEqual(json.loads(proc_parent.stdout), expected_ok)

            bundle = base / "private-bundle-marker"
            shutil.copytree(installed, bundle / "skills" / "dianping-assistant")
            (bundle / ".claude-plugin").mkdir()
            (bundle / ".claude-plugin" / "plugin.json").write_text('{"name":"bundle"}', encoding="utf-8")
            proc_bundle = subprocess.run([sys.executable, script, "--verify", str(bundle)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_bundle.returncode, 0, proc_bundle.stderr)
            self.assertNotIn("private-bundle-marker", proc_bundle.stdout + proc_bundle.stderr)
            self.assertEqual(json.loads(proc_bundle.stdout), expected_ok)

            review_file = installed / "references" / "review.md"
            orig_review = review_file.read_bytes()
            review_file.write_bytes(orig_review + b" ")
            proc_mut = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_mut.returncode, 1)
            self.assertNotIn("private-plugin-marker-dir", proc_mut.stdout + proc_mut.stderr)
            mut_data = json.loads(proc_mut.stdout)
            self.assertFalse(mut_data["ok"])
            self.assertEqual(mut_data["mismatched"], ["references/review.md"])
            review_file.write_bytes(orig_review)

            amap_file = installed / "scripts" / "amap_poi.py"
            orig_amap = amap_file.read_bytes()
            amap_file.unlink()
            proc_miss = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_miss.returncode, 1)
            miss_data = json.loads(proc_miss.stdout)
            self.assertFalse(miss_data["ok"])
            self.assertEqual(miss_data["missing"], ["scripts/amap_poi.py"])
            amap_file.write_bytes(orig_amap)

            secret_extra = installed / "my-secret-portrait-notes.txt"
            secret_extra.write_text("private", encoding="utf-8")
            proc_extra = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
            self.assertEqual(proc_extra.returncode, 1)
            self.assertNotIn("my-secret-portrait-notes", proc_extra.stdout + proc_extra.stderr)
            self.assertNotIn("private-plugin-marker-dir", proc_extra.stdout + proc_extra.stderr)
            extra_data = json.loads(proc_extra.stdout)
            self.assertFalse(extra_data["ok"])
            self.assertEqual(extra_data["extra_count"], 1)
            self.assertEqual(extra_data["extra_categories"], {"unexpected_file": 1})
            secret_extra.unlink()

            for stray_json in (installed / "extra.json", installed / "references" / "plugin.json"):
                stray_json.write_text("{}", encoding="utf-8")
                proc_json = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
                self.assertEqual(proc_json.returncode, 1)
                self.assertFalse(json.loads(proc_json.stdout)["ok"])
                self.assertEqual(json.loads(proc_json.stdout)["extra_count"], 1)
                stray_json.unlink()

            proc_no_dir = subprocess.run(
                [sys.executable, script, "--verify", str(installed / "does-not-exist")],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_no_dir.returncode, 1)
            self.assertNotIn("private-plugin-marker-dir", proc_no_dir.stdout + proc_no_dir.stderr)
            self.assertFalse(json.loads(proc_no_dir.stdout)["ok"])

            outside = base / "outside-secret.txt"
            outside.write_text("secret", encoding="utf-8")
            link_path = installed / "leak.md"
            try:
                os.symlink(outside, link_path)
            except OSError:
                pass
            else:
                proc_sym = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
                self.assertEqual(proc_sym.returncode, 1)
                self.assertNotIn("leak.md", proc_sym.stdout + proc_sym.stderr)
                self.assertNotIn("outside-secret", proc_sym.stdout + proc_sym.stderr)
                self.assertNotIn("private-plugin-marker-dir", proc_sym.stdout + proc_sym.stderr)
                sym_data = json.loads(proc_sym.stdout)
                self.assertFalse(sym_data["ok"])
                self.assertEqual(sym_data["extra_count"], 1)
                self.assertEqual(sym_data["extra_categories"], {"symlink": 1})
                link_path.unlink()

            if os.name == "posix" and os.geteuid() != 0:
                os.chmod(review_file, 0o000)
                try:
                    proc_perm = subprocess.run([sys.executable, script, "--verify", str(installed)], env=env, capture_output=True, text=True)
                finally:
                    os.chmod(review_file, 0o644)
                self.assertEqual(proc_perm.returncode, 1)
                self.assertNotIn("private-plugin-marker-dir", proc_perm.stdout + proc_perm.stderr)
                self.assertNotIn("Traceback", proc_perm.stderr)
                perm_data = json.loads(proc_perm.stdout)
                self.assertFalse(perm_data["ok"])
                self.assertGreaterEqual(perm_data["read_errors"], 1)
                self.assertIn("references/review.md", perm_data["mismatched"])

        proc_default = subprocess.run([sys.executable, script], env=env, capture_output=True, text=True)
        self.assertEqual(proc_default.returncode, 0, proc_default.stderr)
        self.assertEqual(len(json.loads(proc_default.stdout)), 17)


if __name__ == "__main__":
    unittest.main()
