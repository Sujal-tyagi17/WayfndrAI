from typing import Dict, Any, List
import json
import re
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import URLError, HTTPError
import os
from .cache import cached

NOMINATIM_BASE = "https://nominatim.openstreetmap.org"
OVERPASS_API = os.getenv("OVERPASS_API_URL", "https://overpass-api.de/api/interpreter")
USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "WayfndrAI/1.0")


def _http_get(url: str, headers: Dict[str, str] | None = None, timeout: int = 15) -> dict:
    req = Request(url, headers=headers or {})
    try:
        with urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            if not data:
                return {}
            return json.loads(data.decode("utf-8"))
    except HTTPError as e:
        return {"error": True, "status": e.code, "message": e.read().decode("utf-8", errors="ignore")}
    except URLError as e:
        return {"error": True, "message": str(e)}


@cached(ttl=60 * 60)
def geocode(query: str) -> Dict[str, Any]:
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', query)
    cleaned = re.sub(r'\b[A-Z]{3}\b', '', cleaned)
    cleaned = cleaned.strip()

    params = {"q": cleaned, "format": "json", "limit": 1, "accept-language": "en", "namedetails": 1}
    url = f"{NOMINATIM_BASE}/search?{urlencode(params)}"
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en"}
    resp = _http_get(url, headers)
    if not resp or isinstance(resp, dict) and resp.get("error"):
        return {"provider": "nominatim", "name": query, "lat": None, "lon": None, "warning": resp}
    item = resp[0]
    namedetails = item.get("namedetails", {}) or {}
    english_name = (
        namedetails.get("name:en") or
        namedetails.get("int_name") or
        namedetails.get("alt_name:en") or
        namedetails.get("official_name:en") or
        namedetails.get("short_name:en") or
        item.get("name")
    )
    return {"provider": "nominatim", "name": english_name or item.get("display_name"), "lat": float(item.get("lat")), "lon": float(item.get("lon")), "raw": item}


@cached(ttl=60 * 60)
def reverse_geocode(lat: float, lon: float) -> Dict[str, Any]:
    params = {"lat": lat, "lon": lon, "format": "json", "accept-language": "en", "namedetails": 1}
    url = f"{NOMINATIM_BASE}/reverse?{urlencode(params)}"
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en"}
    resp = _http_get(url, headers)
    if not resp or resp.get("error"):
        return {"provider": "nominatim", "name": None, "warning": resp}
    namedetails = resp.get("namedetails", {}) or {}
    english_name = (
        namedetails.get("name:en") or
        namedetails.get("int_name") or
        namedetails.get("alt_name:en") or
        namedetails.get("official_name:en") or
        namedetails.get("short_name:en") or
        resp.get("name")
    )
    return {"provider": "nominatim", "name": english_name or resp.get("display_name"), "raw": resp}


@cached(ttl=60 * 10)
def places_nearby(lat: float, lon: float, place_type: str = "tourism=attraction", radius_m: int = 2000) -> Dict[str, Any]:
    # place_type can be an Overpass tag snippet like 'tourism=hotel' or 'tourism=attraction'
    # Build an Overpass QL query to return nodes and ways within radius
    query = f"[out:json];(node[{place_type}](around:{radius_m},{lat},{lon});way[{place_type}](around:{radius_m},{lat},{lon});rel[{place_type}](around:{radius_m},{lat},{lon}););out center;"
    payload = urlencode({"data": query})
    url = f"{OVERPASS_API}?{payload}"
    resp = _http_get(url, headers={"User-Agent": USER_AGENT})
    if not resp or resp.get("error"):
        return {"provider": "overpass", "places": [], "warning": resp}
    elements = resp.get("elements", [])
    places = []
    for el in elements:
        lat0 = el.get("lat") or (el.get("center") or {}).get("lat")
        lon0 = el.get("lon") or (el.get("center") or {}).get("lon")
        tags = el.get("tags", {})
        name = (
            tags.get("name:en") or
            tags.get("int_name") or
            tags.get("alt_name:en") or
            tags.get("official_name:en") or
            tags.get("short_name:en") or
            tags.get("name") or
            tags.get("brand") or
            tags.get("operator") or
            "Unnamed location"
        )
        places.append({"id": el.get("id"), "type": el.get("type"), "name": name, "lat": lat0, "lon": lon0, "tags": tags})
    return {"provider": "overpass", "places": places}
