"""Install skills from skills/ without overwriting existing folders."""
import argparse
from pathlib import Path
import shutil
import sys

LEGACY_SKILLS = ("dianping-note", "venue-research", "virtual-tryon-assistant")


def find_legacy_skills(dest):
    """Return legacy skill folder or symlink names left in dest."""
    return [name for name in LEGACY_SKILLS if (dest / name).exists() or (dest / name).is_symlink()]

def install(dest):
    src = Path(__file__).resolve().parents[1] / "skills"
    skills = [p for p in sorted(src.iterdir()) if (p / "SKILL.md").is_file()]
    conflicts = [p.name for p in skills if (dest / p.name).exists() or (dest / p.name).is_symlink()]
    if conflicts:
        raise FileExistsError("Existing skills not modified: " + ", ".join(conflicts))
    dest.mkdir(parents=True, exist_ok=True)
    for p in skills:
        shutil.copytree(p, dest / p.name)
    return len(skills)

def main():
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--agent", choices=["codex", "claude-code"])
    g.add_argument("--target", type=Path)
    p.add_argument("--global", dest="global_scope", action="store_true")
    a = p.parse_args()
    base = Path.home() if a.global_scope else Path.cwd()
    dest = a.target or base / (".agents" if a.agent == "codex" else ".claude") / "skills"
    legacy = find_legacy_skills(dest)
    try:
        count = install(dest)
    except FileExistsError as err:
        if legacy:
            print(
                "Note: legacy skill folders left untouched (now unified into dianping-assistant): "
                + ", ".join(legacy),
                file=sys.stderr,
            )
        raise SystemExit(str(err))
    print(f"Installed {count} skill(s) into {dest}")
    if legacy:
        print("Note: legacy skill folders left untouched (now unified into dianping-assistant): " + ", ".join(legacy))
if __name__ == "__main__":
    main()
