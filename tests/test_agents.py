"""Role boundary and provider parsing tests."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from venoxai_auditor.agents import BaselineAgent, ConversionAgent, CriticAgent, EvidenceAgent
from venoxai_auditor.config import ProviderMode, Settings
from venoxai_auditor.exceptions import ProviderError, StructuredOutputError
from venoxai_auditor.parsing import parse_structured_output, remove_markdown_fences
from venoxai_auditor.providers.anthropic_provider import AnthropicProvider
from venoxai_auditor.providers.mock_provider import MockProvider
from venoxai_auditor.schemas import (
    BusinessInput,
    CriticAgentInput,
    EvidenceCollection,
)


class FakeMessages:
    def __init__(self, responses: list[str | Exception]) -> None:
        self.responses = responses
        self.calls = 0

    def create(self, **kwargs):
        del kwargs
        response = self.responses[self.calls]
        self.calls += 1
        if isinstance(response, Exception):
            raise response
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=response)],
            usage=SimpleNamespace(input_tokens=10, output_tokens=5),
        )


class FakeClient:
    def __init__(self, responses: list[str | Exception]) -> None:
        self.messages = FakeMessages(responses)


def test_agents_run_in_explicit_role_order(business: BusinessInput) -> None:
    provider = MockProvider()
    evidence = EvidenceAgent(provider).run(business).output
    analysis = ConversionAgent(provider).run(evidence).output
    CriticAgent(provider).run(CriticAgentInput(evidence=evidence, analysis=analysis))
    BaselineAgent(provider).run(business)
    assert provider.call_log == ["evidence", "conversion", "critic", "baseline"]


def test_markdown_fences_are_removed_before_validation() -> None:
    text = '```json\n{"items": [], "provider_label": "test", "mock_generated": false}\n```'
    parsed = parse_structured_output(text, EvidenceCollection)
    assert parsed.items == []
    assert remove_markdown_fences(text).startswith("{")


def test_invalid_json_returns_clear_error() -> None:
    with pytest.raises(StructuredOutputError, match="invalid JSON"):
        parse_structured_output("not-json", EvidenceCollection)


def test_anthropic_provider_retries_once_for_schema_correction(
    business: BusinessInput,
) -> None:
    valid = '{"items": [], "provider_label": "anthropic", "mock_generated": false}'
    client = FakeClient(["not-json", valid])
    settings = Settings(mode=ProviderMode.ANTHROPIC, max_retries=0)
    result = AnthropicProvider(settings, client=client).generate(
        agent_name="evidence",
        system_prompt="Return evidence.",
        payload=business,
        output_model=EvidenceCollection,
    )
    assert result.output.items == []
    assert result.usage.calls == 2
    assert client.messages.calls == 2


def test_anthropic_retry_limit_is_bounded(monkeypatch, business: BusinessInput) -> None:
    client = FakeClient([ProviderError("temporary"), ProviderError("temporary")])
    settings = Settings(mode=ProviderMode.ANTHROPIC, max_retries=1)
    monkeypatch.setattr("venoxai_auditor.providers.anthropic_provider.time.sleep", lambda _: None)
    provider = AnthropicProvider(settings, client=client)
    with pytest.raises(ProviderError, match="after 2 attempt"):
        provider.generate(
            agent_name="evidence",
            system_prompt="Return evidence.",
            payload=business,
            output_model=EvidenceCollection,
        )
    assert client.messages.calls == 2

