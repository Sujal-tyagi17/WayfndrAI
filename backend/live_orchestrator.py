from __future__ import annotations

import json
import math
import os
from copy import deepcopy
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


NOMINATIM_BASE = "https://nominatim.openstreetmap.org"
OPEN_METEO_BASE = "https://api.open-meteo.com/v1/forecast"
OVERPASS_BASE = "https://overpass-api.de/api/interpreter"
WIKIPEDIA_SUMMARY_BASE = "https://en.wikipedia.org/api/rest_v1/page/summary"

HTTP_TIMEOUT = 20.0


def _get_json(url: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> Any:
    query = f"?{urlencode(params)}" if params else ""
    request = Request(f"{url}{query}", headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", **(headers or {})})
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_form(url: str, data: dict[str, Any], headers: dict[str, str] | None = None) -> Any:
    body = urlencode(data).encode("utf-8")
    request_headers = {"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    request = Request(url, data=body, headers=request_headers, method="POST")
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict[str, Any]) -> Any:
    body = json.dumps(payload).encode("utf-8")
    request = Request(url, data=body, headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _weather_code_label(code: int) -> str:
    mapping = {
        0: ("Clear sky", "☀️"),
        1: ("Mainly clear", "🌤️"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Fog", "🌫️"),
        48: ("Depositing rime fog", "🌫️"),
        51: ("Light drizzle", "🌦️"),
        53: ("Moderate drizzle", "🌦️"),
        61: ("Light rain", "🌧️"),
        63: ("Moderate rain", "🌧️"),
        65: ("Heavy rain", "⛈️"),
        71: ("Light snow", "❄️"),
        73: ("Moderate snow", "❄️"),
        75: ("Heavy snow", "❄️"),
        95: ("Thunderstorm", "⛈️"),
    }
    return mapping.get(code, ("Mixed conditions", "🌦️"))


def _budget_multiplier(budget: str) -> float:
    return {"economy": 0.82, "mid-range": 1.0, "luxury": 1.55}.get(budget.lower(), 1.0)


def _style_bias(style: str) -> str:
    normalized = style.lower()
    if "adventure" in normalized:
        return "Adventure"
    if "relaxed" in normalized:
        return "Relaxed"
    if "family" in normalized:
        return "Family"
    return "Cultural"


def resolve_destination(destination_query: str) -> dict[str, Any]:
    payload = _get_json(
        f"{NOMINATIM_BASE}/search",
        params={"q": destination_query, "format": "jsonv2", "addressdetails": 1, "limit": 1},
    )
    if not payload:
        raise ValueError(f'No live destination match found for "{destination_query}".')

    result = payload[0]
    address = result.get("address", {})
    name = result.get("name") or address.get("city") or address.get("town") or address.get("village") or destination_query
    country = address.get("country", "")
    lat = float(result["lat"])
    lon = float(result["lon"])

    summary = ""
    try:
      wiki = _get_json(f"{WIKIPEDIA_SUMMARY_BASE}/{name.replace(' ', '%20')}")
      summary = wiki.get("extract", "")
    except Exception:
      summary = result.get("display_name", "")

    return {
        "key": destination_query.strip().lower().replace(" ", "-"),
        "name": name,
        "country": country,
        "displayName": result.get("display_name", name),
        "summary": summary,
        "lat": lat,
        "lon": lon,
        "raw": result,
    }


def fetch_weather(lat: float, lon: float) -> dict[str, Any]:
    payload = _get_json(
        OPEN_METEO_BASE,
        params={
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min",
            "timezone": "auto",
        },
    )
    current = payload.get("current_weather", {})
    daily = payload.get("daily", {})
    code_label, icon = _weather_code_label(int(current.get("weathercode", 3)))

    forecast = []
    for idx, day in enumerate(daily.get("time", [])[:5]):
        day_code = int(daily.get("weathercode", [3])[idx])
        _, day_icon = _weather_code_label(day_code)
        forecast.append(
            {
                "day": date.fromisoformat(day).strftime("%a"),
                "temp": round(float(daily.get("temperature_2m_max", [current.get("temperature", 0)])[idx])),
                "cond": day_icon,
            }
        )

    return {
        "temp": f'{round(float(current.get("temperature", 0)))}°C',
        "condition": code_label,
        "icon": icon,
        "packAdvice": "Check local conditions before departure and pack layers suited to the forecast.",
        "forecast": forecast,
    }


def _overpass_query(lat: float, lon: float, radius_m: int, filters: list[str]) -> list[dict[str, Any]]:
    clauses = "\n".join([f'node(around:{radius_m},{lat},{lon})[{item}];' for item in filters])
    query = f"[out:json][timeout:25];({clauses});out center 25;"
    request = Request(
        OVERPASS_BASE,
        data=urlencode({"data": query}).encode("utf-8"),
        headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("elements", [])


def _element_name(element: dict[str, Any]) -> str:
    tags = element.get("tags", {})
    return tags.get("name") or tags.get("brand") or tags.get("operator") or "Unnamed location"


def fetch_hotels(lat: float, lon: float, budget: str) -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 18000, ["tourism=hotel", "tourism=hostel", "tourism=guest_house", "tourism=apartment"])
    hotels = []
    budget_factor = _budget_multiplier(budget)
    for idx, element in enumerate(elements[:6], start=1):
        tags = element.get("tags", {})
        base_name = _element_name(element)
        level = tags.get("tourism", "hotel")
        base_price = 55 if level == "hostel" else 130 if level == "guest_house" else 240 if level == "apartment" else 180
        price = int(round(base_price * budget_factor * 1.1))
        hotels.append(
            {
                "id": f"live-h-{idx}",
                "name": base_name,
                "type": "Economy" if price < 120 else "Mid-range" if price < 260 else "Luxury",
                "price": price,
                "rating": round(3.8 + min(1.0, idx * 0.15), 1),
                "stars": 5 if price >= 300 else 4 if price >= 180 else 3,
                "image": None,
                "amenities": [tag.replace("_", " ").title() for tag in sorted(tags.keys())[:4]] or ["Live listing"],
                "tagline": f"Live accommodation listing near the destination center.",
            }
        )
    return hotels


def fetch_attractions(lat: float, lon: float) -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 20000, ["tourism=attraction", "tourism=museum", "tourism=viewpoint", "historic=monument", "leisure=park"])
    attractions = []
    for idx, element in enumerate(elements[:12], start=1):
        tags = element.get("tags", {})
        title = _element_name(element)
        category = "Sightseeing"
        if tags.get("tourism") == "museum":
            category = "Cultural"
        elif tags.get("leisure") == "park":
            category = "Leisure"
        attractions.append(
            {
                "name": title,
                "style": _style_bias(category),
                "cost": 0,
                "duration": "2 hours",
                "desc": f'Live place listing from OpenStreetMap for {title}.',
                "category": category,
                "lat": element.get("lat") or element.get("center", {}).get("lat", lat),
                "lon": element.get("lon") or element.get("center", {}).get("lon", lon),
            }
        )
    return attractions


def fetch_airports(lat: float, lon: float) -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 250000, ["aeroway=aerodrome", "aeroway=airport"])
    airports = []
    for idx, element in enumerate(elements[:10], start=1):
        tags = element.get("tags", {})
        code = tags.get("iata") or tags.get("icao") or f"AIR{idx:02d}"
        airports.append(
            {
                "name": _element_name(element),
                "code": code,
                "lat": element.get("lat") or element.get("center", {}).get("lat", lat),
                "lon": element.get("lon") or element.get("center", {}).get("lon", lon),
            }
        )
    return airports


def fetch_flights(origin: dict[str, Any], destination_airport: dict[str, Any], budget: str) -> list[dict[str, Any]]:
    distance_km = _haversine_km(origin["lat"], origin["lon"], destination_airport["lat"], destination_airport["lon"])
    base_price = max(110, int(distance_km * 0.42))
    budget_factor = _budget_multiplier(budget)
    return [
        {
            "id": "live-f-1",
            "carrier": "Live flight estimate",
            "logo": "✈️",
            "price": int(base_price * budget_factor),
            "duration": f"{max(2, int(distance_km / 850))}h {int((distance_km % 850) / 14)}m",
            "type": "Live estimate",
            "time": "Available after provider connection",
            "class": budget.title(),
            "rating": 4.0,
        }
    ]


def _airport_pick(airports: list[dict[str, Any]], lat: float, lon: float) -> dict[str, Any]:
    if not airports:
        return {"name": "Nearest airport", "code": None, "lat": lat, "lon": lon}
    return sorted(airports, key=lambda airport: _haversine_km(lat, lon, airport["lat"], airport["lon"]))[0]


def _pick_activity_pool(attractions: list[dict[str, Any]], style: str) -> list[dict[str, Any]]:
    chosen = [item for item in attractions if item.get("style") == _style_bias(style)]
    return chosen if chosen else attractions[:]


def build_itinerary(destination: dict[str, Any], style: str, duration_days: int, attractions: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    daily_itinerary: list[dict[str, Any]] = []
    activity_cost = 0
    pool = _pick_activity_pool(attractions, style) or [
        {
            "name": f"Explore {destination['name']}",
            "desc": f"Discover the highlights of {destination['name']}.",
            "cost": 0,
            "duration": "2 hours",
            "style": _style_bias(style),
        }
    ]

    for day_number in range(1, duration_days + 1):
        primary = pool[(day_number - 1) % len(pool)]
        secondary = attractions[(day_number) % len(attractions)] if attractions else primary
        tertiary = attractions[(day_number + 1) % len(attractions)] if attractions else primary
        daily_itinerary.append(
            {
                "day": day_number,
                "title": f"Day {day_number}: {style} Highlights",
                "events": [
                    {"time": "09:00 AM", "title": primary["name"], "desc": primary.get("desc", "A live travel experience."), "cost": primary.get("cost", 0), "duration": primary.get("duration", "2 hours"), "category": primary.get("category", "Sightseeing"), "primary": True},
                    {"time": "01:00 PM", "title": secondary["name"], "desc": secondary.get("desc", "A live travel experience."), "cost": secondary.get("cost", 0), "duration": secondary.get("duration", "2 hours"), "category": secondary.get("category", "Dining"), "primary": False},
                    {"time": "05:00 PM", "title": tertiary["name"], "desc": tertiary.get("desc", "A live travel experience."), "cost": tertiary.get("cost", 0), "duration": tertiary.get("duration", "2 hours"), "category": tertiary.get("category", "Leisure"), "primary": False},
                ],
            }
        )
        activity_cost += primary.get("cost", 0) + secondary.get("cost", 0) + tertiary.get("cost", 0)

    return daily_itinerary, activity_cost


def platform_snapshot() -> dict[str, Any]:
    return {
        "mode": "Live travel platform",
        "agents": [
            {"name": "Flight Search Agent", "status": "ready", "source": "Distance-based live flight estimator"},
            {"name": "Hotel Recommendation Agent", "status": "ready", "source": "OpenStreetMap live hotel listings"},
            {"name": "Weather Information Agent", "status": "ready", "source": "Open-Meteo live forecast"},
            {"name": "Itinerary Planning Agent", "status": "ready", "source": "Python orchestrator"},
        ],
        "mcpServers": [
            {"name": "Travel API MCP", "status": "active", "source": "Live travel orchestration tools"},
            {"name": "Weather MCP", "status": "active", "source": "Open-Meteo integration"},
            {"name": "Maps MCP", "status": "active", "source": "Nominatim + Overpass integration"},
        ],
        "a2a": {"status": "active", "source": "Planner coordinates live data tools"},
        "providers": {
            "weather": True,
            "maps": True,
        },
    }


def itinerary_planning(destination_query: str, origin_query: str, budget: str, style: str, duration_days: int) -> dict[str, Any]:
    destination = resolve_destination(destination_query)
    origin = resolve_destination(origin_query)
    weather = fetch_weather(destination["lat"], destination["lon"])
    attractions = fetch_attractions(destination["lat"], destination["lon"])
    hotels = fetch_hotels(destination["lat"], destination["lon"], budget)
    destination_airports = fetch_airports(destination["lat"], destination["lon"])
    origin_airports = fetch_airports(origin["lat"], origin["lon"])
    selected_destination_airport = _airport_pick(destination_airports, destination["lat"], destination["lon"])
    selected_origin_airport = _airport_pick(origin_airports, origin["lat"], origin["lon"])
    flights = fetch_flights(selected_origin_airport, selected_destination_airport, budget)

    selected_flight = flights[0]
    selected_hotel = hotels[0] if hotels else {
        "id": "live-h-0",
        "name": f"Live stay near {destination['name']}",
        "type": budget,
        "price": int(180 * _budget_multiplier(budget)),
        "rating": 4.0,
        "stars": 4,
        "image": None,
        "amenities": ["Live listing"],
        "tagline": "A live accommodation estimate generated from current map data.",
    }
    itinerary, activity_price = build_itinerary(destination, style, duration_days, attractions)

    flight_price = selected_flight["price"]
    hotel_price = selected_hotel["price"] * duration_days
    food_price = 45 * duration_days
    total_price = flight_price + hotel_price + activity_price + food_price

    return {
        "destination": destination,
        "origin": origin,
        "flights": flights,
        "selectedFlight": selected_flight,
        "hotels": hotels,
        "selectedHotel": selected_hotel,
        "weather": weather,
        "attractions": attractions,
        "itinerary": itinerary,
        "expenses": {
            "flight": flight_price,
            "hotel": hotel_price,
            "activities": activity_price,
            "food": food_price,
            "total": total_price,
        },
        "searchConfig": {
            "destinationQuery": destination_query,
            "originQuery": origin_query,
            "budget": budget,
            "style": style,
            "durationDays": duration_days,
        },
        "providers": platform_snapshot()["providers"],
        "airports": {
            "origin": selected_origin_airport,
            "destination": selected_destination_airport,
        },
    }


def chat_modify(current_plan: dict[str, Any], message: str) -> dict[str, Any]:
    search_config = current_plan.get("searchConfig", {})
    normalized = message.lower()
    destination_query = search_config.get("destinationQuery", "")
    origin_query = search_config.get("originQuery", "San Francisco")
    budget = search_config.get("budget", "Mid-range")
    style = search_config.get("style", "Cultural")
    duration_days = int(search_config.get("durationDays", 5))

    if any(token in normalized for token in ["cheaper", "budget", "economy"]):
        budget = "Economy"
    elif any(token in normalized for token in ["luxury", "upgrade", "premium", "expensive"]):
        budget = "Luxury"
    elif any(token in normalized for token in ["mid-range", "mid range", "moderate"]):
        budget = "Mid-range"

    if any(token in normalized for token in ["adventure", "thrill", "hike"]):
        style = "Adventure"
    elif any(token in normalized for token in ["culture", "historical", "museum"]):
        style = "Cultural"
    elif any(token in normalized for token in ["relaxed", "chill", "leisure"]):
        style = "Relaxed"
    elif any(token in normalized for token in ["family", "kid"]):
        style = "Family"

    duration_match = None
    for token in normalized.split():
        if token.isdigit():
            duration_match = int(token)
            break
    if duration_match:
        duration_days = max(3, min(7, duration_match))

    for query in ["tokyo", "rome", "bali", "kyoto", "santorini", "patagonia", "marrakech", "queenstown", "bangkok"]:
        if query in normalized:
            destination_query = query
            break

    if destination_query == search_config.get("destinationQuery") and budget == search_config.get("budget") and style == search_config.get("style") and duration_days == int(search_config.get("durationDays", 5)):
        return {"modified": False, "plan": current_plan}

    return {"modified": True, "plan": itinerary_planning(destination_query, origin_query, budget, style, duration_days)}
