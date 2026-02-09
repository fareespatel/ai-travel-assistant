"""Tests for the deterministic compliance evaluation engine."""

import pytest
from datetime import datetime

from app.api.schemas import (
    FlightOption,
    FlightPolicy,
    PolicyRule,
    FlightClass,
    EmployeeRole,
    FlightWithCompliance,
    ComplianceViolation,
)
from app.services.compliance import evaluate_compliance, find_rule_for_role


# ── Helper factories ──────────────────────────────────────────────────


def make_flight(
    price=300,
    flight_class=FlightClass.ECONOMY,
    airline_code="UA",
    airline="United Airlines",
    stops=0,
):
    return FlightOption(
        id="test-1",
        airline=airline,
        airline_code=airline_code,
        flight_number=f"{airline_code} 100",
        origin="JFK",
        origin_city="New York",
        destination="LAX",
        destination_city="Los Angeles",
        departure_time=datetime(2025, 4, 15, 8, 0),
        arrival_time=datetime(2025, 4, 15, 11, 0),
        duration_minutes=360,
        flight_class=flight_class,
        price=price,
        stops=stops,
    )


def make_rule(
    role=EmployeeRole.SOFTWARE_ENGINEER,
    domestic_classes=None,
    intl_classes=None,
    budget=500,
    intl_budget=None,
    airlines=None,
):
    return PolicyRule(
        role=role,
        domestic_flights=FlightPolicy(
            flight_classes=domestic_classes or [FlightClass.ECONOMY],
            max_budget_per_flight=budget,
            preferred_airlines=airlines or ["UA", "DL", "AA"],
        ),
        international_flights=FlightPolicy(
            flight_classes=intl_classes or [FlightClass.ECONOMY],
            max_budget_per_flight=intl_budget if intl_budget is not None else budget,
            preferred_airlines=airlines or ["UA", "DL", "AA"],
        ),
    )


# ── Tests ─────────────────────────────────────────────────────────────


def test_compliant_economy_flight():
    """Economy flight under budget with preferred airline is fully compliant."""
    flight = make_flight(price=300, flight_class=FlightClass.ECONOMY)
    rule = make_rule()
    results = evaluate_compliance([flight], rule)

    assert len(results) == 1
    result = results[0]
    assert result.is_compliant is True
    assert result.violations == []
    assert result.compliance_score == 1.0


def test_non_compliant_wrong_class():
    """Business class for a software engineer triggers a hard violation."""
    flight = make_flight(price=300, flight_class=FlightClass.BUSINESS)
    rule = make_rule()  # only economy allowed
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.is_compliant is False
    assert len(result.violations) >= 1
    class_violation = next(v for v in result.violations if v.rule == "flight_class")
    assert class_violation.severity == "hard"
    assert "not allowed" in class_violation.message.lower()


def test_non_compliant_over_budget():
    """Economy flight over $500 for a software engineer triggers a hard violation."""
    flight = make_flight(price=750, flight_class=FlightClass.ECONOMY)
    rule = make_rule(budget=500)
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.is_compliant is False
    assert any(v.rule == "budget" and v.severity == "hard" for v in result.violations)


def test_non_preferred_airline():
    """Non-preferred airline triggers a soft violation but stays compliant."""
    flight = make_flight(
        price=300,
        flight_class=FlightClass.ECONOMY,
        airline_code="NK",
        airline="Spirit Airlines",
    )
    rule = make_rule()  # preferred: UA, DL, AA
    results = evaluate_compliance([flight], rule)

    result = results[0]
    # Soft violation does not block compliance
    assert result.is_compliant is True
    assert len(result.violations) == 1
    assert result.violations[0].rule == "preferred_airline"
    assert result.violations[0].severity == "soft"
    assert result.compliance_score == pytest.approx(0.85)


def test_multiple_violations():
    """Business class + over budget for a software engineer => two hard violations, score 0.0."""
    flight = make_flight(price=2000, flight_class=FlightClass.BUSINESS)
    rule = make_rule(budget=500)  # only economy, max $500
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.is_compliant is False
    hard_violations = [v for v in result.violations if v.severity == "hard"]
    assert len(hard_violations) == 2
    assert result.compliance_score == 0.0


def test_compliance_score_calculation():
    """Verify score math: 1.0 - 0.5 per hard violation - 0.15 per soft violation."""
    # One hard + one soft => 1.0 - 0.50 - 0.15 = 0.35
    flight = make_flight(
        price=750,
        flight_class=FlightClass.ECONOMY,
        airline_code="NK",
        airline="Spirit Airlines",
    )
    rule = make_rule(budget=500)  # over budget (hard) + non-preferred (soft)
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.compliance_score == pytest.approx(0.35)
    assert result.is_compliant is False  # has at least one hard violation


def test_find_rule_for_role():
    """Correct rule is returned when the role matches."""
    rules = [
        make_rule(role=EmployeeRole.SOFTWARE_ENGINEER, budget=500),
        make_rule(role=EmployeeRole.MANAGER, budget=1500, domestic_classes=[FlightClass.ECONOMY, FlightClass.BUSINESS], intl_classes=[FlightClass.ECONOMY, FlightClass.BUSINESS]),
        make_rule(role=EmployeeRole.DIRECTOR, budget=2500, domestic_classes=[FlightClass.BUSINESS], intl_classes=[FlightClass.BUSINESS]),
    ]
    found = find_rule_for_role(rules, EmployeeRole.MANAGER)
    assert found is not None
    assert found.role == EmployeeRole.MANAGER
    assert found.domestic_flights.max_budget_per_flight == 1500


def test_find_rule_for_role_missing():
    """None is returned when no rule matches the requested role."""
    rules = [
        make_rule(role=EmployeeRole.SOFTWARE_ENGINEER, budget=500),
    ]
    found = find_rule_for_role(rules, EmployeeRole.VP)
    assert found is None


def test_evaluate_compliance_empty_flights():
    """Evaluating an empty flight list returns an empty result list."""
    rule = make_rule()
    results = evaluate_compliance([], rule)
    assert results == []


def test_manager_business_class_compliant():
    """Manager flying business class within budget is compliant."""
    flight = make_flight(price=1200, flight_class=FlightClass.BUSINESS)
    rule = make_rule(
        role=EmployeeRole.MANAGER,
        domestic_classes=[FlightClass.ECONOMY, FlightClass.BUSINESS],
        intl_classes=[FlightClass.ECONOMY, FlightClass.BUSINESS],
        budget=1500,
    )
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.is_compliant is True
    assert result.compliance_score == 1.0


# ── Route-aware tests ────────────────────────────────────────────────


def make_international_flight(
    price=500,
    flight_class=FlightClass.ECONOMY,
    airline_code="BA",
    airline="British Airways",
):
    """JFK → LHR: US to GB = international."""
    return FlightOption(
        id="test-intl-1",
        airline=airline,
        airline_code=airline_code,
        flight_number=f"{airline_code} 200",
        origin="JFK",
        origin_city="New York",
        destination="LHR",
        destination_city="London",
        departure_time=datetime(2025, 4, 15, 18, 0),
        arrival_time=datetime(2025, 4, 16, 6, 0),
        duration_minutes=420,
        flight_class=flight_class,
        price=price,
        stops=0,
    )


def test_domestic_uses_domestic_classes():
    """JFK→LAX (domestic) should check against domestic_flights.flight_classes."""
    flight = make_flight(price=300, flight_class=FlightClass.BUSINESS)
    rule = make_rule(
        domestic_classes=[FlightClass.ECONOMY],
        intl_classes=[FlightClass.BUSINESS],
        budget=2000,
    )
    results = evaluate_compliance([flight], rule)

    result = results[0]
    # Business not in domestic_classes=[economy] → violation
    assert result.is_compliant is False
    assert any(v.rule == "flight_class" and "Domestic" in v.message for v in result.violations)


def test_international_uses_international_classes():
    """JFK→LHR (international) should check against international_flights.flight_classes."""
    flight = make_international_flight(price=800, flight_class=FlightClass.BUSINESS)
    rule = make_rule(
        domestic_classes=[FlightClass.ECONOMY],
        intl_classes=[FlightClass.BUSINESS],
        budget=2000,
        airlines=["BA"]
    )
    results = evaluate_compliance([flight], rule)

    result = results[0]
    # Business IS in international_flights.flight_classes → compliant
    assert result.is_compliant is True
    assert result.compliance_score == 1.0


def test_international_class_violation():
    """JFK→LHR (international) with first class when only economy allowed → violation."""
    flight = make_international_flight(price=800, flight_class=FlightClass.FIRST)
    rule = make_rule(
        domestic_classes=[FlightClass.BUSINESS],
        intl_classes=[FlightClass.ECONOMY],
        budget=2000,
    )
    results = evaluate_compliance([flight], rule)

    result = results[0]
    assert result.is_compliant is False
    assert any(v.rule == "flight_class" and "International" in v.message for v in result.violations)
