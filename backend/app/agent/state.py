from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # Full chat history for this session (LangChain message objects)
    messages: Annotated[list, add_messages]

    # Mirror of the left-panel "Log Interaction" form. This is the shared
    # piece of state the LangGraph tools read from and write to.
    form_state: Dict[str, Any]

    # Bookkeeping surfaced back to the FastAPI layer / frontend
    session_id: str
    interaction_id: Optional[str]
    changed_fields: List[str]
    tool_calls_made: List[str]
    suggestions: List[str]
