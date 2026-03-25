from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.contract import Contract
from app.models.clause import Clause
from app.schemas import ClauseOut, ClauseUpdate

router = APIRouter()


@router.patch("/{clause_id}", response_model=ClauseOut)
def update_clause_review(
    clause_id: int,
    update: ClauseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the review status and/or comment for a clause."""
    clause = db.query(Clause).join(Contract).filter(
        Clause.id == clause_id,
        Contract.user_id == current_user.id,
    ).first()
    if not clause:
        raise HTTPException(status_code=404, detail="Clause not found.")

    if update.review_status is not None:
        clause.review_status = update.review_status
    if update.reviewer_comment is not None:
        clause.reviewer_comment = update.reviewer_comment

    db.commit()
    db.refresh(clause)
    return clause


@router.get("/contract/{contract_id}", response_model=List[ClauseOut])
def get_review_queue(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all clauses pending review for a contract."""
    from app.models.clause import ReviewStatus
    contract = db.query(Contract).filter(
        Contract.id == contract_id, Contract.user_id == current_user.id
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    return db.query(Clause).filter(
        Clause.contract_id == contract_id,
        Clause.review_status == ReviewStatus.PENDING,
    ).order_by(Clause.risk_level).all()
