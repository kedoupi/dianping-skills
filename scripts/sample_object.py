"""Sample a reusable Commons object photo and record provenance beside it."""
import argparse
import json
import random
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image


def fetch(url, limit):
    request = Request(url, headers={"User-Agent": "DianpingSkills/1.0 (github.com/kedoupi/dianping-skills)"})
    with urlopen(request, timeout=20) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("image exceeds download limit")
    return data


def sample(query, seed, destination):
    params = dict(action="query", generator="search", gsrsearch=query + " filetype:bitmap",
                  gsrnamespace=6, gsrlimit=25, prop="imageinfo", iiprop="url|extmetadata|mime", format="json")
    pages = json.loads(fetch("https://commons.wikimedia.org/w/api.php?" + urlencode(params), 2_000_000))
    candidates = sorted(pages.get("query", {}).get("pages", {}).values(), key=lambda p: p["pageid"])
    random.Random(seed).shuffle(candidates)
    destination.mkdir(parents=True, exist_ok=True)
    for page in candidates:
        info = page["imageinfo"][0]
        meta = info["extmetadata"]
        license_name = meta.get("LicenseShortName", {}).get("value", "")
        if license_name not in ("CC0", "Public domain") or info["mime"] != "image/jpeg":
            continue
        path = destination / (str(page["pageid"]) + ".jpg")
        try:
            data = fetch(info["url"], 16_000_000)
            from io import BytesIO
            with Image.open(BytesIO(data)) as image:
                image.verify()
        except (ValueError, OSError):
            continue
        path.write_bytes(data)
        record = dict(query=query, seed=seed, title=page["title"], source=info["descriptionurl"],
                      license=license_name, url=info["url"], file=path.name)
        path.with_suffix(".json").write_text(json.dumps(record, ensure_ascii=False, indent=2))
        return path
    raise SystemExit("No usable CC0/public-domain JPEG in search results; try another query.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()
    print(sample(args.query, args.seed, args.destination))
