"""
LLM service for AI-powered clause explanations and improvement suggestions.
Supports OpenAI, Anthropic, and mock (rule-based fallback) providers.
"""
import logging
from typing import Tuple, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


MOCK_EXPLANATIONS = {
    "indemnity": {
        "high": (
            "This indemnification clause creates significant financial exposure. "
            "It requires you to cover unlimited third-party claims arising from broad, "
            "ill-defined scenarios. The lack of a liability cap means your exposure is unbounded.",
            "Consider limiting indemnification scope: 'Each party shall indemnify the other "
            "only for direct damages arising from its own gross negligence or willful misconduct, "
            "capped at the total fees paid in the preceding 12 months.'"
        ),
        "medium": (
            "This indemnification clause ties liability to negligence, which is standard "
            "but still creates meaningful exposure. The scope should be clearly defined.",
            "Add a mutual indemnification structure with a clear cap: 'Indemnification obligations "
            "shall be limited to direct, proven damages not exceeding the contract value, and shall "
            "only apply where the indemnifying party's negligence is the proximate cause.'"
        ),
        "low": (
            "This indemnification clause appears reasonable and well-scoped. "
            "It limits exposure to specific IP infringement scenarios with a defined cap.",
            "This clause is generally acceptable. Consider adding: 'The indemnified party shall "
            "promptly notify the indemnifying party of any claim and cooperate in its defense.'"
        ),
    },
    "sla": {
        "high": (
            "This SLA clause creates an unusually high uptime commitment. The 'sole and exclusive "
            "remedy' language severely limits your recourse if the SLA is breached, leaving you "
            "with only minor credits despite significant business disruption.",
            "Replace 'sole and exclusive remedy' with proportional remedies: 'In the event of SLA "
            "breach, Customer shall receive service credits of 10% of monthly fees per percentage "
            "point below the SLA target, up to 30% of monthly fees, without prejudice to other remedies.'"
        ),
        "medium": (
            "The SLA terms appear standard but credit caps may be insufficient to compensate "
            "for actual downtime losses. The measurement methodology should be clearly defined.",
            "Clarify measurement: 'Uptime shall be measured monthly, excluding scheduled maintenance "
            "windows communicated 48 hours in advance. Credits shall be calculated against the "
            "monthly recurring charge for the affected service.'"
        ),
        "low": (
            "This SLA clause provides solid uptime guarantees with meaningful service credits. "
            "The structure is fair and provides adequate recourse for service failures.",
            "This SLA is well-structured. Consider adding escalation provisions: 'If three or "
            "more SLA breaches occur in any rolling 90-day period, Customer may terminate this "
            "agreement with 30 days written notice without penalty.'"
        ),
    },
    "termination": {
        "high": (
            "This termination clause is highly one-sided, allowing immediate termination without "
            "notice or cure period. This creates severe business continuity risk and provides "
            "no opportunity to remedy any alleged breach.",
            "Add a balanced cure period: 'Either party may terminate this Agreement for material "
            "breach upon 30 days written notice, provided the breaching party fails to cure "
            "such breach within the notice period. Termination for convenience requires 90 days "
            "written notice to the other party.'"
        ),
        "medium": (
            "The 30-day termination notice is industry standard but may be insufficient for "
            "complex vendor transitions. The trigger conditions should be more precisely defined.",
            "Extend the notice period and add specificity: 'Termination for cause requires "
            "written notice identifying the specific breach and a 30-day cure period. "
            "Termination for convenience requires 60 days notice with payment of all "
            "fees accrued through the termination date.'"
        ),
        "low": (
            "This termination clause is balanced and provides adequate protection for both parties "
            "with reasonable notice periods and cure opportunities.",
            "Consider adding wind-down provisions: 'Upon termination, Vendor shall provide up to "
            "60 days of transition assistance at standard rates to facilitate Customer's "
            "migration to an alternative provider.'"
        ),
    },
    "liability": {
        "high": (
            "Unlimited liability exposure is extremely dangerous. This clause leaves your "
            "organization exposed to catastrophic financial claims with no ceiling.",
            "Insert a mutual liability cap: 'In no event shall either party's aggregate "
            "liability under this Agreement exceed the greater of (a) the total fees paid "
            "or payable in the 12 months preceding the claim, or (b) $500,000. "
            "Neither party shall be liable for indirect, incidental, special, or "
            "consequential damages, regardless of cause.'"
        ),
        "medium": (
            "While liability is capped, the exclusion of consequential damages may prevent "
            "recovery of significant losses such as lost profits or business interruption.",
            "Negotiate exceptions to the consequential damages exclusion: 'The foregoing "
            "exclusion of consequential damages shall not apply to (i) breaches of "
            "confidentiality, (ii) intellectual property infringement, or "
            "(iii) a party's fraud or willful misconduct.'"
        ),
        "low": (
            "The liability cap tied to fees paid is a reasonable and balanced approach "
            "that protects both parties proportionally to the contract value.",
            "This liability structure is sound. Ensure it is mutual: 'The liability limitations "
            "set forth in this section shall apply equally to both parties and shall survive "
            "the expiration or termination of this Agreement.'"
        ),
    },
    "confidentiality": {
        "high": (
            "Perpetual confidentiality with no return obligation creates an open-ended burden. "
            "Information that may become public or obsolete remains forever restricted.",
            "Add a defined term and return obligation: 'Confidentiality obligations shall "
            "survive termination for a period of 5 years, except for trade secrets which "
            "shall remain confidential until no longer qualifying as such. Upon termination, "
            "all Confidential Information shall be returned or certified as destroyed within "
            "30 days upon written request.'"
        ),
        "medium": (
            "The 3-5 year confidentiality period is standard but lacks a clear definition "
            "of what constitutes Confidential Information, creating ambiguity.",
            "Add explicit carve-outs: 'Confidential Information does not include information "
            "that: (i) is or becomes publicly available through no fault of the receiving party; "
            "(ii) was known prior to disclosure; (iii) is independently developed; or "
            "(iv) is required to be disclosed by law or court order, provided prompt notice "
            "is given to the disclosing party.'"
        ),
        "low": (
            "The confidentiality clause is well-structured with a defined period, "
            "return obligations, and appropriate carve-outs.",
            "Consider adding a data security provision: 'Receiving Party shall implement "
            "and maintain technical and organizational security measures that are at least "
            "equivalent to those used to protect its own confidential information of "
            "similar sensitivity, but no less than reasonable industry-standard measures.'"
        ),
    },
    "renewal": {
        "high": (
            "Automatic renewal with price escalation and no opt-out mechanism creates "
            "a financial trap. Customers may be locked into unfavorable terms indefinitely.",
            "Replace with opt-in renewal: 'This Agreement shall expire at the end of the "
            "Initial Term unless renewed by mutual written agreement at least 30 days prior "
            "to expiration. Any renewal shall be at the then-current list prices, which "
            "shall not increase by more than 5% annually without prior written consent.'"
        ),
        "medium": (
            "Auto-renewal with only 30 days notice is a common but problematic provision. "
            "The short window increases the risk of unintentional renewals.",
            "Extend the opt-out window: 'This Agreement will automatically renew for "
            "successive one-year terms unless either party provides written notice of "
            "non-renewal at least 90 days before the end of the then-current term. "
            "Fees for renewal terms shall not exceed the prior term fees by more than 3%.'"
        ),
        "low": (
            "The renewal terms requiring mutual agreement provide good protection "
            "against unwanted automatic renewals.",
            "This renewal clause is sound. Add a pricing protection provision: "
            "'In the event of renewal, Vendor shall provide Customer with proposed "
            "renewal pricing no later than 120 days before expiration, and Customer "
            "shall have 30 days to accept or negotiate such pricing.'"
        ),
    },
    "payment_terms": {
        "high": (
            "Net 7 or immediate payment terms create serious cash flow pressures and "
            "may indicate an unfavorable vendor relationship. Non-refundable provisions "
            "remove important consumer protections.",
            "Negotiate standard terms: 'Customer shall pay undisputed invoices within "
            "30 days of receipt. Disputed amounts shall be notified in writing within "
            "15 days of invoice receipt. Late payments shall accrue interest at 1.5% "
            "per month on undisputed overdue amounts only. All prepaid fees shall be "
            "refundable on a pro-rated basis upon early termination.'"
        ),
        "medium": (
            "Net 30 with standard late fees is industry-typical, but the late fee "
            "structure may be excessive and dispute resolution process unclear.",
            "Add a dispute process: 'If Customer disputes any invoice in good faith, "
            "Customer shall pay the undisputed portion and provide written notice of "
            "the dispute within 15 days. Late fees shall not accrue on disputed amounts "
            "pending resolution. Disputes shall be resolved within 30 days of notice.'"
        ),
        "low": (
            "Net 60/90 payment terms with a grace period are favorable and provide "
            "healthy cash flow management for the paying party.",
            "Preserve these favorable terms and add clarity: 'Payment shall be due "
            "within the specified net days of the invoice date. Customer shall maintain "
            "a valid payment method on file. In the event of payment failure, Vendor "
            "shall provide 10 days written notice before suspending services.'"
        ),
    },
}


async def generate_explanation_and_suggestion(
    clause_type: str,
    clause_text: str,
    risk_level: str,
    risk_factors: list,
) -> Tuple[str, str]:
    """
    Generate AI explanation and improvement suggestion for a clause.
    Routes to appropriate provider based on config.
    """
    provider = settings.AI_PROVIDER.lower()

    if provider == "openai" and settings.OPENAI_API_KEY:
        return await _call_openai(clause_type, clause_text, risk_level, risk_factors)
    elif provider == "anthropic" and settings.ANTHROPIC_API_KEY:
        return await _call_anthropic(clause_type, clause_text, risk_level, risk_factors)
    elif provider == "groq" and settings.GROQ_API_KEY:
        return await _call_groq(clause_type, clause_text, risk_level, risk_factors)
    else:
        return _mock_response(clause_type, risk_level)


def _mock_response(clause_type: str, risk_level: str) -> Tuple[str, str]:
    """Return rule-based explanation and suggestion."""
    print("⚠️ USING MOCK")
    type_responses = MOCK_EXPLANATIONS.get(clause_type, {})
    level_response = type_responses.get(risk_level)
    if level_response:
        return level_response
    return (
        f"This {clause_type.replace('_', ' ')} clause has been assessed as {risk_level} risk "
        "based on pattern analysis and industry standards.",
        f"Review this {clause_type.replace('_', ' ')} clause with legal counsel to ensure "
        "it aligns with your organization's risk tolerance."
    )


async def _call_openai(
    clause_type: str, clause_text: str, risk_level: str, risk_factors: list
) -> Tuple[str, str]:
    """Call OpenAI API for explanation and suggestion."""
    try:
        import openai
        client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        prompt = _build_prompt(clause_type, clause_text, risk_level, risk_factors)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a senior contract lawyer specializing in commercial agreements. Provide concise, actionable analysis."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=600,
            temperature=0.3,
        )
        return _parse_llm_response(response.choices[0].message.content)
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        return _mock_response(clause_type, risk_level)


async def _call_anthropic(
    clause_type: str, clause_text: str, risk_level: str, risk_factors: list
) -> Tuple[str, str]:
    """Call Anthropic API for explanation and suggestion."""
    try:
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

        prompt = _build_prompt(clause_type, clause_text, risk_level, risk_factors)
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=600,
            system="You are a senior contract lawyer specializing in commercial agreements. Provide concise, actionable analysis.",
            messages=[{"role": "user", "content": prompt}],
        )
        return _parse_llm_response(response.content[0].text)
    except Exception as e:
        logger.error(f"Anthropic API error: {e}")
        return _mock_response(clause_type, risk_level)

async def _call_groq(
    clause_type: str, clause_text: str, risk_level: str, risk_factors: list
) -> Tuple[str, str]:
    """Call Groq API for explanation and suggestion."""
    try:
        print("🔥 USING GROQ AI")
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1"  # 🔥 IMPORTANT
        )

        prompt = _build_prompt(clause_type, clause_text, risk_level, risk_factors)

        response = await client.chat.completions.create(
            model="llama-3.1-8b-instant",  # 🔥 Best model on Groq
            messages=[
                {
                    "role": "system",
                    "content": "You are a senior contract lawyer specializing in commercial agreements. Provide concise, actionable analysis."
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=600,
            temperature=0.3,
        )

        return _parse_llm_response(response.choices[0].message.content)

    except Exception as e:
        logger.error(f"Groq API error: {e}")
        return _mock_response(clause_type, risk_level)

def _build_prompt(clause_type: str, clause_text: str, risk_level: str, risk_factors: list) -> str:
    factors_str = "\n".join(f"- {f}" for f in risk_factors)
    return f"""Analyze this {clause_type.upper().replace('_', ' ')} clause from a commercial contract.

CLAUSE TEXT:
{clause_text[:1000]}

RISK ASSESSMENT: {risk_level.upper()} RISK
RISK FACTORS:
{factors_str}

Provide your response in EXACTLY this format:
EXPLANATION: [2-3 sentence explanation of why this clause is risky and what exposure it creates]
SUGGESTION: [A specific improved clause text or negotiation recommendation, 2-4 sentences]"""


def _parse_llm_response(text: str) -> Tuple[str, str]:
    """Parse LLM response into explanation and suggestion."""
    explanation = ""
    suggestion = ""
    lines = text.strip().split("\n")
    current = None
    for line in lines:
        if line.startswith("EXPLANATION:"):
            current = "explanation"
            explanation = line.replace("EXPLANATION:", "").strip()
        elif line.startswith("SUGGESTION:"):
            current = "suggestion"
            suggestion = line.replace("SUGGESTION:", "").strip()
        elif current == "explanation":
            explanation += " " + line.strip()
        elif current == "suggestion":
            suggestion += " " + line.strip()

    if not explanation:
        explanation = text[:300]
    if not suggestion:
        suggestion = text[300:600] if len(text) > 300 else "Review this clause with legal counsel."

    return explanation.strip(), suggestion.strip()
