"""Shared environment calculations for photography; no measured indoor lighting."""
import datetime as dt
import math
import json
import os
import re
import sys
from http.client import HTTPException, InvalidURL
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo
FIELDS = ("weather_code", "cloud_cover", "direct_normal_irradiance", "diffuse_radiation", "temperature_2m")
UNITS = dict(zip(FIELDS, ("wmo code", "%", "W/m²", "W/m²", "°C")))
RANGES = dict(zip(FIELDS, ((0, 99), (0, 100), (0, 2000), (0, 2000), (-100, 70))))
MAX_HOST_WEATHER = 2
GRID_KM = 30   # Responses use the nearest model grid point, not the exact place.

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

def weather_url(timestamp, lat, lon, tz):
    day = timestamp.date().isoformat()
    age = (dt.datetime.now(ZoneInfo(tz)).date() - timestamp.date()).days
    host = "archive-api.open-meteo.com/v1/archive" if age > 5 else "api.open-meteo.com/v1/forecast"
    params = {"latitude":lat,"longitude":lon,"timezone":tz,"start_date":day,"end_date":day,
              "hourly":",".join(FIELDS),"daily":"sunrise,sunset"}
    return "https://"+host+"?"+urlencode(params)

def _sample(data, timestamp, tz):
    hourly = data["hourly"]
    key = timestamp.replace(minute=0,second=0,microsecond=0).strftime("%Y-%m-%dT%H:%M")
    if key not in hourly["time"]:
        return {"status":"not_found","reason":"no sample for target hour","source":"Open-Meteo"}
    i = hourly["time"].index(key)
    result = {f: hourly[f][i] for f in FIELDS}
    if any(result[f] is None for f in FIELDS):
        return {"status":"not_found","reason":"empty fields for target hour","source":"Open-Meteo"}
    result.update({"status":"model_data","source":"Open-Meteo","sample_time":key,"timezone":tz,"radiation_period":"preceding hour mean",
                   "sunrise":data["daily"]["sunrise"][0],"sunset":data["daily"]["sunset"][0]})
    return result

def _weather_once(timestamp, lat, lon, tz):
    answered = False
    try:
        with urlopen(weather_url(timestamp, lat, lon, tz),timeout=12) as response:
            answered = True
            data = json.load(response)
        return _sample(data, timestamp, tz)
    except (OSError, HTTPException, ValueError, KeyError, IndexError, TypeError, RecursionError) as e:
        result = {"status":"unavailable","reason":type(e).__name__,"source":"Open-Meteo"}
        # Any answer counts, including an HTTP error or a broken body; only a failed connection does not.
        if not answered and isinstance(e, (OSError, InvalidURL)) and not isinstance(e, HTTPError):
            result["unreachable"] = True
        return result

def weather(timestamp, lat, lon, tz):
    """Retry once after a failed request; an empty answer is not a failure."""
    first = _weather_once(timestamp, lat, lon, tz)
    if first["status"] != "unavailable":
        return first
    result = _weather_once(timestamp, lat, lon, tz)
    if not first.get("unreachable"):
        result.pop("unreachable", None)
    return result

def _distance_km(lat1, lon1, lat2, lon2):
    a, b, c, d = map(math.radians, (lat1, lon1, lat2, lon2))
    h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 12742 * math.asin(min(1, math.sqrt(h)))

def read_weather(raw, timestamp, lat, lon, tz):
    """Check the raw bytes a host fetched from weather_url; this cannot prove they are unedited."""
    def bad(reason, **extra):
        return {"status":"unavailable","reason":reason,"source":"Open-Meteo","retrieved_by":"host",**extra}
    try:
        data = json.loads(raw)
        if data.get("error"):
            return bad("Open-Meteo returned an error", answered=True)
        if not _distance_km(lat, lon, data["latitude"], data["longitude"]) <= GRID_KM:
            return bad("different location")
        if data["timezone"] != tz:
            return bad("different timezone")
        day, hourly, daily = timestamp.date().isoformat(), data["hourly"], data["daily"]
        if daily["time"] != [day]:
            return bad("different date")
        # Open-Meteo returns 24 local hours even on daylight-saving change days.
        if hourly["time"] != ["%sT%02d:00" % (day, h) for h in range(24)] or not all(
                type(hourly[f]) is list and len(hourly[f]) == 24
                and all(v is None or type(v) in (int, float) and low <= v <= high for v in hourly[f])
                for f, (low, high) in RANGES.items()):
            return bad("invalid hourly data")
        # A column without any value may have no real unit; it is empty data, not a wrong file.
        if any(data["hourly_units"][f] != unit and (data["hourly_units"][f] != "undefined"
               or any(v is not None for v in hourly[f])) for f, unit in UNITS.items()):
            return bad("different units")
        # Polar days may use midnight or the next date, so only the format is fixed.
        if not all(len(daily[f]) == 1 and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", daily[f][0])
                   for f in ("sunrise", "sunset")):
            return bad("invalid sunrise or sunset")
        result = _sample(data, timestamp, tz)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError, RecursionError):
        return bad("not a raw Open-Meteo response")
    result["retrieved_by"] = "host"
    return result

def venue_weather(gate, response, *where):
    """Query, or accept a host response only while every earlier request failed to connect.

    The caller stores gate: request is the URL the host may fetch; once closed, it never reopens.
    """
    if response is not None and not gate["request"]:
        raise ValueError("no weather_request; the host may not supply weather")
    result = weather(*where) if response is None else read_weather(response, *where)
    retry = result.get("unreachable") if response is None else (
        result["status"] == "unavailable" and not result.get("answered"))
    gate["closed"] = gate["closed"] or not retry
    gate["request"] = None if gate["closed"] else weather_url(*where)
    return result


# Source images are authoritative for edits; time-aware creative scenes use
# verified coordinates/time only. No invented geometry or lamp state.
MODES = ("source", "outdoor", "indoor", "studio")
CHECKS = ("source_or_scene", "light_direction", "exposure", "color_temperature",
          "shadows", "camera_consistency", "provenance")
VENUE_CHECKS = ("target_time", "solar_shadows", "surface_reflections", "venue_geometry", "lamp_plausibility")


class DataMissing(ValueError):
    """Required data was not obtained; dependent steps must stop."""


def require_data(context):
    # Only a scene declared fictional and without a real location needs no lookup.
    needed = (not context.get("fictional") or context["location"] is not None
              or context.get("reference_role") == "venue_geometry")
    if context["degraded"] and needed:
        missing = []
        if context["sun"] is None:
            missing.append("time/location: not supplied")
        if context["weather"].get("status") != "model_data":
            missing.append("weather: %s (%s)" % (context["weather"].get("status"),
                                                 context["weather"].get("reason", "not queried")))
        raise DataMissing("Required data missing; no substitute used: " + "; ".join(missing))


def selfie_weather(path, raw, where):
    """Keep the host-weather gate and accepted weather of one /note image in a state file."""
    place = [where[0].isoformat(), *where[1:]]
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
        if (not isinstance(state, dict) or set(state) != {"place", "request", "closed", "host_tries", "weather"}
                or type(state["closed"]) is not bool or type(state["host_tries"]) is not int
                or not (state["weather"] is None or isinstance(state["weather"], dict)
                        and state["weather"].get("status") == "model_data")):
            raise ValueError("invalid weather state")
        if state["place"] != place:
            raise ValueError("the weather state belongs to another time or place; use the printed --time")
        if state["weather"]:    # The earlier output may have been lost.
            return state["weather"], None
    else:
        state = {"place": place, "request": None, "closed": False, "host_tries": 0, "weather": None}
    response = raw.read_bytes() if raw else None
    meteo = venue_weather(state, response, *where)
    state["host_tries"] += response is not None
    if meteo["status"] == "model_data":
        state["weather"] = meteo
    if state["host_tries"] >= MAX_HOST_WEATHER:
        state["request"] = None
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(state), encoding="utf-8")
    os.replace(temporary, path)
    return meteo, state["request"]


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
    require_data(context)
    if mode == "source":
        return ("Preserve the actual source image lighting, capture time appearance, exposure, "
                "color, shadows, camera and non-target content. Never relight using current weather. "
                "Observed source: " + str(context["source_observation"]))
    rules = ["Scene lighting context (model/creative assumptions, not measurement): " + json.dumps(context, ensure_ascii=False),
             "Use one coherent camera exposure. No unmotivated face fill or invented lights."]
    if context.get("reference_role") == "venue_geometry":
        rules.append("Preserve venue architecture, signs and spatial relationships; change viewpoint only as the selected camera requires. Relight the entire scene for the target local time, including faces, glass, vehicles, shadows and reflections. Reference-photo lighting, exposure and color cast are not the lighting baseline. Do not add light fixtures; treat unverified on/off states as creative assumptions.")
    if context["direct_light"] in ("no_direct_sun", "diffuse_only"):
        rules.append("Do not render sharp direct sunlight or solar cast shadows.")
    if context["daylight"] is False:
        rules.append("No sunlight; use only specified or visible artificial sources. Twilight is not direct sunlight.")
    if context["degraded"]:
        rules.append("No real location was requested: do not invent measurements; treat lighting as a creative assumption.")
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
    if hasattr(sys.stdout, "reconfigure"):    # Prompt text must not fail on a non-UTF-8 console.
        sys.stdout.reconfigure(errors="backslashreplace")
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
    a.add_argument("--weather", type=Path,
                   help="Raw response the host fetched from weather_request; needs --weather-state")
    a.add_argument("--weather-state", type=Path,
                   help="Private state file of one venue selfie; required unless --offline")
    a.add_argument("--fictional", action="store_true",
                   help="Entirely fictional scene without a real place; never for a failed lookup")
    for name in ("prompt", "review"):
        a = sub.add_parser(name)
        a.add_argument("--file", type=Path, required=True)
        if name == "review":
            a.add_argument("--context", type=Path, required=True)
    a = p.parse_args()
    if a.command == "context" and a.fictional and (
            a.venue_selfie or a.latitude is not None or a.longitude is not None):
        p.error("a fictional scene has no real venue or coordinates")
    if a.command == "context" and a.venue_selfie:
        if not a.timezone or a.latitude is None or a.longitude is None:
            p.error("venue selfie requires venue timezone and coordinates")
        a.mode = a.venue_selfie
    if a.command == "context" and bool(a.weather_state) != bool(a.venue_selfie and not a.offline):
        p.error("--venue-selfie needs --weather-state unless --offline; other routes do not take it")
    if a.command == "context" and a.weather and not (a.weather_state and a.time):
        p.error("--weather needs --weather-state and the printed --time")
    if a.command == "prompt":
        try:
            print(build_prompt(json.loads(a.file.read_text())))
        except DataMissing as error:
            p.exit(3, str(error) + "\n")
    elif a.command == "review":
        checks = json.loads(a.file.read_text())
        target_passed = True
        if json.loads(a.context.read_text()).get("reference_role") == "venue_geometry":
            for field in VENUE_CHECKS:
                if checks.pop(field, None) is not True:
                    target_passed = False
        passed = validate_review(checks) and target_passed
        print("PASS" if passed else "REPAIR")
        raise SystemExit(0 if passed else 1)
    else:
        tz = ZoneInfo(a.timezone) if a.timezone else None
        t = dt.datetime.fromisoformat(a.time) if a.time else (dt.datetime.now(tz) if tz else None)
        if t is not None and tz:
            t = t.replace(tzinfo=tz) if t.tzinfo is None else t
            # Through UTC, so a local time skipped by daylight saving becomes a real one.
            t = t.astimezone(dt.timezone.utc).astimezone(tz)
        request = None
        # Validate before any online request.
        c = scene_context(a.mode,t,a.latitude,a.longitude,window_bearing=a.window_bearing,
                          curtain=a.curtain,lamps=a.lamps,observation=a.observation)
        if a.mode in ("indoor","outdoor") and not a.offline and t and tz and a.latitude is not None:
            where = (t,a.latitude,a.longitude,a.timezone)
            try:
                meteo, request = (selfie_weather(a.weather_state,a.weather,where) if a.weather_state
                                  else (weather(*where),None))
            except OSError:    # Its full text would show a private path.
                p.error("the weather or state file cannot be read or written")
            except (ValueError, RecursionError) as error:
                p.error(str(error))
            c = scene_context(a.mode,t,a.latitude,a.longitude,meteo,
                              a.window_bearing,a.curtain,a.lamps,a.observation)
        c["fictional"] = a.fictional
        if a.venue_selfie:
            c["reference_role"] = "venue_geometry"
        print(json.dumps(c, ensure_ascii=True, indent=2))
        try:
            require_data(c)
        except DataMissing as error:
            message = str(error) + "\n"
            if request:
                message += ("weather_request: " + request + "\nThen rerun with the same --weather-state, --time "
                            + c["timestamp"] + " and --weather RAW.json\n")
            p.exit(3, message)

if __name__ == "__main__":
    main()
