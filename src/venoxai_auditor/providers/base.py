"""Provider protocol used by all role-specialized agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel

from venoxai_auditor.schemas import ModelUsage

OutputT = TypeVar("OutputT", bound=BaseModel)


@dataclass(frozen=True, slots=True)
class ProviderResult(Generic[OutputT]):
    """A validated model object plus auditable usage metadata."""

    output: OutputT
    usage: ModelUsage


class ModelProvider(ABC):
    """Small provider surface that keeps orchestration framework-free."""

    label: str
    is_mock: bool

    @abstractmethod
    def generate(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        payload: BaseModel,
        output_model: type[OutputT],
    ) -> ProviderResult[OutputT]:
        """Generate and validate one structured response."""

