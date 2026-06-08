from typing import Dict, Any
from ..mcp import travel_mcp


def search_flights(origin: Dict[str, Any], destination: Dict[str, Any], depart_date: str, return_date: str | None = None, passengers: int = 1, cabin: str = "economy") -> Dict[str, Any]:
    """High-level flight search agent that calls the Travel MCP and post-processes results."""
    params = {
        "origin": origin,
        "destination": destination,
        "departDate": depart_date,
        "returnDate": return_date,
        "passengers": passengers,
        "cabin": cabin,
    }
    return travel_mcp.flight_search(params)
