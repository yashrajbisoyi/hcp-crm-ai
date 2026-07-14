import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage

from app.database import get_db
from app.models import ChatSession
from app.schemas import ChatRequest, ChatResponse
from app.agent.graph import build_agent_graph

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _messages_to_lc(raw):
    out = []
    for m in raw:
        if m["role"] == "user":
            out.append(HumanMessage(content=m["content"]))
        else:
            out.append(AIMessage(content=m["content"]))
    return out


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    # 1. Load or create the chat session (conversation memory + form draft)
    session = None
    if req.session_id:
        session = db.query(ChatSession).filter(ChatSession.id == req.session_id).first()
    if session is None:
        session = ChatSession(id=req.session_id or str(uuid.uuid4()), messages=[], form_state={})
        db.add(session)
        db.commit()
        db.refresh(session)

    # Let the frontend's current form_state win if it sent one (e.g. after a manual tweak)
    form_state = req.form_state if req.form_state is not None else (session.form_state or {})

    # 2. Build the LangGraph app for this request and run it
    app_graph = build_agent_graph(db)
    lc_history = _messages_to_lc(session.messages or [])
    result = app_graph.invoke({
        "messages": lc_history + [HumanMessage(content=req.message)],
        "form_state": form_state,
        "session_id": session.id,
        "interaction_id": session.interaction_id,
        "changed_fields": [],
        "tool_calls_made": [],
        "suggestions": [],
    })

    final_ai_message = result["messages"][-1].content

    # 3. Persist updated conversation + form draft
    updated_messages = (session.messages or []) + [
        {"role": "user", "content": req.message},
        {"role": "assistant", "content": final_ai_message},
    ]
    session.messages = updated_messages
    session.form_state = result.get("form_state", form_state)
    session.interaction_id = result.get("interaction_id") or session.interaction_id
    db.add(session)
    db.commit()

    return ChatResponse(
        session_id=session.id,
        reply=final_ai_message,
        form_state=session.form_state,
        changed_fields=result.get("changed_fields", []),
        tool_calls=result.get("tool_calls_made", []),
        interaction_id=session.interaction_id,
        suggestions=result.get("suggestions", []),
    )
