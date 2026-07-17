"""Official Anthropic SDK provider with bounded retries and strict JSON parsing."""

from __future__ import annotations

import json
import logging
import os
import time
from typing import TypeVar, cast

from anthropic import Anthropic, APIConnectionError, APIStatusError, APITimeoutError
from pydantic import BaseModel

from venoxai_auditor.config import Settings
from venoxai_auditor.exceptions import ConfigurationError, ProviderError, StructuredOutputError
from venoxai_auditor.parsing import parse_structured_output
from venoxai_auditor.providers.base import ModelProvider, ProviderResult
from venoxai_auditor.schemas import ModelUsage

OutputT = TypeVar("OutputT", bound=BaseModel)
LOGGER = logging.getLogger(__name__)


class AnthropicProvider(ModelProvider):
    """Call Anthropic directly, with no agent framework or hidden autonomous loop."""

    label = "anthropic"
    is_mock = False

    def __init__(self, settings: Settings, client: Anthropic | None = None) -> None:
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if client is None and not api_key:
            raise ConfigurationError(
                "ANTHROPIC_API_KEY is required in anthropic mode. Use mock mode for offline runs."
            )
        self.settings = settings
        self.client = client or Anthropic(
            api_key=api_key,
            timeout=settings.timeout_seconds,
            max_retries=0,
        )

    def generate(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        payload: BaseModel,
        output_model: type[OutputT],
    ) -> ProviderResult[OutputT]:
        schema = json.dumps(output_model.model_json_schema(), indent=2)
        user_message = (
            "Return only one JSON object matching the supplied JSON Schema.\n\n"
            f"JSON Schema:\n{schema}\n\n"
            f"Allowed input:\n{payload.model_dump_json(indent=2)}"
        )
        response_text, usage = self._request_with_retries(system_prompt, user_message, agent_name)
        try:
            parsed = parse_structured_output(response_text, output_model)
        except StructuredOutputError as first_error:
            correction = (
                f"Your previous response could not be accepted: {first_error}. "
                "Correct it and return only valid JSON matching the same schema. Do not add commentary."
            )
            corrected_text, correction_usage = self._request_with_retries(
                system_prompt,
                f"{user_message}\n\nPrevious response:\n{response_text}\n\n{correction}",
                f"{agent_name}_correction",
            )
            usage = usage + correction_usage
            parsed = parse_structured_output(corrected_text, output_model)
        return ProviderResult(output=parsed, usage=usage)

    def _request_with_retries(
        self, system_prompt: str, user_message: str, operation: str
    ) -> tuple[str, ModelUsage]:
        last_error: Exception | None = None
        for attempt in range(self.settings.max_retries + 1):
            try:
                response = self.client.messages.create(
                    model=self.settings.anthropic_model,
                    max_tokens=4_096,
                    temperature=0,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_message}],
                )
                text_parts = [block.text for block in response.content if block.type == "text"]
                if not text_parts:
                    raise ProviderError("Anthropic returned no text content.")
                input_tokens = int(getattr(response.usage, "input_tokens", 0))
                output_tokens = int(getattr(response.usage, "output_tokens", 0))
                return "\n".join(text_parts), ModelUsage(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    calls=1,
                    estimated_cost_usd=self._cost(input_tokens, output_tokens),
                    source="reported",
                )
            except (APIConnectionError, APITimeoutError, APIStatusError, ProviderError) as exc:
                last_error = exc
                LOGGER.warning(
                    "Provider operation %s failed on attempt %s of %s",
                    operation,
                    attempt + 1,
                    self.settings.max_retries + 1,
                )
                if attempt < self.settings.max_retries:
                    time.sleep(min(2**attempt, 4))
        raise ProviderError(
            f"Anthropic request failed after {self.settings.max_retries + 1} attempt(s)."
        ) from cast(Exception, last_error)

    def _cost(self, input_tokens: int, output_tokens: int) -> float | None:
        if (
            self.settings.input_cost_per_million is None
            or self.settings.output_cost_per_million is None
        ):
            return None
        return round(
            input_tokens / 1_000_000 * self.settings.input_cost_per_million
            + output_tokens / 1_000_000 * self.settings.output_cost_per_million,
            8,
        )

