"""Deterministic home diary task ledger; rendering and visual review remain host tasks."""
import argparse
import hashlib
import json
from pathlib import Path

ENV_CHECKS = ("window_view", "layout", "curtain", "lamps", "light_direction", "exposure")
FINAL_CHECKS = ("identity", "window_view", "layout", "curtain", "lamps", "light_direction",
                "exposure", "selfie", "outfit", "expression", "ai_label")
VERSION = 6


class WeatherMissing(ValueError):
    """Weather was not obtained; HOME images must stop."""


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprint(context, profile_hash, room_hash, layout_hash):
    # Deliberately exact: different time/weather/daylight cannot reuse a prior frame.
    payload = [VERSION, context, profile_hash, room_hash, layout_hash]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def prepare(context, profile, room, layout):
    weather = context["weather"]
    if weather.get("status") != "model_data":
        raise WeatherMissing("Weather %s (%s); no substitute used. Diary text is unaffected." %
                             (weather.get("status"), weather.get("reason", "no reason recorded")))
    return {"version": VERSION, "context": context,
            "room_reference": str(Path(room).resolve()),
            "key": fingerprint(context, digest(profile), digest(room), digest(layout)),
            "references": {"profile": digest(profile), "room": digest(room), "layout": digest(layout)},
            "stage": "environment",
            "attempts": {"environment": 0, "portrait": 0}}


def prompt(task, stage, environment=None):
    if task["stage"] != stage:
        raise ValueError("Invalid stage transition")
    if task.get("version") != VERSION or digest(task["room_reference"]) != task["references"]["room"]:
        raise ValueError("Prepare again with the original room reference and re-review the environment")
    c = task["context"]
    rules = ["Attach the original room photo as the window-view reference: " + task["room_reference"],
             "Preserve each visible window’s exterior from that photo, including building facades, "
             "rooflines, tree trunks and their relative positions. Camera movement may change crop, "
             "perspective and occlusion. Weather and time may change illumination and foliage. "
             "Do not invent scenery beyond the reference or expose a view through opaque curtains. "
             "For additions and revisions keep using the original, even when a prior frame is supplied.",
             "Preserve authorized room geometry and furniture.",
             "Use these exact simulated lighting inputs: " + json.dumps(c, ensure_ascii=False),
             "No unspecified lamps or independent frontal face fill.",
             "No sharp direct sunlight if direct_light is blocked_or_diffused.",
             "All unlisted lamps off; extinguish decorative candles."]
    if stage == "portrait":
        if environment is None or digest(environment) != task["environment_review"]["image_sha256"]:
            raise ValueError("Approved environment image required")
        rules.append("Use approved environment image as lighting/geometry anchor; identity reference does not control lighting. Phone front selfie, camera outside frame; natural skin and posture.")
    return "\n".join(rules)


def review(task, stage, image, checks, *, cache=None):
    if task["stage"] != stage:
        raise ValueError("Invalid stage transition")
    if task.get("version") != VERSION:
        raise ValueError("Prepare again and re-review the environment with the original room reference")
    if cache is not None:
        if stage != "environment" or cache.get("key") != task["key"] or cache.get("image_sha256") != digest(image):
            raise ValueError("Cache mismatch")
        if cache.get("checks") != checks:
            raise ValueError("Cache review mismatch")
    expected = ENV_CHECKS if stage == "environment" else FINAL_CHECKS
    if set(checks) != set(expected) or any(type(v) is not bool for v in checks.values()):
        raise ValueError("Complete boolean visual review required")
    task["attempts"][stage] += 1
    record = {"key": task["key"], "image_sha256": digest(image), "checks": checks}
    task[stage + "_review"] = record
    if all(checks.values()):
        task["stage"] = "portrait" if stage == "environment" else "complete"
    elif task["attempts"][stage] >= 3:
        task["stage"] = "failed"
    return task


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("prepare")
    for arg in ("context", "profile", "room", "layout", "task"):
        a.add_argument("--" + arg, type=Path, required=True)
    for name in ("prompt", "review"):
        a = sub.add_parser(name)
        a.add_argument("--task", type=Path, required=True)
        a.add_argument("--stage", choices=("environment", "portrait"), required=True)
        if name == "prompt":
            a.add_argument("--environment", type=Path)
        if name == "review":
            a.add_argument("--image", type=Path, required=True)
            a.add_argument("--checks", type=Path, required=True)
            a.add_argument("--cache", type=Path)
    a = p.parse_args()
    try:
        if a.command == "prepare":
            task = prepare(json.loads(a.context.read_text()), a.profile, a.room, a.layout)
        else:
            task = json.loads(a.task.read_text())
            if a.command == "prompt":
                print(prompt(task, a.stage, a.environment))
                return
            task = review(task, a.stage, a.image, json.loads(a.checks.read_text()),
                          cache=json.loads(a.cache.read_text()) if a.cache else None)
        a.task.write_text(json.dumps(task, ensure_ascii=False, indent=2))
        print(task["stage"])
    except WeatherMissing as e:
        p.exit(3, str(e) + "\n")
    except (ValueError, KeyError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
