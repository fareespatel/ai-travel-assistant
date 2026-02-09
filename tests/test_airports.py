"""Tests for airport search functionality and endpoint."""
import pytest
from app.data.airports import search_airports, AIRPORTS


class TestAirportSearchFunction:
    """Test the search_airports() utility directly."""

    def test_search_by_city(self):
        """Searching by city name returns matching airports."""
        results = search_airports("new york")
        iata_codes = [r["iata"] for r in results]
        assert "JFK" in iata_codes or "LGA" in iata_codes

    def test_search_by_iata(self):
        """Searching by exact IATA code returns the airport."""
        results = search_airports("JFK")
        assert len(results) >= 1
        assert results[0]["iata"] == "JFK"

    def test_search_by_partial_city(self):
        """Partial city name matches airports."""
        results = search_airports("lond")
        iata_codes = [r["iata"] for r in results]
        assert "LHR" in iata_codes

    def test_search_by_country(self):
        """Searching by country code returns airports in that country."""
        results = search_airports("FR")
        iata_codes = [r["iata"] for r in results]
        assert "CDG" in iata_codes

    def test_search_limit(self):
        """Result count respects the limit parameter."""
        results = search_airports("a", limit=5)
        assert len(results) <= 5

    def test_search_empty_query(self):
        """Empty query returns no results."""
        results = search_airports("")
        assert len(results) == 0

    def test_search_case_insensitive(self):
        """Search is case-insensitive."""
        results_lower = search_airports("paris")
        results_upper = search_airports("PARIS")
        assert len(results_lower) == len(results_upper)
        # Same airports in same order
        for a, b in zip(results_lower, results_upper):
            assert a["iata"] == b["iata"]

    def test_search_by_airport_name(self):
        """Searching by partial airport name returns matches."""
        results = search_airports("heathrow")
        assert len(results) >= 1
        assert results[0]["iata"] == "LHR"

    def test_search_no_matches(self):
        """A query that matches nothing returns an empty list."""
        results = search_airports("xyznonexistent")
        assert len(results) == 0

    def test_airports_data_not_empty(self):
        """The AIRPORTS list contains data."""
        assert len(AIRPORTS) > 50

    def test_airport_structure(self):
        """Each airport dict has the required keys."""
        for airport in AIRPORTS:
            assert "iata" in airport
            assert "name" in airport
            assert "city" in airport
            assert "country" in airport
            assert len(airport["iata"]) == 3


class TestAirportEndpoint:
    """Test GET /api/airports/search."""

    @pytest.mark.asyncio
    async def test_airport_search_endpoint(self, client):
        """Searching 'new' returns results."""
        response = await client.get("/api/airports/search?q=new")
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert len(data["results"]) > 0

    @pytest.mark.asyncio
    async def test_airport_search_returns_fields(self, client):
        """Each result has iata, name, city, country."""
        response = await client.get("/api/airports/search?q=JFK")
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) >= 1
        airport = data["results"][0]
        assert "iata" in airport
        assert "name" in airport
        assert "city" in airport
        assert "country" in airport
        assert airport["iata"] == "JFK"

    @pytest.mark.asyncio
    async def test_airport_search_city(self, client):
        """Searching by city name works via the endpoint."""
        response = await client.get("/api/airports/search?q=london")
        assert response.status_code == 200
        data = response.json()
        iata_codes = [r["iata"] for r in data["results"]]
        assert "LHR" in iata_codes

    @pytest.mark.asyncio
    async def test_airport_search_no_results(self, client):
        """A query with no matches returns an empty results list."""
        response = await client.get("/api/airports/search?q=xyznonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["results"] == []

    @pytest.mark.asyncio
    async def test_airport_search_no_auth_required(self, client):
        """Airport search does not require authentication."""
        # The client fixture does not send auth headers by default
        response = await client.get("/api/airports/search?q=LAX")
        assert response.status_code == 200
