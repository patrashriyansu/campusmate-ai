"""CampusMate agent: intents, prompts, memory, tools and orchestrator."""

from app.agent.agent import CampusMateAgent, AgentResult
from app.agent.intents import Intent, detect_intent
from app.agent.memory import ConversationMemory
from app.agent.prompts import HELP_TEXT, SYSTEM_PROMPT

__all__ = [
    "AgentResult",
    "CampusMateAgent",
    "ConversationMemory",
    "HELP_TEXT",
    "Intent",
    "SYSTEM_PROMPT",
    "detect_intent",
]
