from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.clause import ClauseType, RiskLevel, ReviewStatus
from app.models.contract import ContractStatus


# ─── Auth Schemas ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerify(BaseModel):
    email: EmailStr
    otp: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ─── Contract Schemas ──────────────────────────────────────────────────────────

class ContractOut(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    status: ContractStatus
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ContractDetail(ContractOut):
    extracted_text: Optional[str]
    clause_count: int = 0


# ─── Clause Schemas ────────────────────────────────────────────────────────────

class ClauseOut(BaseModel):
    id: int
    contract_id: int
    clause_type: ClauseType
    original_text: str
    normalized_text: Optional[str]
    risk_level: RiskLevel
    confidence_score: float
    similarity_score: Optional[float]
    risk_factors: Optional[List[str]]
    ai_explanation: Optional[str]
    ai_suggestion: Optional[str]
    review_status: ReviewStatus
    reviewer_comment: Optional[str]
    detection_method: str
    created_at: datetime

    class Config:
        from_attributes = True


class ClauseUpdate(BaseModel):
    review_status: Optional[ReviewStatus] = None
    reviewer_comment: Optional[str] = None


# ─── Gap Analysis Schemas ──────────────────────────────────────────────────────

class GapAnalysisOut(BaseModel):
    id: int
    contract_id: int
    missing_clauses: Optional[List[str]]
    non_standard_clauses: Optional[List[Dict[str, Any]]]
    risk_summary: Optional[Dict[str, int]]
    overall_risk_score: Optional[int]
    recommendations: Optional[List[str]]
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Analysis Request ──────────────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    contract_id: int
    generate_ai_explanations: bool = True
