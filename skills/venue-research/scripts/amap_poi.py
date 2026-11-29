"""Read-only official Amap POI client. Configure AMAP_WEB_SERVICE_KEY externally."""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")
    parser.add_argument("--city", default=None)
    parser.add_argument("--id")
    args = parser.parse_args()
    key = os.environ.get("AMAP_WEB_SERVICE_KEY")
    if not key:
        sys.exit("AMAP_WEB_SERVICE_KEY is not configured")
    if not args.id and not args.name:
        parser.error("name or --id required")
    params = {"key":key,"show_fields":"business,photos"}
    if args.id:
        endpoint = "detail"
        params["id"] = args.id
    else:
        endpoint = "text"
        params.update(keywords=args.name, page_size=5)
        if args.city:
            params.update(region=args.city, city_limit="true")
    url = "https://restapi.amap.com/v5/place/" + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url,timeout=20) as response:
            data = json.load(response)
    except Exception as exc:
        sys.exit("Amap request failed: " + type(exc).__name__)
    if data.get("status") != "1":
        sys.exit("Amap API error: " + str(data.get("infocode","unknown")))
    fields = ("id","name","address","location","type","business","photos")
    print(json.dumps([{k:p.get(k) for k in fields} for p in data.get("pois",[])],ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()

