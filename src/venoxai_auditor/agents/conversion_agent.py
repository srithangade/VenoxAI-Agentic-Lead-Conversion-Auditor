"""Evidence-bound conversion analysis role."""

from venoxai_auditor.agents.base import StructuredAgent
from venoxai_auditor.prompts.conversion import SYSTEM_PROMPT
from venoxai_auditor.schemas import ConversionAnalysis, EvidenceCollection


class ConversionAgent(StructuredAgent[EvidenceCollection, ConversionAnalysis]):
    agent_name = "conversion"
    system_prompt = SYSTEM_PROMPT
    output_model = ConversionAnalysis

