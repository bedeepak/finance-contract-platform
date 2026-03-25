import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.contract import Contract, ContractStatus
from app.schemas import ContractOut, ContractDetail
from app.services.file_service import save_uploaded_file, extract_text

router = APIRouter()

ALLOWED_EXTENSIONS = {"pdf", "docx", "doc"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post("/upload", response_model=ContractOut, status_code=201)
async def upload_contract(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a PDF or DOCX contract file."""
    # Validate extension
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    # Read content
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Maximum 20MB allowed.")

    # Save file
    saved_filename, file_path = save_uploaded_file(content, filename, settings.UPLOAD_DIR)

    # Extract text
    try:
        extracted_text = extract_text(file_path, ext)
    except Exception as e:
        os.remove(file_path)
        raise HTTPException(status_code=422, detail=f"Could not extract text: {str(e)}")

    # Create DB record
    contract = Contract(
        user_id=current_user.id,
        filename=saved_filename,
        original_filename=filename,
        file_path=file_path,
        file_type=ext,
        extracted_text=extracted_text,
        status=ContractStatus.UPLOADED,
    )
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


@router.get("/", response_model=List[ContractOut])
def list_contracts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all contracts for the current user."""
    return db.query(Contract).filter(Contract.user_id == current_user.id).order_by(Contract.created_at.desc()).all()


@router.get("/{contract_id}", response_model=ContractDetail)
def get_contract(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get contract details including extracted text."""
    contract = db.query(Contract).filter(
        Contract.id == contract_id, Contract.user_id == current_user.id
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    clause_count = len(contract.clauses)
    result = ContractDetail(
        id=contract.id,
        filename=contract.filename,
        original_filename=contract.original_filename,
        file_type=contract.file_type,
        status=contract.status,
        created_at=contract.created_at,
        updated_at=contract.updated_at,
        extracted_text=contract.extracted_text,
        clause_count=clause_count,
    )
    return result


@router.delete("/{contract_id}", status_code=204)
def delete_contract(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a contract and all associated data."""
    contract = db.query(Contract).filter(
        Contract.id == contract_id, Contract.user_id == current_user.id
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found.")

    # Remove file
    if os.path.exists(contract.file_path):
        os.remove(contract.file_path)

    db.delete(contract)
    db.commit()
