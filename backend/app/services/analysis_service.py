"""
Main analysis orchestration service.
Coordinates rule-based extraction, embedding similarity, LLM explanations, and gap analysis.
"""

import logging
from typing import List
from sqlalchemy.orm import Session

from app.services.rule_engine import extract_clauses
from app.services.embedding_service import compute_similarity
from app.services.llm_service import generate_explanation_and_suggestion
from app.services.gap_analysis import perform_gap_analysis

from app.models.contract import Contract, ContractStatus
from app.models.clause import Clause, ClauseType, RiskLevel, ReviewStatus
from app.models.gap_analysis import GapAnalysis

logger = logging.getLogger(__name__)


async def analyze_contract(
    contract: Contract,
    db: Session,
    generate_ai: bool = True,
) -> List[Clause]:
    """
    Full analysis pipeline:
    1. Rule-based clause extraction
    2. Embedding similarity scoring
    3. LLM explanation & suggestion (optional)
    4. Gap analysis
    5. Persist results to DB
    """

    # Step 0: Mark as processing
    contract.status = ContractStatus.PROCESSING
    db.commit()

    try:
        # Step 1: Rule-based extraction
        text = contract.extracted_text or ""
        detected = extract_clauses(text)

        logger.info(
            f"Contract {contract.id}: extracted {len(detected)} clauses via rules."
        )

        # Step 2: Create Clause ORM objects + similarity
        clause_objects: List[Clause] = []

        for dc in detected:
            try:
                similarity_score, _ = compute_similarity(
                    dc.original_text, dc.clause_type
                )
            except Exception as e:
                logger.warning(f"Embedding error: {e}")
                similarity_score = None

            clause = Clause(
                contract_id=contract.id,
                clause_type=ClauseType(dc.clause_type),
                original_text=dc.original_text,
                normalized_text=dc.original_text.lower().strip(),
                risk_level=RiskLevel(dc.risk_level),
                confidence_score=dc.confidence_score,
                similarity_score=similarity_score,
                risk_factors=dc.risk_factors,
                review_status=ReviewStatus.PENDING,
                detection_method=dc.detection_method,
            )

            clause_objects.append(clause)

        # Step 3: LLM explanations (optional)
        if generate_ai:
            for clause in clause_objects:
                print("🔥 CALLING LLM")   # DEBUG
                if clause.risk_level in (RiskLevel.HIGH, RiskLevel.MEDIUM):
                    try:
                        explanation, suggestion = (
                            await generate_explanation_and_suggestion(
                                clause_type=clause.clause_type.value,
                                clause_text=clause.original_text,
                                risk_level=clause.risk_level.value,
                                risk_factors=clause.risk_factors or [],
                            )
                        )
                        clause.ai_explanation = explanation
                        clause.ai_suggestion = suggestion

                    except Exception as e:
                        logger.warning(
                            f"LLM error for clause {clause.clause_type}: {e}"
                        )

        # Step 4: Save clauses safely
        for clause in clause_objects:
            db.add(clause)

        try:
            db.flush()  # get IDs
        except Exception as e:
            db.rollback()  # ✅ CRITICAL FIX
            logger.error(f"DB flush failed: {e}")
            raise e

        # Step 5: Gap analysis
        gap_data = perform_gap_analysis(clause_objects)

        gap = GapAnalysis(
            contract_id=contract.id,
            missing_clauses=gap_data.get("missing_clauses"),
            non_standard_clauses=gap_data.get("non_standard_clauses"),
            risk_summary=gap_data.get("risk_summary"),
            overall_risk_score=gap_data.get("overall_risk_score"),
            recommendations=gap_data.get("recommendations"),
        )

        db.add(gap)

        # Step 6: Mark as analyzed
        contract.status = ContractStatus.ANALYZED
        db.commit()

        logger.info(
            f"Contract {contract.id}: analysis complete. "
            f"{len(clause_objects)} clauses, "
            f"risk score {gap_data.get('overall_risk_score')}."
        )

        return clause_objects

    except Exception as e:
        logger.error(f"Analysis error for contract {contract.id}: {e}")

        # ✅ FIX: rollback session before reuse
        db.rollback()

        contract.status = ContractStatus.FAILED
        db.commit()

        raise