"""Pydantic models for API request/response validation."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# -- Enums --

class FlightClass(str, Enum):
    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"
    FIRST = "first"


class EmployeeRole(str, Enum):
    INTERN = "intern"
    SOFTWARE_ENGINEER = "software_engineer"
    SENIOR_ENGINEER = "senior_engineer"
    MANAGER = "manager"
    SENIOR_MANAGER = "senior_manager"
    DIRECTOR = "director"
    VP = "vp"
    C_SUITE = "c_suite"


# -- Policy Models --

class FlightPolicy(BaseModel):
    """Route-specific travel policy (domestic or international)."""
    flight_classes: list[FlightClass]
    max_budget_per_flight: float
    advance_booking_days: int = 14
    max_trip_duration_days: int = 14
    preferred_airlines: list[str] = []
    requires_approval_above: Optional[float] = None
    notes: str = ""


class PolicyRule(BaseModel):
    role: EmployeeRole
    domestic_flights: FlightPolicy
    international_flights: FlightPolicy
    international_allowed: bool = True


class PolicyResponse(BaseModel):
    company_id: str
    company_name: str
    version: int
    rules: list[PolicyRule]
    raw_text_preview: str
    created_at: datetime


class PolicyUploadResponse(BaseModel):
    company_id: str
    company_name: str
    version: int
    rules: list[PolicyRule]
    raw_text_preview: str
    employees_invalidated: int


# -- Airport Models --

class AirportResult(BaseModel):
    iata: str
    name: str
    city: str
    country: str


class AirportSearchResponse(BaseModel):
    results: list[AirportResult]


# -- Flight Models --

class FlightOption(BaseModel):
    id: str
    airline: str
    airline_code: str
    flight_number: str
    origin: str
    origin_city: str
    destination: str
    destination_city: str
    departure_time: datetime
    arrival_time: datetime
    duration_minutes: int
    flight_class: FlightClass
    price: float
    currency: str = "USD"
    stops: int = 0


class ComplianceViolation(BaseModel):
    rule: str
    message: str
    severity: str = Field(
        default="hard",
        description='"hard" blocks booking, "soft" is a warning',
    )


class FlightWithCompliance(BaseModel):
    flight: FlightOption
    is_compliant: bool
    violations: list[ComplianceViolation] = []
    compliance_score: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="1.0 = fully compliant, 0.0 = fully non-compliant",
    )


# -- API Request / Response --

class FlightSearchRequest(BaseModel):
    origin: str = Field(..., min_length=3, max_length=3, description="IATA code")
    destination: str = Field(..., min_length=3, max_length=3, description="IATA code")
    departure_date: date
    return_date: Optional[date] = None
    passengers: int = Field(default=1, ge=1, le=9)


class FlightSearchResponse(BaseModel):
    flights: list[FlightWithCompliance]
    applied_rules: Optional[PolicyRule] = None
    policy_version: int
    policy_up_to_date: bool
    total_found: int
    compliant_count: int
    search_metadata: dict = {}


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    llm_provider: str
    flight_provider: str


class ErrorResponse(BaseModel):
    detail: str
