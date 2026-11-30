"""Bind visual observations to a specific image and its visible scene inventory."""
import argparse
import hashlib
import json
from pathlib import Path

GLOBAL = ("sources", "exposure", "camera", "shadow_direction")
SUBJECT = ("local_light", "material_response", "scale", "occlusion")
CONTACT = ("geometry", "contact_shadow", "support_or_deformation")


def required(scene):
    subjects = scene["subjects"]
    if not isinstance(subjects, dict) or not subjects:
        raise ValueError("identify visible subjects and their materials")
    keys = list(GLOBAL)
    for name, material in subjects.items():
        if not name.strip() or not isinstance(material, str) or not material.strip():
            raise ValueError("missing subject or material")
        keys.extend(f"subject/{name}/{check}" for check in SUBJECT)
    for left, action, right in scene["relations"]:
        if left not in subjects or right not in subjects or not action.strip() or left == right:
            raise ValueError("invalid relation")
        keys.extend(f"interaction/{left}/{action}/{right}/{check}" for check in CONTACT)
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate check")
    return keys


def template(scene, image):
    return {"image_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
            "scene_sha256": hashlib.sha256(json.dumps(scene, sort_keys=True).encode()).hexdigest(),
            "checks": dict.fromkeys(required(scene))}


def passed(expected, actual):
    return (actual.keys() == expected.keys()
            and all(actual[k] == expected[k] for k in ("image_sha256", "scene_sha256"))
            and isinstance(actual["checks"], dict)
            and actual["checks"].keys() == expected["checks"].keys()
            and all(value is True for value in actual["checks"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    expected = template(json.loads(args.scene.read_text()), args.image)
    if args.review:
        ok = passed(expected, json.loads(args.review.read_text()))
        print("PASS" if ok else "REPAIR")
        raise SystemExit(0 if ok else 1)
    print(json.dumps(expected, indent=2, ensure_ascii=False))
