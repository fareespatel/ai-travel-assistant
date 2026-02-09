"""Flight search service with mock and Amadeus providers."""

import hashlib
import logging
import random
import uuid
from datetime import date, datetime, timedelta
from typing import TypeVar

from app.api.schemas import FlightClass, FlightOption
from app.config import Config

logger = logging.getLogger(__name__)

T = TypeVar('T')

# ── Constants ─────────────────────────────────────────────────────────────────

AIRPORT_CITIES = {
    "JFK": "New York",
    "LAX": "Los Angeles",
    "ORD": "Chicago",
    "SFO": "San Francisco",
    "ATL": "Atlanta",
    "DFW": "Dallas",
    "SEA": "Seattle",
    "BOS": "Boston",
    "MIA": "Miami",
    "DEN": "Denver",
    "LHR": "London",
    "CDG": "Paris",
    "NRT": "Tokyo",
    "SIN": "Singapore",
    "DXB": "Dubai",
}

AIRLINES = [
    ("UA", "United Airlines"),
    ("DL", "Delta Air Lines"),
    ("AA", "American Airlines"),
    ("B6", "JetBlue"),
    ("WN", "Southwest"),
    ("AS", "Alaska Airlines"),
    ("NK", "Spirit Airlines"),
    ("F9", "Frontier Airlines"),
]

# Price ranges per class: (min, max)
CLASS_PRICE_RANGES: dict[FlightClass, tuple[float, float]] = {
    FlightClass.ECONOMY: (150.0, 600.0),
    FlightClass.PREMIUM_ECONOMY: (400.0, 1200.0),
    FlightClass.BUSINESS: (1000.0, 3500.0),
    FlightClass.FIRST: (2500.0, 8000.0),
}

# Weighted distribution: economy 50%, premium_economy 25%, business 15%, first 10%
CLASS_WEIGHTS = [
    (FlightClass.ECONOMY, 50),
    (FlightClass.PREMIUM_ECONOMY, 25),
    (FlightClass.BUSINESS, 15),
    (FlightClass.FIRST, 10),
]

# Stops distribution: non-stop 60%, 1-stop 30%, 2-stop 10%
STOPS_WEIGHTS = [
    (0, 60),
    (1, 30),
    (2, 10),
]


# ── Public entry point ────────────────────────────────────────────────────────

async def search_flights(
    origin: str,
    destination: str,
    departure_date: date,
    return_date: date | None = None,
    passengers: int = 1,
) -> list[FlightOption]:
    """Search for flights using the configured provider."""
    provider = Config.FLIGHT_PROVIDER.lower()
    logger.info(
        "Searching flights %s -> %s on %s (provider=%s, passengers=%d)",
        origin,
        destination,
        departure_date,
        provider,
        passengers,
    )

    if provider == "amadeus":
        return await _search_amadeus(
            origin, destination, departure_date, return_date, passengers
        )

    # Default to mock
    return await _search_mock(
        origin, destination, departure_date, return_date, passengers
    )


# ── Mock provider ─────────────────────────────────────────────────────────────

def _deterministic_seed(origin: str, destination: str, dep_date: date) -> int:
    """Create a consistent seed from the search parameters so identical
    searches always return the same results."""
    raw = f"{origin.upper()}-{destination.upper()}-{dep_date.isoformat()}"
    return int(hashlib.sha256(raw.encode()).hexdigest()[:8], 16)


def _city_for(code: str) -> str:
    """Resolve an IATA code to a city name, falling back to the code itself."""
    return AIRPORT_CITIES.get(code.upper(), code.upper())


def _pick_weighted(rng: random.Random, weighted_items: list[tuple[T, int]]) -> T:
    """Weighted random choice using a pre-seeded Random instance."""
    items, weights = zip(*weighted_items)
    return rng.choices(items, weights=weights, k=1)[0]


async def _search_mock(
    origin: str,
    destination: str,
    departure_date: date,
    return_date: date | None = None,
    passengers: int = 1,
) -> list[FlightOption]:
    """Generate realistic fake flight data seeded by the search parameters."""
    seed = _deterministic_seed(origin, destination, departure_date)
    rng = random.Random(seed)

    num_flights = rng.randint(12, 18)
    origin = origin.upper()
    destination = destination.upper()
    origin_city = _city_for(origin)
    destination_city = _city_for(destination)

    flights: list[FlightOption] = []

    for _ in range(num_flights):
        # Airline
        airline_code, airline_name = rng.choice(AIRLINES)

        # Flight number: airline code + 1-4 digit number
        flight_num = rng.randint(100, 9999)
        flight_number = f"{airline_code} {flight_num}"

        # Flight class
        flight_class: FlightClass = _pick_weighted(rng, CLASS_WEIGHTS)

        # Price (per passenger base) — rounded to nearest dollar
        price_min, price_max = CLASS_PRICE_RANGES[flight_class]
        base_price = round(rng.uniform(price_min, price_max), 2)
        price = round(base_price * passengers, 2)

        # Stops
        stops: int = _pick_weighted(rng, STOPS_WEIGHTS)

        # Duration: base 180-420 minutes (domestic-ish), add time for stops
        base_duration = rng.randint(180, 420)
        stop_penalty = stops * rng.randint(45, 120)
        duration_minutes = base_duration + stop_penalty

        # Departure time: spread between 06:00 and 22:00
        dep_hour = rng.randint(6, 22)
        dep_minute = rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
        departure_dt = datetime(
            departure_date.year,
            departure_date.month,
            departure_date.day,
            dep_hour,
            dep_minute,
        )
        arrival_dt = departure_dt + timedelta(minutes=duration_minutes)

        # Unique ID
        flight_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))

        flights.append(
            FlightOption(
                id=flight_id,
                airline=airline_name,
                airline_code=airline_code,
                flight_number=flight_number,
                origin=origin,
                origin_city=origin_city,
                destination=destination,
                destination_city=destination_city,
                departure_time=departure_dt,
                arrival_time=arrival_dt,
                duration_minutes=duration_minutes,
                flight_class=flight_class,
                price=price,
                currency="USD",
                stops=stops,
            )
        )

    # Sort by departure time, then price
    flights.sort(key=lambda f: (f.departure_time, f.price))

    logger.info("Mock search returned %d flights", len(flights))
    return flights


# ── Amadeus provider ──────────────────────────────────────────────────────────

async def _search_amadeus(
    origin: str,
    destination: str,
    departure_date: date,
    return_date: date | None = None,
    passengers: int = 1,
) -> list[FlightOption]:
    """Call the Amadeus API for real flight data.

    Not implemented yet - falls back to mock provider with a warning.
    """
    logger.warning(
        "Amadeus provider not implemented yet, falling back to mock data"
    )
    return await _search_mock(
        origin, destination, departure_date, return_date, passengers
    )
