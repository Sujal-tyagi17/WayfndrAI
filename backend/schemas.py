from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class FlightRequest(BaseModel):
    origin: Dict[str, Any]
    destination: Dict[str, Any]
    departDate: str
    returnDate: Optional[str] = None
    passengers: int = 1
    cabin: str = "economy"


class HotelRequest(BaseModel):
    location: Dict[str, Any]
    checkin: str
    checkout: str
    guests: int = 2


class WeatherRequest(BaseModel):
    lat: float
    lon: float
    start_date: str
    end_date: str


class ItineraryRequest(BaseModel):
    destinationQuery: str
    originQuery: str
    budget: str = "mid"
    style: str = "general"
    durationDays: int = Field(default=3, ge=1)
