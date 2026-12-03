"""Build cross-platform distribution archives and web instruction bundles from skills/dianping-assistant."""
import argparse
import json
from pathlib import Path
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
SKIP_NAMES = {".DS_Store", "__pycache__"}


def _ensure_safe_output(root, output_path):
    """Reject writing build artifacts into skills/ source directories."""
    resolved_out = Path(output_path).resolve()
    skills_dir = (Path(root).resolve() / "skills")
    if resolved_out == skills_dir or resolved_out.is_relative_to(skills_dir):
        raise ValueError("Refusing to write build output inside skills/")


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
    for rel in sorted(files):
        if not rel.startswith(prefix):
            raise ValueError(f"Unexpected skill path outside {prefix}: {rel}")
        arcname = rel[len("skills/"):]
        entries.append((arcname, root_path / rel))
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
    for item in sorted(base.rglob("*")):
        resolved = item.resolve()
        if not resolved.is_relative_to(base):
            raise ValueError("Overlay path escapes overlay directory")
        if item.is_symlink():
            raise ValueError("Overlay symlinks are not allowed")
        rel = item.relative_to(base)
        if any(part in SKIP_NAMES for part in rel.parts) or item.suffix == ".pyc":
            continue
        if item.is_dir():
            continue
        parts = rel.parts
        if parts[0] == "assets":
            parts = parts[1:]
        if not parts or any(part in ("", ".", "..") for part in parts):
            raise ValueError("Invalid overlay relative path")
        arcname = f"{SKILL_NAME}/assets/" + "/".join(parts)
        entries.append((arcname, resolved))
    return sorted(entries, key=lambda pair: pair[0])


def build_private_zip(root, overlay_dir, output_path):
    """Build a local private .zip bundling portable skill source plus private overlay assets."""
    out = Path(output_path)
    _ensure_safe_output(root, out)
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
        "<!-- Auto-generated from skills/dianping-assistant/ via scripts/package.py. "
        "For single-file web hosts (e.g. Grok Projects) without local Python execution; "
        "scripts/ steps degrade to manual checks per Section 2. -->"
    )
    sections = [banner, skill_text.strip()]
    for name in MODULE_ORDER:
        sections.append((ref_dir / name).read_text(encoding="utf-8").strip())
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
