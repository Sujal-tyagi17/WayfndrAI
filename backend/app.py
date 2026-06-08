from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .live_orchestrator import chat_modify, platform_snapshot
from . import google_ai
from .agents.itinerary_agent import plan_itinerary
from .mcp import travel_mcp, weather_mcp, maps_mcp

# Resolve project root (one level up from backend/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(title="WayfndrAI Travel Platform API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files (/src/agents.js, /src/styles.css, etc.)
app.mount("/src", StaticFiles(directory=str(PROJECT_ROOT / "src")), name="src")


class PlanRequest(BaseModel):
    destinationQuery: str = Field(default="Tokyo")
    originQuery: str = Field(default="San Francisco")
    budget: str = Field(default="Mid-range")
    style: str = Field(default="Cultural")
    durationDays: int = Field(default=5, ge=3, le=7)
    departureDate: str | None = Field(default=None)


class ChatRequest(BaseModel):
    message: str
    currentPlan: Dict[str, Any]


class GoogleChatRequest(BaseModel):
    model: str = Field(default="gemini-1.5")
    messages: list[Dict[str, Any]]


@app.get("/health")
def health() -> dict[str, Any]:
    return platform_snapshot() | {"status": "ok"}


@app.get("/platform")
def platform() -> dict[str, Any]:
    return platform_snapshot()


@app.post("/plan")
def plan(request: PlanRequest) -> dict[str, Any]:
    # Use the agents-based orchestrator (free providers) to satisfy frontend requests.
    from .live_orchestrator import itinerary_planning
    return itinerary_planning(
        request.destinationQuery,
        request.originQuery,
        request.budget,
        request.style,
        request.durationDays,
        request.departureDate
    )


@app.post("/mcp/flight_search")
def mcp_flight_search(payload: dict) -> dict[str, Any]:
    return travel_mcp.flight_search(payload)


@app.post("/mcp/hotel_search")
def mcp_hotel_search(payload: dict) -> dict[str, Any]:
    return travel_mcp.hotel_search(payload)


@app.post("/mcp/get_forecast")
def mcp_get_forecast(payload: dict) -> dict[str, Any]:
    lat = payload.get("lat")
    lon = payload.get("lon")
    start = payload.get("start_date")
    end = payload.get("end_date")
    return weather_mcp.get_forecast(lat, lon, start, end)


@app.post("/mcp/geocode")
def mcp_geocode(payload: dict) -> dict[str, Any]:
    q = payload.get("query")
    return maps_mcp.geocode(q)


@app.post("/mcp/reverse_geocode")
def mcp_reverse_geocode(payload: dict) -> dict[str, Any]:
    lat = payload.get("lat")
    lon = payload.get("lon")
    return maps_mcp.reverse_geocode(lat, lon)



@app.post("/mcp/places_nearby")
def mcp_places_nearby(payload: dict) -> dict[str, Any]:
    lat = payload.get("lat")
    lon = payload.get("lon")
    place_type = payload.get("place_type", "tourism=attraction")
    radius = payload.get("radius_m", 2000)
    return maps_mcp.places_nearby(lat, lon, place_type=place_type, radius_m=radius)


@app.post("/chat")
def chat(request: ChatRequest) -> dict[str, Any]:
    return chat_modify(request.currentPlan, request.message)


@app.post("/chat/google")
def google_chat(request: GoogleChatRequest) -> dict[str, Any]:
    # Proxy a chat-style request to Google AI endpoints. The helper reads the API key
    # from the `GOOGLE_AI_API_KEY` environment variable. Do not store keys in code.
    return google_ai.chat_generate(request.messages, model=request.model)


@app.get("/")
def serve_frontend() -> FileResponse:
    return FileResponse(str(PROJECT_ROOT / "index.html"))
