"""Compliance evaluation service.

Rule-based engine that checks flight options against company travel
policy rules. Deterministic checks only.
"""

import logging

from app.api.schemas import (
    ComplianceViolation,
    EmployeeRole,
    FlightClass,
    FlightOption,
    FlightPolicy,
    FlightWithCompliance,
    PolicyRule,
)
from app.data.airports import is_domestic_flight

logger = logging.getLogger(__name__)

# Flight class hierarchy: higher number = higher class.
# If you're allowed business, you can book anything at or below it.
_CLASS_RANK: dict[FlightClass, int] = {
    FlightClass.ECONOMY: 0,
    FlightClass.PREMIUM_ECONOMY: 1,
    FlightClass.BUSINESS: 2,
    FlightClass.FIRST: 3,
}


# ── Public API ────────────────────────────────────────────────────────
# Public API

def evaluate_compliance(
    flights: list[FlightOption],
    rule: PolicyRule,
) -> list[FlightWithCompliance]:
    """Evaluate each flight against the policy rule and return annotated results."""
    logger.info(
        "Evaluating %d flight(s) against policy for role=%s",
        len(flights),
        rule.role.value,
    )

    results: list[FlightWithCompliance] = []

    for flight in flights:
        violations = _collect_violations(flight, rule)

        score = _compute_score(violations)
        is_compliant = not any(v.severity == "hard" for v in violations)

        if violations:
            logger.debug(
                "Flight %s: %d violation(s), score=%.2f, compliant=%s",
                flight.flight_number,
                len(violations),
                score,
                is_compliant,
            )

        results.append(
            FlightWithCompliance(
                flight=flight,
                is_compliant=is_compliant,
                violations=violations,
                compliance_score=score,
            )
        )

    compliant_count = sum(1 for r in results if r.is_compliant)
    logger.info(
        "Compliance evaluation complete: %d/%d flights compliant",
        compliant_count,
        len(results),
    )

    return results


def find_rule_for_role(
    rules: list[PolicyRule],
    role: EmployeeRole,
) -> PolicyRule | None:
    """Return the first rule whose *role* matches, or ``None``."""
    for rule in rules:
        if rule.role == role:
            return rule
    logger.warning("No policy rule found for role=%s", role.value)
    return None


# ── Internal helpers ──────────────────────────────────────────────────
# Internal helpers

def _collect_violations(
    flight: FlightOption,
    rule: PolicyRule,
) -> list[ComplianceViolation]:
    """Run every compliance check and return the list of violations."""
    violations: list[ComplianceViolation] = []

    # Pick the route-specific policy sub-object.
    is_domestic = is_domestic_flight(flight.origin, flight.destination)
    policy: FlightPolicy = (
        rule.domestic_flights if is_domestic
        else rule.international_flights
    )
    route_label = "Domestic" if is_domestic else "International"

    # 1. Flight class check (hierarchy-aware: if business is allowed, economy is too)
    max_allowed_rank = max(_CLASS_RANK[fc] for fc in policy.flight_classes)
    flight_rank = _CLASS_RANK.get(flight.flight_class, 0)
    if flight_rank > max_allowed_rank:
        allowed_str = ", ".join(fc.value for fc in policy.flight_classes)
        violations.append(
            ComplianceViolation(
                rule="flight_class",
                message=(
                    f"{route_label}: {flight.flight_class.value.replace('_', ' ').title()} class "
                    f"not allowed for {rule.role.value}. "
                    f"Allowed: {allowed_str} and below"
                ),
                severity="hard",
            )
        )

    # 2. Budget check
    if flight.price > policy.max_budget_per_flight:
        violations.append(
            ComplianceViolation(
                rule="budget",
                message=(
                    f"{route_label}: Price ${flight.price:.0f} exceeds limit "
                    f"of ${policy.max_budget_per_flight:.0f}"
                ),
                severity="hard",
            )
        )

    # 3. Preferred airline check (only when the policy specifies airlines)
    if policy.preferred_airlines and flight.airline_code not in policy.preferred_airlines:
        violations.append(
            ComplianceViolation(
                rule="preferred_airline",
                message=f"{flight.airline} is not a preferred airline",
                severity="soft",
            )
        )

    return violations


def _compute_score(violations: list[ComplianceViolation]) -> float:
    """Derive a 0.0–1.0 compliance score from the violation list.

    Penalties:
        - hard violation: -0.50
        - soft violation: -0.15
    """
    score = 1.0
    for violation in violations:
        if violation.severity == "hard":
            score -= 0.5
        elif violation.severity == "soft":
            score -= 0.15
    return max(score, 0.0)
