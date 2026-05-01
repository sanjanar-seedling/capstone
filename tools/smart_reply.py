import os
from typing import Dict

from utils.gemini_client import generate_text

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


PROMPT_TEMPLATE = """
You are a startup founder replying to an email.
Inputs provided: email body, category, and sentiment.

Tone rules (apply exactly):
- Investor: confident and strategic
- Customer Issue: empathetic and solution-focused
- Sales: persuasive but not pushy
- Partnership/Internal/Other: professional and direct

Requirements (must follow):
- Match the sender's tone.
- Be clear and action-oriented.
- Move the conversation forward with one concrete next step.
- Keep under 120 words.
- No fluff. No generic filler.
- Do not add signature lines.

Return only the reply text (no JSON, no commentary).

Now produce an appropriate reply for the following inputs.
Category: {category}
Sentiment: {sentiment}
Email:
{email}
"""


def _call_gemini(prompt: str, model: str = DEFAULT_MODEL) -> str:
    response_text = generate_text(prompt, model=model, max_output_tokens=256)
    return response_text or ""


def _template_reply(email: str, category: str, sentiment: str) -> str:
    c = category.lower()
    s = (sentiment or "").lower()

    # Investor: formal + confident
    if "investor" in c:
        return (
            "Thanks for the update. We're aligned on momentum and can move quickly. "
            "Please send your latest terms and two call slots this week; we'll confirm structure and close next steps on that call."
        )

    # Customer complaint: empathetic + solution-oriented
    if "customer" in c or "issue" in c or "support" in c:
        if "negative" in s:
            return (
                "I'm sorry you're dealing with this. We've escalated it to engineering now. "
                "Please share your account ID and a screenshot so we can isolate root cause and send you a concrete ETA today."
            )
        else:
            return (
                "Thanks for flagging this. We'll investigate immediately and send a resolution timeline today. "
                "Please share any repro steps so we can fix it faster."
            )

    # Sales: persuasive
    if "sales" in c or "opportunity" in c:
        return (
            "Thanks for the interest. Based on your goals, we can likely deliver value quickly. "
            "If you're open, let's book a 20-minute demo this week and map your use case to pricing and rollout plan."
        )

    # Partnership: strategic and direct
    if "partnership" in c or "partner" in c:
        return (
            "Appreciate the partnership interest. There's clear strategic overlap worth exploring. "
            "Please share your proposed scope and outcomes, and we'll set up a working session to define a pilot."
        )

    # Internal: casual
    if "internal" in c or "team" in c:
        return (
            "Thanks for the update. Let's align on owner, deadline, and success metric in the next sync so execution stays tight."
        )

    # Fallback
    return "Thanks for the note. Please share any constraints or deadline, and I'll respond with a concrete plan and next step today."


def generate_reply(email: str, category: str, sentiment: str, use_model: bool = True) -> str:
    """Generate a short professional reply given the email, category, and sentiment.

    Attempts to use Google Gemini for richer, contextual replies. Falls back to concise templates when the model or API isn't available.
    """
    email = (email or "").strip()
    category = (category or "").strip()
    sentiment = (sentiment or "").strip()

    if use_model and HAS_GEMINI:
        try:
            prompt = PROMPT_TEMPLATE.format(category=category, sentiment=sentiment, email=email)
            resp = _call_gemini(prompt)
            # sanitize: keep it short
            resp = "\n".join([line.strip() for line in resp.splitlines() if line.strip()])
            words = resp.split()
            if len(words) > 120:
                resp = " ".join(words[:120]).rstrip(" ,;:") + "."
            return resp
        except Exception:
            # fallback to templates
            pass

    return _template_reply(email, category, sentiment)


if __name__ == "__main__":
    sample = (
        "Hi, we've completed due diligence and are ready to move forward pending final cap table updates."
    )
    print(generate_reply(sample, category="Investor Communication", sentiment="Positive", use_model=False))
