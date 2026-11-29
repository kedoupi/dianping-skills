"""Install all four skills without overwriting existing folders."""
import argparse
from pathlib import Path
import shutil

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
    print(f"Installed {install(dest)} skills into {dest}")
if __name__ == "__main__":
    main()
