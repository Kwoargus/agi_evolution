"""Domain ports implemented by runtime and infrastructure adapters."""

from agi_evolution.domain.ports.body import Body
from agi_evolution.domain.ports.knowledge import KnowledgeProvider
from agi_evolution.domain.ports.language import TextEncoder, TextGenerator
from agi_evolution.domain.ports.dialogue import MessageChannel, ReplyComposer
from agi_evolution.domain.ports.repository import BotRepository
from agi_evolution.domain.ports.consciousness import (
    ExperiencePort,
    MetamodelPort,
    PlanExecutionPort,
    PlanGenerationPort,
    PrincipleEvaluatorPort,
    SignalRelevancePort,
    SituationAnalysisPort,
    SolutionGenerationPort,
    SolutionSelectionPort,
)

__all__ = [
    "Body",
    "KnowledgeProvider",
    "BotRepository",
    "SignalRelevancePort",
    "SituationAnalysisPort",
    "SolutionGenerationPort",
    "SolutionSelectionPort",
    "PlanGenerationPort",
    "PlanExecutionPort",
    "PrincipleEvaluatorPort",
    "MetamodelPort",
    "ExperiencePort",
    "TextEncoder",
    "TextGenerator",
    "ReplyComposer",
    "MessageChannel",
]
