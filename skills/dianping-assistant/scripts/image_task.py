"""One-image task ledger. The host searches, renders and looks; this script routes and gates.

Exit codes: 0 accepted, 1 REPAIR/EXHAUSTED/HOLD, 2 invalid input or step,
3 BLOCKED because required data was not obtained. Nothing is ever substituted.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_direction
import environment_engine as engine
import resource_resolver
import watermark_gate

VERSION = 2

# ---- Policy data -----------------------------------------------------------
ENUMS = {
    "entry": ("review", "photo", "text"),
    "operation": ("portrait", "text"),
    "place": ("venue", "none"),
    "light_request": ("default", "keep_source", "new_time"),
    "setting": ("indoor", "outdoor"),
    "time_source": ("now", "specified"),
    "lamp_basis": ("opening_hours", "creative_assumption"),
    "scene": ("entrance", "table", "cafe", "other"),
    "mood": ("neutral", "low", "happy"),
    "activity": ("none", "hands_busy"),
    "camera": ("auto", "selfie", "friend"),
}
ENTRY = {"review": {"portrait", "text"}, "photo": {"portrait"}, "text": {"text"}}
# (operation, place, light_request) -> light. A missing key is an error, never a guess.
# Other image flows are not in v1 and keep their own documented commands.
LIGHT = {("portrait", "venue", "default"): "venue", ("portrait", "venue", "new_time"): "venue",
         ("portrait", "venue", "keep_source"): "source", ("text", "none", "default"): "none"}
DATA = {"venue": ("coordinates", "timezone")}   # venue also needs weather, queried here.
# Asset -> resource key. This script searches these itself; the host cannot declare the result.
RESOURCES = {"identity": "CHARACTER_REFERENCE_PATH", "outfit_dataset": "COSTUME_DATASET_PATH",
             "expression_dataset": "EXPRESSION_DATASET_PATH"}
# A picture is required when the user asked for it or its dataset is configured.
DATASETS = {"outfit": "outfit_dataset", "expression": "expression_dataset"}
PROGRAM = ("weather",) + tuple(RESOURCES)       # Searched by this script, retried by resume.
LOOKUPS = ("coordinates", "timezone", "opening_hours", "scene") + tuple(DATASETS)
SAME_VENUE = ("coordinates", "timezone", "opening_hours", "scene")
MAX_PER_SOURCE, MAX_RESUMES = 2, 2

PERSON = ("identity", "outfit", "expression", "anatomy")
CORE = ("identity", "source_or_scene", "venue_geometry", "provenance")
NOT_APPLICABLE = ("outfit", "expression", "solar_shadows", "surface_reflections")
LIMITS = {"initial": 1, "repair": 2, "regenerate": 1, "watermark": 2}
ROLES = {"identity": "Identity only: face, hair and skin tone. Never its lighting.",
         "outfit": "Garment cut, colour, fabric and layering only. Never its lighting.",
         "expression": "Gaze, mouth and intensity only. Never its identity or lighting."}
SCENE_ROLE = {"source": "Authoritative for space, camera, image quality, lighting, exposure and colour.",
              "venue": "Space, signs, materials, fixture positions and image quality only, never lighting."}
DISCLOSURE = "AI 人物合成图·非真实到店照片"
LAMP_NOTE = "灯具开关为创作设定，未经核实"
LABELS = {"coordinates": "门店坐标", "timezone": "门店时区", "weather": "目标时刻天气", "opening_hours": "营业时间", "scene": "场景照片",
          "identity": "人物参考图", "outfit": "服装参考图", "expression": "表情参考图",
          "outfit_dataset": "服装库", "expression_dataset": "表情库"}
FIELDS = set(ENUMS) | {"time", "observation", "limited_space", "venue_id", "requested_assets", "lookups",
                      "assets", "skill_dirs"}
CHILD = {"revise": set(), "add": {"scene", "mood", "activity", "camera", "limited_space", "setting", "lookups",
                                 "observation", "requested_assets"}}


class TaskError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise TaskError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve(intake):
    """Return the one policy for an intake; unknown or undecided input is an error."""
    need(isinstance(intake, dict), "intake must be a JSON object")
    need(not set(intake) - FIELDS, f"unknown fields: {sorted(set(intake) - FIELDS)}")
    for field, allowed in ENUMS.items():
        need(field not in intake or intake[field] in allowed,
             f"{field}={intake.get(field)!r} is not one of {list(allowed)}")
    for field in ("entry", "operation", "place", "light_request"):
        need(field in intake, f"missing field: {field}")
    operation = intake["operation"]
    need(operation in ENTRY[intake["entry"]], f"entry {intake['entry']} does not allow {operation}")
    key = (operation, intake["place"], intake["light_request"])
    need(key in LIGHT, f"no decided policy for {key}")
    light = LIGHT[key]
    requested = intake.get("requested_assets", [])
    need(isinstance(requested, list) and set(requested) <= set(DATASETS),
         f"requested_assets must be from {list(DATASETS)}")
    need(isinstance(intake.get("limited_space", False), bool), "limited_space must be true or false")
    assets, skills = intake.get("assets", {}), intake.get("skill_dirs", [])
    need(isinstance(assets, dict) and set(assets) <= set(RESOURCES)
         and all(isinstance(v, dict) and set(v) <= {"explicit", "project"}
                 and all(isinstance(x, str) and x for x in v.values()) for v in assets.values()),
         f"assets maps {list(RESOURCES)} to explicit/project files")
    need(isinstance(skills, list) and all(isinstance(x, str) and x for x in skills)
         and all(resource_resolver.is_skill(x) for x in skills), "skill_dirs must list installed Skill folders")
    policy = {"light": light, "camera": "none", "requires": []}
    if light == "none":
        return policy
    need(intake.get("venue_id"), "a venue image needs venue_id")
    if light == "source":
        need(intake.get("observation"), "source needs an actual light observation")
        need(not {"time", "time_source", "lamp_basis"} & set(intake), "source takes no target time or lamp_basis")
        need(intake.get("camera", "auto") == "auto", "source keeps the original camera; resolve this conflict first")
        policy["camera"] = "source"
    else:
        need("observation" not in intake, "observation is only valid for source")
        for field in ("setting", "time_source", "lamp_basis", "scene"):
            need(intake.get(field), f"venue needs {field}")
        need((intake["time_source"] == "specified") == bool(intake.get("time")),
             "time is required for specified and forbidden for now")
        need(not intake.get("time") or re.match(r"\d{4}-\d\d-\d\dT\d\d", str(intake["time"])),
             "time needs a date and an hour, such as 2026-12-01T12:00")
        need(intake["light_request"] != "new_time" or intake["time_source"] == "specified",
             "new_time needs a specified time")
        need((intake["scene"] != "entrance") or intake["setting"] == "outdoor", "an entrance is not an indoor scene")
        policy["camera"] = "adaptive"
    checks = engine.CHECKS + (engine.VENUE_CHECKS if light == "venue" else ()) + PERSON
    policy.update(requires=list(DATA.get(light, ())) + ["scene"] + requested, checks=list(checks),
                  core=[c for c in CORE if c in checks],
                  not_applicable=[c for c in NOT_APPLICABLE if c in checks],
                  limits=dict(LIMITS), disclosure=DISCLOSURE)
    if intake.get("lamp_basis") == "opening_hours":
        policy["requires"].append("opening_hours")
    elif light == "venue":
        policy["disclosure"] += "；" + LAMP_NOTE
    return policy


# ---- Lookups ---------------------------------------------------------------
def failure(field, status, attempts):
    sources = [{"source": a["source"], "result": a["result"], "reason": a.get("reason", "")} for a in attempts]
    meaning = ("已查来源都正常返回，但没有这项数据" if status == "not_found"
               else "有来源没查成，无法确认有没有这项数据")
    tried = "；".join(a["source"] + ("（%s）" % a["reason"] if a["reason"] else "") for a in sources)
    return {"field": field, "status": status, "attempts": sources,
            "message": f"查不到{LABELS[field]}：{meaning}。已查：{tried}。"}


def picture_problem(path):
    try:
        resource_resolver.image_suffix(Path(path).read_bytes())
    except FileNotFoundError:
        return "not_found", "文件不存在"
    except ValueError:
        return "unavailable", "文件损坏或格式不支持"
    except OSError:
        return "unavailable", "文件无法读取"
    return None


def classify(field, record, intake):
    """Derive the status from recorded attempts; the caller cannot declare it."""
    venue_id = intake.get("venue_id")
    allowed = {"subject_id", "attempts", "value"} | ({"setting"} if field == "scene" else set())
    need(isinstance(record, dict) and set(record) <= allowed, f"{field}: use only {sorted(allowed)}")
    attempts = record.get("attempts")
    need(isinstance(attempts, list) and attempts, f"{field}: not searched yet")
    counts = {}
    for attempt in attempts:
        need(isinstance(attempt, dict) and set(attempt) <= {"source", "result", "reason"}
             and isinstance(attempt.get("source"), str) and attempt["source"]
             and isinstance(attempt.get("reason", ""), str)
             and attempt.get("result") in ("found", "empty", "error"),
             f"{field}: each attempt needs source and result found/empty/error")
        need(attempt["result"] != "error" or attempt.get("reason"), f"{field}: an error needs a reason")
        counts[attempt["source"]] = counts.get(attempt["source"], 0) + 1
        need(counts[attempt["source"]] <= MAX_PER_SOURCE, f"{field}: too many tries of one source")
    results = [a["result"] for a in attempts]
    if "found" not in results:
        need("value" not in record, f"{field}: a value needs a found attempt")
        return None, failure(field, "unavailable" if "error" in results else "not_found", attempts)
    value = record.get("value")
    need(value is not None, f"{field}: found needs a value")
    if venue_id and field in SAME_VENUE:
        need(record.get("subject_id") == venue_id, f"{field}: 属于其他门店；首版不支持使用其他门店的资料或背景")
    if field == "coordinates":
        need(isinstance(value, dict) and set(value) == {"latitude", "longitude"}
             and all(type(v) in (int, float) for v in value.values())
             and -90 <= value["latitude"] <= 90 and -180 <= value["longitude"] <= 180, "invalid coordinates")
    elif field == "timezone":
        ZoneInfo(value)
    elif field == "opening_hours":
        need(isinstance(value, str) and value.strip(), "opening_hours must be the verified text")
    else:
        need(isinstance(value, str) and value, f"{field}: value must be a file")
        need(field != "scene" or "setting" not in intake or record.get("setting") == intake["setting"],
             f"scene: the photo must be seen to be {intake.get('setting')}; otherwise record the attempt as empty")
        problem = picture_problem(value)
        if problem:
            return None, failure(field, problem[0], [
                a for a in attempts if a["result"] != "found"] + [{"source": "本地文件检查", "reason": problem[1],
                "result": "empty" if problem[0] == "not_found" else "error"}])
    return value, None


def find_assets(task):
    """Search configured resources once; a found or unset result stays fixed for this task."""
    intake, failures = task["intake"], []
    for asset, key in RESOURCES.items():
        role = next((r for r, dataset in DATASETS.items() if dataset == asset), None)
        if role in intake.get("requested_assets", []):
            continue    # The user's own picture for this task comes first; its dataset is not used.
        if asset not in task["resources"]:
            skills = [resource_resolver.SKILL] + intake.get("skill_dirs", [])
            result = resource_resolver.resolve(key, task["assets_dir"], skills=skills,
                                               **intake.get("assets", {}).get(asset, {}))
            if result["status"] != "found" and (result["configured"] or role is None):
                failures.append(failure(asset, result["status"], result["attempts"]))
                continue
            path = result.get("value")
            task["resources"][asset] = path and {"path": str(Path(path).resolve()), "sha256": digest(path)}
        if task["resources"][asset]:
            check_file(task["resources"][asset], asset)
    return failures


def assess(task, response=None):
    """Move a new or blocked task to planned, or record exactly what is missing."""
    intake, policy = task["intake"], task["policy"]
    lookups = intake.get("lookups", {})
    need(isinstance(lookups, dict) and set(lookups) <= set(LOOKUPS), f"lookups must be from {list(LOOKUPS)}")
    text = policy["light"] == "none"
    missing = [] if text else find_assets(task)
    fields = list(lookups) if text else policy["requires"] + [
        role for role, dataset in DATASETS.items()
        if role not in policy["requires"] and (role in lookups or task["resources"].get(dataset))]
    found = {}
    for field in fields:
        need(field in lookups, f"{field}: not searched yet")
        found[field], problem = classify(field, lookups[field], intake)
        if problem:
            missing.append(problem)
    if text:
        task.update(stage="text_ready", failures=missing)
        return
    references = {role: {"path": str(Path(found[role]).resolve()), "sha256": digest(found[role])}
                  for role in ("scene",) + tuple(DATASETS) if found.get(role)}
    if task["resources"].get("identity"):
        references["identity"] = task["resources"]["identity"]
    task["references"] = [{"role": role, **references[role]}
                          for role in ("scene", "identity") + tuple(DATASETS) if role in references]
    if not missing:
        missing = set_context(task, found, response)
    else:
        task["weather_gate"]["request"] = None    # Weather is not the missing item now.
    task["failures"], task["stage"] = missing, "blocked" if missing else "planned"
    if missing:
        task["context"] = None


def set_context(task, found, response=None):
    intake, light = task["intake"], task["policy"]["light"]
    if light == "source":
        task["context"] = engine.scene_context("source", observation=intake["observation"])
        return []
    if task["inherited"]:
        stamp, meteo = dt.datetime.fromisoformat(task["inherited"]["timestamp"]), task["inherited"]["weather"]
    else:
        zone = ZoneInfo(found["timezone"])
        stamp = dt.datetime.fromisoformat(intake.get("time") or task["requested_at"])
        stamp = stamp.replace(tzinfo=zone) if stamp.tzinfo is None else stamp.astimezone(zone)
        place = found["coordinates"]
        where = (stamp, place["latitude"], place["longitude"], found["timezone"])
        meteo = engine.venue_weather(task["weather_gate"], response, *where)
        if meteo["status"] != "model_data":
            status = "not_found" if meteo["status"] == "not_found" else "unavailable"
            return [failure("weather", status, [{"source": meteo.get("source", "Open-Meteo"),
                    "result": "empty" if status == "not_found" else "error",
                    "reason": meteo.get("reason", "")}])]
    task["context"] = engine.scene_context(intake["setting"], stamp, found["coordinates"]["latitude"],
                                           found["coordinates"]["longitude"], meteo)
    task["context"]["reference_role"] = "venue_geometry"
    task["context"]["opening_hours"] = found.get("opening_hours")
    return []


def plan(intake, assets_dir, parent=None, action=None):
    resources = {}
    inherited = base = link = None
    if action:
        need(isinstance(intake, dict) and parent is not None, f"{action} needs a parent and a changes object")
        need(parent.get("context"), "the parent task has no completed plan to inherit")
        bad = sorted(set(intake) - CHILD[action])
        changed = set(intake.get("lookups", {})) & {"coordinates", "timezone"}
        need(action != "add" or parent["policy"]["light"] != "source" or "scene" not in intake.get("lookups", {})
             or intake.get("observation"), "a new scene needs a new light observation")
        need(not bad and not changed, f"{action} inherits mode, time and place; cannot change {bad + sorted(changed)}")
        check_references(parent)
        resources = dict(parent["resources"])
        if parent["policy"]["light"] == "venue":
            inherited = {k: parent["context"][k] for k in ("timestamp", "weather")}
        if action == "revise":
            need(parent["approved"], "revise needs an approved image")
            base = check_file(parent["approved"], "approved parent image")
        intake = {**parent["intake"], **intake,
                  "lookups": {**parent["intake"]["lookups"], **intake.get("lookups", {})}}
        link = {"action": action, "task_id": parent["task_id"]}
    policy = resolve(intake)
    task = {"version": VERSION, "task_id": os.urandom(8).hex(), "stage": "new", "parent": link,
            "requested_at": dt.datetime.now(dt.timezone.utc).isoformat(), "inherited": inherited,
            "intake": intake, "policy": policy, "context": None, "camera": None, "failures": [],
            "weather_gate": {"request": None, "closed": False},
            "resumes": 0, "assets_dir": str(assets_dir), "resources": resources, "references": [], "base": base, "next_kind": "initial", "candidates": [],
            "approved": None, "outcome": None}
    if policy["camera"] == "adaptive":
        task["camera"] = camera_direction.select_camera(
            intake["scene"], intake.get("mood", "neutral"), intake.get("activity", "none"),
            intake.get("camera", "auto"), not intake.get("limited_space", False))
    assess(task)
    return task


def resume(task, lookups, response=None):
    """Retry only what failed. Mode, time, venue and already found data stay fixed."""
    require_stage(task, "blocked")
    need(response is None or task["weather_gate"]["request"], "no weather_request; the host may not supply weather")
    need(task["resumes"] < MAX_RESUMES, "no lookup retries left; the result stays 查不到")
    failed = {f["field"] for f in task["failures"]}
    # A repaired dataset makes its picture required, so that first lookup may arrive now.
    allowed = {f for f in failed if f not in PROGRAM} | {
        role for role, dataset in DATASETS.items() if dataset in failed and role not in task["intake"].get("lookups", {})}
    need(isinstance(lookups, dict) and set(lookups) <= allowed, f"only failed lookups may be added: {sorted(allowed)}")
    need(lookups or failed & set(PROGRAM), "add new attempts for a failed lookup")
    for field, record in lookups.items():
        need(isinstance(record, dict) and isinstance(record.get("attempts"), list) and record["attempts"],
             f"{field}: add new attempts")
        earlier = task["intake"]["lookups"].get(field, {}).get("attempts", [])
        # An earlier file that turned out missing or damaged no longer counts as found.
        earlier = [{**a, "result": "error", "reason": "文件不存在、损坏或无法读取"} if a["result"] == "found" else a
                   for a in earlier]
        task["intake"]["lookups"][field] = {**record, "attempts": earlier + record["attempts"]}
    task["resumes"] += 1
    assess(task, response)


# ---- Image steps -----------------------------------------------------------
def check_file(item, label):
    need(intact(item), f"{label} is missing or changed")
    return dict(item)


def check_references(task):
    for item in task["references"]:
        check_file(item, item["role"] + " reference")


def require_stage(task, *stages):
    need(task["stage"] in stages, f"step not allowed at stage {task['stage']}; expected {list(stages)}")


def remaining(task):
    return {kind: limit - sum(c["kind"] == kind for c in task["candidates"])
            for kind, limit in task["policy"].get("limits", {}).items()}


def intact(item):
    return Path(item["path"]).is_file() and digest(item["path"]) == item["sha256"]


def last_reviewed(task, outcome):
    return next((c for c in reversed(task["candidates"]) if c["outcome"] == outcome), None)


def prompt(task):
    require_stage(task, "planned", "prompted", "repair")
    check_references(task)
    attach, rules = [], [engine.build_prompt(task["context"])]
    for item in task["references"]:
        attach.append(item["path"])
        role = SCENE_ROLE[task["policy"]["light"]] if item["role"] == "scene" else ROLES[item["role"]]
        rules.append(f"Reference {len(attach)} ({item['role']}): {role}")
    if task["camera"]:
        rules.append("Camera: " + json.dumps(task["camera"], ensure_ascii=False))
    edit, failed = task["base"], last_reviewed(task, "failed")
    if task["next_kind"] == "repair":
        edit = {k: failed[k] for k in ("path", "sha256")}
    if edit:
        attach.append(check_file(edit, "edit base")["path"])
        rules.append(f"Reference {len(attach)} (edit base): change only what is requested; keep accepted content.")
    if failed:
        rules.append("Fix these failed checks: " + ", ".join(failed["failed"]))
    task["stage"] = "prompted"
    return {"stage": "prompted", "kind": task["next_kind"], "attach": attach, "prompt": "\n".join(rules)}


def register(task, image):
    """Bind one candidate and return the null-filled template to complete after looking at it."""
    require_stage(task, "prompted", "inspecting", "approved", "exhausted")
    check_references(task)
    path = Path(image).resolve()
    sha = digest(path)
    if task["stage"] == "inspecting":
        need(sha == task["candidates"][-1]["sha256"], "registered image was replaced")
    else:
        used = [c["sha256"] for c in task["candidates"]] + [r["sha256"] for r in task["references"]]
        need(sha not in used + ([task["base"]["sha256"]] if task["base"] else []),
             "a reference, edit base or earlier candidate is not a new result")
        need(task["stage"] != "exhausted" or last_reviewed(task, "failed"), "no reviewed image to edit")
        kind = "watermark" if task["stage"] in ("approved", "exhausted") else task["next_kind"]
        need(remaining(task)[kind] > 0, f"no {kind} attempts left")
        task["candidates"].append({"kind": kind, "path": str(path), "sha256": sha, "outcome": None, "failed": [],
                                   "from": task["stage"]})
        task["approved"], task["stage"] = None, "inspecting"
    return {"stage": "inspecting", "not_applicable_allowed": task["policy"]["not_applicable"],
            "template": {"task_id": task["task_id"], "image_sha256": sha,
                         "checks": dict.fromkeys(task["policy"]["checks"]), "recovery": None}}


def lose(task):
    """Record a registered image or repair base that is gone or changed. Used attempts stay used."""
    require_stage(task, "inspecting", "approved", "repair", "prompted")
    if task["stage"] in ("repair", "prompted"):
        need(task["next_kind"] == "repair" and not intact(last_reviewed(task, "failed")), "no repair base is lost")
        return recover(task)
    current = task["candidates"][-1] if task["stage"] == "inspecting" else next(
        c for c in task["candidates"] if c["sha256"] == task["approved"]["sha256"])
    need(not intact(current), "the registered image is intact; review it instead")
    current["outcome"], task["approved"] = "lost", None
    if current["from"] == "exhausted":
        task["stage"] = "exhausted"
        return {"stage": "exhausted", "verdict": "EXHAUSTED", "next_kind": None}
    return recover(task)


def recover(task):
    approved, failed, left = last_reviewed(task, "approved"), last_reviewed(task, "failed"), remaining(task)
    if approved and intact(approved):
        task.update(stage="approved", approved={k: approved[k] for k in ("path", "sha256")})
        return {"stage": "approved", "verdict": "PASS"}
    if failed and intact(failed) and left["repair"] > 0:
        kind = "repair"
    else:
        kind = "regenerate" if left["regenerate"] > 0 else None
    task["next_kind"], task["stage"] = kind, "repair" if kind else "exhausted"
    return {"stage": task["stage"], "verdict": "REPAIR" if kind else "EXHAUSTED", "next_kind": kind}


def submit(task, record):
    require_stage(task, "inspecting")
    check_references(task)
    current, policy = task["candidates"][-1], task["policy"]
    need(isinstance(record, dict) and set(record) == {"task_id", "image_sha256", "checks", "recovery"}
         and isinstance(record["checks"], dict), "use the complete review template")
    need(record["task_id"] == task["task_id"], "review belongs to another task")
    check_file({k: current[k] for k in ("path", "sha256")}, "registered image")
    need(record["image_sha256"] == current["sha256"], "review belongs to another image")
    checks, recovery = record["checks"], record["recovery"]
    need(set(checks) == set(policy["checks"]),
         f"missing checks {sorted(set(policy['checks']) - set(checks))}; "
         f"unknown checks {sorted(set(checks) - set(policy['checks']))}")
    for name, value in checks.items():
        need(type(value) is bool or (value == "not_applicable" and name in policy["not_applicable"]),
             f"{name} must be an actual observation, got {value!r}")
    failed = [name for name in policy["checks"] if checks[name] is False]
    edited = current["kind"] == "watermark"
    original = last_reviewed(task, "approved")
    if not failed:
        need(recovery is None, "recovery must be null when every check passes")
        current.update(outcome="approved", checks=checks)
        task["stage"], task["approved"] = "approved", {k: current[k] for k in ("path", "sha256")}
        return {"stage": "approved", "verdict": "PASS"}
    need(recovery in ("repair", "regenerate"), "failed checks need recovery repair or regenerate")
    left = remaining(task)
    if edited and current["from"] == "exhausted":
        current.update(outcome="failed", checks=checks, failed=failed)
        task["stage"] = "exhausted"
        return {"stage": "exhausted", "verdict": "EXHAUSTED", "next_kind": None, "failed": failed}
    if edited and original and intact(original) and (recovery == "repair" or not left["regenerate"]):
        # Drop this edit: redo it from the approved image, or deliver that image.
        current.update(outcome="edit_failed", checks=checks, failed=failed)
        task.update(stage="approved", approved={k: original[k] for k in ("path", "sha256")})
        return {"stage": "approved", "verdict": "REPAIR", "next_kind": "watermark", "failed": failed}
    options = [kind for kind in ("repair", "regenerate") if left[kind] > 0]
    need(not options or recovery in options, f"{recovery} is used up; remaining: {options}")
    current.update(outcome="failed", checks=checks, failed=failed)
    task["next_kind"] = recovery if options else None
    task["stage"] = "repair" if options else "exhausted"
    return {"stage": task["stage"], "verdict": "REPAIR" if options else "EXHAUSTED",
            "next_kind": task["next_kind"], "failed": failed}


def deliver(task, image, watermark):
    require_stage(task, "approved", "exhausted")
    sha, unresolved, verdict = digest(image), [], "DELIVER"
    if task["stage"] == "approved":
        need(sha == task["approved"]["sha256"], "not the approved image")
    else:
        match = [c for c in task["candidates"] if c["sha256"] == sha and c["outcome"] == "failed"]
        need(match, "not a reviewed candidate of this task")
        unresolved, verdict = match[0]["failed"], "QUALITY_UNRESOLVED"
        if set(unresolved) & set(task["policy"]["core"]):
            return {"stage": task["stage"], "verdict": "HOLD", "reason": "core checks failed", "failed": unresolved}
    need(isinstance(watermark, dict), "the watermark record must be a JSON object")
    if watermark_gate.delivery(watermark, image)["action"] != "DELIVER":
        return {"stage": task["stage"], "verdict": "HOLD", "reason": "watermark gate"}
    task["stage"], task["outcome"] = "delivered", {
        "verdict": verdict, "sha256": sha, "unresolved": unresolved,
        "disclosure": task["policy"]["disclosure"], "public_evidence": False}
    return {"stage": "delivered", **task["outcome"]}


NEXT = {"blocked": "show messages as written; resume only after a further search of the same data",
        "planned": "prompt",
        "prompted": "check the host for an existing result first, then review --image; if none exists, rerun prompt, or review --lost when the repair base is gone",
        "inspecting": "if the file is gone or changed, review --lost; otherwise look at the registered image, fill the template, then review --checks",
        "repair": "prompt; if the repair base is gone or changed, review --lost", "approved": "deliver; if the file is gone or changed, review --lost; after a watermark edit, review --image NEW_FILE",
        "exhausted": "deliver a reviewed candidate with its unresolved checks, or report HOLD; "
                     "after a watermark edit of one, review --image NEW_FILE",
        "delivered": "none", "text_ready": "write the text; leave out facts listed in failures"}


def status(task):
    result = {"task_id": task["task_id"], "stage": task["stage"], "next": NEXT[task["stage"]],
              "light": task["policy"]["light"], "timestamp": (task["context"] or {}).get("timestamp"),
              "remaining": remaining(task), "failures": task["failures"],
              "messages": [f["message"] for f in task["failures"]], "outcome": task["outcome"]}
    if task["stage"] == "blocked":
        result.update(verdict="BLOCKED", stopped=["image"], unaffected=["text"],
                      resumes_left=MAX_RESUMES - task["resumes"])
        if task["weather_gate"]["request"] and result["resumes_left"]:
            result["weather_request"] = task["weather_gate"]["request"]
            result["next"] = ("fetch weather_request unchanged with a host tool, save the raw JSON and run "
                              "resume --weather FILE; if it cannot be fetched, show messages as written")
    return result


def load(path):
    task = json.loads(Path(path).read_text(encoding="utf-8"))
    need(isinstance(task, dict) and task.get("version") == VERSION, f"unsupported task version; expected {VERSION}")
    need(task.get("stage") in NEXT, f"unknown stage: {task.get('stage')!r}")
    return task


def save(path, task):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def run(a):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    if a.command == "plan":
        need(not a.task.exists(), "task file already exists; use status to continue")
        need(bool(a.parent) == bool(a.action), "--parent and --action go together")
        task = plan(read(a.intake), a.task.resolve().with_name(a.task.name + ".assets"),
                    load(a.parent) if a.parent else None, a.action)
        result = status(task)
    else:
        task = load(a.task)
        if a.command == "status":
            return status(task)
        if a.command == "resume":
            resume(task, read(a.lookups) if a.lookups else {}, a.weather.read_bytes() if a.weather else None)
            result = status(task)
        elif a.command == "prompt":
            result = prompt(task)
        elif a.command == "deliver":
            result = deliver(task, a.image, read(a.watermark))
        else:
            result = (lose(task) if a.lost else register(task, a.image) if a.image
                      else submit(task, read(a.checks)))
    save(a.task, task)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "resume", "prompt", "review", "deliver", "status"):
        p = sub.add_parser(name)
        p.add_argument("--task", type=Path, required=True)
        if name == "plan":
            p.add_argument("--intake", type=Path, required=True)
            p.add_argument("--parent", type=Path)
            p.add_argument("--action", choices=("add", "revise"))
        elif name == "resume":
            group = p.add_mutually_exclusive_group()
            group.add_argument("--lookups", type=Path)
            group.add_argument("--weather", type=Path, help="raw response fetched from weather_request")
        elif name == "review":
            group = p.add_mutually_exclusive_group(required=True)
            group.add_argument("--image", type=Path)
            group.add_argument("--checks", type=Path)
            group.add_argument("--lost", action="store_true", help="the registered image is gone or changed")
        elif name == "deliver":
            p.add_argument("--image", type=Path, required=True)
            p.add_argument("--watermark", type=Path, required=True)
    try:
        result = run(parser.parse_args(argv))
    except OSError as error:    # Its full text would show a private path.
        result = {"verdict": "ERROR", "message": f"file error: {error.strerror or type(error).__name__}"}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        result = {"verdict": "ERROR", "message": str(error)}
    # ASCII output cannot fail on a non-UTF-8 console after the task was saved.
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return {"ERROR": 2, "BLOCKED": 3, "REPAIR": 1, "EXHAUSTED": 1, "HOLD": 1}.get(result.get("verdict"), 0)


if __name__ == "__main__":
    raise SystemExit(main())
