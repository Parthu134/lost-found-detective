from typing import Optional
from pydantic import BaseModel

from .item_schema import ItemResponse


class AgentTraceItem(BaseModel):
    agent: str
    status: str
    summary: str
    duration_ms: Optional[float] = None


class MatchReasonSchema(BaseModel):
    key: str
    label: str
    score: int
    weight: int
    detail: str


class StudentMatchCandidateSchema(BaseModel):
    item: ItemResponse
    status_label: str
    confidence_level: str
    human_explanation: str
    card_summary: str
    why_it_matches: list[str]
    disclaimer: str
    challenge_prompt: str


class StudentInvestigationResponse(BaseModel):
    lost_item: ItemResponse
    status: str
    headline: str
    matches: list[StudentMatchCandidateSchema]
    disclaimer: str


class MatchCandidateSchema(BaseModel):
    item: ItemResponse
    score: float
    confidence_band: str
    reasons: list[MatchReasonSchema]
    explanation: str
    why_it_matches: list[str]
    card_summary: str
    shared_keywords: list[str]
    disclaimer: str
    challenge_prompt: str


class InvestigationResponse(BaseModel):
    lost_item: ItemResponse
    matches: list[MatchCandidateSchema]
    total_evaluated: int
    agent_trace: list[AgentTraceItem]
    disclaimer: str
