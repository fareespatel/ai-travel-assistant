"""Shared test fixtures."""
import asyncio
import pytest
import pytest_asyncio
from unittest.mock import patch
from httpx import AsyncClient, ASGITransport
from app.auth.jwt_handler import create_access_token


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def client():
    """Async HTTP test client with test database.

    Patches Config to point at a dedicated test database, manually
    connects MongoDB (ASGITransport doesn't trigger lifespan events),
    seeds data, then provides an AsyncClient for requests.
    """
    with patch("app.config.Config.MONGODB_URI", "mongodb://mongodb:27017/test_travel_assistant"), \
         patch("app.config.Config.MONGODB_DB_NAME", "test_travel_assistant"):
        from app.db.mongodb import connect_db, close_db, get_database
        from app.db.seed import seed_database
        from app.main import app

        # ASGITransport does NOT run ASGI lifespan, so connect manually
        await connect_db()

        db = get_database()
        await db.drop_collection("users")
        await db.drop_collection("policies")
        # Recreate indexes after drop
        await db.users.create_index("username", unique=True)
        await db.users.create_index("company_id")
        await db.policies.create_index(
            [("company_id", 1), ("version", -1)], unique=True
        )
        await seed_database()

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

        # Cleanup
        await db.drop_collection("users")
        await db.drop_collection("policies")
        await close_db()


@pytest.fixture
def admin_token():
    """JWT token for alice.admin (admin user at Aurora Health)."""
    return create_access_token(data={"sub": "alice.admin"})


@pytest.fixture
def engineer_token():
    """JWT token for bob.engineer (software_engineer at Aurora Health)."""
    return create_access_token(data={"sub": "bob.engineer"})


@pytest.fixture
def vp_token():
    """JWT token for carol.vp (VP at Meridian Financial)."""
    return create_access_token(data={"sub": "carol.vp"})


@pytest.fixture
def auth_headers_admin(admin_token):
    """Auth headers for admin user."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def auth_headers_engineer(engineer_token):
    """Auth headers for engineer user."""
    return {"Authorization": f"Bearer {engineer_token}"}


@pytest.fixture
def auth_headers_vp(vp_token):
    """Auth headers for VP user."""
    return {"Authorization": f"Bearer {vp_token}"}


@pytest.fixture
def sample_policy_text():
    """Sample policy text for testing."""
    return (
        "ACME Corporation Travel Policy\n\n"
        "Software Engineers: Economy class only, maximum $500 per flight.\n"
        "Preferred airlines: United (UA), Delta (DL), American (AA).\n"
        "Advance booking: 14 days domestic, 21 days international.\n"
    )


@pytest_asyncio.fixture
async def seed_test_policies(client):
    """Insert test policies into MongoDB for tests that need them.

    Policies are NOT seeded by default (admin uploads via UI). This fixture
    inserts minimal test policies so flight search and policy-read tests work.
    """
    from datetime import datetime, timezone
    from app.db.mongodb import get_database

    db = get_database()

    test_policies = [
        {
            "company_id": "aurora_health",
            "company_name": "Aurora Health",
            "version": 1,
            "rules": [
                {
                    "role": "intern",
                    "domestic_flights": {"flight_classes": ["economy"], "max_budget_per_flight": 300, "advance_booking_days": 21, "max_trip_duration_days": 7, "preferred_airlines": ["DL", "AA", "UA"], "requires_approval_above": 200, "notes": ""},
                    "international_flights": {"flight_classes": ["economy"], "max_budget_per_flight": 300, "advance_booking_days": 30, "max_trip_duration_days": 7, "preferred_airlines": ["DL", "AA", "UA"], "requires_approval_above": 200, "notes": ""},
                    "international_allowed": False,
                },
                {
                    "role": "software_engineer",
                    "domestic_flights": {"flight_classes": ["economy"], "max_budget_per_flight": 600, "advance_booking_days": 14, "max_trip_duration_days": 10, "preferred_airlines": ["DL", "AA", "UA"], "requires_approval_above": 400, "notes": ""},
                    "international_flights": {"flight_classes": ["economy"], "max_budget_per_flight": 600, "advance_booking_days": 21, "max_trip_duration_days": 10, "preferred_airlines": ["DL", "AA", "UA"], "requires_approval_above": 400, "notes": ""},
                    "international_allowed": True,
                },
                {
                    "role": "manager",
                    "domestic_flights": {"flight_classes": ["economy", "premium_economy"], "max_budget_per_flight": 1800, "advance_booking_days": 7, "max_trip_duration_days": 14, "preferred_airlines": [], "requires_approval_above": 1500, "notes": ""},
                    "international_flights": {"flight_classes": ["business"], "max_budget_per_flight": 1800, "advance_booking_days": 14, "max_trip_duration_days": 14, "preferred_airlines": [], "requires_approval_above": 1500, "notes": ""},
                    "international_allowed": True,
                },
            ],
            "raw_text": "",
            "raw_text_preview": "Aurora Health test policy",
            "source_filename": "test_policy.txt",
            "is_seed": False,
            "created_at": datetime.now(timezone.utc),
        },
        {
            "company_id": "meridian_financial",
            "company_name": "Meridian Financial",
            "version": 1,
            "rules": [
                {
                    "role": "vp",
                    "domestic_flights": {"flight_classes": ["business", "first"], "max_budget_per_flight": 7000, "advance_booking_days": 1, "max_trip_duration_days": 30, "preferred_airlines": [], "requires_approval_above": None, "notes": ""},
                    "international_flights": {"flight_classes": ["business", "first"], "max_budget_per_flight": 7000, "advance_booking_days": 1, "max_trip_duration_days": 30, "preferred_airlines": [], "requires_approval_above": None, "notes": ""},
                    "international_allowed": True,
                },
            ],
            "raw_text": "",
            "raw_text_preview": "Meridian Financial test policy",
            "source_filename": "test_policy.txt",
            "is_seed": False,
            "created_at": datetime.now(timezone.utc),
        },
    ]

    await db.policies.insert_many(test_policies)
    yield
    await db.drop_collection("policies")
    await db.policies.create_index(
        [("company_id", 1), ("version", -1)], unique=True
    )
