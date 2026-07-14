from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str
    form_state: Optional[Dict[str, Any]] = None  # current left-panel state from the frontend


class FormUpdate(BaseModel):
    fields: Dict[str, Any]
    changed_fields: List[str] = []


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    form_state: Dict[str, Any]
    changed_fields: List[str] = []
    tool_calls: List[str] = []
    interaction_id: Optional[str] = None
    suggestions: List[str] = []


class InteractionOut(BaseModel):
    id: str
    hcp_name: Optional[str]
    interaction_type: Optional[str]
    interaction_date: Optional[str]
    interaction_time: Optional[str]
    attendees: Optional[List[str]] = []
    topics_discussed: Optional[str]
    sentiment: Optional[str]
    materials_shared: Optional[List[str]] = []
    status: str

    class Config:
        from_attributes = True


class HCPOut(BaseModel):
    id: str
    name: str
    specialty: Optional[str]
    institution: Optional[str]

    class Config:
        from_attributes = True
