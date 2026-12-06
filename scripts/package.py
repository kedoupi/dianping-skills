"""Build cross-platform distribution archives and web instruction bundles from skills/dianping-assistant."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

try:
    from scripts.sync_manifest import manifest
except ModuleNotFoundError:
    from sync_manifest import manifest

SKILL_NAME = "dianping-assistant"
FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)
MODULE_ORDER = (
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
SKIP_NAMES = {".DS_Store", "__pycache__"}
ALLOWED_OVERLAY_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".json"}
FORBIDDEN_OVERLAY_FILENAMES = {
    "dianping-private.json",
    "credentials.json",
    "secrets.json",
    ".env",
}
FORBIDDEN_OVERLAY_NAME_TOKENS = (
    "secret",
    "credential",
    "token",
    "apikey",
    "api_key",
    "private-config",
    "private_config",
)
FORBIDDEN_JSON_KEY_SUBSTRINGS = (
    "_key",
    "apikey",
    "api_key",
    "secret",
    "token",
    "password",
    "passwd",
    "auth_header",
    "authorization",
)
FORBIDDEN_JSON_VALUE_PATTERNS = (
    ("openai_or_anthropic_key", re.compile(r"(?<![A-Za-z0-9_-])sk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}")),
    ("github_token", re.compile(r"(?<![A-Za-z0-9_])(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("aws_access_key", re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])")),
    ("google_api_key", re.compile(r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}")),
    ("private_key_pem", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("bearer_token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}")),
    ("url_credential_param", re.compile(r"(?i)[?&](?:api_?key|access_?token|auth_?token|secret|key|token)=[^&#\s]{8,}")),
)


def _ensure_safe_output(root, output_path):
    """Reject writing build artifacts into skills/ source directories."""
    resolved_out = Path(output_path).resolve()
    skills_dir = (Path(root).resolve() / "skills")
    if resolved_out == skills_dir or resolved_out.is_relative_to(skills_dir):
        raise ValueError("Refusing to write build output inside skills/")


def _ensure_no_overlay_overlap(overlay_dir, target_path):
    """Reject writing build artifacts inside the private overlay input directory."""
    resolved_overlay = Path(overlay_dir).resolve()
    resolved_target = Path(target_path).resolve()
    if resolved_target == resolved_overlay or resolved_target.is_relative_to(resolved_overlay):
        raise ValueError("Refusing to write build output inside private overlay directory")


def _check_json_no_credentials(data, rel_posix):
    """Reject JSON overlay files containing credential keys or sensitive token values."""
    if isinstance(data, dict):
        for k, v in data.items():
            low = str(k).lower()
            if low == "amap_web_service_key" or any(sub in low for sub in FORBIDDEN_JSON_KEY_SUBSTRINGS):
                raise ValueError(f"Refusing to package JSON containing sensitive key {k!r}: {rel_posix}")
            _check_json_no_credentials(v, rel_posix)
    elif isinstance(data, list):
        for item in data:
            _check_json_no_credentials(item, rel_posix)
    elif isinstance(data, str):
        for label, pattern in FORBIDDEN_JSON_VALUE_PATTERNS:
            if pattern.search(data):
                raise ValueError(
                    f"Refusing to package JSON containing sensitive value pattern ({label}): {rel_posix}"
                )


def _validate_overlay_file(item, rel):
    """Validate an overlay file is an authorized asset or non-credential JSON."""
    rel_posix = rel.as_posix()
    if any(part.startswith(".") for part in rel.parts):
        raise ValueError(f"Refusing to package hidden file in private overlay: {rel_posix}")
    suffix = item.suffix.lower()
    if suffix not in ALLOWED_OVERLAY_SUFFIXES:
        raise ValueError(f"Unsupported file type in private overlay: {rel_posix}")
    name_low = item.name.lower()
    if name_low in FORBIDDEN_OVERLAY_FILENAMES or any(tok in name_low for tok in FORBIDDEN_OVERLAY_NAME_TOKENS):
        raise ValueError(f"Refusing to package sensitive config file in private overlay: {rel_posix}")
    if suffix == ".json":
        try:
            parsed = json.loads(item.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in private overlay: {rel_posix}") from exc
        _check_json_no_credentials(parsed, rel_posix)


def _write_zip_bytes(zf, arcname, data):
    """Write deterministic zip entry with fixed timestamp and standard file permissions."""
    info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def public_entries(root):
    """Return sorted (archive_path, source_path) tuples for the portable public skill."""
    root_path = Path(root).resolve()
    files = manifest(root_path)
    prefix = f"skills/{SKILL_NAME}/"
    entries = []
    found_skill_md = False
    found_refs = set()
    found_scripts = set()
    for rel in sorted(files):
        rel_path = Path(rel)
        if any(part in SKIP_NAMES for part in rel_path.parts) or rel.lower().endswith(".pyc"):
            continue
        if not rel.startswith(prefix):
            raise ValueError(f"Unexpected skill path outside {prefix}: {rel}")
        arcname = rel[len("skills/"):]
        sub = arcname[len(f"{SKILL_NAME}/"):]
        if sub == "SKILL.md":
            found_skill_md = True
        elif sub.startswith("references/") and sub.count("/") == 1 and sub.endswith(".md"):
            found_refs.add(sub[len("references/"):])
        elif sub.startswith("scripts/") and sub.count("/") == 1 and sub.endswith(".py"):
            found_scripts.add(sub[len("scripts/"):])
        else:
            raise ValueError(f"Unexpected non-portable file inside skill directory: {rel}")
        entries.append((arcname, root_path / rel))
    if not found_skill_md:
        raise ValueError("Missing SKILL.md inside skill directory")
    if found_refs != set(MODULE_ORDER):
        raise ValueError("Reference modules out of sync with MODULE_ORDER")
    if found_scripts != set(EXPECTED_SCRIPTS):
        raise ValueError("Scripts out of sync with EXPECTED_SCRIPTS")
    return entries


def build_public_zip(root, output_path):
    """Build a deterministic public .zip archive containing only dianping-assistant/."""
    out = Path(output_path)
    _ensure_safe_output(root, out)
    entries = public_entries(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as zf:
        for arcname, src in entries:
            _write_zip_bytes(zf, arcname, src.read_bytes())
    return {"archive": str(out), "count": len(entries), "files": [arc for arc, _ in entries]}


def collect_overlay_entries(overlay_dir):
    """Collect private overlay files mapped under dianping-assistant/assets/, rejecting escapes."""
    base = Path(overlay_dir).resolve()
    if not base.is_dir():
        raise ValueError("Private overlay directory not found")
    entries = []
    seen = {}
    for item in sorted(base.rglob("*")):
        resolved = item.resolve()
        if not resolved.is_relative_to(base):
            raise ValueError("Overlay path escapes overlay directory")
        if item.is_symlink():
            raise ValueError("Overlay symlinks are not allowed")
        rel = item.relative_to(base)
        if any(part in SKIP_NAMES for part in rel.parts) or item.suffix.lower() == ".pyc":
            continue
        if item.is_dir():
            continue
        _validate_overlay_file(item, rel)
        parts = rel.parts
        if parts[0] == "assets":
            parts = parts[1:]
        if not parts or any(part in ("", ".", "..") for part in parts):
            raise ValueError("Invalid overlay relative path")
        arcname = f"{SKILL_NAME}/assets/" + "/".join(parts)
        rel_posix = rel.as_posix()
        if arcname in seen:
            raise ValueError(f"Duplicate private overlay archive path: {arcname} ({seen[arcname]} vs {rel_posix})")
        seen[arcname] = rel_posix
        entries.append((arcname, resolved))
    return sorted(entries, key=lambda pair: pair[0])


def build_private_zip(root, overlay_dir, output_path):
    """Build a local private .zip bundling portable skill source plus private overlay assets."""
    out = Path(output_path)
    _ensure_safe_output(root, out)
    _ensure_no_overlay_overlap(overlay_dir, out)
    pub = public_entries(root)
    priv = collect_overlay_entries(overlay_dir)
    pub_names = {arc for arc, _ in pub}
    priv_names = {arc for arc, _ in priv}
    overlap = pub_names & priv_names
    if overlap:
        raise ValueError("Private overlay overlaps public skill files: " + ", ".join(sorted(overlap)))
    all_entries = sorted(pub + priv, key=lambda pair: pair[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as zf:
        for arcname, src in all_entries:
            _write_zip_bytes(zf, arcname, src.read_bytes())
    return {
        "archive": str(out),
        "public_count": len(pub),
        "private_count": len(priv),
        "count": len(all_entries),
    }


def build_web_instructions(root, output_path):
    """Flatten SKILL.md and all reference modules into one Markdown document for web hosts."""
    out = Path(output_path)
    _ensure_safe_output(root, out)
    skill_dir = Path(root).resolve() / "skills" / SKILL_NAME
    skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    if skill_text.startswith("---\n"):
        end = skill_text.find("\n---\n", 4)
        if end != -1:
            skill_text = skill_text[end + 5:].lstrip("\n")
    ref_dir = skill_dir / "references"
    actual_refs = {p.name for p in ref_dir.glob("*.md") if p.is_file()}
    if actual_refs != set(MODULE_ORDER):
        raise ValueError("Reference modules out of sync with MODULE_ORDER")
    banner = (
        "<!-- Auto-generated from skills/dianping-assistant/ via scripts/package.py -->\n\n"
        "> 单文件网页端指令说明（由 `skills/dianping-assistant/` 扁平化生成）：\n"
        "> - 正文中的所有 `references/<模块>.md` 路径均对应下方同文件内的 `## 内联模块：references/<模块>.md` 章节，请直接在本文件内查找，勿尝试读取外部独立模块文件。\n"
        "> - 本单文件本身不包含 `scripts/*.py` 确定性脚本，请严格按第二节「当前会话实际可执行状态」分流：若同时加载的 `.zip` 等资产已在当前会话挂载且可直接运行 `scripts/` 脚本（如部分项目沙盒），照常运行对应脚本门禁；**仅当当前会话未挂载或无法直接运行对应 `scripts/*.py`** 时，立即走各模块内的「原生直出路径」——调用宿主原生联网检索、原生图片生成/编辑及可用参考文件完成图文交付并做等价目视验收与恢复，简短标注 `未运行脚本门禁（原生直出）`，不得因未挂载脚本而报错、扣留图片或降级为仅文案。"
    )
    sections = [banner, skill_text.strip()]
    for name in MODULE_ORDER:
        body = (ref_dir / name).read_text(encoding="utf-8").strip()
        sections.append(f"## 内联模块：references/{name}\n\n{body}")
    content = "\n\n---\n\n".join(sections) + "\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return {"output": str(out), "modules": list(MODULE_ORDER), "chars": len(content)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("dist"))
    parser.add_argument("--target", choices=("all", "zip", "instructions"), default="all")
    parser.add_argument("--private-overlay", type=Path, help="Optional private asset directory for local bundle")
    args = parser.parse_args(argv)
    if args.private_overlay is not None:
        _ensure_no_overlay_overlap(args.private_overlay, args.out_dir)
    root = Path(__file__).resolve().parents[1]
    summary = {}
    if args.target in ("all", "zip"):
        pub = build_public_zip(root, args.out_dir / f"{SKILL_NAME}.zip")
        summary["public_zip"] = {"archive": pub["archive"], "count": pub["count"]}
    if args.target in ("all", "instructions"):
        summary["web_instructions"] = build_web_instructions(root, args.out_dir / f"{SKILL_NAME}-web-instructions.md")
    if args.private_overlay is not None:
        summary["private_zip"] = build_private_zip(
            root, args.private_overlay, args.out_dir / f"{SKILL_NAME}-private.zip"
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
