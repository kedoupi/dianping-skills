"""Generate a deterministic SHA-256 inventory of portable skill source and verify installed copies."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

SKILL_NAME = "dianping-assistant"
EXCLUDED_PARTS = {"assets", "__pycache__"}
EXCLUDED_NAMES = {".DS_Store"}


def manifest(root):
    root_path = Path(root)
    return {
        p.relative_to(root_path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((root_path / "skills").rglob("*"))
        if p.is_file()
        and "assets" not in p.relative_to(root_path).parts
        and "__pycache__" not in p.parts
    }


def verify_installed(root, installed_dir):
    """Read-only SHA-256 comparison against an installed plugin directory without printing private paths."""
    root_path = Path(root)
    prefix = f"skills/{SKILL_NAME}/"
    expected = {
        rel[len(prefix):]: sha
        for rel, sha in manifest(root_path).items()
        if rel.startswith(prefix)
    }
    base = Path(installed_dir)
    if not base.exists() or base.is_symlink() or not base.is_dir():
        return {
            "ok": False,
            "error": "Installed directory not found",
            "expected_count": len(expected),
            "matched_count": 0,
            "missing": sorted(expected),
            "mismatched": [],
            "extra": [],
        }

    resolved_base = base.resolve()
    if (resolved_base / "SKILL.md").exists() or (resolved_base / "SKILL.md").is_symlink():
        skill_root = resolved_base
    elif (resolved_base / SKILL_NAME).is_dir() and not (resolved_base / SKILL_NAME).is_symlink():
        skill_root = (resolved_base / SKILL_NAME).resolve()
    else:
        skill_root = resolved_base

    seen = set()
    matched_count = 0
    mismatched = []
    extra = []

    for item in sorted(skill_root.rglob("*")):
        rel = item.relative_to(skill_root)
        if any(part in EXCLUDED_PARTS for part in rel.parts) or item.name in EXCLUDED_NAMES or item.suffix.lower() == ".pyc":
            continue
        rel_posix = rel.as_posix()
        if item.is_symlink():
            if rel_posix in expected:
                seen.add(rel_posix)
                mismatched.append(rel_posix)
            else:
                extra.append(rel_posix)
            continue
        if item.is_dir():
            continue
        resolved_item = item.resolve()
        if not resolved_item.is_relative_to(skill_root):
            if rel_posix in expected:
                seen.add(rel_posix)
                mismatched.append(rel_posix)
            else:
                extra.append(rel_posix)
            continue
        if rel_posix in expected:
            seen.add(rel_posix)
            digest = hashlib.sha256(resolved_item.read_bytes()).hexdigest()
            if digest == expected[rel_posix]:
                matched_count += 1
            else:
                mismatched.append(rel_posix)
        else:
            extra.append(rel_posix)

    missing = sorted(rel for rel in expected if rel not in seen)
    mismatched.sort()
    extra.sort()
    ok = not missing and not mismatched and not extra and matched_count == len(expected)
    return {
        "ok": ok,
        "expected_count": len(expected),
        "matched_count": matched_count,
        "missing": missing,
        "mismatched": mismatched,
        "extra": extra,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        type=Path,
        help="Read-only byte-for-byte SHA-256 verification against an installed skill directory",
    )
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    if args.verify is None:
        print(json.dumps(manifest(root), indent=2, sort_keys=True))
        return 0
    result = verify_installed(root, args.verify)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
