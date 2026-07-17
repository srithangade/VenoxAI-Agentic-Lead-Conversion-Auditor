"""Finding verification and revision role."""

from venoxai_auditor.agents.base import StructuredAgent
from venoxai_auditor.prompts.critic import SYSTEM_PROMPT
from venoxai_auditor.schemas import CriticAgentInput, CriticReviewCollection


class CriticAgent(StructuredAgent[CriticAgentInput, CriticReviewCollection]):
    agent_name = "critic"
    system_prompt = SYSTEM_PROMPT
    output_model = CriticReviewCollection

