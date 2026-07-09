"""
ai_analyzer.py
Core AI layer: prompt engineering + Groq LLM calls for
  1. Structured clause/field extraction
  2. Risk detection (with confidence + explanation)
  3. Executive summary generation

All three functions ask the LLM to return STRICT JSON, which we parse defensively
(handles cases where the model wraps output in markdown fences).
"""

import json
import re
from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL, GROQ_TEMPERATURE

_client = None


def get_client() -> Groq:
    global _client
    if _client is None:
        if not GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to .streamlit/secrets.toml or as an environment variable."
            )
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def _call_llm(system_prompt: str, user_prompt: str) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=GROQ_TEMPERATURE,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def _parse_json(raw: str) -> dict:
    """Strips markdown code fences if present, then parses JSON. Falls back to {} on failure."""
    cleaned = re.sub(r"^```(json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return {}


_MAX_CHARS = 18000


def extract_contract_fields(document_text: str) -> dict:
    """Identifies contract type, parties, dates, payment terms, and key clauses."""
    system_prompt = (
        "You are a meticulous legal document analyst. You extract structured facts "
        "from contracts with high precision. If a field is not present in the document, "
        "use an empty string or empty list rather than guessing. Respond with ONLY valid JSON, "
        "no markdown, no commentary."
    )
    user_prompt = f"""
Analyze the following legal document and extract these fields as JSON:

{{
  "contract_type": "string, e.g. Employment Agreement, NDA, Lease, Service Agreement",
  "parties": ["list of party names/roles involved"],
  "effective_date": "string date or empty",
  "expiry_date": "string date or empty",
  "payment_terms": "short description of payment terms, or empty",
  "renewal_clause": "short description of renewal terms, or empty",
  "confidentiality_clause": "short description, or empty",
  "termination_clause": "short description of termination conditions, or empty",
  "responsibilities": ["list of key responsibilities/obligations by party"]
}}

DOCUMENT:
\"\"\"{document_text[:_MAX_CHARS]}\"\"\"

Respond with ONLY the JSON object.
"""
    raw = _call_llm(system_prompt, user_prompt)
    return _parse_json(raw)


def detect_risks(document_text: str) -> list[dict]:
    """Identifies missing clauses, high-risk conditions, ambiguous statements, and red flags."""
    system_prompt = (
        "You are an AI legal risk analyst. You identify risks in contracts that a human "
        "reviewer would flag: missing standard clauses, high-risk conditions, ambiguous "
        "or vague language, unusual payment terms, and legal red flags. Be conservative "
        "and specific — do not invent risks that aren't supported by the text or by the "
        "absence of a clause a document of this type would normally include. Respond with "
        "ONLY valid JSON, no markdown, no commentary."
    )
    user_prompt = f"""
Review the following legal document and identify risk findings. Return JSON in this exact shape:

{{
  "findings": [
    {{
      "risk_type": "one of: Missing Clause | High-Risk Condition | Ambiguous Statement | Unusual Payment Term | Legal Red Flag",
      "description": "short title of the issue",
      "severity": "one of: Low | Medium | High | Critical",
      "confidence": 0.0 to 1.0,
      "explanation": "1-3 sentences explaining WHY this is a risk and what could go wrong"
    }}
  ]
}}

DOCUMENT:
\"\"\"{document_text[:_MAX_CHARS]}\"\"\"

Respond with ONLY the JSON object. Include at least 2 findings if the document has any
notable gaps or risk-relevant language; if the document is unusually thorough, it is fine
to return fewer.
"""
    raw = _call_llm(system_prompt, user_prompt)
    parsed = _parse_json(raw)
    return parsed.get("findings", [])


def generate_summary(document_text: str) -> dict:
    """Produces an executive summary, obligations, key dates, and recommended actions."""
    system_prompt = (
        "You are an AI assistant that writes clear, plain-English summaries of legal "
        "documents for business stakeholders who are not lawyers. Be concise and actionable. "
        "Respond with ONLY valid JSON, no markdown, no commentary."
    )
    user_prompt = f"""
Summarize the following legal document as JSON in this exact shape:

{{
  "executive_summary": "2-4 sentence plain-English summary of what this document is and does",
  "key_obligations": ["list of the main obligations each party has"],
  "important_dates": ["list of important dates and what they mean, e.g. 'Jan 1 2027 - contract expires'"],
  "recommended_actions": ["list of concrete actions the reader should consider taking"]
}}

DOCUMENT:
\"\"\"{document_text[:_MAX_CHARS]}\"\"\"

Respond with ONLY the JSON object.
"""
    raw = _call_llm(system_prompt, user_prompt)
    return _parse_json(raw)


def compute_overall_risk_score(findings: list[dict]) -> float:
    """
    Converts individual risk findings into a single 0-100 risk score.
    Weighted by severity and confidence so one low-confidence 'Low' finding
    doesn't move the needle much, but multiple high-confidence 'Critical'
    findings push the score up sharply.
    """
    if not findings:
        return 5.0

    severity_weight = {"Low": 10, "Medium": 30, "High": 60, "Critical": 90}
    weighted_scores = []
    for f in findings:
        severity = f.get("severity", "Low")
        confidence = float(f.get("confidence", 0.5))
        weighted_scores.append(severity_weight.get(severity, 10) * confidence)

    avg_score = sum(weighted_scores) / len(weighted_scores)
    volume_boost = min(len(findings) * 1.5, 15)
    final_score = min(avg_score + volume_boost, 100)
    return round(final_score, 1)


def answer_question_with_context(question: str, context_chunks: list[str]) -> str:
    """RAG-style Q&A: answers a natural-language question using only retrieved chunks."""
    system_prompt = (
        "You are a legal document assistant. Answer the user's question using ONLY the "
        "provided document excerpts. If the answer is not present in the excerpts, say so "
        "clearly instead of guessing. Keep answers concise and cite which excerpt you used "
        "by number."
    )
    context_block = "\n\n".join(f"[Excerpt {i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks))
    user_prompt = f"""
DOCUMENT EXCERPTS:
{context_block}

QUESTION: {question}

Answer using only the excerpts above.
"""
    return _call_llm(system_prompt, user_prompt)