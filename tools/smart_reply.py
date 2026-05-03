import os
import json
from typing import Dict, Optional

from utils.gemini_client import generate_text

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


PROMPT_TEMPLATE = """
You are a startup founder replying to an email.
Inputs provided: email body, category, sentiment, mode, and contact memory.

Tone rules (apply exactly):
- Investor: confident and strategic
- Customer Issue: empathetic and solution-focused
- Sales: persuasive but not pushy
- Partnership/Internal/Other: professional and direct

Contact memory guidance:
{tone_guidance}

Workflow mode guidance:
{mode_guidance}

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
Mode: {mode}
Contact context: {contact_context}
Email:
{email}
"""


def _call_gemini(prompt: str, model: str = DEFAULT_MODEL) -> str:
    response_text = generate_text(prompt, model=model, max_output_tokens=256)
    return response_text or ""


def _template_reply(email: str, category: str, sentiment: str, mode: Optional[str] = None) -> str:
    c = category.lower()
    s = (sentiment or "").lower()
    m = (mode or "").lower()

    if m == "investor":
        return (
            "Thanks for the update. We're aligned on the fundraising timeline and can move quickly. "
            "Please share your preferred call slots and any deadline details so we can send a concise investor update."
        )

    if m == "customer":
        return (
            "Thanks for flagging this. We’re on it and will move this to resolution now. "
            "Please share any screenshots or error details so we can escalate with a clear ETA."
        )

    if m == "sales":
        return (
            "Thanks for reaching out. Happy to share pricing and next steps. "
            "If you send a couple of time slots, I can set up a demo and tailor it to your use case."
        )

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

    # Lead: concise and conversion-focused
    if "lead" in c:
        return (
            "Thanks for reaching out. Happy to share pricing and next steps. "
            "If you send a couple of time slots, I can set up a short demo and tailor it to your use case."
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


def _tone_guidance(contact_category: Optional[str]) -> str:
    mapping = {
        "investor": "Investor memory: use confident, strategic language and include a clear next step.",
        "customer": "Customer memory: use empathetic, solution-focused language and show ownership.",
        "lead": "Lead memory: use concise, persuasive language that nudges toward conversion.",
        "partner": "Partner memory: use collaborative, professional language focused on alignment.",
    }
    return mapping.get((contact_category or "").lower(), "No special memory signal available; keep the tone professional and direct.")


def _mode_guidance(mode: Optional[str]) -> str:
    mapping = {
        "investor": "Investor mode: emphasize fundraising, updates, deadlines, and a crisp next step.",
        "customer": "Customer mode: emphasize issue handling, empathy, escalation, and clear resolution ownership.",
        "sales": "Sales mode: emphasize leads, demos, pricing, and conversion-focused next steps.",
    }
    return mapping.get((mode or "").lower(), "No workflow mode specified; stay concise and professional.")


def generate_reply(email: str, category: str, sentiment: str, sender: Optional[str] = None, mode: Optional[str] = None, use_model: bool = True) -> str:
    """Generate a short professional reply given the email, category, and sentiment.

    Attempts to use Google Gemini for richer, contextual replies. Falls back to concise templates when the model or API isn't available.
    """
    email = (email or "").strip()
    category = (category or "").strip()
    sentiment = (sentiment or "").strip()
    mode_value = (mode or "").strip().lower()
    contact = None
    contact_category = None

    if sender:
        try:
            from utils.persistent_memory import get_contact
            contact = get_contact(sender)
            if contact:
                contact_category = contact.get("category")
        except Exception:
            contact = None
            contact_category = None

    effective_category = contact_category or category
    contact_context = contact or {}

    if use_model and HAS_GEMINI:
        try:
            prompt = PROMPT_TEMPLATE.format(
                category=effective_category,
                sentiment=sentiment,
                mode=mode_value,
                email=email,
                tone_guidance=_tone_guidance(contact_category or effective_category),
                mode_guidance=_mode_guidance(mode_value),
                contact_context=json.dumps(contact_context) if contact_context else "{}",
            )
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

    return _template_reply(email, effective_category, sentiment, mode=mode_value)


if __name__ == "__main__":
    sample = (
        "Hi, we've completed due diligence and are ready to move forward pending final cap table updates."
    )
    print(generate_reply(sample, category="Investor Communication", sentiment="Positive", use_model=False))
