"""Core API routes for policy management and flight search.

Endpoints:
- GET /api/health - Health check
- GET /api/policies/current - Get current company policy
- POST /api/policies/upload - Upload new policy (admin only)
- POST /api/flights/search - Search flights with compliance evaluation
"""
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from app.api.schemas import (
    FlightSearchRequest, FlightSearchResponse, FlightWithCompliance,
    PolicyRule, PolicyResponse, PolicyUploadResponse, EmployeeRole,
)
from app.agent.graph import run_policy_extraction, run_flight_search
from app.services.metrics import configure_langfuse_context
from app.auth.dependencies import get_current_user, require_admin
from app.db.mongodb import get_database
from app.config import Config

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "version": Config.APP_VERSION,
        "llm_provider": Config.LLM_PROVIDER,
        "flight_provider": Config.FLIGHT_PROVIDER,
    }


@router.get("/policies/current", response_model=PolicyResponse)
async def get_current_policy(user: dict = Depends(get_current_user)):
    """Get the latest policy for the authenticated user's company."""
    db = get_database()
    policy = await db.policies.find_one(
        {"company_id": user["company_id"]},
        sort=[("version", -1)],
    )
    if not policy:
        raise HTTPException(status_code=404, detail=f"No policy found for company '{user['company_id']}'")

    return PolicyResponse(
        company_id=policy["company_id"],
        company_name=policy["company_name"],
        version=policy["version"],
        rules=[PolicyRule(**r) for r in policy["rules"]],
        raw_text_preview=policy.get("raw_text_preview", ""),
        created_at=policy.get("created_at", datetime.now(timezone.utc)),
    )


@router.post("/policies/upload", response_model=PolicyUploadResponse)
async def upload_policy(
    file: UploadFile = File(...),
    admin: dict = Depends(require_admin),
):
    """Upload a new policy PDF/TXT (admin only)."""
    # Configure Langfuse context for this request
    configure_langfuse_context(
        user_id=admin.get("username"),
        session_id=f"policy-upload-{admin.get('company_id')}",
        company_id=admin.get("company_id"),
        trace_name="policy-upload",
    )

    # Validate file type
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = file.filename.lower().split(".")[-1]
    if ext not in ("pdf", "txt"):
        raise HTTPException(status_code=400, detail="Only .pdf and .txt files are supported")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file")

    try:
        # Run the full extraction pipeline (text extraction + LLM parsing)
        company_name, rules, raw_text = await run_policy_extraction(contents, file.filename)
    except Exception as e:
        logger.error(f"Policy extraction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Policy extraction failed: {e}")

    db = get_database()
    company_id = admin["company_id"]

    # Get next version number
    latest = await db.policies.find_one(
        {"company_id": company_id},
        sort=[("version", -1)],
        projection={"version": 1},
    )
    next_version = (latest["version"] + 1) if latest else 1

    # Insert new policy version
    policy_doc = {
        "company_id": company_id,
        "company_name": admin["company_name"],
        "version": next_version,
        "rules": [r.model_dump() for r in rules],
        "raw_text": raw_text,
        "raw_text_preview": raw_text[:500],
        "source_filename": file.filename,
        "is_seed": False,
        "created_at": datetime.now(timezone.utc),
    }
    await db.policies.insert_one(policy_doc)

    # Invalidate all company employees' policy_up_to_date flag (except the uploading admin)
    result = await db.users.update_many(
        {"company_id": company_id, "username": {"$ne": admin["username"]}},
        {"$set": {"policy_up_to_date": False, "updated_at": datetime.now(timezone.utc)}},
    )
    # The admin who uploaded already knows about the new policy
    await db.users.update_one(
        {"username": admin["username"]},
        {"$set": {"policy_up_to_date": True, "updated_at": datetime.now(timezone.utc)}},
    )

    logger.info(f"Policy v{next_version} uploaded for {company_id}. {result.modified_count} users invalidated.")

    return PolicyUploadResponse(
        company_id=company_id,
        company_name=admin["company_name"],
        version=next_version,
        rules=rules,
        raw_text_preview=raw_text[:500],
        employees_invalidated=result.modified_count,
    )


@router.post("/flights/search", response_model=FlightSearchResponse)
async def search_flights(
    request: FlightSearchRequest,
    user: dict = Depends(get_current_user),
):
    """Search flights with compliance evaluation."""
    # Configure Langfuse context for this request
    configure_langfuse_context(
        user_id=user.get("username"),
        session_id=f"flight-search-{user.get('company_id')}-{request.origin}-{request.destination}",
        company_id=user.get("company_id"),
        trace_name="flight-search",
    )

    db = get_database()

    # Load latest policy for user's company
    policy = await db.policies.find_one(
        {"company_id": user["company_id"]},
        sort=[("version", -1)],
    )
    if not policy:
        raise HTTPException(
            status_code=404,
            detail=f"No policy found for company '{user['company_id']}'. Ask your admin to upload one.",
        )

    rules = [PolicyRule(**r) for r in policy["rules"]]
    employee_role = EmployeeRole(user["role"])

    try:
        compliant, non_compliant, applied_rule = await run_flight_search(
            rules=rules,
            role=employee_role,
            origin=request.origin.upper(),
            destination=request.destination.upper(),
            departure_date=request.departure_date,
            return_date=request.return_date,
            passengers=request.passengers,
        )
    except Exception as e:
        logger.error(f"Flight search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Flight search failed: {e}")

    # Merge compliant + non-compliant into single list, sorted: compliant first, then by price
    all_flights = sorted(compliant, key=lambda f: f.flight.price) + sorted(non_compliant, key=lambda f: f.flight.price)

    # Limit to top 15
    all_flights = all_flights[:15]

    # Mark user's policy as up-to-date (they just used the latest version)
    await db.users.update_one(
        {"username": user["username"]},
        {"$set": {"policy_up_to_date": True, "updated_at": datetime.now(timezone.utc)}},
    )

    return FlightSearchResponse(
        flights=all_flights,
        applied_rules=applied_rule,
        policy_version=policy["version"],
        policy_up_to_date=True,  # Just updated
        total_found=len(compliant) + len(non_compliant),
        compliant_count=len(compliant),
        search_metadata={
            "provider": Config.FLIGHT_PROVIDER,
            "company_id": user["company_id"],
            "employee_role": user["role"],
        },
    )
