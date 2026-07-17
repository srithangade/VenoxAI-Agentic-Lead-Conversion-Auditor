"""Evidence extraction role."""

from venoxai_auditor.agents.base import StructuredAgent
from venoxai_auditor.prompts.evidence import SYSTEM_PROMPT
from venoxai_auditor.schemas import BusinessInput, EvidenceCollection


class EvidenceAgent(StructuredAgent[BusinessInput, EvidenceCollection]):
    agent_name = "evidence"
    system_prompt = SYSTEM_PROMPT
    output_model = EvidenceCollection

