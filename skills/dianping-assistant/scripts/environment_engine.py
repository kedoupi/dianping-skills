"""Shared environment calculations for photography; no measured indoor lighting."""
import datetime as dt
import math
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo
FIELDS = ("weather_code", "cloud_cover", "direct_normal_irradiance", "diffuse_radiation", "temperature_2m")

def solar_position(timestamp, latitude, longitude):
    """Approximate solar coordinates using fractional-year equations, north-clockwise."""
    t = timestamp.astimezone(dt.timezone.utc)
    hour = t.hour + t.minute / 60 + t.second / 3600
    year_days = 366 if (dt.date(t.year,12,31).timetuple().tm_yday == 366) else 365
    g = 2 * math.pi / year_days * (t.timetuple().tm_yday - 1 + (hour - 12) / 24)
    eq = 229.18 * (.000075 + .001868*math.cos(g) - .032077*math.sin(g) - .014615*math.cos(2*g) - .040849*math.sin(2*g))
    dec = .006918 - .399912*math.cos(g) + .070257*math.sin(g) - .006758*math.cos(2*g) + .000907*math.sin(2*g) - .002697*math.cos(3*g) + .00148*math.sin(3*g)
    h = math.radians(((hour*60 + eq + 4*longitude) % 1440)/4 - 180)
    lat = math.radians(latitude)
    elev = math.asin(max(-1,min(1,math.sin(lat)*math.sin(dec)+math.cos(lat)*math.cos(dec)*math.cos(h))))
    az = (math.degrees(math.atan2(math.sin(h),math.cos(h)*math.sin(lat)-math.tan(dec)*math.cos(lat)))+180)%360
    return {"azimuth_deg": round(az,2), "elevation_deg": round(math.degrees(elev),2), "method": "approximate astronomical calculation"}

def _weather_once(timestamp, lat, lon, tz):
    day = timestamp.date().isoformat()
    age = (dt.datetime.now(ZoneInfo(tz)).date() - timestamp.date()).days
    host = "archive-api.open-meteo.com/v1/archive" if age > 5 else "api.open-meteo.com/v1/forecast"
    params = {"latitude":lat,"longitude":lon,"timezone":tz,"start_date":day,"end_date":day,
              "hourly":",".join(FIELDS),"daily":"sunrise,sunset"}
    try:
        with urlopen("https://"+host+"?"+urlencode(params),timeout=12) as response:
            data = json.load(response)
        hourly = data["hourly"]
        key = timestamp.replace(minute=0,second=0,microsecond=0).strftime("%Y-%m-%dT%H:%M")
        i = hourly["time"].index(key)
        result = {f: hourly[f][i] for f in FIELDS}
        if any(result[f] is None for f in FIELDS):
            raise ValueError("incomplete weather sample")
        result.update({"status":"model_data","source":"Open-Meteo","sample_time":key,"timezone":tz,"radiation_period":"preceding hour mean",
                       "sunrise":data["daily"]["sunrise"][0],"sunset":data["daily"]["sunset"][0]})
        return result
    except (OSError, ValueError, KeyError, IndexError) as e:
        return {"status":"unavailable","reason":type(e).__name__,"source":"Open-Meteo"}

def weather(timestamp, lat, lon, tz):
    """Retry once when transport or model data are unavailable."""
    result = _weather_once(timestamp, lat, lon, tz)
    if result["status"] != "model_data":
        result = _weather_once(timestamp, lat, lon, tz)
    return result


# Source images are authoritative for edits; time-aware creative scenes use
# verified coordinates/time only. No invented geometry or lamp state.
MODES = ("source", "outdoor", "indoor", "studio")
CHECKS = ("source_or_scene", "light_direction", "exposure", "color_temperature",
          "shadows", "camera_consistency", "provenance")

def scene_context(mode, timestamp=None, lat=None, lon=None, meteo=None,
                  window_bearing=None, curtain=None, lamps=None, observation=None):
    if mode not in MODES:
        raise ValueError("unknown scene mode")
    if timestamp is not None and timestamp.utcoffset() is None:
        raise ValueError("timezone-aware timestamp required")
    if (lat is None) != (lon is None) or (lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180)):
        raise ValueError("invalid coordinates")
    if window_bearing is not None and not 0 <= window_bearing < 360:
        raise ValueError("invalid window bearing")
    if curtain not in (None, "open", "sheer", "blackout"):
        raise ValueError("invalid curtain")
    if mode == "source" and not observation:
        raise ValueError("actual source-light observation required")
    sun = solar_position(timestamp, lat, lon) if timestamp is not None and lat is not None else None
    meteo = meteo or {"status": "unavailable"}
    daylight = sun["elevation_deg"] > 0 if sun else None
    direct = "unknown"
    if mode == "source":
        direct = "inherit_source"
    elif mode == "studio":
        direct = "studio_defined"
    elif daylight is False or curtain == "blackout":
        direct = "no_direct_sun"
    elif daylight is True:
        dni = meteo.get("direct_normal_irradiance")
        if curtain == "sheer" or (dni is not None and dni < 120):
            direct = "diffuse_only"
        elif mode == "outdoor":
            direct = "possible_subject_to_obstruction" if dni is not None else "weather_unknown"
        elif window_bearing is not None and curtain == "open":
            incidence = math.cos(math.radians(sun["azimuth_deg"]-window_bearing))
            direct = ("no_direct_sun" if incidence <= 0 else
                      "possible_subject_to_obstruction" if dni is not None else "weather_unknown")
    return {"mode": mode, "timestamp": timestamp.isoformat() if timestamp else None,
            "location": {"latitude": lat, "longitude": lon} if lat is not None else None,
            "weather": meteo, "sun": sun, "daylight": daylight, "direct_light": direct,
            "window_bearing": window_bearing, "curtain": curtain, "lamps": lamps,
            "source_observation": observation,
            "degraded": mode in ("outdoor", "indoor") and (sun is None or meteo.get("status") != "model_data")}

def build_prompt(context):
    mode = context["mode"]
    if mode == "source":
        return ("Preserve the actual source image lighting, capture time appearance, exposure, "
                "color, shadows, camera and non-target content. Never relight using current weather. "
                "Observed source: " + str(context["source_observation"]))
    rules = ["Scene lighting context (model/creative assumptions, not measurement): " + json.dumps(context, ensure_ascii=False),
             "Use one coherent camera exposure. No unmotivated face fill or invented lights."]
    if context.get("reference_role") == "venue_geometry":
        rules.append("Preserve venue architecture, signs and camera perspective. Relight the entire scene for the target local time, including faces, glass, vehicles, shadows and reflections. Treat unverified lamp states as creative assumptions.")
    if context["direct_light"] in ("no_direct_sun", "diffuse_only"):
        rules.append("Do not render sharp direct sunlight or solar cast shadows.")
    if context["daylight"] is False:
        rules.append("No sunlight; use only specified or visible artificial sources. Twilight is not direct sunlight.")
    if context["degraded"]:
        rules.append("Unknown weather/time/location: do not invent measurements; choose conservative plausible lighting.")
    if mode == "indoor" and context["window_bearing"] is None:
        rules.append("Unknown window orientation: no precise sunbeam direction; use the selected scene lighting.")
    if mode == "studio":
        rules.append("Use specified studio lighting, not current outdoor weather.")
    return "\n".join(rules)

def validate_review(checks):
    if set(checks) != set(CHECKS) or any(type(v) is not bool for v in checks.values()):
        raise ValueError("complete boolean visual checks required")
    return all(checks.values())

def main():
    import argparse
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("context")
    route = a.add_mutually_exclusive_group(required=True)
    route.add_argument("--mode", choices=MODES)
    route.add_argument("--venue-selfie", choices=("indoor", "outdoor"),
                       help="Build a new selfie at the venue local time using a structural reference")
    a.add_argument("--timezone")
    a.add_argument("--time")
    a.add_argument("--latitude", type=float)
    a.add_argument("--longitude", type=float)
    a.add_argument("--window-bearing", type=float)
    a.add_argument("--curtain", choices=("open","sheer","blackout"))
    a.add_argument("--lamps", nargs="*")
    a.add_argument("--observation")
    a.add_argument("--offline", action="store_true")
    for name in ("prompt", "review"):
        a = sub.add_parser(name)
        a.add_argument("--file", type=Path, required=True)
        if name == "review":
            a.add_argument("--context", type=Path)
    a = p.parse_args()
    if a.command == "context" and a.venue_selfie:
        if not a.timezone or a.latitude is None or a.longitude is None:
            p.error("venue selfie requires venue timezone and coordinates")
        a.mode = a.venue_selfie
    if a.command == "prompt":
        print(build_prompt(json.loads(a.file.read_text())))
    elif a.command == "review":
        checks = json.loads(a.file.read_text())
        target_passed = True
        if a.context and json.loads(a.context.read_text()).get("reference_role") == "venue_geometry":
            for field in ("target_time", "solar_shadows", "surface_reflections", "venue_geometry", "lamp_plausibility"):
                if checks.pop(field, None) is not True:
                    target_passed = False
        passed = validate_review(checks) and target_passed
        print("PASS" if passed else "REPAIR")
        raise SystemExit(0 if passed else 1)
    else:
        tz = ZoneInfo(a.timezone) if a.timezone else None
        t = dt.datetime.fromisoformat(a.time) if a.time else (dt.datetime.now(tz) if tz else None)
        if t is not None and tz:
            t = t.replace(tzinfo=tz) if t.tzinfo is None else t.astimezone(tz)
        # Validate before any online request.
        c = scene_context(a.mode,t,a.latitude,a.longitude,window_bearing=a.window_bearing,
                          curtain=a.curtain,lamps=a.lamps,observation=a.observation)
        if a.mode in ("indoor","outdoor") and not a.offline and t and tz and a.latitude is not None:
            c = scene_context(a.mode,t,a.latitude,a.longitude,weather(t,a.latitude,a.longitude,a.timezone),
                              a.window_bearing,a.curtain,a.lamps,a.observation)
        if a.venue_selfie:
            c["reference_role"] = "venue_geometry"
        print(json.dumps(c, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
