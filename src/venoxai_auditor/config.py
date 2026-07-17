"""Environment-backed configuration for repeatable audit runs."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum

from dotenv import load_dotenv

from venoxai_auditor.exceptions import ConfigurationError


class ProviderMode(StrEnum):
    """Supported model provider modes."""

    MOCK = "mock"
    ANTHROPIC = "anthropic"


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings with conservative bounds and mock-first defaults."""

    mode: ProviderMode = ProviderMode.MOCK
    anthropic_model: str = "claude-sonnet-4-20250514"
    max_retries: int = 2
    max_findings: int = 12
    timeout_seconds: float = 60.0
    input_cost_per_million: float | None = None
    output_cost_per_million: float | None = None

    @classmethod
    def from_env(cls, mode: str | ProviderMode | None = None) -> "Settings":
        """Load settings without ever reading or exposing the API key value."""

        load_dotenv()
        selected_mode = ProviderMode(mode or os.getenv("VENOXAI_MODE", "mock"))
        max_retries = int(os.getenv("VENOXAI_MAX_RETRIES", "2"))
        max_findings = int(os.getenv("VENOXAI_MAX_FINDINGS", "12"))
        timeout_seconds = float(os.getenv("VENOXAI_TIMEOUT_SECONDS", "60"))
        if not 0 <= max_retries <= 5:
            raise ConfigurationError("VENOXAI_MAX_RETRIES must be between 0 and 5.")
        if not 1 <= max_findings <= 25:
            raise ConfigurationError("VENOXAI_MAX_FINDINGS must be between 1 and 25.")
        if not 1 <= timeout_seconds <= 300:
            raise ConfigurationError("VENOXAI_TIMEOUT_SECONDS must be between 1 and 300.")
        return cls(
            mode=selected_mode,
            anthropic_model=os.getenv(
                "ANTHROPIC_MODEL", "claude-sonnet-4-20250514"
            ).strip(),
            max_retries=max_retries,
            max_findings=max_findings,
            timeout_seconds=timeout_seconds,
            input_cost_per_million=_optional_float("VENOXAI_INPUT_COST_PER_MILLION"),
            output_cost_per_million=_optional_float("VENOXAI_OUTPUT_COST_PER_MILLION"),
        )


def _optional_float(name: str) -> float | None:
    raw = os.getenv(name, "").strip()
    if not raw:
        return None
    value = float(raw)
    if value < 0:
        raise ConfigurationError(f"{name} cannot be negative.")
    return value

