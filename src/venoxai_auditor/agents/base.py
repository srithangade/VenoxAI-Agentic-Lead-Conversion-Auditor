"""Shared, deliberately small agent adapter."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

from venoxai_auditor.providers.base import ModelProvider, ProviderResult

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class StructuredAgent(Generic[InputT, OutputT]):
    """Bind a role prompt and output schema to an injected provider."""

    agent_name: str
    system_prompt: str
    output_model: type[OutputT]

    def __init__(self, provider: ModelProvider) -> None:
        self.provider = provider

    def run(self, payload: InputT) -> ProviderResult[OutputT]:
        """Perform exactly one logical role call."""

        return self.provider.generate(
            agent_name=self.agent_name,
            system_prompt=self.system_prompt,
            payload=payload,
            output_model=self.output_model,
        )

