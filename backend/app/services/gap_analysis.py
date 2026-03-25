"""
Gap analysis service.
Identifies missing clauses, non-standard clauses, and computes overall risk summary.
"""
from typing import List, Dict, Any
from app.models.clause import Clause, ClauseType, RiskLevel

REQUIRED_CLAUSE_TYPES = [
    ClauseType.INDEMNITY,
    ClauseType.TERMINATION,
    ClauseType.LIABILITY,
    ClauseType.CONFIDENTIALITY,
    ClauseType.PAYMENT_TERMS,
]

RECOMMENDED_CLAUSE_TYPES = [
    ClauseType.SLA,
    ClauseType.RENEWAL,
]

NON_STANDARD_SIMILARITY_THRESHOLD = 0.65

RECOMMENDATIONS_MAP = {
    "indemnity": "Add a mutual indemnification clause capped at contract value to protect both parties.",
    "sla": "Include a Service Level Agreement defining uptime guarantees and associated remedies.",
    "termination": "Add a termination clause with defined notice periods and cure provisions.",
    "liability": "Add a limitation of liability clause with a mutual cap based on fees paid.",
    "confidentiality": "Include a confidentiality/NDA clause with defined duration and return obligations.",
    "renewal": "Add a renewal clause specifying auto-renewal opt-out procedures and timing.",
    "payment_terms": "Include clear payment terms specifying due dates, late fees, and dispute processes.",
}


def perform_gap_analysis(clauses: List[Clause]) -> Dict[str, Any]:
    """
    Perform comprehensive gap analysis on extracted clauses.
    Returns a dictionary ready to be saved as GapAnalysis.
    """
    found_types = {c.clause_type for c in clauses}

    # 1. Missing clauses
    missing_clauses = []
    for required in REQUIRED_CLAUSE_TYPES:
        if required not in found_types:
            missing_clauses.append(required.value)

    for recommended in RECOMMENDED_CLAUSE_TYPES:
        if recommended not in found_types:
            missing_clauses.append(f"{recommended.value} (recommended)")

    # 2. Non-standard clauses (low similarity score)
    non_standard_clauses = []
    for clause in clauses:
        if clause.similarity_score is not None and clause.similarity_score < NON_STANDARD_SIMILARITY_THRESHOLD:
            non_standard_clauses.append({
                "clause_id": clause.id,
                "clause_type": clause.clause_type.value,
                "similarity_score": clause.similarity_score,
                "risk_level": clause.risk_level.value,
                "issue": f"This {clause.clause_type.value} clause deviates significantly from standard language (similarity: {clause.similarity_score:.0%}).",
            })
        elif clause.risk_level == RiskLevel.HIGH:
            non_standard_clauses.append({
                "clause_id": clause.id,
                "clause_type": clause.clause_type.value,
                "similarity_score": clause.similarity_score,
                "risk_level": clause.risk_level.value,
                "issue": f"High-risk {clause.clause_type.value} clause that requires review.",
            })

    # Deduplicate by clause_id
    seen_ids = set()
    deduped_non_standard = []
    for item in non_standard_clauses:
        if item["clause_id"] not in seen_ids:
            seen_ids.add(item["clause_id"])
            deduped_non_standard.append(item)

    # 3. Risk summary
    risk_summary = {"high": 0, "medium": 0, "low": 0}
    for clause in clauses:
        risk_summary[clause.risk_level.value] += 1

    # 4. Overall risk score (0-100, higher = riskier)
    total_clauses = len(clauses) if clauses else 1
    high_weight = risk_summary["high"] * 3
    medium_weight = risk_summary["medium"] * 1.5
    missing_weight = len([m for m in missing_clauses if "(recommended)" not in m]) * 10
    max_possible = (total_clauses * 3) + (len(REQUIRED_CLAUSE_TYPES) * 10)

    if max_possible > 0:
        raw_score = (high_weight + medium_weight + missing_weight) / max_possible
        overall_risk_score = min(int(raw_score * 100), 100)
    else:
        overall_risk_score = 0

    # 5. Recommendations
    recommendations = []
    for missing in missing_clauses:
        clause_key = missing.replace(" (recommended)", "")
        if clause_key in RECOMMENDATIONS_MAP:
            recommendations.append(RECOMMENDATIONS_MAP[clause_key])

    for ns in deduped_non_standard[:5]:  # top 5 non-standard
        recommendations.append(
            f"Review {ns['clause_type'].replace('_', ' ').title()} clause: {ns['issue']}"
        )

    if overall_risk_score >= 70:
        recommendations.insert(0, "⚠️ HIGH RISK CONTRACT: Immediate legal review recommended before signing.")
    elif overall_risk_score >= 40:
        recommendations.insert(0, "⚠️ MODERATE RISK: Several clauses require negotiation before proceeding.")
    else:
        recommendations.insert(0, "✅ LOW RISK: Contract appears generally balanced. Standard review recommended.")

    return {
        "missing_clauses": missing_clauses,
        "non_standard_clauses": deduped_non_standard,
        "risk_summary": risk_summary,
        "overall_risk_score": overall_risk_score,
        "recommendations": recommendations,
    }
