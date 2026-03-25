from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.contract import Contract, ContractStatus
from app.schemas import AnalysisRequest, GapAnalysisOut
from app.services.analysis_service import analyze_contract

router = APIRouter()


@router.post("/run")
async def run_analysis(
    req: AnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger AI analysis on an uploaded contract."""
    contract = db.query(Contract).filter(
        Contract.id == req.contract_id,
        Contract.user_id == current_user.id,
    ).first()

    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    if contract.status == ContractStatus.PROCESSING:
        raise HTTPException(status_code=409, detail="Analysis already in progress.")

    if not contract.extracted_text:
        raise HTTPException(status_code=422, detail="No text extracted from contract.")

    clauses = await analyze_contract(contract, db, generate_ai=req.generate_ai_explanations)

    return {
        "message": "Analysis complete.",
        "contract_id": contract.id,
        "clauses_found": len(clauses),
        "status": contract.status.value,
    }


@router.get("/gap/{contract_id}", response_model=GapAnalysisOut)
def get_gap_analysis(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get gap analysis results for a contract."""
    from app.models.gap_analysis import GapAnalysis
    contract = db.query(Contract).filter(
        Contract.id == contract_id, Contract.user_id == current_user.id
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    gap = db.query(GapAnalysis).filter(GapAnalysis.contract_id == contract_id).first()
    if not gap:
        raise HTTPException(status_code=404, detail="Gap analysis not found. Run analysis first.")

    return gap
