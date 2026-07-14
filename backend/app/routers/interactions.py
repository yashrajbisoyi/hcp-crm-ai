from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Interaction, HCP, FollowUpTask
from app.schemas import InteractionOut, HCPOut

router = APIRouter(prefix="/api", tags=["interactions"])


@router.get("/interactions", response_model=List[InteractionOut])
def list_interactions(hcp_name: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Interaction).order_by(Interaction.created_at.desc())
    if hcp_name:
        q = q.filter(Interaction.hcp_name.ilike(f"%{hcp_name}%"))
    return q.limit(100).all()


@router.get("/interactions/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    return row


@router.get("/hcps", response_model=List[HCPOut])
def search_hcps(q: Optional[str] = Query(None), db: Session = Depends(get_db)):
    query = db.query(HCP)
    if q:
        query = query.filter(HCP.name.ilike(f"%{q}%"))
    return query.limit(20).all()


@router.get("/followups")
def list_followups(db: Session = Depends(get_db)):
    rows = db.query(FollowUpTask).order_by(FollowUpTask.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "hcp_name": r.hcp_name,
            "action": r.action,
            "due_date": r.due_date,
            "notes": r.notes,
            "status": r.status,
        }
        for r in rows
    ]
