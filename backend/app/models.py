import uuid
import datetime as dt
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    """Healthcare Professional master record."""
    __tablename__ = "hcps"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255), nullable=True)
    institution = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    """A single logged HCP interaction (the 'Log Interaction' record)."""
    __tablename__ = "interactions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=True)
    hcp_name = Column(String(255), nullable=True)  # denormalized for quick display / unresolved HCPs

    interaction_type = Column(String(50), default="Meeting")  # Meeting, Call, Email, Conference
    interaction_date = Column(String(20), nullable=True)   # YYYY-MM-DD
    interaction_time = Column(String(20), nullable=True)   # HH:MM AM/PM

    attendees = Column(JSON, default=list)              # list[str]
    topics_discussed = Column(Text, nullable=True)
    sentiment = Column(String(20), nullable=True)        # Positive / Neutral / Negative
    materials_shared = Column(JSON, default=list)        # list[str] e.g. ["Brochures", "Samples"]
    samples_distributed = Column(JSON, default=list)     # list[{name, qty}]

    status = Column(String(20), default="draft")         # draft / logged / edited
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
    followups = relationship("FollowUpTask", back_populates="interaction")


class FollowUpTask(Base):
    """Follow-up / next-best-action task created by the agent."""
    __tablename__ = "followup_tasks"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    interaction_id = Column(String(36), ForeignKey("interactions.id"), nullable=True)
    hcp_name = Column(String(255), nullable=True)
    action = Column(String(255), nullable=False)
    due_date = Column(String(20), nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String(20), default="open")  # open / done
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    interaction = relationship("Interaction", back_populates="followups")


class ChatSession(Base):
    """Stores conversation + form-draft state per chat thread (for LangGraph memory)."""
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    messages = Column(JSON, default=list)     # list[{role, content}]
    form_state = Column(JSON, default=dict)   # current draft interaction fields
    interaction_id = Column(String(36), nullable=True)  # linked once logged
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)
