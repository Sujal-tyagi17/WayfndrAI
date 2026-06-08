from typing import Dict, Any
import os
from .cache import cached

# Use the high-level openmeteo-requests client with requests-cache and retry support
try:
    import requests_cache
    from retry_requests import retry
    import openmeteo_requests
except Exception:
    requests_cache = None
    retry = None
    openmeteo_requests = None

OPENMETEO_BASE = os.getenv("OPENMETEO_BASE_URL", "https://api.open-meteo.com/v1")
CACHE_FILE = os.getenv("WEATHER_CACHE_FILE", "backend/.cache.sqlite")
CACHE_EXPIRE = int(os.getenv("WEATHER_CACHE_EXPIRE_S", str(60 * 60)))


def _build_client():
    if openmeteo_requests is None:
        return None
    # setup requests-cache session
    session = None
    if requests_cache is not None:
        session = requests_cache.CachedSession(CACHE_FILE, expire_after=CACHE_EXPIRE)
    else:
        import requests
        session = requests.Session()

    # wrap with retry if available
    if retry is not None:
        session = retry(session, retries=3, backoff_factor=0.2)

    client = openmeteo_requests.Client(session=session)
    return client


_CLIENT = _build_client()


@cached(ttl=60 * 30)
def get_forecast(lat: float, lon: float, start_date: str, end_date: str) -> Dict[str, Any]:
    """Fetch a rich daily forecast from Open-Meteo using the openmeteo-requests client.

    Returns a normalized daily array with keys: date, temp_max, temp_min, precip_prob.
    """
    if _CLIENT is None:
        return {"provider": "open-meteo", "forecast": [], "warning": "openmeteo_requests not available"}

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max", "weathercode"],
        "start_date": start_date,
        "end_date": end_date,
        "timezone": "auto",
    }
    try:
        responses = _CLIENT.weather_api("https://api.open-meteo.com/v1/forecast", params=params)
    except Exception as e:
        return {"provider": "open-meteo", "forecast": [], "warning": str(e)}

    # openmeteo-requests returns a list of response objects; pick first
    if not responses:
        return {"provider": "open-meteo", "forecast": [], "warning": "empty response"}
    resp = responses[0]

    # attempt to extract daily via resp.Daily()
    try:
        daily = resp.Daily()
        dates = list(daily.TimeAsDatetime())
        temp_max = daily.Variables(1).ValuesAsNumpy().tolist()
        temp_min = daily.Variables(2).ValuesAsNumpy().tolist()
        precip = daily.Variables(3).ValuesAsNumpy().tolist()
        forecast = []
        for i, d in enumerate(dates):
            forecast.append({
                "date": d.isoformat(),
                "temp_max": temp_max[i] if i < len(temp_max) else None,
                "temp_min": temp_min[i] if i < len(temp_min) else None,
                "precip_prob": precip[i] if i < len(precip) else None,
            })
        return {"provider": "open-meteo", "location": {"lat": lat, "lon": lon}, "forecast": forecast}
    except Exception as e:
        # fallback to dict parsing
        try:
            data = resp.__dict__
            daily = data.get("daily", {})
            dates = daily.get("time", [])
            forecast = []
            for i, d in enumerate(dates):
                forecast.append({
                    "date": d,
                    "temp_max": daily.get("temperature_2m_max", [None])[i] if daily.get("temperature_2m_max") else None,
                    "temp_min": daily.get("temperature_2m_min", [None])[i] if daily.get("temperature_2m_min") else None,
                    "precip_prob": daily.get("precipitation_probability_max", [None])[i] if daily.get("precipitation_probability_max") else None,
                })
            return {"provider": "open-meteo", "location": {"lat": lat, "lon": lon}, "forecast": forecast}
        except Exception as e2:
            return {"provider": "open-meteo", "forecast": [], "warning": f"parsing_error: {e} / {e2}"}


def get_alerts(lat: float, lon: float) -> Dict[str, Any]:
    # Open-Meteo does not provide unified alerts in the free endpoint; return empty.
    return {"provider": "open-meteo", "alerts": []}
