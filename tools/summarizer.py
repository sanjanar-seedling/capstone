import os
import json
import re
from typing import Dict, List

from utils.gemini_client import generate_text

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

PROMPT = """
You are summarizing emails for a busy startup founder.
Task: Given an email body, produce only decision-critical output.

Requirements:
- Be extremely concise and actionable.
- Ignore fluff.
- Focus on money, growth, customer trust, and investor outcomes.

Output ONLY a single JSON object with these keys in this exact order:
{
    "summary": "one short, high-signal summary",
  "key_points": ["point1", "point2"],
    "action_items": ["action1", "action2"],
    "business_impact": "1 sentence on revenue/growth/risk impact"
}

Example:
Email: "Customer reports outage in EU region since 10:00 UTC. They can't access the dashboard. Engineering investigating. Please prioritize a patch; we'll notify affected customers."
JSON: {"summary": "EU outage is blocking customer operations; response must be same-day.", "key_points": ["Dashboard inaccessible since 10:00 UTC","Issue blocks customer workflows"], "action_items": ["Assign owner and ship fix today","Send ETA and update to affected customers"], "business_impact": "Delays increase churn risk and can trigger revenue loss from affected accounts."}

Now analyze the provided email and return the JSON only.
"""


def _call_gemini(prompt: str, model: str = DEFAULT_MODEL) -> str:
    response_text = generate_text(prompt, model=model, max_output_tokens=400)
    if response_text is None:
        raise RuntimeError("groq not available")
    return response_text


def _split_sentences(text: str) -> List[str]:
    # simple sentence splitter
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [s.strip() for s in sentences if s.strip()]
    return sentences


def _heuristic_summarize(email: str) -> Dict:
    text = re.sub(r"\s+", " ", email).strip()
    sentences = _split_sentences(text)

    # keywords for points and actions
    action_kw = ["please", "please", "action", "assign", "follow up", "follow-up", "schedule", "call", "meet", "send", "review", "approve", "deploy", "patch", "escalate", "notify"]
    decision_kw = ["decide", "decision", "agree", "agreement", "approve", "proposal", "offer", "terms", "funding", "invest"]
    timeline_kw = ["by", "before", "by end", "tomorrow", "today", "this week", "next week", "in 2 weeks", "in two weeks"]

    key_points = []
    action_items = []

    for s in sentences:
        sl = s.lower()
        if any(k in sl for k in decision_kw + timeline_kw) and s not in key_points:
            key_points.append(s)
        if any(k in sl for k in action_kw) and s not in action_items:
            # normalize into short action phrase (strip lead words)
            a = re.sub(r"^(please[:,]?\s*)", "", s, flags=re.I)
            action_items.append(a)

    # fallback: if no key points, take top 2 sentences that mention business nouns
    if not key_points and sentences:
        # prefer sentences with words like "customer", "investor", "sales", "outage", "error"
        prefer_kw = ["customer", "investor", "sales", "outage", "error", "fund", "hire", "interview", "pricing"]
        for s in sentences:
            if any(k in s.lower() for k in prefer_kw) and s not in key_points:
                key_points.append(s)
        if not key_points:
            key_points = sentences[:2]

    # ensure concise action items: convert to short imperative where possible
    action_items_short = []
    for a in action_items:
        # remove trailing clauses after semicolons
        short = a.split(';')[0]
        short = re.sub(r"^\s*to\s+", "", short, flags=re.I)
        action_items_short.append(short)

    # build a 2-line summary: pick up to 2 sentences prioritized by presence of keywords
    summary_sentences = []
    for s in sentences:
        if any(k in s.lower() for k in decision_kw + action_kw + timeline_kw):
            summary_sentences.append(s)
        if len(summary_sentences) >= 2:
            break
    if not summary_sentences:
        summary_sentences = sentences[:2]

    summary = " ".join(summary_sentences)[:220]

    # trim lists
    key_points = key_points[:5]
    action_items_short = action_items_short[:5]

    lower_text = text.lower()
    if any(k in lower_text for k in ["outage", "cannot", "can't", "error", "blocking", "issue", "refund", "cancel"]):
        business_impact = "Customer disruption creates churn and reputation risk if unresolved today."
    elif any(k in lower_text for k in ["invest", "funding", "term sheet", "due diligence", "round"]):
        business_impact = "Slow response can weaken fundraising momentum and financing outcomes."
    elif any(k in lower_text for k in ["pricing", "demo", "quote", "buy", "purchase", "interested"]):
        business_impact = "Fast follow-up improves conversion odds and protects near-term revenue."
    elif any(k in lower_text for k in ["hiring", "candidate", "interview", "offer"]):
        business_impact = "Hiring delays can slow execution across product and go-to-market plans."
    else:
        business_impact = "A clear owner and timeline prevents execution drift and missed opportunities."

    return {
        "summary": summary,
        "key_points": key_points,
        "action_items": action_items_short,
        "business_impact": business_impact,
    }


def summarize_email(email_body: str, use_model: bool = True) -> Dict:
    email_body = (email_body or "").strip()
    if use_model and HAS_GEMINI:
        try:
            prompt = PROMPT + "\n\nEMAIL:\n" + email_body + "\n\nReturn JSON only."
            raw = _call_gemini(prompt)
            parsed = json.loads(raw)
            # basic validation/normalization
            summary = parsed.get("summary", "")
            key_points = parsed.get("key_points", [])
            action_items = parsed.get("action_items", [])
            business_impact = parsed.get("business_impact", "")
            if not business_impact:
                # ensure impact is always present for downstream consumers
                fallback = _heuristic_summarize(email_body)
                business_impact = fallback.get("business_impact", "")
            return {
                "summary": summary,
                "key_points": key_points,
                "action_items": action_items,
                "business_impact": business_impact,
            }
        except Exception:
            pass

    return _heuristic_summarize(email_body)


if __name__ == "__main__":
    sample = """
    Hi team,
    Customer X reports they cannot access the dashboard in EU since 10:00 UTC. Engineering is investigating; a fix is expected today. Please prioritize a patch and notify affected customers. Also prepare a postmortem for next week's retro.
    """
    print(json.dumps(summarize_email(sample, use_model=False), indent=2))
