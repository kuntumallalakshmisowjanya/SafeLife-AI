from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LocationInput(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    consent: bool


class EmergencyReportRequest(BaseModel):
    description: str = Field(min_length=5, max_length=3000)
    category: Literal["medical", "road_accident", "women_safety", "elderly", "other"] | None = None
    language: Literal["en-IN", "te-IN"] = "en-IN"
    location: LocationInput | None = None
    additional_details: str | None = Field(default=None, max_length=2000)


class EmergencyReportResponse(BaseModel):
    request_id: str
    category: str
    status: str
    urgency: str
    selected_agents: list[str]
    assistance: dict
