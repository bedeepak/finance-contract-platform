from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, Enum, func, JSON
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class ClauseType(str, enum.Enum):
    INDEMNITY = "indemnity"
    SLA = "sla"
    TERMINATION = "termination"
    LIABILITY = "liability"
    CONFIDENTIALITY = "confidentiality"
    RENEWAL = "renewal"
    PAYMENT_TERMS = "payment_terms"
    OTHER = "other"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    FLAGGED = "flagged"


class Clause(Base):
    __tablename__ = "clauses"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)

    # ✅ FIXED ENUM NAME (match DB)
    clause_type = Column(
        Enum(
            ClauseType,
            values_callable=lambda x: [e.value for e in x],
            name="clausetype"
        ),
        nullable=False
    )

    original_text = Column(Text, nullable=False)
    normalized_text = Column(Text, nullable=True)

    # ✅ FIXED ENUM NAME
    risk_level = Column(
        Enum(
            RiskLevel,
            values_callable=lambda x: [e.value for e in x],
            name="risklevel"
        ),
        nullable=False
    )

    confidence_score = Column(Float, nullable=False)
    similarity_score = Column(Float, nullable=True)
    risk_factors = Column(JSON, nullable=True)

    ai_explanation = Column(Text, nullable=True)
    ai_suggestion = Column(Text, nullable=True)

    # ✅ FIXED ENUM NAME
    review_status = Column(
        Enum(
            ReviewStatus,
            values_callable=lambda x: [e.value for e in x],
            name="reviewstatus"
        ),
        default=ReviewStatus.PENDING,
        nullable=False
    )

    reviewer_comment = Column(Text, nullable=True)
    detection_method = Column(String, default="rule_based")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    contract = relationship("Contract", back_populates="clauses")