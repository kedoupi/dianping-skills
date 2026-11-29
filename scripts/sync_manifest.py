"""Generate a deterministic SHA-256 inventory of portable skill source."""
import hashlib
import json
from pathlib import Path

def manifest(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root / "skills").rglob("*"))
            if p.is_file() and "assets" not in p.relative_to(root).parts
            and "__pycache__" not in p.parts}
if __name__ == "__main__":
    print(json.dumps(manifest(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True))
