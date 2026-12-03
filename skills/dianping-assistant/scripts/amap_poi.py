"""Query official Amap POIs. Use --report to keep API and web evidence distinct."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, urlopen


def resolve_key():
    key = os.environ.get("AMAP_WEB_SERVICE_KEY", "").strip()
    if key:
        return key
    config = os.environ.get("DIANPING_PRIVATE_CONFIG")
    if not config:
        sources = Path.cwd() / "project_sources"
        if not sources.is_dir():
            return ""
        matches = [p for p in sources.iterdir()
                   if re.fullmatch(r"(?:[0-9]+-)?dianping-private\.json", p.name)
                   and p.is_file() and not p.is_symlink()]
        if len(matches) > 1:
            raise ValueError("Multiple project configurations; select one explicitly")
        config = matches[0] if matches else None
    if config:
        data = json.loads(Path(config).expanduser().read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Expected a private configuration object")
        key = data.get("AMAP_WEB_SERVICE_KEY", "")
        if not isinstance(key, str):
            raise ValueError("Expected a string key")
    return key.strip()


class FirstRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def shared_id(url):
    if not re.fullmatch(r"https://surl\.amap\.com/[A-Za-z0-9]+", url):
        raise ValueError("Expected an Amap share link")
    # The first public redirect identifies the POI; do not follow it to other hosts.
    try:
        with build_opener(FirstRedirect()).open(url, timeout=15):
            raise ValueError("Share link did not identify a POI")
    except HTTPError as error:
        with error:
            target = urlsplit(error.headers.get("Location", ""))
            if error.code not in (301, 302, 303, 307, 308) or target.hostname not in ("wb.amap.com", "www.amap.com", "m.amap.com"):
                raise ValueError("Unrecognized share response") from None
            poi = parse_qs(target.query).get("p", [""])[0].split(",")[0]
            if not re.fullmatch(r"B[A-Za-z0-9]{9}", poi):
                raise ValueError("Share link has no supported POI ID")
            return poi


def lookup(poi_id, name, city):
    result = {"poi_id": poi_id, "api_status": "key_missing", "pois": None}
    if poi_id:
        result["web_url"] = "https://uri.amap.com/marker?" + urlencode(
            {"poiid": poi_id, "src": "dianpingskills", "callnative": 0})
    try:
        key = resolve_key()
    except (OSError, ValueError):
        result["api_status"] = "config_error"
        return result
    if not key:
        return result
    params = {"key": key, "show_fields": "business,photos"}
    if poi_id:
        endpoint = "detail"
        params["id"] = poi_id
    else:
        endpoint = "text"
        params.update(keywords=name, page_size=5)
        if city:
            params.update(region=city, city_limit="true")
    url = "https://restapi.amap.com/v5/place/" + endpoint + "?" + urlencode(params)
    try:
        with urlopen(url, timeout=20) as response:
            data = json.load(response)
    except (OSError, ValueError):
        result["api_status"] = "request_failed"
        return result
    if not isinstance(data, dict) or data.get("status") != "1":
        result["api_status"] = "api_error"
        if isinstance(data, dict):
            result["infocode"] = data.get("infocode")
        return result
    rows = data.get("pois")
    if not isinstance(rows, list) or any(not isinstance(p, dict) for p in rows):
        result["api_status"] = "invalid_response"
        return result
    fields = ("id", "name", "address", "location", "type", "business", "photos")
    result["pois"] = [{k: p.get(k) for k in fields} for p in rows]
    result["api_status"] = "ok"
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")
    parser.add_argument("--city")
    ids = parser.add_mutually_exclusive_group()
    ids.add_argument("--id")
    ids.add_argument("--share", help="Amap short link, resolved before API lookup")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    try:
        poi = shared_id(args.share) if args.share else args.id
    except (OSError, ValueError) as error:
        parser.exit(1, "Share resolution failed: " + type(error).__name__ + "\n")
    if not poi and not args.name:
        parser.error("Provide a name, --id or --share")
    result = lookup(poi, args.name, args.city)
    if args.report:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result["api_status"] == "ok":
        print(json.dumps(result["pois"], ensure_ascii=False, indent=2))
    else:
        print("Amap API: " + result["api_status"] + " " + str(result.get("infocode", "")), file=sys.stderr)
    return 0 if result["api_status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
