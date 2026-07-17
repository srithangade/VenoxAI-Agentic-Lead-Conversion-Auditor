"""Fair one-call single-agent comparator."""

from venoxai_auditor.agents.base import StructuredAgent
from venoxai_auditor.prompts.baseline import SYSTEM_PROMPT
from venoxai_auditor.schemas import BaselineAgentOutput, BusinessInput


class BaselineAgent(StructuredAgent[BusinessInput, BaselineAgentOutput]):
    agent_name = "baseline"
    system_prompt = SYSTEM_PROMPT
    output_model = BaselineAgentOutput

