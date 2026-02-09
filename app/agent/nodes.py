"""
LangGraph node functions for workflow pipelines.

Each node is a single step in a LangGraph StateGraph workflow. Nodes receive
the current state dictionary, perform one logical action, and return a partial
state update. Exceptions are caught and surfaced as state["error"] for
graceful termination.
"""

import logging
from datetime import date

from app.agent.state import FlightSearchState, PolicyState
from app.api.schemas import EmployeeRole, PolicyRule
from app.services.compliance import evaluate_compliance, find_rule_for_role
from app.services.flight_search import search_flights
from app.services.policy_engine import extract_policy_rules

logger = logging.getLogger(__name__)


# ── Policy Extraction Pipeline Nodes ─────────────────────────────────


async def extract_text_node(state: PolicyState) -> PolicyState:
    """
    Extract raw text from an uploaded file.

    Supports PDF and TXT file formats.

    Returns:
        State update with 'raw_text' on success, 'error' on failure.
    """
    from app.services.pdf_parser import extract_text_from_pdf

    file_bytes = state.get("file_bytes", b"")
    filename = state.get("filename", "unknown")

    logger.info(
        "extract_text_node: extracting text from '%s' (%d bytes)",
        filename,
        len(file_bytes),
    )

    try:
        raw_text = await extract_text_from_pdf(file_bytes, filename)
        logger.info(
            "extract_text_node: extracted %d characters from '%s'",
            len(raw_text),
            filename,
        )
        return {"raw_text": raw_text}
    except Exception as exc:
        error_msg = f"Text extraction failed: {exc}"
        logger.error("extract_text_node: %s", error_msg, exc_info=True)
        return {"error": error_msg}


async def extract_policy_node(state: PolicyState) -> PolicyState:
    """
    Parse raw text to extract structured policy rules using the LLM.

    Returns:
        State update with 'company_name' and 'rules' on success, 'error' on failure.
    """
    raw_text = state.get("raw_text", "")

    if not raw_text:
        error_msg = "No raw text available for policy extraction"
        logger.error("extract_policy_node: %s", error_msg)
        return {"error": error_msg}

    logger.info(
        "extract_policy_node: parsing %d characters of policy text",
        len(raw_text),
    )

    try:
        company_name, rules = await extract_policy_rules(raw_text)
        logger.info(
            "extract_policy_node: extracted %d rules for '%s'",
            len(rules),
            company_name,
        )
        return {"company_name": company_name, "rules": rules}
    except Exception as exc:
        error_msg = f"Policy rule extraction failed: {exc}"
        logger.error("extract_policy_node: %s", error_msg, exc_info=True)
        return {"error": error_msg}


# ── Flight Search Pipeline Nodes ──────────────────────────────────────


async def load_rule_node(state: FlightSearchState) -> FlightSearchState:
    """
    Find the policy rule that applies to the employee's role.

    Returns:
        State update with 'applied_rule' on success, 'error' on failure.
    """
    rules = state.get("rules", [])
    employee_role = state.get("employee_role")

    if not rules:
        error_msg = "No policy rules available"
        logger.error("load_rule_node: %s", error_msg)
        return {"error": error_msg}

    if not employee_role:
        error_msg = "Employee role not specified"
        logger.error("load_rule_node: %s", error_msg)
        return {"error": error_msg}

    logger.info(
        "load_rule_node: finding rule for role '%s' among %d rules",
        employee_role.value,
        len(rules),
    )

    try:
        applied_rule = find_rule_for_role(rules, employee_role)
        if not applied_rule:
            error_msg = f"No policy rule found for role: {employee_role.value}"
            logger.error("load_rule_node: %s", error_msg)
            return {"error": error_msg}

        logger.info(
            "load_rule_node: found rule for role '%s'",
            employee_role.value,
        )
        return {"applied_rule": applied_rule}
    except Exception as exc:
        error_msg = f"Rule lookup failed: {exc}"
        logger.error("load_rule_node: %s", error_msg, exc_info=True)
        return {"error": error_msg}


async def search_flights_node(state: FlightSearchState) -> FlightSearchState:
    """
    Search for flights based on the travel parameters.

    Returns:
        State update with 'flight_options' on success, 'error' on failure.
    """
    origin = state.get("origin")
    destination = state.get("destination")
    departure_date = state.get("departure_date")
    return_date = state.get("return_date")
    passengers = state.get("passengers", 1)

    if not all([origin, destination, departure_date]):
        error_msg = "Missing required flight search parameters"
        logger.error("search_flights_node: %s", error_msg)
        return {"error": error_msg}

    logger.info(
        "search_flights_node: searching %s -> %s on %s (%d passengers)",
        origin,
        destination,
        departure_date,
        passengers,
    )

    try:
        flight_options = await search_flights(
            origin=origin,
            destination=destination,
            departure_date=departure_date,
            return_date=return_date,
            passengers=passengers,
        )

        logger.info(
            "search_flights_node: found %d flight options",
            len(flight_options),
        )
        return {"flight_options": flight_options}
    except Exception as exc:
        error_msg = f"Flight search failed: {exc}"
        logger.error("search_flights_node: %s", error_msg, exc_info=True)
        return {"error": error_msg}


async def evaluate_compliance_node(
    state: FlightSearchState,
) -> FlightSearchState:
    """
    Evaluate flight options against the company policy.

    Returns:
        State update with 'compliant_flights' and 'non_compliant_flights'.
    """
    flight_options = state.get("flight_options", [])
    applied_rule = state.get("applied_rule")

    if not flight_options:
        logger.warning("evaluate_compliance_node: no flight options to evaluate")
        return {"compliant_flights": [], "non_compliant_flights": []}

    if not applied_rule:
        error_msg = "No policy rule available for compliance evaluation"
        logger.error("evaluate_compliance_node: %s", error_msg)
        return {"error": error_msg}

    logger.info(
        "evaluate_compliance_node: evaluating %d flights against policy",
        len(flight_options),
    )

    try:
        evaluated_flights = evaluate_compliance(flight_options, applied_rule)

        compliant_flights = [f for f in evaluated_flights if f.is_compliant]
        non_compliant_flights = [f for f in evaluated_flights if not f.is_compliant]

        logger.info(
            "evaluate_compliance_node: %d compliant, %d non-compliant",
            len(compliant_flights),
            len(non_compliant_flights),
        )

        return {
            "compliant_flights": compliant_flights,
            "non_compliant_flights": non_compliant_flights,
        }
    except Exception as exc:
        error_msg = f"Compliance evaluation failed: {exc}"
        logger.error("evaluate_compliance_node: %s", error_msg, exc_info=True)
        return {"error": error_msg}
