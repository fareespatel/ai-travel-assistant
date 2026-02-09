"""Tests for MongoDB seed data and database operations."""
import pytest


class TestSeedData:
    """Test that seed data is correctly loaded into the test database."""

    @pytest.mark.asyncio
    async def test_users_seeded(self, client):
        """All 3 seed users are present in the users collection."""
        from app.db.mongodb import get_database

        db = get_database()
        count = await db.users.count_documents({})
        assert count == 3

    @pytest.mark.asyncio
    async def test_user_fields(self, client):
        """Seeded users have all required fields."""
        from app.db.mongodb import get_database

        db = get_database()
        user = await db.users.find_one({"username": "bob.engineer"})
        assert user is not None
        assert user["full_name"] == "Bob Smith"
        assert user["email"] == "bob@aurorahealth.com"
        assert user["role"] == "intern"
        assert user["company_id"] == "aurora_health"
        assert user["company_name"] == "Aurora Health"
        assert user["is_admin"] is False
        assert "password_hash" in user
        assert "created_at" in user
        assert "updated_at" in user

    @pytest.mark.asyncio
    async def test_admin_user_seeded(self, client):
        """Admin user alice.admin exists with is_admin=True."""
        from app.db.mongodb import get_database

        db = get_database()
        user = await db.users.find_one({"username": "alice.admin"})
        assert user is not None
        assert user["is_admin"] is True
        assert user["company_id"] == "aurora_health"

    @pytest.mark.asyncio
    async def test_no_policies_seeded(self, client):
        """No policies are seeded -- admin must upload via the UI."""
        from app.db.mongodb import get_database

        db = get_database()
        count = await db.policies.count_documents({})
        assert count == 0

    @pytest.mark.asyncio
    async def test_users_do_not_have_policy_up_to_date(self, client):
        """Newly seeded users have policy_up_to_date set to False."""
        from app.db.mongodb import get_database

        db = get_database()
        async for user in db.users.find({}):
            assert user["policy_up_to_date"] is False

    @pytest.mark.asyncio
    async def test_password_is_hashed(self, client):
        """Stored passwords are bcrypt hashes, not plaintext."""
        from app.db.mongodb import get_database

        db = get_database()
        user = await db.users.find_one({"username": "bob.engineer"})
        assert user is not None
        # bcrypt hashes start with $2b$ or $2a$
        assert user["password_hash"].startswith("$2")
        assert user["password_hash"] != "engineer123"
