"""Tests for the mock flight search service."""

import pytest
from datetime import date

from app.services.flight_search import search_flights
from app.api.schemas import FlightClass


@pytest.mark.asyncio
async def test_mock_returns_flights():
    """Mock provider returns a non-empty list of flights."""
    flights = await search_flights("JFK", "LAX", date(2025, 6, 15))
    assert isinstance(flights, list)
    assert len(flights) > 0


@pytest.mark.asyncio
async def test_mock_flight_structure():
    """Every returned FlightOption has all required fields populated."""
    flights = await search_flights("JFK", "LAX", date(2025, 6, 15))
    flight = flights[0]

    assert flight.id  # non-empty string
    assert flight.airline
    assert flight.airline_code
    assert flight.flight_number
    assert flight.origin == "JFK"
    assert flight.destination == "LAX"
    assert flight.origin_city == "New York"
    assert flight.destination_city == "Los Angeles"
    assert flight.departure_time is not None
    assert flight.arrival_time is not None
    assert flight.duration_minutes > 0
    assert flight.price > 0
    assert flight.currency == "USD"
    assert isinstance(flight.flight_class, FlightClass)
    assert flight.stops >= 0


@pytest.mark.asyncio
async def test_mock_consistent_results():
    """Same search parameters always produce the same results (deterministic seed)."""
    flights_a = await search_flights("JFK", "LAX", date(2025, 6, 15))
    flights_b = await search_flights("JFK", "LAX", date(2025, 6, 15))

    assert len(flights_a) == len(flights_b)
    for a, b in zip(flights_a, flights_b):
        assert a.id == b.id
        assert a.flight_number == b.flight_number
        assert a.price == b.price
        assert a.flight_class == b.flight_class


@pytest.mark.asyncio
async def test_mock_variety():
    """Results contain multiple flight classes and airlines."""
    flights = await search_flights("JFK", "LAX", date(2025, 6, 15))

    classes = {f.flight_class for f in flights}
    airlines = {f.airline_code for f in flights}

    # With 12-18 generated flights and weighted distribution, we expect variety
    assert len(classes) >= 2, f"Expected at least 2 flight classes, got {classes}"
    assert len(airlines) >= 2, f"Expected at least 2 airlines, got {airlines}"


@pytest.mark.asyncio
async def test_mock_different_routes_differ():
    """Different routes produce different flight sets."""
    flights_jfk_lax = await search_flights("JFK", "LAX", date(2025, 6, 15))
    flights_sfo_ord = await search_flights("SFO", "ORD", date(2025, 6, 15))

    ids_a = {f.id for f in flights_jfk_lax}
    ids_b = {f.id for f in flights_sfo_ord}
    assert ids_a != ids_b


@pytest.mark.asyncio
async def test_mock_flights_sorted_by_departure_then_price():
    """Flights are sorted by departure time, then price."""
    flights = await search_flights("JFK", "LAX", date(2025, 6, 15))
    for i in range(len(flights) - 1):
        a, b = flights[i], flights[i + 1]
        assert (a.departure_time, a.price) <= (b.departure_time, b.price)
