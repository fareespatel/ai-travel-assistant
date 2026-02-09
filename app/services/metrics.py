"""Metrics and observability helpers for policy extraction."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Optional

from app.config import Config

logger = logging.getLogger(__name__)

# Module-level storage for context configuration
_langfuse_context_config: dict = {}


def configure_langfuse_context(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    company_id: Optional[str] = None,
    trace_name: Optional[str] = None,
) -> None:
    """Configure Langfuse context for the current request."""
    global _langfuse_context_config

    if session_id is None:
        session_id = str(uuid.uuid4())

    _langfuse_context_config = {
        "user_id": user_id,
        "session_id": session_id,
        "company_id": company_id,
        "trace_name": trace_name,
    }

    logger.debug(
        "Configured Langfuse context: session=%s, user=%s, company=%s",
        session_id,
        user_id,
        company_id,
    )


@dataclass
class ModelConfig:
    """LLM model configuration for metrics tracking."""

    provider: str = ""
    model: str = ""
    num_ctx: int = 0
    num_predict: int = 0
    temperature: float = 0.0
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1
    seed: int | None = None

    @classmethod
    def from_config(cls) -> "ModelConfig":
        """Create from current app configuration."""
        return cls(
            provider=Config.LLM_PROVIDER,
            model=Config.OLLAMA_MODEL,
            num_ctx=Config.OLLAMA_NUM_CTX,
            num_predict=Config.OLLAMA_NUM_PREDICT,
            temperature=Config.OLLAMA_TEMPERATURE,
            top_p=Config.OLLAMA_TOP_P,
            top_k=Config.OLLAMA_TOP_K,
            repeat_penalty=Config.OLLAMA_REPEAT_PENALTY,
            seed=Config.OLLAMA_SEED,
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for metadata."""
        return {
            "provider": self.provider,
            "model": self.model,
            "num_ctx": self.num_ctx,
            "num_predict": self.num_predict,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "repeat_penalty": self.repeat_penalty,
            "seed": self.seed,
        }

    def to_tags(self) -> list[str]:
        """Generate tags for filtering."""
        tags = [
            f"provider:{self.provider}",
            f"model:{self.model}",
            f"num_ctx:{self.num_ctx}",
            f"temperature:{self.temperature}",
            f"top_p:{self.top_p}",
            f"top_k:{self.top_k}",
        ]
        if self.seed is not None:
            tags.append(f"seed:{self.seed}")
        return tags


@dataclass
class JSONCleaningMetrics:
    """Tracks JSON parsing/repair steps."""

    response_length: int = 0
    fence_removed: bool = False
    direct_parse_success: bool = False
    repair_attempted: bool = False
    repair_braces_added: int = 0
    repair_brackets_added: int = 0
    regex_fallback: bool = False


@dataclass
class RuleNormalizationMetrics:
    """Per-rule normalization tracking."""

    original_role: str = ""
    normalized_role: str = ""
    role_was_normalized: bool = False
    original_flight_classes: list[str] = field(default_factory=list)
    normalized_flight_classes: list[str] = field(default_factory=list)
    flight_classes_were_normalized: bool = False
    validation_success: bool = False


@dataclass
class ExtractionMetrics:
    """Aggregates metrics for one extract_policy_rules() call."""

    model_config: ModelConfig = field(default_factory=ModelConfig.from_config)
    llm_call_duration_ms: float = 0.0
    total_processing_duration_ms: float = 0.0
    json_cleaning: JSONCleaningMetrics = field(default_factory=JSONCleaningMetrics)
    rules_total: int = 0
    rules_valid: int = 0
    rules_invalid: int = 0
    roles_normalized_count: int = 0
    flight_classes_normalized_count: int = 0
    rule_details: list[RuleNormalizationMetrics] = field(default_factory=list)
    extraction_success: bool = False
    input_text_length: int = 0
    prompt_length: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def update_trace_with_model_config(
    model_config: Optional[ModelConfig] = None,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    company_id: Optional[str] = None,
) -> None:
    """Update the current Langfuse trace with model configuration metadata."""
    try:
        from langfuse.decorators import langfuse_context
    except ImportError:
        logger.debug("langfuse not installed, skipping trace update")
        return

    if model_config is None:
        model_config = ModelConfig.from_config()

    ctx = _langfuse_context_config
    user_id = user_id or ctx.get("user_id")
    session_id = session_id or ctx.get("session_id")
    company_id = company_id or ctx.get("company_id")

    metadata = {
        "environment": Config.APP_ENVIRONMENT,
        "app_version": Config.APP_VERSION,
        "release": Config.APP_RELEASE or "local",
        **model_config.to_dict(),
    }
    if company_id:
        metadata["company_id"] = company_id

    tags = [
        Config.APP_ENVIRONMENT,
        f"version:{Config.APP_VERSION}",
        *model_config.to_tags(),
    ]
    if company_id:
        tags.append(f"company:{company_id}")

    try:
        update_kwargs: dict = {
            "metadata": metadata,
            "tags": tags,
            "version": Config.APP_VERSION,
        }
        if Config.APP_RELEASE:
            update_kwargs["release"] = Config.APP_RELEASE
        if user_id:
            update_kwargs["user_id"] = user_id
        if session_id:
            update_kwargs["session_id"] = session_id

        langfuse_context.update_current_trace(**update_kwargs)
        logger.debug(
            "Updated Langfuse trace: env=%s, model=%s, user=%s, session=%s",
            Config.APP_ENVIRONMENT,
            model_config.model,
            user_id,
            session_id,
        )
    except Exception:
        logger.warning("Failed to update Langfuse trace with model config", exc_info=True)


def log_extraction_metrics(metrics: ExtractionMetrics) -> None:
    """Log extraction metrics as Langfuse scores on the current trace."""
    try:
        from langfuse.decorators import langfuse_context
    except ImportError:
        logger.debug("langfuse not installed, skipping metrics logging")
        return

    model_metadata = metrics.model_config.to_dict()

    scores: dict[str, float] = {
        "llm_call_duration_ms": metrics.llm_call_duration_ms,
        "total_processing_duration_ms": metrics.total_processing_duration_ms,
        "json_response_length": float(metrics.json_cleaning.response_length),
        "json_direct_parse_success": float(metrics.json_cleaning.direct_parse_success),
        "json_fence_removal": float(metrics.json_cleaning.fence_removed),
        "json_repair_attempted": float(metrics.json_cleaning.repair_attempted),
        "json_repair_braces_added": float(metrics.json_cleaning.repair_braces_added),
        "json_repair_brackets_added": float(metrics.json_cleaning.repair_brackets_added),
        "json_regex_fallback": float(metrics.json_cleaning.regex_fallback),
        "rules_total": float(metrics.rules_total),
        "rules_valid": float(metrics.rules_valid),
        "rules_invalid": float(metrics.rules_invalid),
        "validation_success_rate": (
            metrics.rules_valid / metrics.rules_total if metrics.rules_total > 0 else 0.0
        ),
        "roles_normalized_count": float(metrics.roles_normalized_count),
        "flight_classes_normalized_count": float(metrics.flight_classes_normalized_count),
        "extraction_success": float(metrics.extraction_success),
        "input_text_length": float(metrics.input_text_length),
        "prompt_length": float(metrics.prompt_length),
        "input_tokens": float(metrics.input_tokens),
        "output_tokens": float(metrics.output_tokens),
        "total_tokens": float(metrics.input_tokens + metrics.output_tokens),
    }

    try:
        for name, value in scores.items():
            langfuse_context.score_current_trace(
                name=name,
                value=value,
                comment=f"model={model_metadata['model']}, num_ctx={model_metadata['num_ctx']}",
            )

        quality_score = _compute_quality_score(metrics)
        langfuse_context.score_current_trace(
            name="overall_quality",
            value=quality_score,
            comment=f"Combined quality metric for {model_metadata['model']}",
        )

        logger.info(
            "Logged %d Langfuse scores (valid=%d/%d, quality=%.2f, model=%s)",
            len(scores) + 1,
            metrics.rules_valid,
            metrics.rules_total,
            quality_score,
            model_metadata["model"],
        )
    except Exception:
        logger.warning("Failed to log metrics to Langfuse", exc_info=True)


def _compute_quality_score(metrics: ExtractionMetrics) -> float:
    """Compute a combined quality score (0.0-1.0) for model comparison."""
    score = 0.0

    # 40% - Extraction success
    if metrics.extraction_success:
        score += 0.4

    # 30% - Validation success rate
    if metrics.rules_total > 0:
        score += 0.3 * (metrics.rules_valid / metrics.rules_total)

    # 20% - JSON parsing quality
    if metrics.json_cleaning.direct_parse_success:
        score += 0.2
    elif not metrics.json_cleaning.regex_fallback:
        score += 0.1

    # 10% - Clean extraction (no normalization needed)
    if metrics.rules_total > 0:
        normalization_ratio = (
            metrics.roles_normalized_count + metrics.flight_classes_normalized_count
        ) / metrics.rules_total
        score += 0.1 * max(0.0, 1.0 - normalization_ratio)

    return round(score, 3)

