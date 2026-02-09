"""Tests for API endpoints."""
import pytest
from unittest.mock import AsyncMock, patch

from app.api.schemas import FlightPolicy, PolicyRule, EmployeeRole, FlightClass


class TestHealthEndpoint:
    """Test GET /api/health (no auth required)."""

    @pytest.mark.asyncio
    async def test_health(self, client):
        """Health endpoint returns 200 with expected fields."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "version" in data

    @pytest.mark.asyncio
    async def test_health_fields(self, client):
        """Health response includes version, llm_provider, and flight_provider."""
        resp = await client.get("/api/health")
        data = resp.json()
        assert data["version"] == "1.0.0"
        assert "llm_provider" in data
        assert "flight_provider" in data


class TestPolicyEndpoints:
    """Test /api/policies/* endpoints."""

    @pytest.mark.asyncio
    async def test_get_current_policy_no_policy_exists(self, client, auth_headers_engineer):
        """Returns 404 when no policy has been uploaded for the company."""
        response = await client.get("/api/policies/current", headers=auth_headers_engineer)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_current_policy(self, client, auth_headers_engineer, seed_test_policies):
        """Engineer can get their company's current policy after upload."""
        response = await client.get("/api/policies/current", headers=auth_headers_engineer)
        assert response.status_code == 200
        data = response.json()
        assert data["company_id"] == "aurora_health"
        assert data["version"] == 1
        assert len(data["rules"]) > 0

    @pytest.mark.asyncio
    async def test_get_current_policy_vp(self, client, auth_headers_vp, seed_test_policies):
        """VP gets their own company's policy (Meridian Financial)."""
        response = await client.get("/api/policies/current", headers=auth_headers_vp)
        assert response.status_code == 200
        data = response.json()
        assert data["company_id"] == "meridian_financial"
        assert data["company_name"] == "Meridian Financial"

    @pytest.mark.asyncio
    async def test_get_current_policy_no_auth(self, client):
        """Policy endpoint requires authentication."""
        response = await client.get("/api/policies/current")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_upload_policy_admin(self, client, auth_headers_admin):
        """Admin can upload a new policy (first upload creates v1)."""
        async def mock_extraction(file_bytes: bytes, filename: str):
            return (
                "Aurora Health",
                [
                    PolicyRule(
                        role=EmployeeRole.SOFTWARE_ENGINEER,
                        domestic_flights=FlightPolicy(
                            flight_classes=[FlightClass.ECONOMY],
                            max_budget_per_flight=500,
                        ),
                        international_flights=FlightPolicy(
                            flight_classes=[FlightClass.ECONOMY],
                            max_budget_per_flight=500,
                        ),
                    )
                ],
                "Aurora Health Travel Policy: Economy only, max $500.",
            )

        with patch(
            "app.api.routes.run_policy_extraction",
            new_callable=AsyncMock,
            side_effect=mock_extraction,
        ):
            response = await client.post(
                "/api/policies/upload",
                headers=auth_headers_admin,
                files={"file": ("test_policy.txt", b"Aurora Health Travel Policy: Economy only, max $500.", "text/plain")},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["company_id"] == "aurora_health"
            assert data["version"] == 1
            assert data["employees_invalidated"] >= 1

    @pytest.mark.asyncio
    async def test_upload_policy_non_admin(self, client, auth_headers_engineer):
        """Non-admin cannot upload policies (403)."""
        response = await client.post(
            "/api/policies/upload",
            headers=auth_headers_engineer,
            files={"file": ("test.txt", b"policy content", "text/plain")},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_upload_policy_no_auth(self, client):
        """Unauthenticated upload returns 401."""
        response = await client.post(
            "/api/policies/upload",
            files={"file": ("test.txt", b"policy content", "text/plain")},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_upload_invalid_file_type(self, client, auth_headers_admin):
        """Reject non-PDF/TXT files with 400."""
        response = await client.post(
            "/api/policies/upload",
            headers=auth_headers_admin,
            files={"file": ("test.jpg", b"fake image", "image/jpeg")},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_empty_file(self, client, auth_headers_admin):
        """Uploading an empty .txt file returns 400."""
        response = await client.post(
            "/api/policies/upload",
            headers=auth_headers_admin,
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert response.status_code == 400


class TestFlightSearch:
    """Test POST /api/flights/search."""

    @pytest.mark.asyncio
    async def test_search_requires_auth(self, client):
        """Flight search requires authentication."""
        response = await client.post("/api/flights/search", json={
            "origin": "JFK",
            "destination": "LAX",
            "departure_date": "2026-03-15",
            "passengers": 1,
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_search_no_policy_returns_404(self, client, auth_headers_engineer):
        """Flight search returns 404 when no policy has been uploaded."""
        response = await client.post(
            "/api/flights/search",
            headers=auth_headers_engineer,
            json={
                "origin": "JFK",
                "destination": "LAX",
                "departure_date": "2026-03-15",
                "passengers": 1,
            },
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_search_flights(self, client, auth_headers_engineer, seed_test_policies):
        """Engineer can search flights once a policy exists."""
        response = await client.post(
            "/api/flights/search",
            headers=auth_headers_engineer,
            json={
                "origin": "JFK",
                "destination": "LAX",
                "departure_date": "2026-03-15",
                "passengers": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "flights" in data
        assert "policy_version" in data
        assert "policy_up_to_date" in data
        assert data["total_found"] > 0
        # Verify flights have compliance info
        if len(data["flights"]) > 0:
            flight = data["flights"][0]
            assert "is_compliant" in flight
            assert "flight" in flight

    @pytest.mark.asyncio
    async def test_search_flights_vp(self, client, auth_headers_vp, seed_test_policies):
        """VP can search flights using Meridian Financial policy."""
        response = await client.post(
            "/api/flights/search",
            headers=auth_headers_vp,
            json={
                "origin": "SFO",
                "destination": "LHR",
                "departure_date": "2026-04-01",
                "passengers": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["policy_version"] >= 1
        assert "search_metadata" in data

    @pytest.mark.asyncio
    async def test_search_flights_response_structure(self, client, auth_headers_engineer, seed_test_policies):
        """Flight search response contains all required top-level fields."""
        response = await client.post(
            "/api/flights/search",
            headers=auth_headers_engineer,
            json={
                "origin": "JFK",
                "destination": "LAX",
                "departure_date": "2026-03-15",
                "passengers": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Verify all top-level response fields exist
        assert "flights" in data
        assert "applied_rules" in data
        assert "policy_version" in data
        assert "policy_up_to_date" in data
        assert "total_found" in data
        assert "compliant_count" in data
        assert "search_metadata" in data

    @pytest.mark.asyncio
    async def test_search_flights_invalid_origin(self, client, auth_headers_engineer):
        """Invalid IATA code (too short) returns 422 validation error."""
        response = await client.post(
            "/api/flights/search",
            headers=auth_headers_engineer,
            json={
                "origin": "J",
                "destination": "LAX",
                "departure_date": "2026-03-15",
                "passengers": 1,
            },
        )
        assert response.status_code == 422
