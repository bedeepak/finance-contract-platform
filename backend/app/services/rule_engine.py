"""
Rule-based clause extraction engine.
Uses regex patterns and keyword matching to detect and classify legal clauses.
"""
import re
import json
import os
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class DetectedClause:
    clause_type: str
    original_text: str
    confidence_score: float
    risk_level: str
    risk_factors: List[str]
    detection_method: str = "rule_based"


# ─── Clause Detection Rules ────────────────────────────────────────────────────

CLAUSE_PATTERNS = {
    "indemnity": {
        "primary_keywords": [
            "indemnify", "indemnification", "indemnitor", "indemnitee",
            "hold harmless", "defend and indemnify", "indemnified party"
        ],
        "secondary_keywords": [
            "losses", "damages", "claims", "liabilities", "expenses",
            "costs", "third party claims", "arising from", "arising out of"
        ],
        "patterns": [
            r"\bindemnif\w+\b",
            r"\bhold\s+harmless\b",
            r"\bdefend.*indemnif\w+\b",
        ],
        "min_keyword_score": 1,
    },
    "sla": {
        "primary_keywords": [
            "service level", "SLA", "uptime", "availability", "response time",
            "resolution time", "service credits", "performance metrics",
            "service level agreement", "guaranteed uptime"
        ],
        "secondary_keywords": [
            "99.9%", "99.5%", "99%", "downtime", "maintenance window",
            "incident", "outage", "mean time to repair", "MTTR", "RTO", "RPO"
        ],
        "patterns": [
            r"\bservice\s+level\s+agreement\b",
            r"\bSLA\b",
            r"\b\d+\.?\d*\s*%\s*(uptime|availability)\b",
            r"\buptime\s+guarantee\b",
        ],
        "min_keyword_score": 1,
    },
    "termination": {
        "primary_keywords": [
            "termination", "terminate", "termination clause", "right to terminate",
            "termination for cause", "termination for convenience", "termination notice",
            "cancel", "cancellation", "expiration", "end of agreement"
        ],
        "secondary_keywords": [
            "notice period", "30 days", "60 days", "90 days", "written notice",
            "effective date", "without cause", "for cause", "breach", "cure period"
        ],
        "patterns": [
            r"\btermina\w+\b",
            r"\bcancel\w+\b",
            r"\bright\s+to\s+terminat\w+\b",
            r"\btermination\s+for\s+(cause|convenience)\b",
        ],
        "min_keyword_score": 1,
    },
    "liability": {
        "primary_keywords": [
            "liability", "limitation of liability", "limit of liability",
            "cap on liability", "liable", "maximum liability", "aggregate liability",
            "consequential damages", "indirect damages", "punitive damages"
        ],
        "secondary_keywords": [
            "in no event", "shall not be liable", "not responsible",
            "exclude", "exclusion", "limitation", "cap", "total liability",
            "direct damages", "special damages", "incidental damages"
        ],
        "patterns": [
            r"\blimitation\s+of\s+liabilit\w+\b",
            r"\bin\s+no\s+event\s+shall\b",
            r"\bliabilit\w+\s+shall\s+not\s+exceed\b",
            r"\baggregate\s+liabilit\w+\b",
        ],
        "min_keyword_score": 1,
    },
    "confidentiality": {
        "primary_keywords": [
            "confidentiality", "confidential information", "non-disclosure",
            "NDA", "proprietary information", "trade secrets", "confidential",
            "keep confidential", "disclosure restrictions"
        ],
        "secondary_keywords": [
            "disclose", "disclosure", "third party", "protect", "safeguard",
            "use only for", "need to know", "return or destroy", "perpetual",
            "survival", "intellectual property"
        ],
        "patterns": [
            r"\bnon[\-\s]?disclosure\b",
            r"\bconfidential\s+information\b",
            r"\btrade\s+secret\w*\b",
            r"\bproprietary\s+information\b",
        ],
        "min_keyword_score": 1,
    },
    "renewal": {
        "primary_keywords": [
            "renewal", "renew", "auto-renewal", "automatic renewal",
            "evergreen clause", "rollover", "extension", "successive term"
        ],
        "secondary_keywords": [
            "notice period", "opt-out", "non-renewal", "continued", "same terms",
            "additional term", "renewal notice", "automatic extension",
            "unless terminated", "annual renewal"
        ],
        "patterns": [
            r"\bauto\w*[\-\s]?renew\w*\b",
            r"\bautomatically\s+renew\w*\b",
            r"\brenewal\s+term\b",
            r"\bsuccessive\s+(one|1)[\-\s]?year\b",
        ],
        "min_keyword_score": 1,
    },
    "payment_terms": {
        "primary_keywords": [
            "payment", "invoice", "fee", "fees", "price", "pricing",
            "payment terms", "net 30", "net 60", "net 90", "due date",
            "late payment", "interest", "billing cycle"
        ],
        "secondary_keywords": [
            "overdue", "penalty", "surcharge", "credit", "refund",
            "subscription", "per month", "per year", "annually",
            "currency", "USD", "EUR", "wire transfer", "ACH"
        ],
        "patterns": [
            r"\bnet\s+\d+\s+days?\b",
            r"\bpayment\s+due\b",
            r"\blate\s+payment\s+(fee|penalty|interest)\b",
            r"\binvoice\w*\s+within\s+\d+\s+days?\b",
        ],
        "min_keyword_score": 1,
    },
}


# ─── Risk Rules ────────────────────────────────────────────────────────────────

RISK_RULES = {
    "indemnity": {
        "high": {
            "patterns": [
                r"\bundefined\s+scope\b",
                r"\bany\s+and\s+all\s+(claims|losses|damages)\b",
                r"\bthird[\-\s]party\s+claims\b.*\bwithout\s+limit\b",
                r"\bsolely\s+responsible\b",
                r"\bfull\s+indemnification\b",
                r"\bincluding\s+attorney\w*\s+fees?\b",
            ],
            "keywords": ["unlimited", "all claims", "any third party", "sole responsibility"],
            "explanation": "Broad indemnification scope with potentially unlimited exposure.",
        },
        "medium": {
            "patterns": [
                r"\bnegligencc?\b",
                r"\bgross\s+negligence\b",
                r"\bbreach\s+of\s+warranty\b",
            ],
            "keywords": ["negligence", "breach", "willful misconduct"],
            "explanation": "Indemnification tied to negligence or breach scenarios.",
        },
        "low": {
            "patterns": [
                r"\bintellectual\s+property\s+infringement\b",
                r"\bcapped\s+at\b",
                r"\bup\s+to\s+\$[\d,]+\b",
            ],
            "keywords": ["capped", "limited to", "IP infringement only"],
            "explanation": "Limited indemnification with defined scope.",
        },
    },
    "sla": {
        "high": {
            "patterns": [
                r"\b(99|100)\.?[0-9]*\s*%\s*uptime\b",
                r"\bno\s+service\s+credit\b",
                r"\bsole\s+(and\s+exclusive\s+)?remedy\b",
            ],
            "keywords": ["sole remedy", "no credit", "no compensation"],
            "explanation": "SLA with very high uptime commitment or inadequate remedies.",
        },
        "medium": {
            "patterns": [
                r"\b99\.5\s*%\s*uptime\b",
                r"\bservice\s+credit\s+limited\b",
            ],
            "keywords": ["limited credits", "99.5% uptime"],
            "explanation": "Moderate SLA with standard credit structure.",
        },
        "low": {
            "patterns": [
                r"\b99\.9\s*%\s*uptime\b",
                r"\bservice\s+credits.*\bup\s+to\s+\d+\s*%\b",
            ],
            "keywords": ["99.9% uptime", "credits up to"],
            "explanation": "Strong SLA with meaningful credits.",
        },
    },
    "termination": {
        "high": {
            "patterns": [
                r"\bterminate\s+immediately\b",
                r"\bno\s+cure\s+period\b",
                r"\bwithout\s+notice\b.*\bterminate\b",
                r"\bterminate\s+for\s+convenience\b.*\bno\b",
            ],
            "keywords": ["immediately", "no notice", "without cause unilaterally"],
            "explanation": "Termination with immediate effect or without adequate notice.",
        },
        "medium": {
            "patterns": [
                r"\b(30|14|7)\s+days?\s+notice\b",
                r"\bterminate\s+for\s+cause\b",
            ],
            "keywords": ["30 days", "for cause"],
            "explanation": "Standard termination with short notice period.",
        },
        "low": {
            "patterns": [
                r"\b(60|90|180)\s+days?\s+notice\b",
                r"\bcure\s+period\s+of\s+\d+\s+days?\b",
            ],
            "keywords": ["90 days notice", "cure period"],
            "explanation": "Balanced termination with adequate notice and cure period.",
        },
    },
    "liability": {
        "high": {
            "patterns": [
                r"\bno\s+limitation\s+on\s+liabilit\w+\b",
                r"\bunlimited\s+liabilit\w+\b",
                r"\bliabilit\w+\s+shall\s+not\s+be\s+limited\b",
            ],
            "keywords": ["unlimited liability", "no cap", "not limited"],
            "explanation": "Unlimited liability exposure with no cap.",
        },
        "medium": {
            "patterns": [
                r"\bliabilit\w+\s+limited\s+to\s+\$[\d,]+\b",
                r"\bexclud\w+\s+consequential\s+damages\b",
                r"\bno\s+consequential\s+damages\b",
            ],
            "keywords": ["exclude consequential", "no indirect damages"],
            "explanation": "Liability capped but excludes important damage categories.",
        },
        "low": {
            "patterns": [
                r"\bliabilit\w+\s+capped\s+at\s+(fees|amount\s+paid)\b",
                r"\binsurance\s+coverage\b",
                r"\bmutually\s+limited\b",
            ],
            "keywords": ["capped at fees paid", "mutual limitation"],
            "explanation": "Balanced liability limitation tied to contract value.",
        },
    },
    "confidentiality": {
        "high": {
            "patterns": [
                r"\bno\s+return\s+or\s+destroy\b",
                r"\bperpetual\s+confidentiality\b",
                r"\bunlimited\s+disclosure\b",
                r"\bno\s+expir\w+\b",
            ],
            "keywords": ["perpetual", "no expiry", "unlimited duration"],
            "explanation": "Confidentiality with perpetual duration or no return obligation.",
        },
        "medium": {
            "patterns": [
                r"\b(3|5)\s+year\s+confidentialit\w+\b",
                r"\bpartially\s+restrict\w+\b",
            ],
            "keywords": ["3-5 year confidentiality"],
            "explanation": "Standard duration confidentiality obligation.",
        },
        "low": {
            "patterns": [
                r"\bconfidentialit\w+\s+(period\s+of\s+)?(\d+)\s+year\b",
                r"\breturn\s+or\s+destroy\b",
                r"\bsurvives\s+termination\s+for\b",
            ],
            "keywords": ["return or destroy", "defined period"],
            "explanation": "Clear confidentiality duration with return obligations.",
        },
    },
    "renewal": {
        "high": {
            "patterns": [
                r"\bautomatic\s+renew\w+\b.*\bno\s+opt[\-\s]?out\b",
                r"\bincrease\s+in\s+fees\b.*\brenewal\b",
                r"\bprice\s+escalat\w+\b.*\rrenewal\b",
            ],
            "keywords": ["automatic renewal with price increase", "no opt-out"],
            "explanation": "Auto-renewal with price escalation and limited opt-out.",
        },
        "medium": {
            "patterns": [
                r"\bauto[\-\s]?renew\w*\b",
                r"\b30\s+day\w*\s+notice\b.*\bnon[\-\s]?renewal\b",
            ],
            "keywords": ["auto-renew 30 days"],
            "explanation": "Auto-renewal with short notice period for opt-out.",
        },
        "low": {
            "patterns": [
                r"\b90\s+day\w*\s+notice\b.*\bnon[\-\s]?renewal\b",
                r"\brenew\w*\s+upon\s+mutual\s+agreement\b",
            ],
            "keywords": ["mutual agreement renewal", "90 days notice"],
            "explanation": "Renewal requires mutual agreement or adequate notice.",
        },
    },
    "payment_terms": {
        "high": {
            "patterns": [
                r"\bnet\s+7\s+days?\b",
                r"\bimmediately\s+upon\s+invoice\b",
                r"\bpenalt\w+\s+of\s+\d+\s*%\s+per\s+(month|day)\b",
                r"\bnon[\-\s]?refundable\b",
            ],
            "keywords": ["net 7", "non-refundable", "immediate payment"],
            "explanation": "Very short payment window or non-refundable conditions.",
        },
        "medium": {
            "patterns": [
                r"\bnet\s+30\s+days?\b",
                r"\blate\s+(fee|penalty|interest)\b",
                r"\b1\.5\s*%\s+per\s+month\b",
            ],
            "keywords": ["net 30", "late fee"],
            "explanation": "Standard payment terms with late payment penalties.",
        },
        "low": {
            "patterns": [
                r"\bnet\s+(60|90)\s+days?\b",
                r"\bgrace\s+period\b",
                r"\bpayment\s+plan\b",
            ],
            "keywords": ["net 60", "net 90", "grace period"],
            "explanation": "Favorable payment terms with grace period.",
        },
    },
}


def _compute_keyword_score(text: str, keywords: List[str]) -> int:
    """Count how many keywords appear in the text."""
    text_lower = text.lower()
    return sum(1 for kw in keywords if kw.lower() in text_lower)


def _compute_pattern_score(text: str, patterns: List[str]) -> int:
    """Count how many patterns match the text."""
    count = 0
    for pattern in patterns:
        if re.search(pattern, text, re.IGNORECASE):
            count += 1
    return count


def _detect_clause_type(sentence: str) -> Tuple[Optional[str], float]:
    """
    Detect the clause type for a given sentence/paragraph.
    Returns (clause_type, confidence_score) or (None, 0.0).
    """
    best_type = None
    best_score = 0.0

    for clause_type, rules in CLAUSE_PATTERNS.items():
        primary_score = _compute_keyword_score(sentence, rules["primary_keywords"])
        secondary_score = _compute_keyword_score(sentence, rules["secondary_keywords"])
        pattern_score = _compute_pattern_score(sentence, rules["patterns"])

        # Weighted score
        total = (primary_score * 3) + (secondary_score * 1) + (pattern_score * 2)

        # Normalize to 0-1
        max_possible = (len(rules["primary_keywords"]) * 3 +
                        len(rules["secondary_keywords"]) * 1 +
                        len(rules["patterns"]) * 2)

        if max_possible > 0:
            confidence = min(total / max_possible * 3, 1.0)  # scale up to be generous
        else:
            confidence = 0.0

        if primary_score >= rules["min_keyword_score"] and confidence > best_score:
            best_score = confidence
            best_type = clause_type

    return best_type, best_score


def _assess_risk(clause_type: str, text: str) -> Tuple[str, List[str]]:
    """
    Assess risk level for a detected clause.
    Returns (risk_level, risk_factors).
    """
    if clause_type not in RISK_RULES:
        return "medium", ["Unknown clause type, defaulting to medium risk."]

    rules = RISK_RULES[clause_type]
    risk_factors = []

    # Check high risk
    for pattern in rules["high"]["patterns"]:
        if re.search(pattern, text, re.IGNORECASE):
            risk_factors.append(f"High-risk pattern: {rules['high']['explanation']}")
            break
    for kw in rules["high"]["keywords"]:
        if kw.lower() in text.lower():
            if not risk_factors:
                risk_factors.append(f"High-risk indicator: '{kw}' found.")
            break

    if risk_factors:
        return "high", risk_factors

    # Check medium risk
    for pattern in rules["medium"]["patterns"]:
        if re.search(pattern, text, re.IGNORECASE):
            risk_factors.append(f"Medium-risk pattern: {rules['medium']['explanation']}")
            break
    for kw in rules["medium"]["keywords"]:
        if kw.lower() in text.lower():
            if not risk_factors:
                risk_factors.append(f"Medium-risk indicator: '{kw}' found.")
            break

    if risk_factors:
        return "medium", risk_factors

    # Check low risk
    for pattern in rules["low"]["patterns"]:
        if re.search(pattern, text, re.IGNORECASE):
            risk_factors.append(f"Low-risk pattern: {rules['low']['explanation']}")
            break

    if not risk_factors:
        risk_factors.append("No specific risk indicators found; assuming low risk.")

    return "low", risk_factors


def _split_into_segments(text: str) -> List[str]:
    """
    Split contract text into meaningful segments (paragraphs/clauses).
    Filters out noise like addresses, signatures, dates.
    """
    # Split on paragraph-like separators
    raw_segments = re.split(r'\n{2,}|\r\n{2,}', text)

    # Further split very long paragraphs on sentence boundaries with clause indicators
    segments = []
    for seg in raw_segments:
        seg = seg.strip()
        if not seg:
            continue

        # Filter noise: skip very short segments
        if len(seg.split()) < 5:
            continue

        # Filter noise: addresses (e.g., "123 Main St, City, State 12345")
        if re.match(r'^\d+\s+\w+\s+(St|Ave|Blvd|Rd|Dr|Lane|Court|Way)', seg, re.IGNORECASE):
            continue

        # Filter noise: signatures/names only
        if re.match(r'^(Signed|Signature|Name|Date|By):\s*[\w\s]*$', seg, re.IGNORECASE):
            continue

        # Filter noise: pure header/title lines (short, no clause keywords)
        word_count = len(seg.split())
        if word_count < 10:
            has_legal_keyword = any(
                kw in seg.lower()
                for kw_list in [rules["primary_keywords"] for rules in CLAUSE_PATTERNS.values()]
                for kw in kw_list
            )
            if not has_legal_keyword:
                continue

        segments.append(seg)

    return segments


def extract_clauses(text: str) -> List[DetectedClause]:
    """
    Main extraction function.
    Returns a list of detected clauses from contract text.
    """
    segments = _split_into_segments(text)
    detected_clauses = []
    seen_types = set()  # avoid exact duplicates

    for segment in segments:
        clause_type, confidence = _detect_clause_type(segment)

        if clause_type is None or confidence < 0.05:
            continue

        risk_level, risk_factors = _assess_risk(clause_type, segment)

        # Deduplicate: if we've seen a very similar clause of same type, skip
        sig = f"{clause_type}:{segment[:80]}"
        if sig in seen_types:
            continue
        seen_types.add(sig)

        detected_clauses.append(DetectedClause(
            clause_type=clause_type,
            original_text=segment,
            confidence_score=round(confidence, 4),
            risk_level=risk_level,
            risk_factors=risk_factors,
            detection_method="rule_based",
        ))

    return detected_clauses
