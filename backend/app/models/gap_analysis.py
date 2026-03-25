from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import relationship
from app.core.database import Base


class GapAnalysis(Base):
    __tablename__ = "gap_analyses"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    missing_clauses = Column(JSON, nullable=True)       # list of clause types missing
    non_standard_clauses = Column(JSON, nullable=True)   # list of clause ids with details
    risk_summary = Column(JSON, nullable=True)           # {high: N, medium: N, low: N}
    overall_risk_score = Column(Integer, nullable=True)  # 0-100
    recommendations = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    contract = relationship("Contract", back_populates="gap_analysis")
