import os
import json
from typing import Dict

from utils.gemini_client import generate_text


DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


PROMPT_TEMPLATE = """
You are an expert assistant that classifies noisy, real-world email text for a startup called Founders Intelligence Agent.
Task: classify the email into one of these categories exactly (choose one):
- Investor
- Customer Issue
- Sales
- Partnership
- Internal
- Spam

Also extract an urgency level (High, Medium, Low) and the overall sentiment (Positive, Neutral, Negative).
Also extract sender intent (what the sender wants in one concise sentence).
Return a confidence score between 0.0 and 1.0.

Important:
- Detect hidden urgency, including deadlines, revenue risk, investor timelines, payment or outage consequences, and customer complaints.
- Detect business intent, not just keywords.

Be robust to noisy text, forwarded content, signatures, and truncated messages. When unsure choose the best-fit category and set confidence accordingly.

Respond ONLY with a single JSON object (no extra text) with these keys in this exact order:
{{
  "category": "",
  "urgency": "",
  "sentiment": "",
    "intent": "",
  "confidence": ""
}}

Example 1:
Email: "Following up on our last meeting — we're ready to invest $500k if terms look reasonable. Can we schedule a call?"
JSON: {{"category": "Investor", "urgency": "High", "sentiment": "Positive", "intent": "Finalize investment terms and schedule next discussion", "confidence": "0.92"}}

Example 2:
Email: "My account is broken: I can't login and I keep seeing errors. Please help ASAP — this is blocking my work."
JSON: {{"category": "Customer Issue", "urgency": "High", "sentiment": "Negative", "intent": "Get immediate support to restore account access", "confidence": "0.95"}}

Example 3:
Email: "FYI: We'll have the sprint retro next Tuesday. No action required."
JSON: {{"category": "Internal", "urgency": "Low", "sentiment": "Neutral", "intent": "Share internal update with no immediate action", "confidence": "0.7"}}

Now classify the following email. Output only JSON.
Email:
{email_text}
"""


def _call_gemini(prompt: str, model: str = DEFAULT_MODEL) -> str:
    response_text = generate_text(prompt, model=model, max_output_tokens=512)
    if response_text is None:
        raise RuntimeError("groq not available")
    return response_text


def _heuristic_classify(email: str) -> Dict:
    text = email.lower()
    # category keywords
    kws = {
        "Investor": ["invest", "seed", "series a", "due diligence", "term sheet", "funding", "capital", "wire"],
        "Customer Issue": ["error", "can't", "cannot", "unable to", "bug", "support", "help", "ticket", "issue"],
        "Sales": ["demo", "pricing", "quote", "interested", "purchase", "buy", "rfp", "proposal"],
        "Partnership": ["partner", "partnership", "integrate", "integration", "reseller", "co-market", "collaboration"],
        "Internal": ["sprint", "retro", "sync", "standup", "fyi", "note", "update", "roadmap"],
        "Spam": ["unsubscribe", "newsletter", "buy now", "free", "win", "congratulations"]
    }

    scores = {k: 0 for k in kws}
    for cat, words in kws.items():
        for w in words:
            if w in text:
                scores[cat] += 1

    # choose highest
    best_cat = max(scores, key=lambda k: scores[k])
    best_score = scores[best_cat]

    # urgency
    # urgency with hidden urgency detection
    has_calendar_signal = any(x in text for x in ["meeting", "demo", "deadline", "schedule a call", "schedule a meeting", "book a call"])
    has_deadline = any(x in text for x in ["by friday", "by monday", "deadline", "this week", "before", "by "])
    has_money_risk = any(x in text for x in ["reallocate funds", "wire", "term sheet", "$", "investment", "funding", "lost deal", "miss this window"])

    if any(x in text for x in ["asap", "urgent", "immediately", "right away", "today", "now", "blocking", "outage", "churn", "cancel"]):
        urgency = "High"
    elif has_deadline and has_money_risk:
        urgency = "High"
    elif has_calendar_signal:
        urgency = "Medium"
    elif any(x in text for x in ["soon", "this week", "by friday", "next week", "follow up", "review"]):
        urgency = "Medium"
    else:
        urgency = "Low"

    # sentiment simple polarity
    pos = ["thank", "thanks", "great", "love", "happy", "congratulations", "congrats", "excited"]
    neg = ["not", "can't", "cannot", "error", "fail", "problem", "angry", "disappointed", "issue"]
    pos_count = sum(1 for p in pos if p in text)
    neg_count = sum(1 for n in neg if n in text)
    if pos_count > neg_count:
        sentiment = "Positive"
    elif neg_count > pos_count:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    # infer sender intent
    if best_cat == "Investor":
        intent = "Advance fundraising discussion and align on investment terms"
    elif best_cat == "Customer Issue":
        intent = "Get issue resolved quickly to restore normal operations"
    elif best_cat == "Sales":
        intent = "Evaluate offering and move forward with a commercial conversation"
    elif best_cat == "Partnership":
        intent = "Explore strategic collaboration and mutual growth"
    elif best_cat == "Internal":
        intent = "Share an internal update or request execution alignment"
    else:
        intent = "Broadcast a low-priority or promotional message"

    # estimate confidence
    if best_score >= 2:
        confidence = 0.78 + min(0.2, 0.1 * (best_score - 2))
    elif best_score == 1:
        confidence = 0.55
    else:
        confidence = 0.35

    # treat low-priority detections
    if best_cat == "Spam":
        confidence = max(confidence, 0.5)

    return {
        "category": best_cat,
        "urgency": urgency,
        "sentiment": sentiment,
        "intent": intent,
        "confidence": f"{confidence:.2f}"
    }


def classify_email(email_text: str, use_model: bool = True) -> Dict:
    """Classify an email into the requested structure.

    Attempts to use Groq (via the groq Python SDK). If unavailable or the model call
    fails, falls back to a lightweight heuristic classifier.
    """
    email_text = email_text.strip()
    prompt = PROMPT_TEMPLATE.format(email_text=email_text)
    if use_model and HAS_GEMINI:
        try:
            raw = _call_gemini(prompt)
            # the model is instructed to return JSON only
            parsed = json.loads(raw)
            # normalize keys and minimal validation
            out = {
                "category": parsed.get("category", "Spam"),
                "urgency": parsed.get("urgency", "Low"),
                "sentiment": parsed.get("sentiment", "Neutral"),
                "intent": parsed.get("intent", "No clear intent detected"),
                "confidence": str(parsed.get("confidence", parsed.get("confidence", "0.0")))
            }
            return out
        except Exception:
            # on any model failure, continue to heuristic
            pass

    return _heuristic_classify(email_text)


if __name__ == "__main__":
    # quick manual test
    sample = """
    Hi team,
    We're seeing an outage in the API and multiple customers report failures. This is blocking sales.
    Please escalate and patch ASAP.
    Thanks,
    Alice
    """
    print(json.dumps(classify_email(sample), indent=2))
