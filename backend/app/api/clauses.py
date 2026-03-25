from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.contract import Contract
from app.models.clause import Clause, ClauseType, RiskLevel
from app.schemas import ClauseOut, ClauseUpdate

router = APIRouter()


@router.get("/{contract_id}", response_model=List[ClauseOut])
def get_clauses(
    contract_id: int,
    risk_level: Optional[str] = None,
    clause_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all clauses for a contract, with optional filtering."""
    contract = db.query(Contract).filter(
        Contract.id == contract_id, Contract.user_id == current_user.id
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    query = db.query(Clause).filter(Clause.contract_id == contract_id)

    if risk_level:
        try:
            query = query.filter(Clause.risk_level == RiskLevel(risk_level))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid risk_level: {risk_level}")

    if clause_type:
        try:
            query = query.filter(Clause.clause_type == ClauseType(clause_type))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid clause_type: {clause_type}")

    return query.order_by(Clause.risk_level).all()


@router.get("/detail/{clause_id}", response_model=ClauseOut)
def get_clause(
    clause_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single clause by ID."""
    clause = db.query(Clause).join(Contract).filter(
        Clause.id == clause_id,
        Contract.user_id == current_user.id,
    ).first()
    if not clause:
        raise HTTPException(status_code=404, detail="Clause not found.")
    return clause
