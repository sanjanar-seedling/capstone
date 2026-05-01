import os
import json
from typing import Dict, List

from utils.gemini_client import generate_text


DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Keywords for detection
URGENCY_KEYWORDS = ["urgent", "asap", "immediately", "right away", "deadline", "now"]
COMPLAINT_KEYWORDS = ["outage", "down", "blocking", "can't", "cannot", "error", "fail", "complaint", "issue", "problem"]
INVESTOR_KEYWORDS = ["funding", "invest", "term sheet", "closing", "lead investor", "due diligence", "wire", "funds"]


PROMPT = """
You are an expert assistant that computes a Business Impact Score (1-10) for an email to help founders prioritize.
Inputs (explicit):
- email_content: the raw email text
- category: one of [Investor Communication, Customer Issue, Sales Opportunity, Hiring / Talent, Internal Team, Spam / Low Priority]
- urgency: one of [High, Medium, Low]
- sentiment: one of [Positive, Neutral, Negative]

Rules (apply when relevant):
- If category is Investor Communication and there is any sign of delay or non-High urgency, mark as Critical (impact 9-10).
- Negative Customer Issue -> High (impact 7-9).
- Sales Opportunity -> High (impact 7-9), raise if positive and urgent.
- Internal Team -> Medium or Low depending on urgency.

Produce ONLY a single JSON object (no extra text) with these keys exactly in this order:
{
  "impact_score": <int 1-10>,
  "priority": "Critical | High | Medium | Low",
  "reason": "short explanation (1-2 sentences)"
}

When uncertain, favor conservative (higher) priority for investor/customer signals. Use the rules above and combine with reasoning from the email content.

Example:
email_content: "We're ready to invest but need final terms in two weeks — please get back to us."
category: "Investor Communication"
urgency: "Medium"
sentiment: "Positive"
JSON: {"impact_score": 10, "priority": "Critical", "reason": "Investor indicates funding timeline; requires founder attention to avoid losing deal."}

Now compute the JSON for the provided inputs.
"""


def _call_gemini(prompt: str, model: str = DEFAULT_MODEL) -> str:
    response_text = generate_text(prompt, model=model, max_output_tokens=256)
    if response_text is None:
        raise RuntimeError("groq not available")
    return response_text


def _heuristic_score(email_content: str, category: str, urgency: str, sentiment: str) -> Dict:
    """Compute impact score with explainable reasons.
    
    Returns dict with keys: score (0-100), priority ('low'|'medium'|'high'), reasons (list of strings).
    """
    # base by category
    base = {
        "Investor Communication": 80,
        "Investor": 80,
        "Customer Issue": 70,
        "Sales Opportunity": 70,
        "Sales": 70,
        "Partnership": 65,
        "Hiring / Talent": 50,
        "Internal Team": 40,
        "Internal": 40,
        "Spam / Low Priority": 20,
        "Spam": 20,
    }

    cat = category if category in base else "Spam"
    score = base.get(cat, 30)
    reasons: List[str] = []

    # Category-based reasons
    if cat in ("Investor Communication", "Investor"):
        reasons.append("Email classified as investor communication")
    elif cat == "Customer Issue":
        reasons.append("Email classified as customer issue")
    elif cat in ("Sales Opportunity", "Sales"):
        reasons.append("Email classified as sales opportunity")
    elif cat == "Partnership":
        reasons.append("Email classified as partnership opportunity")

    # urgency adjustments
    if urgency == "High":
        score += 15
        reasons.append("High urgency flagged")
    elif urgency == "Medium":
        score += 5
        reasons.append("Medium urgency flagged")

    # sentiment adjustments
    if sentiment == "Negative":
        # negative customer issues are more impactful
        if cat == "Customer Issue":
            score += 15
            reasons.append("Negative sentiment on customer complaint increases urgency")
    elif sentiment == "Positive":
        if cat in ("Sales Opportunity", "Sales"):
            score += 10
            reasons.append("Positive sentiment on sales opportunity is favorable")

    # textual heuristics
    text = (email_content or "").lower()
    
    # Check for investor keywords
    if any(kw in text for kw in INVESTOR_KEYWORDS):
        score = max(score, 85)
        reasons.append("Investor-related keywords detected (funding, investment, term sheet, etc.)")
    
    # Check for complaint keywords
    if any(kw in text for kw in COMPLAINT_KEYWORDS):
        score = max(score, 75)
        reasons.append("Complaint indicators detected (outage, blocking, error, etc.)")
    
    # Check for urgency keywords
    if any(kw in text for kw in URGENCY_KEYWORDS):
        score += 10
        reasons.append("Contains urgent language (ASAP, immediately, deadline, etc.)")

    # special rule: Investor + non-High urgency -> very high score
    if cat in ("Investor Communication", "Investor") and urgency != "High":
        score = max(score, 95)
        if "Investor + delay signals critical timing" not in reasons:
            reasons.append("Investor communication with delayed response risk")

    # clamp 0-100
    score = int(max(0, min(100, score)))

    # map score to priority
    if score >= 80:
        priority = "high"
    elif score >= 50:
        priority = "medium"
    else:
        priority = "low"

    # Add priority reason if not already present
    if not any("priority" in r.lower() for r in reasons):
        if priority == "high":
            reasons.append(f"Overall score ({score}) indicates high priority")
        elif priority == "medium":
            reasons.append(f"Overall score ({score}) indicates medium priority")
        else:
            reasons.append(f"Overall score ({score}) indicates low priority")

    return {"score": score, "priority": priority, "reasons": reasons}


def score_email(email_content: str, category: str, urgency: str, sentiment: str, use_model: bool = True) -> Dict:
    """Return impact scoring JSON with explainable reasons.
    
    Returns:
        {
            "score": int (0-100),
            "priority": "low" | "medium" | "high",
            "reasons": list[str]
        }
    
    Attempts AI reasoning first, falls back to heuristics.
    Inputs should be sanitized strings for category/urgency/sentiment using expected labels.
    """
    # Normalize inputs
    category = (category or "").strip()
    urgency = (urgency or "").strip().title()
    sentiment = (sentiment or "").strip().title()

    if use_model and HAS_GEMINI:
        try:
            # build a prompt with embedded inputs
            prompt = PROMPT + "\n\nJSON output:\n"
            prompt += f"\nINPUT_EMAIL: {email_content}\nINPUT_CATEGORY: {category}\nINPUT_URGENCY: {urgency}\nINPUT_SENTIMENT: {sentiment}\n\nRespond with the JSON only."
            raw = _call_gemini(prompt)
            parsed = json.loads(raw)
            
            # normalize to new format
            # convert 1-10 scale to 0-100 if needed
            impact = parsed.get("impact_score") or parsed.get("score")
            if isinstance(impact, int):
                if impact <= 10:
                    # convert 1-10 to 0-100
                    score_value = int((impact - 1) * 10) if impact >= 1 else 0
                else:
                    score_value = int(impact)
            else:
                score_value = 50
            
            score_value = max(0, min(100, score_value))
            
            # map priority names to lowercase
            raw_priority = (parsed.get("priority") or "Medium").lower()
            if raw_priority.startswith("critic"):
                priority = "high"
            elif raw_priority in ("high", "medium", "low"):
                priority = raw_priority
            else:
                priority = "medium"
            
            # ensure reasons is a list
            reasons = []
            if "reason" in parsed:
                reasons = [parsed["reason"]] if isinstance(parsed["reason"], str) else list(parsed.get("reason", []))
            elif "reasons" in parsed:
                reasons = list(parsed.get("reasons", []))
            
            if not reasons:
                reasons = ["AI-generated score based on email content analysis"]
            
            return {"score": score_value, "priority": priority, "reasons": reasons}
        except Exception:
            pass

    return _heuristic_score(email_content, category, urgency, sentiment)


if __name__ == "__main__":
    # Example 1: Investor communication
    sample_email = "Hi, we've completed due diligence and expect to wire funds in 2 weeks — please confirm cap table updates."
    out = score_email(sample_email, category="Investor Communication", urgency="Medium", sentiment="Positive", use_model=False)
    print("Example 1: Investor Communication")
    print(json.dumps(out, indent=2))
    
    # Example 2: Customer complaint
    sample_email2 = "We're unable to access the dashboard since 10:00 UTC; this blocks our operations."
    out2 = score_email(sample_email2, category="Customer Issue", urgency="High", sentiment="Negative", use_model=False)
    print("\nExample 2: Customer Complaint")
    print(json.dumps(out2, indent=2))
    
    # Example 3: Sales opportunity
    sample_email3 = "Interested in your product. Can we schedule a demo?"
    out3 = score_email(sample_email3, category="Sales Opportunity", urgency="Medium", sentiment="Positive", use_model=False)
    print("\nExample 3: Sales Opportunity")
    print(json.dumps(out3, indent=2))
