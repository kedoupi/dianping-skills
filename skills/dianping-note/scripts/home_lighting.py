"""Estimate lighting for explicitly identified fictional indoor artwork.
Weather is model data, geometry and switches are assumptions, not sensor readings.
No dependencies beyond Python 3.9+ and optional network access to Open-Meteo.
"""
import argparse
import datetime as dt
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo

ROOMS = {
    "living": {"windows": [180], "lamps": {"ceiling": [4000, "overhead"], "floor": [2700, "near sofa"]}, "indirect": None},
    "bedroom": {"windows": [180], "lamps": {"ceiling": [4000, "overhead"], "bedside": [2700, "beside bed"]}, "indirect": None},
    "kitchen": {"windows": [180], "lamps": {"ceiling": [4000, "overhead"], "cabinet": [3500, "under cabinets"]}, "indirect": None},
    "dining": {"windows": [], "lamps": {"pendant": [3000, "above table"], "sideboard": [2700, "on sideboard"]}, "indirect": "living"},
    "bathroom": {"windows": [], "lamps": {"ceiling": [4000, "overhead"], "vanity": [3500, "at mirror"]}, "indirect": "hall"},
    "wardrobe": {"windows": [], "lamps": {"ceiling": [4000, "overhead"], "closet": [3000, "inside wardrobe"]}, "indirect": "bedroom"},
}
FIELDS = ("weather_code", "cloud_cover", "direct_normal_irradiance", "diffuse_radiation", "temperature_2m")
CURTAINS = ("open", "sheer", "blackout")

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

def context(timestamp, lat, lon, room, curtain, lamps, door_open, meteo, rooms=ROOMS):
    if room not in rooms or curtain not in CURTAINS:
        raise ValueError("unknown room or curtain")
    spec = rooms[room]
    if set(lamps)-set(spec["lamps"]):
        raise ValueError("lamp not in room")
    sun = solar_position(timestamp,lat,lon)
    el, az = sun["elevation_deg"], sun["azimuth_deg"]
    daylight = el > 0
    direct_possible = False
    depth = []
    for bearing in spec["windows"]:
        incidence = max(0,math.cos(math.radians(el))*math.cos(math.radians(az-bearing))) if daylight else 0
        depth.append({"bearing_deg":bearing,"direct_projection_factor":round(incidence,3)})
        direct_possible |= incidence > 0
    dni = meteo.get("direct_normal_irradiance")
    if not daylight or not direct_possible or curtain != "open":
        direct = "blocked_or_diffused"
    elif dni is None:
        direct = "geometrically_possible_weather_unknown"
    elif dni < 120:
        direct = "weak_or_no_direct_beam"
    else:
        direct = "possible_subject_to_external_obstruction"
    diffuse = daylight and bool(spec["windows"]) and curtain != "blackout"
    indirect = daylight and door_open and bool(spec["indirect"])
    return {"timestamp":timestamp.isoformat(),"location":{"latitude":lat,"longitude":lon},
            "room":room,"geometry_status":"fictional design assumption","weather":meteo,"sun":sun,
            "daylight":daylight,"windows":depth,"curtain":curtain,"door_open":door_open,
            "direct_light":direct,"diffuse_window_light_possible":diffuse,"indirect_door_light_possible":indirect,
            "indirect_source":spec["indirect"] if indirect else None,
            "active_lamps":[{"id":k,"nominal_kelvin":spec["lamps"][k][0],"position":spec["lamps"][k][1]} for k in lamps],
            "notes":["No measured indoor illuminance, exact shadow ray tracing or sensor data.",
                     "Door, curtain, lamp states and nominal lamp colors are simulated inputs.",
                     "No direct solar beam in windowless or blackout rooms. No extra frontal fill.",
                     "AI creative illustration; not a real photograph or proof of location."]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--latitude",type=float,required=True)
    p.add_argument("--longitude",type=float,required=True)
    p.add_argument("--timezone",required=True)
    p.add_argument("--profile",type=Path,help="Optional private profile with room geometry overrides")
    p.add_argument("--time",help="ISO local datetime; default current time in timezone")
    p.add_argument("--room",choices=ROOMS,required=True)
    p.add_argument("--curtain",choices=CURTAINS,default="sheer")
    p.add_argument("--lamps",nargs="*",default=[])
    p.add_argument("--door-open",action="store_true")
    p.add_argument("--offline",action="store_true")
    p.add_argument("--weather-file",type=Path,help="JSON model data or explicitly identified test fixture")
    a = p.parse_args()
    if not (-90 <= a.latitude <= 90 and -180 <= a.longitude <= 180):
        p.error("invalid coordinates")
    tz = ZoneInfo(a.timezone)
    t = dt.datetime.fromisoformat(a.time) if a.time else dt.datetime.now(tz)
    t = t.replace(tzinfo=tz) if t.tzinfo is None else t.astimezone(tz)
    w = json.loads(a.weather_file.read_text()) if a.weather_file else (
        {"status":"unavailable","reason":"offline"} if a.offline else weather(t,a.latitude,a.longitude,a.timezone))
    if a.weather_file:
        w["status"]="supplied_data_unverified"
    try:
        rooms = ROOMS
        if a.profile:
            profile = json.loads(a.profile.read_text())
            rooms = {**ROOMS, **profile.get("rooms", {})}
        result = context(t,a.latitude,a.longitude,a.room,a.curtain,a.lamps,a.door_open,w,rooms)
    except (ValueError, OSError, KeyError, TypeError) as e:
        p.error(str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
