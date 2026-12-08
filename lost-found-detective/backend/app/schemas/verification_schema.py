from typing import Optional
from pydantic import BaseModel, Field

from .item_schema import ItemResponse
from .match_schema import AgentTraceItem


class VerifyRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    found_item_id: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=2, max_length=500)


class VerifyResponse(BaseModel):
    verified: bool
    state: str
    confidence: Optional[float] = None
    requires_supervised_handover: bool
    handover_protocol: str
    challenge_prompt: Optional[str] = None
    message: str
    agent_trace: Optional[list[AgentTraceItem]] = None


class RecoverRequest(BaseModel):
    lost_item_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class RecoverResponse(BaseModel):
    status: str
    item: ItemResponse
    lost_item: Optional[ItemResponse] = None
    requires_supervised_handover: bool
    handover_guidance: str
    recovered_at: str
    cleaned_up: bool = False
    removed_item_ids: list[str] = []
    recovery_record: Optional[dict] = None
    message: Optional[str] = None
    agent_trace: Optional[list[AgentTraceItem]] = None
