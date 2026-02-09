"""Versioned prompt loader."""

from pathlib import Path
from typing import Optional

_PROMPTS_DIR = Path(__file__).parent


def load_prompt(name: str, version: Optional[str] = None) -> str:
    """Load a prompt template from disk.

    Parameters
    ----------
    name:
        Prompt name (e.g. ``"policy_extraction"``). This is a subdirectory
        under ``prompts/``.
    version:
        Version string (e.g. ``"v1"``, ``"v2"``). If not provided, uses
        ``Config.PROMPT_VERSION`` from environment.

    Returns
    -------
    str
        Raw template text with ``__PLACEHOLDER__`` markers.

    Raises
    ------
    FileNotFoundError
        If the prompt file doesn't exist.
    """
    if version is None:
        from app.config import Config
        version = Config.PROMPT_VERSION

    prompt_file = _PROMPTS_DIR / name / f"{version}.txt"
    if not prompt_file.exists():
        raise FileNotFoundError(f"Prompt not found: {prompt_file}")

    return prompt_file.read_text(encoding="utf-8")


def list_prompt_versions(name: str) -> list[str]:
    """List available versions for a prompt.

    Parameters
    ----------
    name:
        Prompt name (e.g. ``"policy_extraction"``).

    Returns
    -------
    list[str]
        List of version strings (e.g. ``["v1", "v2"]``).
    """
    prompt_dir = _PROMPTS_DIR / name
    if not prompt_dir.exists():
        return []

    versions = []
    for path in prompt_dir.glob("*.txt"):
        versions.append(path.stem)  # "v1.txt" -> "v1"

    return sorted(versions)

