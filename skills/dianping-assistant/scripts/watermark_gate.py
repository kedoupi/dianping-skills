"""Route visually inspected watermark findings; never infer removal permission."""
import argparse
import json
import hashlib
from pathlib import Path

def decide(record):
    if record.get("inspected") is not True or not isinstance(record.get("marks"), list):
        return {"action": "INSPECT", "repair": [], "preserve": []}
    repair, preserve = [], []
    for mark in record["marks"]:
        if not isinstance(mark, dict) or not mark.get("region"):
            return {"action": "INSPECT", "repair": [], "preserve": []}
        if mark.get("kind") == "overlay" and mark.get("permission") == "remove":
            repair.append(mark["region"])
        else:
            preserve.append(mark["region"])
    return {"action": "REPAIR" if repair else "PASS", "repair": repair, "preserve": preserve}

# Marks the rules require keeping; anything else that is not scene text stays on hold.
REQUIRED_MARKS = {"attribution", "provenance"}
REGIONS = {"full", "top_left", "top_right", "bottom_left", "bottom_right"}


def deliverable(mark):
    return mark.get("kind") == "scene_text" or (
        mark.get("kind") in REQUIRED_MARKS and mark.get("permission") == "preserve")


def delivery(record, image):
    """Bind a human/agent visual review to the exact bytes selected for delivery."""
    digest = hashlib.sha256(Path(image).read_bytes()).hexdigest()
    checks = record.get("clean_regions")
    if (record.get("sha256") != digest or not isinstance(checks, dict)
            or set(checks) != REGIONS or any(v is not True for v in checks.values())):
        return {"action": "HOLD"}
    gate = decide(record)
    if gate["action"] != "PASS" or not all(deliverable(m) for m in record["marks"]):
        return {"action": "HOLD"}
    return {"action": "DELIVER", "sha256": digest}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--delivery-image", type=Path)
    args = parser.parse_args()
    with open(args.file, encoding="utf-8") as source:
        record = json.load(source)
    result = delivery(record, args.delivery_image) if args.delivery_image else decide(record)
    print(json.dumps(result, ensure_ascii=False))
    if args.delivery_image and result["action"] != "DELIVER":
        raise SystemExit(1)
