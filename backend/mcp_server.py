from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .live_orchestrator import itinerary_planning, platform_snapshot


mcp = FastMCP("WayfndrAI Travel MCP")


@mcp.tool()
def platform_status() -> dict:
    return platform_snapshot()


@mcp.tool()
def flight_search_agent(destination_query: str, origin_query: str = "San Francisco", budget: str = "Mid-range", style: str = "Cultural", duration_days: int = 5) -> dict:
    return itinerary_planning(destination_query, origin_query, budget, style, duration_days)["flights"]


@mcp.tool()
def hotel_recommendation_agent(destination_query: str, origin_query: str = "San Francisco", budget: str = "Mid-range", style: str = "Cultural", duration_days: int = 5) -> dict:
    return itinerary_planning(destination_query, origin_query, budget, style, duration_days)["hotels"]


@mcp.tool()
def weather_information_agent(destination_query: str, origin_query: str = "San Francisco", budget: str = "Mid-range", style: str = "Cultural", duration_days: int = 5) -> dict:
    return itinerary_planning(destination_query, origin_query, budget, style, duration_days)["weather"]


@mcp.tool()
def itinerary_planning_agent(destination_query: str, origin_query: str = "San Francisco", budget: str = "Mid-range", style: str = "Cultural", duration_days: int = 5) -> dict:
    return itinerary_planning(destination_query, origin_query, budget, style, duration_days)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
