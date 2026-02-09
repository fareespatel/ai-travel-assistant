"""Airport search API endpoints."""
from fastapi import APIRouter, Query
from app.api.schemas import AirportResult, AirportSearchResponse
from app.data.airports import search_airports

router = APIRouter()


@router.get("/airports/search", response_model=AirportSearchResponse)
async def search_airports_endpoint(
    q: str = Query("", min_length=1, max_length=50, description="Search query"),
):
    """Search airports by IATA code, city name, or airport name."""
    results = search_airports(q, limit=10)
    return AirportSearchResponse(
        results=[AirportResult(**a) for a in results]
    )
