"""Policy extraction engine using LLM to parse travel policy documents."""

import json
import logging
import re
import time

from langchain_ollama import ChatOllama
from langfuse.decorators import langfuse_context, observe

from app.agent.prompts import load_prompt
from app.api.schemas import EmployeeRole, FlightClass, PolicyRule
from app.config import Config
from app.services.metrics import (
    ExtractionMetrics,
    JSONCleaningMetrics,
    ModelConfig,
    RuleNormalizationMetrics,
    log_extraction_metrics,
    update_trace_with_model_config,
)

logger = logging.getLogger(__name__)

# Pre-compute the valid enum values once so they can be embedded in prompts.
_VALID_ROLES = [r.value for r in EmployeeRole]
_VALID_FLIGHT_CLASSES = [c.value for c in FlightClass]

# Lookup sets for fast validation after normalization.
_VALID_ROLES_SET = set(_VALID_ROLES)
_VALID_FLIGHT_CLASSES_SET = set(_VALID_FLIGHT_CLASSES)

# Prompt template loaded once from disk.
_PROMPT_TEMPLATE = load_prompt("policy_extraction", version=Config.PROMPT_VERSION)

# Static fallback maps for known LLM quirks.
_ROLE_FALLBACK_MAP: dict[str, str] = {
    "c-suite": "c_suite",
    "csuite": "c_suite",
    "senior_staff": "senior_engineer",
    "senior staff": "senior_engineer",
    "sr_engineer": "senior_engineer",
    "senior_mgr": "senior_manager",
    "sr_manager": "senior_manager",
    "vice_president": "vp",
    "vp_and_above": "vp",
    "fellow": "intern",
    "intern___fellow": "intern",
    "intern_/_fellow": "intern",
}

_FLIGHT_CLASS_FALLBACK_MAP: dict[str, str] = {
    "first class": "first",
    "first_class": "first",
    "business class": "business",
    "business_class": "business",
    "premium": "premium_economy",
    "premium economy": "premium_economy",
    "economy class": "economy",
    "economy_class": "economy",
}


def _normalize_role(raw: str) -> str:
    """Normalize a role string to match EmployeeRole enum values.

    Strips whitespace, lowercases, replaces spaces/hyphens with underscores,
    then checks a fallback map for known LLM quirks.
    """
    normalized = raw.strip().lower().replace(" ", "_").replace("-", "_")
    if normalized in _VALID_ROLES_SET:
        return normalized
    return _ROLE_FALLBACK_MAP.get(normalized, normalized)


def _normalize_flight_classes(classes: list) -> list[str]:
    """Normalize a list of flight class strings to match FlightClass enum values.

    Strips whitespace, lowercases, replaces spaces/hyphens with underscores,
    then checks a fallback map for known LLM quirks.
    """
    result = []
    for raw in classes:
        if not isinstance(raw, str):
            result.append(str(raw))
            continue
        normalized = raw.strip().lower().replace(" ", "_").replace("-", "_")
        if normalized in _VALID_FLIGHT_CLASSES_SET:
            result.append(normalized)
        else:
            result.append(_FLIGHT_CLASS_FALLBACK_MAP.get(normalized, normalized))
    return result


def _repair_json(text: str, jc: JSONCleaningMetrics) -> str | None:
    """Try to repair truncated JSON by closing unbalanced braces/brackets.

    Returns the repaired string, or None if parsing still fails.
    """
    jc.repair_attempted = True

    open_braces = text.count("{") - text.count("}")
    open_brackets = text.count("[") - text.count("]")

    if open_braces <= 0 and open_brackets <= 0:
        return None

    repaired = text
    if open_brackets > 0:
        repaired += "]" * open_brackets
        jc.repair_brackets_added = open_brackets
    if open_braces > 0:
        repaired += "}" * open_braces
        jc.repair_braces_added = open_braces

    try:
        json.loads(repaired)
        logger.info(
            "JSON repair succeeded: added %d '}' and %d ']'",
            jc.repair_braces_added,
            jc.repair_brackets_added,
        )
        return repaired
    except json.JSONDecodeError:
        logger.warning("JSON repair did not produce valid JSON")
        return None


def _build_extraction_prompt(text: str) -> str:
    """Build the prompt from the versioned template on disk."""
    return (
        _PROMPT_TEMPLATE
        .replace("__VALID_ROLES__", json.dumps(_VALID_ROLES))
        .replace("__VALID_FLIGHT_CLASSES__", json.dumps(_VALID_FLIGHT_CLASSES))
        .replace("__POLICY_TEXT__", text)
    )


@observe(as_type="generation", name="llm-policy-extraction")
async def _call_llm(prompt: str):
    """Send the prompt to Ollama and return the raw response.

    Decorated as a Langfuse 'generation' so the prompt, response,
    and latency are recorded without needing the LangChain callback.
    """
    langfuse_context.update_current_observation(
        model=Config.OLLAMA_MODEL,
        model_parameters={
            "num_ctx": Config.OLLAMA_NUM_CTX,
            "num_predict": Config.OLLAMA_NUM_PREDICT,
            "temperature": Config.OLLAMA_TEMPERATURE,
            "top_p": Config.OLLAMA_TOP_P,
            "top_k": Config.OLLAMA_TOP_K,
            "repeat_penalty": Config.OLLAMA_REPEAT_PENALTY,
            "seed": Config.OLLAMA_SEED,
        },
        input=prompt,
    )

    # Build kwargs for ChatOllama, only include seed if set
    llm_kwargs = {
        "base_url": Config.OLLAMA_BASE_URL,
        "model": Config.OLLAMA_MODEL,
        "num_ctx": Config.OLLAMA_NUM_CTX,
        "num_predict": Config.OLLAMA_NUM_PREDICT,
        "temperature": Config.OLLAMA_TEMPERATURE,
        "top_p": Config.OLLAMA_TOP_P,
        "top_k": Config.OLLAMA_TOP_K,
        "repeat_penalty": Config.OLLAMA_REPEAT_PENALTY,
    }
    if Config.OLLAMA_SEED is not None:
        llm_kwargs["seed"] = Config.OLLAMA_SEED

    llm = ChatOllama(**llm_kwargs)
    response = await llm.ainvoke(prompt)

    # Extract token usage from response metadata if available
    usage_metadata = getattr(response, "usage_metadata", None) or {}
    input_tokens = usage_metadata.get("input_tokens") or usage_metadata.get("prompt_tokens")
    output_tokens = usage_metadata.get("output_tokens") or usage_metadata.get("completion_tokens")

    # Also check response_metadata for Ollama-specific fields
    response_metadata = getattr(response, "response_metadata", {})
    if not input_tokens:
        input_tokens = response_metadata.get("prompt_eval_count")
    if not output_tokens:
        output_tokens = response_metadata.get("eval_count")

    # Build usage dict for Langfuse
    usage = None
    if input_tokens or output_tokens:
        usage = {
            "input": input_tokens or 0,
            "output": output_tokens or 0,
            "unit": "TOKENS",
        }
        logger.debug("Token usage: input=%s, output=%s", input_tokens, output_tokens)

    langfuse_context.update_current_observation(
        output=response.content,
        usage=usage,
    )
    return response


@observe()
async def extract_policy_rules(text: str) -> tuple[str, list[PolicyRule]]:
    """Send raw policy text to the LLM and return (company_name, rules).

    Raises
    ------
    ValueError
        If the LLM response cannot be parsed or yields zero valid rules.
    """
    t_start = time.perf_counter()

    # Initialize metrics with current model config for Langfuse filtering
    model_config = ModelConfig.from_config()
    metrics = ExtractionMetrics(model_config=model_config)

    # Update the Langfuse trace with model metadata and tags for filtering
    update_trace_with_model_config(model_config)

    prompt = _build_extraction_prompt(text)

    # Track input characteristics for correlation analysis
    metrics.input_text_length = len(text)
    metrics.prompt_length = len(prompt)

    logger.info(
        "Sending policy text to %s (%s) for rule extraction "
        "(input_len=%d, prompt_len=%d, num_ctx=%d) …",
        Config.LLM_PROVIDER,
        Config.OLLAMA_MODEL,
        metrics.input_text_length,
        metrics.prompt_length,
        model_config.num_ctx,
    )

    t_llm_start = time.perf_counter()
    response = await _call_llm(prompt)
    metrics.llm_call_duration_ms = (time.perf_counter() - t_llm_start) * 1000

    # Extract token usage from response metadata
    usage_metadata = getattr(response, "usage_metadata", None) or {}
    response_metadata = getattr(response, "response_metadata", {})

    metrics.input_tokens = (
        usage_metadata.get("input_tokens")
        or usage_metadata.get("prompt_tokens")
        or response_metadata.get("prompt_eval_count")
        or 0
    )
    metrics.output_tokens = (
        usage_metadata.get("output_tokens")
        or usage_metadata.get("completion_tokens")
        or response_metadata.get("eval_count")
        or 0
    )

    raw_content: str = response.content
    logger.debug("Raw LLM response:\n%s", raw_content)

    jc = metrics.json_cleaning
    jc.response_length = len(raw_content)

    # ------------------------------------------------------------------
    # 1. Strip markdown code fences if the LLM wrapped the JSON in them.
    # ------------------------------------------------------------------
    cleaned = raw_content.strip()
    # Handle ```json ... ``` or ``` ... ```
    fence_pattern = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?\s*```$", re.DOTALL)
    fence_match = fence_pattern.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
        jc.fence_removed = True

    # ------------------------------------------------------------------
    # 2. Try to parse JSON directly.
    # ------------------------------------------------------------------
    parsed: dict | None = None
    try:
        parsed = json.loads(cleaned)
        jc.direct_parse_success = True
    except json.JSONDecodeError:
        logger.warning("Direct JSON parse failed; attempting repair.")

    # ------------------------------------------------------------------
    # 3. Repair: fix unbalanced braces/brackets from truncated responses.
    # ------------------------------------------------------------------
    if parsed is None:
        repaired = _repair_json(cleaned, jc)
        if repaired is not None:
            try:
                parsed = json.loads(repaired)
            except json.JSONDecodeError:
                pass

    # ------------------------------------------------------------------
    # 4. Fallback: extract the first top-level JSON object via regex.
    # ------------------------------------------------------------------
    if parsed is None:
        jc.regex_fallback = True
        obj_match = re.search(r"\{.*\}", raw_content, re.DOTALL)
        if obj_match:
            try:
                parsed = json.loads(obj_match.group(0))
            except json.JSONDecodeError:
                logger.error("Regex-extracted text is not valid JSON either.")

    if parsed is None:
        metrics.total_processing_duration_ms = (
            time.perf_counter() - t_start
        ) * 1000
        log_extraction_metrics(metrics)
        raise ValueError(
            "Failed to parse LLM response as JSON. Raw response:\n" + raw_content
        )

    # ------------------------------------------------------------------
    # 5. Pull company_name and rules out of the parsed dict.
    # ------------------------------------------------------------------
    company_name: str = parsed.get("company_name", "Unknown Company")
    raw_rules: list[dict] = parsed.get("rules", [])

    if not raw_rules:
        metrics.total_processing_duration_ms = (
            time.perf_counter() - t_start
        ) * 1000
        log_extraction_metrics(metrics)
        raise ValueError(
            "LLM returned no rules. Parsed JSON:\n" + json.dumps(parsed, indent=2)
        )

    metrics.rules_total = len(raw_rules)

    # ------------------------------------------------------------------
    # 6. Normalize + validate each rule through the Pydantic model.
    # ------------------------------------------------------------------
    validated_rules: list[PolicyRule] = []
    for idx, raw_rule in enumerate(raw_rules):
        rule_metrics = RuleNormalizationMetrics()

        # --- Normalize role ---
        if "role" in raw_rule and isinstance(raw_rule["role"], str):
            original_role = raw_rule["role"]
            rule_metrics.original_role = original_role
            normalized_role = _normalize_role(original_role)
            rule_metrics.normalized_role = normalized_role
            if normalized_role != original_role:
                rule_metrics.role_was_normalized = True
                metrics.roles_normalized_count += 1
                logger.info(
                    "Rule %d: normalized role %r → %r",
                    idx,
                    original_role,
                    normalized_role,
                )
            raw_rule["role"] = normalized_role

        # --- Normalize nested flight policy sub-objects ---
        for sub_key in ("domestic_flights", "international_flights"):
            sub = raw_rule.get(sub_key)
            if not isinstance(sub, dict):
                continue

            # Normalize flight classes
            if "flight_classes" in sub and isinstance(sub["flight_classes"], list):
                original_classes = list(sub["flight_classes"])
                normalized_classes = _normalize_flight_classes(original_classes)
                if normalized_classes != original_classes:
                    metrics.flight_classes_normalized_count += 1
                    logger.info(
                        "Rule %d %s: normalized flight classes %s → %s",
                        idx,
                        sub_key,
                        original_classes,
                        normalized_classes,
                    )
                sub["flight_classes"] = normalized_classes

            # Normalize preferred airlines (uppercase IATA codes)
            if "preferred_airlines" in sub and isinstance(
                sub["preferred_airlines"], list
            ):
                sub["preferred_airlines"] = [
                    code.strip().upper()
                    for code in sub["preferred_airlines"]
                    if isinstance(code, str)
                ]

        # --- Validate ---
        try:
            rule = PolicyRule(**raw_rule)
            validated_rules.append(rule)
            rule_metrics.validation_success = True
        except Exception as exc:
            logger.warning(
                "Skipping invalid rule at index %d: %s — %s", idx, raw_rule, exc
            )

        metrics.rule_details.append(rule_metrics)

    metrics.rules_valid = len(validated_rules)
    metrics.rules_invalid = metrics.rules_total - metrics.rules_valid

    if not validated_rules:
        metrics.total_processing_duration_ms = (
            time.perf_counter() - t_start
        ) * 1000
        log_extraction_metrics(metrics)
        raise ValueError(
            "All rules returned by the LLM failed validation. "
            "Raw rules:\n" + json.dumps(raw_rules, indent=2)
        )

    metrics.extraction_success = True
    metrics.total_processing_duration_ms = (time.perf_counter() - t_start) * 1000
    log_extraction_metrics(metrics)

    logger.info(
        "Extracted %d valid rule(s) for '%s'.",
        len(validated_rules),
        company_name,
    )

    return company_name, validated_rules
