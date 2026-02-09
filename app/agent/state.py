"""State definitions for workflow pipelines."""

from typing import TypedDict, Optional
from datetime import date

from app.api.schemas import (
    EmployeeRole,
    FlightOption,
    FlightWithCompliance,
    PolicyRule,
)


class PolicyState(TypedDict, total=False):
    """State for the policy extraction pipeline."""

    # Input
    file_bytes: bytes
    filename: str

    # Intermediate (after text extraction)
    raw_text: str

    # Output
    company_name: str
    rules: list[PolicyRule]
    error: str


class FlightSearchState(TypedDict, total=False):
    """State for the flight search and compliance pipeline."""

    # Input
    rules: list[PolicyRule]
    employee_role: EmployeeRole
    origin: str
    destination: str
    departure_date: date
    return_date: Optional[date]
    passengers: int

    # Intermediate
    flights: list[FlightOption]
    applied_rule: Optional[PolicyRule]

    # Output
    compliant_flights: list[FlightWithCompliance]
    non_compliant_flights: list[FlightWithCompliance]
    error: str
