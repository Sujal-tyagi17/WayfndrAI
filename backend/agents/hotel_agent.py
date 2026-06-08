from typing import Dict, Any
from ..mcp import travel_mcp


def search_hotels(location: Dict[str, Any], checkin: str, checkout: str, guests: int = 2, filters: Dict[str, Any] | None = None) -> Dict[str, Any]:
    params = {"location": location, "checkin": checkin, "checkout": checkout, "guests": guests, "filters": filters}
    return travel_mcp.hotel_search(params)
