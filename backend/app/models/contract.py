from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class ContractStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    REVIEWED = "reviewed"
    FAILED = "failed"


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    extracted_text = Column(Text, nullable=True)

    status = Column(
        Enum(
            ContractStatus,
            values_callable=lambda x: [e.value for e in x],
            name="contract_status_enum"
        ),
        default=ContractStatus.UPLOADED,
        nullable=False
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    clauses = relationship("Clause", back_populates="contract", cascade="all, delete-orphan")
    gap_analysis = relationship("GapAnalysis", back_populates="contract", uselist=False, cascade="all, delete-orphan")
    user = relationship("User")