from typing import Dict, Any, List
import math
from urllib.parse import urlencode
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import os

from .maps_mcp import places_nearby


def _haversine(lat1, lon1, lat2, lon2):
    # returns kilometers
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def flight_search(params: Dict[str, Any]) -> Dict[str, Any]:
    """Estimate flight options using distance-based heuristics (free).

    This is not live pricing but provides a reasonable fallback when no paid
    flight API is available. Price is in USD.
    """
    origin = params.get("origin") or {}
    dest = params.get("destination") or {}
    try:
        lat1 = float(origin.get("lat"))
        lon1 = float(origin.get("lon"))
        lat2 = float(dest.get("lat"))
        lon2 = float(dest.get("lon"))
    except Exception:
        return {"provider": "estimator", "options": [], "warning": "Missing coordinates for origin/destination"}

    km = _haversine(lat1, lon1, lat2, lon2)
    # naive price per km in USD (economy)
    price_per_km = float(os.getenv("PRICE_PER_KM_USD", "0.12"))
    base = float(os.getenv("FLIGHT_BASE_USD", "50.0"))
    est_price = round(base + (km * price_per_km), 2)
    option = {
        "id": "estimate-1",
        "legs": [{"from": origin.get("name"), "to": dest.get("name"), "distance_km": round(km, 1)}],
        "price": est_price,
        "currency": "USD",
        "provider": "estimator",
    }
    return {"provider": "estimator", "options": [option]}


def hotel_search(params: Dict[str, Any]) -> Dict[str, Any]:
    """Use Overpass to find nearby hotels/places and return a normalized list.

    Expects `location` key with lat/lon.
    """
    loc = params.get("location") or {}
    lat = loc.get("lat")
    lon = loc.get("lon")
    if lat is None or lon is None:
        return {"provider": "overpass", "hotels": [], "warning": "Missing location coordinates"}
    res = places_nearby(float(lat), float(lon), place_type="tourism=hotel", radius_m=3000)
    hotels = []
    for p in res.get("places", []):
        hotels.append({
            "id": p.get("id"),
            "name": p.get("name"),
            "lat": p.get("lat"),
            "lon": p.get("lon"),
            "tags": p.get("tags"),
            "approx_price_per_night": None,
        })
    return {"provider": "overpass", "hotels": hotels}


def book_flight(offer_id: str, traveler_info: Dict[str, Any]) -> Dict[str, Any]:
    return {"status": "not_implemented", "offer_id": offer_id}


def book_hotel(hotel_id: str, booking_info: Dict[str, Any]) -> Dict[str, Any]:
    return {"status": "not_implemented", "hotel_id": hotel_id}
