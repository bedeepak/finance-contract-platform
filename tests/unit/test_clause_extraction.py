"""
Unit tests for the rule-based clause extraction engine.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
from app.services.rule_engine import (
    extract_clauses,
    _detect_clause_type,
    _assess_risk,
    _split_into_segments,
    DetectedClause,
)


# ─── Fixture Texts ─────────────────────────────────────────────────────────────

INDEMNITY_HIGH = """
Customer shall indemnify, defend, and hold harmless Vendor and its affiliates from any and all 
claims, liabilities, damages, losses, costs, and expenses including attorneys' fees arising from 
or relating to Customer's use of the Services. Customer is solely responsible for all claims
and there shall be no limit on the amount of indemnification obligations.
"""

INDEMNITY_LOW = """
Each party shall indemnify the other for direct damages only, arising from its own gross 
negligence or willful misconduct, capped at fees paid in the prior 12 months. This 
indemnification does not cover indirect or consequential damages.
"""

SLA_HIGH = """
Vendor will use commercially reasonable efforts to maintain service availability. No specific 
uptime guarantee is made. Service credits shall not be available and they are the sole remedy 
for any downtime experienced by Customer.
"""

SLA_LOW = """
Vendor guarantees 99.9% monthly uptime. Service credits up to 30% of monthly fees shall be 
provided for availability failures below the guaranteed threshold. Customer may terminate for 
repeated SLA breaches.
"""

TERMINATION_HIGH = """
Vendor may terminate this Agreement immediately without notice and without any cure period 
if Customer breaches any provision of this Agreement or Vendor's acceptable use policy.
"""

TERMINATION_LOW = """
Either party may terminate this Agreement for material breach upon 90 days written notice, 
provided the breaching party fails to cure such breach within the cure period of 60 days.
"""

LIABILITY_HIGH = """
In no event shall Vendor's total liability under this Agreement be limited. Customer assumes 
all risk and Vendor's unlimited liability arises from any cause whatsoever.
"""

LIABILITY_LOW = """
In no event shall either party be liable for indirect, incidental, or consequential damages.
Each party's aggregate liability shall not exceed the total fees paid in the 12 months 
preceding the claim giving rise to liability under this agreement.
"""

CONFIDENTIALITY_HIGH = """
Customer must keep all Vendor information confidential indefinitely and in perpetuity. 
No expiry date applies to these confidentiality obligations. The receiving party has no 
obligation to return or destroy any confidential information.
"""

CONFIDENTIALITY_LOW = """
Each party agrees to maintain the confidentiality of the other's Confidential Information 
for a period of 5 years following disclosure. Upon termination, all Confidential Information 
shall be returned or certifiably destroyed within 30 days of written request.
"""

RENEWAL_HIGH = """
This Agreement automatically renews for successive two-year terms. Customer must provide 
at least 180 days written notice of non-renewal. Vendor may increase fees by 15% per 
renewal term without Customer consent.
"""

RENEWAL_LOW = """
This Agreement renews only upon mutual written agreement. Customer shall have 90 days 
written notice before any renewal takes effect, with no obligation to renew.
"""

PAYMENT_HIGH = """
All fees are due immediately upon invoice issuance and are non-refundable under all 
circumstances. Late payments shall incur a penalty of 5% per month plus collection costs.
Net 7 days payment terms apply to all invoices.
"""

PAYMENT_LOW = """
Customer shall pay undisputed invoices within 60 days. Customer may dispute invoices in 
writing within 30 days. A grace period of 15 days applies before any late fees accrue.
Late charges of 1% per month apply to undisputed overdue amounts.
"""

NOISE_TEXT = """
123 Main Street, New York, NY 10001
John Smith, Chief Executive Officer
Signed: ___________________
Date: _____________________
"""

FULL_CONTRACT = f"""
{INDEMNITY_HIGH}

{SLA_LOW}

{TERMINATION_LOW}

{LIABILITY_LOW}

{CONFIDENTIALITY_LOW}

{RENEWAL_HIGH}

{PAYMENT_LOW}
"""


# ─── Tests: Clause Type Detection ─────────────────────────────────────────────

class TestClauseTypeDetection:

    def test_detect_indemnity(self):
        clause_type, confidence = _detect_clause_type(INDEMNITY_HIGH)
        assert clause_type == "indemnity"
        assert confidence > 0.1

    def test_detect_sla(self):
        clause_type, confidence = _detect_clause_type(SLA_LOW)
        assert clause_type == "sla"
        assert confidence > 0.1

    def test_detect_termination(self):
        clause_type, confidence = _detect_clause_type(TERMINATION_HIGH)
        assert clause_type == "termination"
        assert confidence > 0.1

    def test_detect_liability(self):
        clause_type, confidence = _detect_clause_type(LIABILITY_LOW)
        assert clause_type == "liability"
        assert confidence > 0.1

    def test_detect_confidentiality(self):
        clause_type, confidence = _detect_clause_type(CONFIDENTIALITY_LOW)
        assert clause_type == "confidentiality"
        assert confidence > 0.1

    def test_detect_renewal(self):
        clause_type, confidence = _detect_clause_type(RENEWAL_HIGH)
        assert clause_type == "renewal"
        assert confidence > 0.1

    def test_detect_payment_terms(self):
        clause_type, confidence = _detect_clause_type(PAYMENT_HIGH)
        assert clause_type == "payment_terms"
        assert confidence > 0.1

    def test_noise_not_detected(self):
        clause_type, confidence = _detect_clause_type(NOISE_TEXT)
        assert clause_type is None or confidence < 0.05


# ─── Tests: Risk Assessment ────────────────────────────────────────────────────

class TestRiskAssessment:

    def test_indemnity_high_risk(self):
        risk, factors = _assess_risk("indemnity", INDEMNITY_HIGH)
        assert risk == "high"
        assert len(factors) > 0

    def test_indemnity_low_risk(self):
        risk, factors = _assess_risk("indemnity", INDEMNITY_LOW)
        assert risk == "low"

    def test_sla_high_risk(self):
        risk, factors = _assess_risk("sla", SLA_HIGH)
        assert risk in ("high", "medium")  # sole remedy is a medium/high indicator

    def test_sla_low_risk(self):
        risk, factors = _assess_risk("sla", SLA_LOW)
        assert risk == "low"

    def test_termination_high_risk(self):
        risk, factors = _assess_risk("termination", TERMINATION_HIGH)
        assert risk == "high"

    def test_termination_low_risk(self):
        risk, factors = _assess_risk("termination", TERMINATION_LOW)
        assert risk == "low"

    def test_liability_high_risk(self):
        risk, factors = _assess_risk("liability", LIABILITY_HIGH)
        assert risk == "high"

    def test_liability_low_risk(self):
        risk, factors = _assess_risk("liability", LIABILITY_LOW)
        assert risk in ("low", "medium")

    def test_confidentiality_high_risk(self):
        risk, factors = _assess_risk("confidentiality", CONFIDENTIALITY_HIGH)
        assert risk == "high"

    def test_confidentiality_low_risk(self):
        risk, factors = _assess_risk("confidentiality", CONFIDENTIALITY_LOW)
        assert risk == "low"

    def test_renewal_high_risk(self):
        risk, factors = _assess_risk("renewal", RENEWAL_HIGH)
        assert risk in ("high", "medium")

    def test_renewal_low_risk(self):
        risk, factors = _assess_risk("renewal", RENEWAL_LOW)
        assert risk == "low"

    def test_payment_high_risk(self):
        risk, factors = _assess_risk("payment_terms", PAYMENT_HIGH)
        assert risk == "high"

    def test_payment_low_risk(self):
        risk, factors = _assess_risk("payment_terms", PAYMENT_LOW)
        assert risk == "low"

    def test_risk_factors_not_empty(self):
        _, factors = _assess_risk("indemnity", INDEMNITY_HIGH)
        assert len(factors) > 0

    def test_unknown_clause_type(self):
        risk, factors = _assess_risk("unknown_type", "some text here")
        assert risk == "medium"


# ─── Tests: Segment Splitting ──────────────────────────────────────────────────

class TestSegmentSplitting:

    def test_noise_filtered(self):
        segments = _split_into_segments(NOISE_TEXT)
        assert len(segments) == 0 or all("indemnif" not in s.lower() for s in segments)

    def test_contract_produces_segments(self):
        segments = _split_into_segments(FULL_CONTRACT)
        assert len(segments) > 0

    def test_empty_text(self):
        segments = _split_into_segments("")
        assert segments == []


# ─── Tests: Full Extraction Pipeline ──────────────────────────────────────────

class TestFullExtraction:

    def test_extract_from_full_contract(self):
        clauses = extract_clauses(FULL_CONTRACT)
        assert len(clauses) >= 3

    def test_extracted_clauses_have_required_fields(self):
        clauses = extract_clauses(FULL_CONTRACT)
        for c in clauses:
            assert c.clause_type in [
                "indemnity", "sla", "termination", "liability",
                "confidentiality", "renewal", "payment_terms"
            ]
            assert 0.0 <= c.confidence_score <= 1.0
            assert c.risk_level in ("low", "medium", "high")
            assert isinstance(c.risk_factors, list)
            assert len(c.original_text) > 0

    def test_extracts_indemnity(self):
        clauses = extract_clauses(INDEMNITY_HIGH + "\n\n" + INDEMNITY_LOW)
        types = [c.clause_type for c in clauses]
        assert "indemnity" in types

    def test_extracts_sla(self):
        clauses = extract_clauses(SLA_LOW)
        types = [c.clause_type for c in clauses]
        assert "sla" in types

    def test_no_false_positives_from_noise(self):
        clauses = extract_clauses(NOISE_TEXT)
        assert len(clauses) == 0

    def test_detection_method_set(self):
        clauses = extract_clauses(FULL_CONTRACT)
        for c in clauses:
            assert c.detection_method == "rule_based"

    def test_returns_list_of_detected_clauses(self):
        result = extract_clauses(FULL_CONTRACT)
        assert isinstance(result, list)
        for item in result:
            assert isinstance(item, DetectedClause)
