"""
LangGraph workflow definitions for policy extraction and flight search.

This module defines two compiled StateGraph pipelines:

1. Policy Extraction Pipeline
   Parses uploaded policy documents and extracts structured rules.
   Flow: extract_text -> extract_policy -> END

2. Flight Search Pipeline
   Searches flights and evaluates compliance against company policies.
   Flow: load_rule -> search_flights -> evaluate_compliance -> END

Both pipelines are linear with no conditional branching. Runner functions
provide convenient async interfaces for use by API routes.
"""

import logging
from datetime import date
from typing import Optional

from langfuse.decorators import observe
from langgraph.graph import END, StateGraph

from app.agent.nodes import (
    evaluate_compliance_node,
    extract_policy_node,
    extract_text_node,
    load_rule_node,
    search_flights_node,
)
from app.agent.state import FlightSearchState, PolicyState
from app.api.schemas import EmployeeRole, FlightWithCompliance, PolicyRule
from app.services.metrics import update_trace_with_model_config

logger = logging.getLogger(__name__)


# ── Graph builders ────────────────────────────────────────────────────


def build_policy_graph():
    """
    Build and compile the policy extraction workflow.

    Returns:
        CompiledStateGraph: Executable graph for policy extraction.
    """
    graph = StateGraph(PolicyState)

    graph.add_node("extract_text", extract_text_node)
    graph.add_node("extract_policy", extract_policy_node)

    graph.set_entry_point("extract_text")
    graph.add_edge("extract_text", "extract_policy")
    graph.add_edge("extract_policy", END)

    return graph.compile()


def build_flight_search_graph():
    """
    Build and compile the flight search and compliance workflow.

    Returns:
        CompiledStateGraph: Executable graph for flight search with compliance.
    """
    graph = StateGraph(FlightSearchState)

    graph.add_node("load_rule", load_rule_node)
    graph.add_node("search_flights", search_flights_node)
    graph.add_node("evaluate_compliance", evaluate_compliance_node)

    graph.set_entry_point("load_rule")
    graph.add_edge("load_rule", "search_flights")
    graph.add_edge("search_flights", "evaluate_compliance")
    graph.add_edge("evaluate_compliance", END)

    return graph.compile()


# ── Convenience runners ──────────────────────────────────────────────


@observe(name="policy-extraction-pipeline")
async def run_policy_extraction(
    file_bytes: bytes,
    filename: str,
) -> tuple[str, list[PolicyRule], str]:
    """
    Execute the policy extraction pipeline end-to-end.

    Args:
        file_bytes: Raw bytes of the uploaded PDF or TXT file.
        filename: Original filename (used to determine file type).

    Returns:
        Tuple of (company_name, rules, raw_text).
    """
    compiled = build_policy_graph()

    final_state = await compiled.ainvoke({
        "file_bytes": file_bytes,
        "filename": filename,
    })

    if final_state.get("error"):
        raise ValueError(final_state["error"])

    company_name: str = final_state.get("company_name", "Unknown Company")
    rules: list[PolicyRule] = final_state.get("rules", [])
    raw_text: str = final_state.get("raw_text", "")

    logger.info(
        "run_policy_extraction: completed — company='%s', %d rule(s)",
        company_name,
        len(rules),
    )
    return company_name, rules, raw_text


@observe(name="flight-search-pipeline")
async def run_flight_search(
    rules: list[PolicyRule],
    role: EmployeeRole,
    origin: str,
    destination: str,
    departure_date: date,
    return_date: Optional[date],
    passengers: int,
) -> tuple[list[FlightWithCompliance], list[FlightWithCompliance], PolicyRule]:
    """
    Execute the flight search pipeline with compliance evaluation.

    Args:
        rules: Company policy rules extracted from policy documents.
        role: Employee's role for determining applicable rules.
        origin: IATA airport code for departure.
        destination: IATA airport code for arrival.
        departure_date: Outbound travel date.
        return_date: Return date (None for one-way trips).
        passengers: Number of passengers.

    Returns:
        Tuple of (compliant_flights, non_compliant_flights, applied_rule).
    """
    compiled = build_flight_search_graph()

    initial_state = {
        "rules": rules,
        "employee_role": role,
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "return_date": return_date,
        "passengers": passengers,
    }

    final_state = await compiled.ainvoke(initial_state)

    if final_state.get("error"):
        raise ValueError(final_state["error"])

    compliant: list[FlightWithCompliance] = final_state.get(
        "compliant_flights", []
    )
    non_compliant: list[FlightWithCompliance] = final_state.get(
        "non_compliant_flights", []
    )
    applied_rule: PolicyRule = final_state["applied_rule"]

    logger.info(
        "run_flight_search: completed — %d compliant, %d non-compliant",
        len(compliant),
        len(non_compliant),
    )
    return compliant, non_compliant, applied_rule
