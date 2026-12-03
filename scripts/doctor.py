"""Check optional configuration without printing personal paths or credentials."""
import os
import json
from pathlib import Path

def report():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts"))
    try:
        from amap_poi import resolve_key
    finally:
        sys.path.pop(0)
    try:
        amap = "configured" if resolve_key() else "optional: unset"
    except (ValueError, OSError):
        amap = "invalid private configuration"
    result = {"AMAP_WEB_SERVICE_KEY": amap}
    for k in ("CHARACTER_REFERENCE_PATH", "COSTUME_DATASET_PATH", "EXPRESSION_DATASET_PATH"):
        v = os.getenv(k)
        state = "optional: unset"
        if v:
            state = "readable" if Path(v).is_file() else "missing"
            if state == "readable" and k.endswith("DATASET_PATH"):
                try:
                    data = json.loads(Path(v).read_text(encoding="utf-8"))
                    state = "valid JSON array" if isinstance(data, list) else "expected JSON array"
                except (ValueError, OSError):
                    state = "invalid JSON"
        result[k] = state
    for k in ("COSTUME_IMAGE_BASE_TO", "COSTUME_IMAGE_BASE_MI", "EXPRESSION_IMAGE_BASE_OT", "EXPRESSION_IMAGE_BASE_I"):
        result[k] = "configured" if os.getenv(k) else "optional: unset"
    home = os.getenv("HOME_ASSET_DIR")
    names = ("profile.json", "layout.png", "living.png", "bedroom.png", "kitchen.png", "bathroom.png", "dining.png", "wardrobe.png")
    result["HOME_ASSET_DIR"] = ("readable" if all((Path(home)/n).is_file() for n in names) else "missing assets") if home else "optional: unset"
    return result
if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
    print("Host search, image generation and visual inspection require manual runtime verification.")
