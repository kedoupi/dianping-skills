"""Generate a deterministic SHA-256 inventory of portable skill source and verify installed copies."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

SKILL_NAME = "dianping-assistant"
EXCLUDED_DIRS = {"assets", "__pycache__"}
EXCLUDED_NAMES = {".DS_Store"}
EXCLUDED_PLUGIN_MANIFEST_FILES = {"plugin.json", "manifest.json"}


def _is_excluded_common(rel_parts, name, suffix):
    return (
        any(part in EXCLUDED_DIRS for part in rel_parts)
        or name in EXCLUDED_NAMES
        or suffix.lower() == ".pyc"
    )


def _is_excluded_plugin_manifest(rel):
    """Exclude only explicit host plugin manifest files/directories; never ignore arbitrary JSON."""
    return rel.parts[0] == ".claude-plugin" or (
        len(rel.parts) == 1 and rel.name in EXCLUDED_PLUGIN_MANIFEST_FILES
    )


def manifest(root):
    root_path = Path(root)
    return {
        p.relative_to(root_path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((root_path / "skills").rglob("*"))
        if p.is_file()
        and not p.is_symlink()
        and not _is_excluded_common(p.relative_to(root_path).parts, p.name, p.suffix)
    }


def _select_skill_root(resolved_base):
    if (resolved_base / "SKILL.md").exists() or (resolved_base / "SKILL.md").is_symlink():
        return resolved_base
    direct_child = resolved_base / SKILL_NAME
    if direct_child.is_dir() and not direct_child.is_symlink():
        return direct_child.resolve()
    bundle_child = resolved_base / "skills" / SKILL_NAME
    if bundle_child.is_dir() and not bundle_child.is_symlink():
        return bundle_child.resolve()
    return resolved_base


def verify_installed(root, installed_dir):
    """Read-only SHA-256 comparison against an installed plugin directory without printing private paths."""
    root_path = Path(root)
    prefix = f"skills/{SKILL_NAME}/"
    expected = {
        rel[len(prefix):]: sha
        for rel, sha in manifest(root_path).items()
        if rel.startswith(prefix)
    }

    def _error_result(message, read_errors=0):
        return {
            "ok": False,
            "error": message,
            "expected_count": len(expected),
            "matched_count": 0,
            "missing": sorted(expected),
            "mismatched": [],
            "extra_count": 0,
            "extra_categories": {},
            "read_errors": read_errors,
        }

    try:
        base = Path(installed_dir)
        if not base.exists() or base.is_symlink() or not base.is_dir():
            return _error_result("Installed directory not found")
        skill_root = _select_skill_root(base.resolve())
    except OSError:
        return _error_result("Installed directory is inaccessible", read_errors=1)

    seen = set()
    matched_count = 0
    mismatched = []
    extra_categories = {}
    read_errors = 0

    def _record_extra(category):
        extra_categories[category] = extra_categories.get(category, 0) + 1

    def _walk_dir(current_dir):
        nonlocal matched_count, read_errors
        try:
            entries = sorted(current_dir.iterdir(), key=lambda p: p.name)
        except OSError:
            read_errors += 1
            return
        for item in entries:
            rel = item.relative_to(skill_root)
            if _is_excluded_common(rel.parts, item.name, item.suffix) or _is_excluded_plugin_manifest(rel):
                continue
            rel_posix = rel.as_posix()
            if item.is_symlink():
                if rel_posix in expected:
                    seen.add(rel_posix)
                    mismatched.append(rel_posix)
                else:
                    _record_extra("symlink")
                continue
            try:
                is_dir = item.is_dir()
            except OSError:
                read_errors += 1
                if rel_posix in expected:
                    seen.add(rel_posix)
                    mismatched.append(rel_posix)
                else:
                    _record_extra("unreadable_entry")
                continue
            if is_dir:
                _walk_dir(item)
                continue
            try:
                resolved_item = item.resolve()
                inside = resolved_item.is_relative_to(skill_root)
            except OSError:
                read_errors += 1
                if rel_posix in expected:
                    seen.add(rel_posix)
                    mismatched.append(rel_posix)
                else:
                    _record_extra("unreadable_entry")
                continue
            if not inside:
                if rel_posix in expected:
                    seen.add(rel_posix)
                    mismatched.append(rel_posix)
                else:
                    _record_extra("outside_root")
                continue
            if rel_posix in expected:
                seen.add(rel_posix)
                try:
                    digest = hashlib.sha256(resolved_item.read_bytes()).hexdigest()
                except OSError:
                    read_errors += 1
                    mismatched.append(rel_posix)
                    continue
                if digest == expected[rel_posix]:
                    matched_count += 1
                else:
                    mismatched.append(rel_posix)
            else:
                _record_extra("unexpected_file")

    _walk_dir(skill_root)
    missing = sorted(rel for rel in expected if rel not in seen)
    mismatched.sort()
    extra_count = sum(extra_categories.values())
    ok = (
        not missing
        and not mismatched
        and extra_count == 0
        and read_errors == 0
        and matched_count == len(expected)
    )
    return {
        "ok": ok,
        "expected_count": len(expected),
        "matched_count": matched_count,
        "missing": missing,
        "mismatched": mismatched,
        "extra_count": extra_count,
        "extra_categories": extra_categories,
        "read_errors": read_errors,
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
    try:
        result = verify_installed(root, args.verify)
    except OSError:
        result = {"ok": False, "error": "Installed directory is inaccessible", "read_errors": 1}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
