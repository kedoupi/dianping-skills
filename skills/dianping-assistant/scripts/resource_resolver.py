"""Find one authorized resource in a fixed order. Never substitutes or prints private locations.

Only an unset level is skipped. A level that is set but missing, damaged or unreadable stops the
search. Exit codes: 0 found, 3 not_found or unavailable. The image check covers format and
truncation only; the host must still open the returned copy and look at it.
"""
import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

# Resource key: same-type private file inside a Skill's assets folder.
RESOURCES = {"CHARACTER_REFERENCE_PATH": "portrait.webp",
             "COSTUME_DATASET_PATH": "costumes.json",
             "EXPRESSION_DATASET_PATH": "expressions.json"}
SKILL = Path(__file__).resolve().parents[1]
MAX_BYTES = 20 * 1024 * 1024


class HttpsOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise URLError("redirect left https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def png_complete(data):
    position = 8
    while position + 12 <= len(data):
        end = position + 12 + int.from_bytes(data[position:position + 4], "big")
        if data[position + 4:position + 8] == b"IEND":
            return end <= len(data)
        position = end
    return False


def jpeg_complete(data):
    """Skip header segments: an embedded thumbnail has its own end marker."""
    position = 2
    while position + 4 <= len(data) and data[position] == 0xFF:
        marker = data[position + 1]
        if marker == 0xFF:
            position += 1
        elif marker == 0xDA:
            return data.find(b"\xff\xd9", position + 2) != -1
        else:
            position += 2 + int.from_bytes(data[position + 2:position + 4], "big")
    return False


def image_suffix(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and png_complete(data):
        return ".png"
    if data.startswith(b"\xff\xd8\xff") and jpeg_complete(data):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= int.from_bytes(data[4:8], "little") + 8:
        return ".webp"
    raise ValueError("not a complete PNG, JPEG or WebP image")


def check(name, data):
    """Return the suffix for valid data; raise ValueError otherwise."""
    if not name.endswith("DATASET_PATH"):
        return image_suffix(data)
    records = json.loads(data.decode("utf-8-sig"))
    if not isinstance(records, list) or not records or not all(isinstance(x, dict) for x in records):
        raise ValueError("not a list of records")
    return ".json"


def read(value, opener):
    if value.startswith("https://"):
        request = Request(value, headers={"User-Agent": "DianpingSkills/1.0"})
        with opener(request, timeout=15) as response:
            data = response.read(MAX_BYTES + 1)
    else:
        data = Path(value).expanduser().read_bytes()
    if len(data) > MAX_BYTES:
        raise OverflowError
    return data


def is_skill(path):
    return (Path(path) / "SKILL.md").is_file()


def from_config(skill, name):
    config = skill / "assets/resource-config.json"
    try:
        data = json.loads(config.read_bytes().decode("utf-8-sig"))
    except FileNotFoundError:
        return None
    value = data.get(name) if isinstance(data, dict) else 0
    if value is not None and not isinstance(value, str):
        raise ValueError("invalid configuration")
    if value and "://" not in value and not Path(value).expanduser().is_absolute():
        value = str(config.parent / value)
    return value


def from_fixed(skill, name):
    path = skill / "assets" / RESOURCES[name]
    try:
        path.read_bytes()
    except FileNotFoundError:
        return None
    return str(path)


def resolve(name, out, explicit=None, project=None, env=None, skills=None, opener=None):
    env = os.environ if env is None else env
    opener = opener or build_opener(HttpsOnly()).open
    levels = [("本次指定", lambda: explicit), ("项目指定", lambda: project), ("环境变量", lambda: env.get(name))]
    for number, skill in enumerate(skills or [SKILL], 1):
        levels += [(f"Skill {number} 的配置", lambda s=Path(skill): from_config(s, name)),
                   (f"Skill {number} 的固定文件", lambda s=Path(skill): from_fixed(s, name))]
    attempts = []

    def stop(status, reason):
        attempts[-1].update(result="empty" if status == "not_found" else "error", reason=reason)
        return {"resource": name, "status": status, "configured": True, "attempts": attempts}

    for label, get in levels:
        attempts.append({"source": label, "result": "empty", "reason": "未设置"})
        try:
            value = get()
            if not value:
                continue
            if "://" in value and not value.startswith("https://"):
                return stop("unavailable", "只支持本地文件或 HTTPS")
            data = read(value, opener)
            suffix = check(name, data)
        except HTTPError as error:
            if error.code in (404, 410):
                return stop("not_found", f"HTTP {error.code}")
            return stop("unavailable", f"HTTP {error.code}")
        except FileNotFoundError:
            return stop("not_found", "已设置，但文件不存在")
        except OverflowError:
            return stop("unavailable", "文件过大")
        except ValueError:
            return stop("unavailable", "内容损坏或格式不支持")
        except (OSError, HTTPException, RuntimeError):
            # RuntimeError: unknown ~user. Never show the message; it may hold a private location.
            return stop("unavailable", "无法读取或网络失败")
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        target = out / (name.lower() + suffix)
        target.write_bytes(data)
        attempts[-1].update(result="found", reason="")
        return {"resource": name, "status": "found", "configured": True, "attempts": attempts, "value": str(target)}
    return {"resource": name, "status": "not_found", "configured": False, "attempts": attempts}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("resource", choices=RESOURCES)
    p.add_argument("--explicit", help="file the user supplied for this task")
    p.add_argument("--project", help="file the user chose for this project")
    p.add_argument("--skill-dir", type=Path, action="append", default=[],
                   help="another installed Skill to search after this one; never guessed")
    p.add_argument("--output-dir", type=Path, required=True, help="new private folder for this task")
    a = p.parse_args(argv)
    if not all(is_skill(path) for path in a.skill_dir):
        p.error("--skill-dir is not an installed Skill folder")
    result = resolve(a.resource, a.output_dir, a.explicit, a.project, skills=[SKILL] + a.skill_dir)
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["status"] == "found" else 3


if __name__ == "__main__":
    raise SystemExit(main())
