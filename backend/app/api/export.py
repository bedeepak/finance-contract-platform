from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.contract import Contract
from app.models.clause import Clause
from app.models.gap_analysis import GapAnalysis
from app.services.export_service import generate_contract_report

router = APIRouter()


@router.get("/report/{contract_id}")
def export_report(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export a full contract analysis report as DOCX."""
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.user_id == current_user.id,
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    clauses = db.query(Clause).filter(Clause.contract_id == contract_id).all()
    gap = db.query(GapAnalysis).filter(GapAnalysis.contract_id == contract_id).first()

    try:
        report_bytes = generate_contract_report(contract, clauses, gap)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")

    safe_name = contract.original_filename.rsplit(".", 1)[0].replace(" ", "_")
    filename = f"{safe_name}_analysis_report.docx"

    return Response(
        content=report_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
