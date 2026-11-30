"""Route visually inspected watermark findings; never infer removal permission."""
import argparse
import json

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

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    args = parser.parse_args()
    with open(args.file, encoding="utf-8") as source:
        print(json.dumps(decide(json.load(source)), ensure_ascii=False))
