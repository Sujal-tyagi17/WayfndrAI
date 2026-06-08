from typing import Dict, Any
from ..mcp import weather_mcp


def get_weather_for_trip(lat: float, lon: float, start_date: str, end_date: str) -> Dict[str, Any]:
    return weather_mcp.get_forecast(lat, lon, start_date, end_date)
