"""Agent utilities for Founders Intelligence Agent.

Provides tools: fetch_emails, classify_email, score_email, summarize_email,
generate_reply, generate_brief and exposes `run_agent(query)` to interact.
The interactive agent is implemented with a lightweight built-in router so the
module does not depend on optional LangChain imports.
"""
from typing import List, Dict
import os
import json

from utils.gemini_client import generate_text

try:
    import groq as _groq  # noqa: F401
    HAS_GROQ = True
except Exception:
    HAS_GROQ = False

def _load_sample_emails() -> List[Dict]:
    # Try to load sample_emails.json if present, otherwise return small in-memory samples
    base = os.path.dirname(__file__)
    sample_path = os.path.join(base, "..", "data", "sample_emails.json")
    try:
        sample_path = os.path.abspath(sample_path)
        if os.path.exists(sample_path):
            with open(sample_path, "r") as f:
                return json.load(f)
    except Exception:
        pass

    # Minimal in-memory examples
    return [
        {
            "id": "1",
            "from": "investor@example.com",
            "subject": "Follow-up on investment",
            "body": "Following up: we're ready to lead the round but need final terms in two weeks.",
            "date": "2026-04-28",
        },
        {
            "id": "2",
            "from": "customer@acme.com",
            "subject": "Dashboard outage",
            "body": "We're unable to access the dashboard since 10:00 UTC; this blocks our operations.",
            "date": "2026-04-28",
        },
        {
            "id": "3",
            "from": "lead@company.com",
            "subject": "Interested in pricing",
            "body": "Can you share pricing and schedule a demo next week?",
            "date": "2026-04-27",
        },
    ]


# --- Tool wrappers around existing modules ---
def fetch_emails(_: str = "top=10") -> str:
    """Return a JSON list of recent emails. Accepts a simple arg string (ignored)."""
    emails = _load_sample_emails()
    return json.dumps(emails)


def classify_email_tool(input_text: str) -> str:
    """Expects JSON: {"email": "..."} or raw email text. Returns JSON string."""
    try:
        from tools.email_classifier import classify_email
    except Exception:
        return json.dumps({"error": "email_classifier not available"})

    try:
        payload = json.loads(input_text)
        email = payload.get("email") or payload.get("body") or input_text
    except Exception:
        email = input_text

    out = classify_email(email, use_model=False)
    return json.dumps(out)


def score_email_tool(input_text: str) -> str:
    """Expects JSON: {"email": "...", "category":"...", "urgency":"...", "sentiment":"..."}
    Returns JSON string.
    """
    try:
        from tools.impact_scoring import score_email
    except Exception:
        return json.dumps({"error": "impact_scoring not available"})

    try:
        payload = json.loads(input_text)
        email = payload.get("email", "")
        category = payload.get("category", "")
        urgency = payload.get("urgency", "Low")
        sentiment = payload.get("sentiment", "Neutral")
    except Exception:
        return json.dumps({"error": "invalid input"})

    out = score_email(email, category, urgency, sentiment, use_model=False)
    return json.dumps(out)


def summarize_email_tool(input_text: str) -> str:
    """Expects raw email text or JSON {"email":"..."}. Returns JSON string from summarizer."""
    try:
        from tools.summarizer import summarize_email
    except Exception:
        return json.dumps({"error": "summarizer not available"})

    try:
        payload = json.loads(input_text)
        email = payload.get("email") or input_text
    except Exception:
        email = input_text

    out = summarize_email(email, use_model=False)
    # persist summary to memory
    try:
        from utils.persistent_memory import save_summary
        # use provided id if present
        email_id = None
        try:
            payload = json.loads(input_text)
            email_id = payload.get("id")
        except Exception:
            email_id = None
        save_summary(email_id, out)
    except Exception:
        pass
    return json.dumps(out)


def generate_reply_tool(input_text: str) -> str:
    """Expects JSON: {"email":"...","category":"...","sentiment":"...","mode":"..."} or raw text.
    Returns plain reply text.
    """
    try:
        from tools.smart_reply import generate_reply
    except Exception:
        return "error: smart_reply not available"

    try:
        payload = json.loads(input_text)
        email = payload.get("email", "")
        category = payload.get("category", "")
        sentiment = payload.get("sentiment", "Neutral")
        mode = payload.get("mode", "")
        sender = payload.get("sender", "")
    except Exception:
        email = input_text
        category = ""
        sentiment = "Neutral"
        mode = ""
        sender = ""

    reply = generate_reply(email, category, sentiment, sender=sender, mode=mode, use_model=False)
    # persist reply to memory
    try:
        from utils.persistent_memory import save_reply, register_contact_interaction
        email_id = None
        try:
            payload = json.loads(input_text)
            email_id = payload.get("id")
        except Exception:
            email_id = None
        save_reply(email_id, reply)
        if sender:
            register_contact_interaction(
                sender,
                classification=category or "lead",
                summary=reply,
            )
    except Exception:
        pass
    return reply


def set_pref_tool(input_text: str) -> str:
    """Set a user preference. Expects JSON: {"key":"...","value":...} or 'key=value'."""
    try:
        from utils.persistent_memory import set_preference
    except Exception:
        return json.dumps({"error": "memory not available"})
    try:
        payload = json.loads(input_text)
        key = payload.get("key")
        value = payload.get("value")
        if not key:
            return json.dumps({"error": "missing key"})
        set_preference(key, value)
        return json.dumps({"ok": True, "key": key})
    except Exception:
        if "=" in input_text:
            k, v = input_text.split("=", 1)
            set_preference(k.strip(), v.strip())
            return json.dumps({"ok": True, "key": k.strip()})
        return json.dumps({"error": "invalid input"})


def get_pref_tool(input_text: str) -> str:
    """Get a user preference by key. Input is the key string."""
    try:
        from utils.persistent_memory import get_preference
    except Exception:
        return json.dumps({"error": "memory not available"})
    key = input_text.strip().strip('"')
    if not key:
        return json.dumps({"error": "missing key"})
    val = get_preference(key)
    return json.dumps({"key": key, "value": val})


def generate_brief_tool(input_text: str) -> str:
    """Generate a founder daily brief from recent emails.

    Accepts JSON {"top_n": 3} or a raw integer. Returns JSON with both:
    - legacy fields: top_count, items, note
    - structured founder fields: top_priorities, risks_alerts, opportunities,
        suggested_action_plan, key_insights
    """
    try:
        from tools.summarizer import summarize_email
        from tools.email_classifier import classify_email
        from tools.impact_scoring import score_email
        from utils.persistent_memory import register_contact_interaction, get_all_summaries
    except Exception:
        return json.dumps({"error": "required tools not available"})

    try:
        payload = json.loads(input_text)
        top_n = int(payload.get("top_n", 3))
    except Exception:
        try:
            top_n = int(input_text)
        except Exception:
            top_n = 3

    emails = _load_sample_emails()

    def _score_value(score_obj: Dict) -> int:
        raw = score_obj.get("score") if isinstance(score_obj, dict) else None
        if raw is None and isinstance(score_obj, dict):
            raw = score_obj.get("impact_score")
        if isinstance(raw, int) and raw <= 10:
            return int((raw - 1) * 10) if raw >= 1 else 0
        try:
            return max(0, min(100, int(raw or 0)))
        except Exception:
            return 0

    def _priority_value(priority: str) -> int:
        p = (priority or "").lower()
        if p.startswith("critic") or p == "high":
            return 3
        if p == "medium":
            return 2
        return 1

    def _urgency_value(urgency: str) -> int:
        u = (urgency or "").lower()
        if u == "high":
            return 3
        if u == "medium":
            return 2
        return 1

    scored = []
    for e in emails:
        cls = classify_email(e.get("body", ""), use_model=False)
        sc = score_email(e.get("body", ""), cls.get("category", ""), cls.get("urgency", "Low"), cls.get("sentiment", "Neutral"), use_model=False)
        summary = summarize_email(e.get("body", ""), use_model=False)
        contact = register_contact_interaction(
            e.get("from"),
            classification=cls.get("category", "lead"),
            subject=e.get("subject"),
            summary=summary.get("summary") if isinstance(summary, dict) else summary,
            importance_score=sc.get("score") if isinstance(sc, dict) else None,
        )

        contact_category = (contact.get("category") or "").lower()
        contact_importance = int(contact.get("importance_score", 0) or 0)
        score_value = max(_score_value(sc), contact_importance)
        priority_value = _priority_value(sc.get("priority", "medium") if isinstance(sc, dict) else "medium")
        if contact_category in ("investor", "customer"):
            priority_value = max(priority_value, 3)
        elif contact_category in ("lead", "partner"):
            priority_value = max(priority_value, 2)

        scored.append({
            "email": e,
            "class": cls,
            "score": sc,
            "summary": summary,
            "contact": contact,
            "score_value": score_value,
            "priority_value": priority_value,
            "urgency_value": _urgency_value(cls.get("urgency", "Low") if isinstance(cls, dict) else "Low"),
        })

    scored_sorted = sorted(
        scored,
        key=lambda x: (x["score_value"], x["priority_value"], x["urgency_value"]),
        reverse=True,
    )

    brief_items = []
    for item in scored_sorted[:top_n]:
        brief_items.append({
            "id": item["email"].get("id"),
            "subject": item["email"].get("subject"),
            "from": item["email"].get("from"),
            "impact": item["score"],
            "summary": item["summary"],
        })

    top_priorities = []
    for item in scored_sorted[:3]:
        category = item["class"].get("category", "")
        urgency = item["class"].get("urgency", "Low")
        sentiment = item["class"].get("sentiment", "Neutral")
        score_value = item["score_value"]
        contact = item.get("contact") or {}

        reasons = []
        if contact.get("category") == "investor":
            reasons.append("Known investor contact with high founder importance")
        elif contact.get("category") == "customer":
            reasons.append("Known customer contact with retention risk if ignored")
        elif contact.get("category") == "lead":
            reasons.append("Known lead contact with conversion potential")
        elif contact.get("category") == "partner":
            reasons.append("Known partner contact with strategic collaboration potential")
        if category == "Customer Issue":
            reasons.append("Direct customer pain with churn and trust risk")
        elif category in ("Investor Communication", "Investor"):
            reasons.append("Investor momentum can decay quickly if response is delayed")
        elif category in ("Sales Opportunity", "Sales"):
            reasons.append("Revenue opportunity with near-term pipeline impact")
        elif category in ("Hiring / Talent", "Partnership"):
            reasons.append("Talent pipeline signal that can affect execution speed")
        else:
            reasons.append("Operational signal with business impact")

        if urgency == "High":
            reasons.append("Time-sensitive request needs action today")
        if sentiment == "Negative":
            reasons.append("Negative tone increases downside risk if ignored")
        if score_value >= 80:
            reasons.append(f"High impact score ({score_value}/100)")

        top_priorities.append({
            "id": item["email"].get("id"),
            "subject": item["email"].get("subject"),
            "from": item["email"].get("from"),
            "why_it_matters": "; ".join(reasons[:3]),
            "impact": {
                "score": score_value,
                "priority": item["score"].get("priority", "medium") if isinstance(item["score"], dict) else "medium",
            },
        })

    risks_alerts = []
    for item in scored_sorted:
        category = item["class"].get("category", "")
        sentiment = item["class"].get("sentiment", "Neutral")
        urgency = item["class"].get("urgency", "Low")
        body = (item["email"].get("body") or "").lower()
        subject = item["email"].get("subject")

        if category == "Customer Issue" and (sentiment == "Negative" or "outage" in body or "blocking" in body):
            risks_alerts.append({
                "subject": subject,
                "risk": "Customer churn and reputation damage",
                "consequence_if_ignored": "Escalation, churn risk, and lower expansion potential from affected accounts.",
            })
        elif category in ("Investor Communication", "Investor") and urgency in ("High", "Medium"):
            risks_alerts.append({
                "subject": subject,
                "risk": "Investor pressure and financing timeline slippage",
                "consequence_if_ignored": "Loss of deal momentum and weaker negotiation position for the round.",
            })
        elif category in ("Sales Opportunity", "Sales") and urgency == "High":
            risks_alerts.append({
                "subject": subject,
                "risk": "Missed revenue window",
                "consequence_if_ignored": "Deal may stall or go to a competitor, reducing near-term ARR pipeline.",
            })

    opportunities = []
    for item in scored_sorted:
        category = item["class"].get("category", "")
        sentiment = item["class"].get("sentiment", "Neutral")
        subject = item["email"].get("subject")
        score_value = item["score_value"]

        if category in ("Sales Opportunity", "Sales"):
            opportunities.append({
                "subject": subject,
                "opportunity": "Potential revenue conversion",
                "signal": f"Sales intent detected with impact score {score_value}/100.",
            })
        elif category in ("Investor Communication", "Investor") and sentiment in ("Positive", "Neutral"):
            opportunities.append({
                "subject": subject,
                "opportunity": "Investor engagement",
                "signal": "Active investor communication can accelerate fundraising momentum.",
            })
        elif category in ("Hiring / Talent", "Partnership") and sentiment == "Positive":
            opportunities.append({
                "subject": subject,
                "opportunity": "Hiring pipeline strength",
                "signal": "Positive talent signal can improve team execution velocity.",
            })

    suggested_action_plan = []
    for idx, item in enumerate(scored_sorted[:3], start=1):
        subject = item["email"].get("subject")
        category = item["class"].get("category", "")
        from_addr = item["email"].get("from")
        summary = item.get("summary", {}) if isinstance(item.get("summary"), dict) else {}
        action_items = summary.get("action_items", []) if isinstance(summary, dict) else []
        first_action = action_items[0] if action_items else None

        if first_action:
            step = f"P{idx}: Address '{subject}' from {from_addr}. Start with: {first_action}"
        elif category == "Customer Issue":
            step = f"P{idx}: Respond to '{subject}' and assign an owner with a same-day resolution update to the customer."
        elif category in ("Investor Communication", "Investor"):
            step = f"P{idx}: Reply to '{subject}' with next-step timeline and schedule a call today."
        elif category in ("Sales Opportunity", "Sales"):
            step = f"P{idx}: Follow up on '{subject}' with pricing context and lock a demo slot today."
        else:
            step = f"P{idx}: Triage '{subject}' and close with a concrete owner and deadline."
        suggested_action_plan.append(step)

    key_insights = []
    category_counts: Dict[str, int] = {}
    high_urgency = 0
    negative_count = 0
    for item in scored:
        cat = item["class"].get("category", "Unknown")
        category_counts[cat] = category_counts.get(cat, 0) + 1
        if item["class"].get("urgency") == "High":
            high_urgency += 1
        if item["class"].get("sentiment") == "Negative":
            negative_count += 1

    if category_counts:
        dominant_cat = max(category_counts, key=lambda c: category_counts[c])
        key_insights.append(f"Most frequent signal: {dominant_cat} ({category_counts[dominant_cat]} email(s)).")
    if high_urgency:
        key_insights.append(f"{high_urgency} email(s) marked High urgency, indicating immediate execution pressure.")
    if negative_count:
        key_insights.append(f"{negative_count} email(s) with negative sentiment; unresolved issues may compound quickly.")
    sales_count = category_counts.get("Sales Opportunity", 0) + category_counts.get("Sales", 0)
    investor_count = category_counts.get("Investor Communication", 0) + category_counts.get("Investor", 0)
    if sales_count > 0 and investor_count > 0:
        key_insights.append("Both fundraising and revenue signals are active; prioritize responses that preserve momentum on both fronts.")

    customer_issue_count = category_counts.get("Customer Issue", 0)
    partnership_count = category_counts.get("Partnership", 0)

    trends = []
    if customer_issue_count > 0:
        trends.append(f"Customer complaints/issues recurring across {customer_issue_count} email(s).")
    if sales_count > 0:
        trends.append(f"Sales interest appears in {sales_count} email(s), indicating active demand.")
    if investor_count > 0:
        trends.append(f"Investor signals present in {investor_count} email(s), showing financing activity.")
    if partnership_count > 0:
        trends.append(f"Partnership outreach detected in {partnership_count} email(s).")
    if not trends:
        trends.append("No dominant business theme yet; inbox is mixed and requires manual founder triage.")

    red_flags = []
    if customer_issue_count >= 2 and negative_count > 0:
        red_flags.append("Repeated negative customer issues may indicate product reliability risk and potential churn acceleration.")
    elif customer_issue_count > 0 and negative_count > 0:
        red_flags.append("Negative customer signal detected; unresolved support issues can damage trust and renewals.")
    if investor_count > 0 and high_urgency > 0:
        red_flags.append("Time-sensitive investor communication may create fundraising timeline slippage if responses lag.")
    if high_urgency >= 3:
        red_flags.append("Multiple high-urgency threads suggest leadership bandwidth risk and execution overload.")
    if not red_flags:
        red_flags.append("No compounding risk trend detected in current set.")

    strategic_insights = []
    if customer_issue_count >= sales_count and customer_issue_count > 0:
        strategic_insights.append("Prioritize customer reliability and response quality first to protect retention before accelerating outbound growth.")
    if sales_count > 0:
        strategic_insights.append("Create a same-day sales follow-up cadence to convert current demand while intent is warm.")
    if investor_count > 0:
        strategic_insights.append("Bundle investor updates with clear milestones and decision timelines to preserve fundraising momentum.")
    if partnership_count > 0:
        strategic_insights.append("Evaluate partnership requests against near-term distribution impact, not just brand exposure.")
    if not strategic_insights:
        strategic_insights.append("Focus on disciplined triage: assign owners, due dates, and measurable outcomes per thread.")

    growth_signals = []
    if sales_count > 0:
        growth_signals.append("Inbound commercial intent indicates pipeline traction.")
    if investor_count > 0 and negative_count == 0:
        growth_signals.append("Investor engagement without strong negative sentiment suggests healthy market confidence.")
    if partnership_count > 0:
        growth_signals.append("Partnership interest could unlock channel or distribution expansion.")
    if customer_issue_count == 0:
        growth_signals.append("No customer complaints in this batch suggests lower immediate retention pressure.")
    if not growth_signals:
        growth_signals.append("No explicit growth signal detected; opportunities may require proactive outreach.")

    brief = {
        "top_count": len(brief_items),
        "items": brief_items,
        "note": "Founder brief: top prioritized emails with summary and impact.",
        "top_priorities": top_priorities,
        "risks_alerts": risks_alerts,
        "opportunities": opportunities,
        "suggested_action_plan": suggested_action_plan,
        "key_insights": key_insights,
        "trends": trends,
        "red_flags": red_flags,
        "strategic_insights": strategic_insights,
        "growth_signals": growth_signals,
    }

    try:
        persisted = get_all_summaries()
        if persisted:
            brief["persisted_summaries_count"] = len(persisted)
    except Exception:
        pass
    return json.dumps(brief)


class _SimpleAgent:
    def run(self, query: str) -> str:
        q = (query or "").strip().lower()

        if any(keyword in q for keyword in ["brief", "founder brief", "top emails"]):
            return generate_brief_tool(json.dumps({"top_n": 3}))

        if any(keyword in q for keyword in ["reply", "draft reply", "write a reply"]):
            emails = _load_sample_emails()
            if not emails:
                return "No emails available to draft a reply."
            first_email = emails[0]
            classification = classify_email_tool(json.dumps({"email": first_email.get("body", "")}))
            classification_data = json.loads(classification)
            payload = {
                "email": first_email.get("body", ""),
                "category": classification_data.get("category", ""),
                "sentiment": classification_data.get("sentiment", "Neutral"),
                "id": first_email.get("id"),
            }
            return generate_reply_tool(json.dumps(payload))

        if any(keyword in q for keyword in ["important emails", "show emails", "list emails"]):
            return fetch_emails("top=10")

        if any(keyword in q for keyword in ["classify", "score", "summarize"]):
            emails = _load_sample_emails()
            if not emails:
                return "No emails available."
            email_body = emails[0].get("body", "")
            classification = json.loads(classify_email_tool(json.dumps({"email": email_body})))
            score = json.loads(score_email_tool(json.dumps({"email": email_body, "category": classification.get("category", ""), "urgency": classification.get("urgency", "Low"), "sentiment": classification.get("sentiment", "Neutral")})))
            summary = json.loads(summarize_email_tool(json.dumps({"email": email_body, "id": emails[0].get("id")})))
            return json.dumps({"classification": classification, "score": score, "summary": summary}, indent=2)

        return (
            "Try one of these commands: 'Show important emails', 'Generate founder brief', "
            "'Draft reply for top email', 'Classify top email'."
        )


AGENT = None


def _build_agent():
    global AGENT
    if AGENT is None:
        AGENT = _SimpleAgent()
    return AGENT


def run_agent(query: str) -> str:
    """Run the built-in agent on a user query and return the response."""
    agent = _build_agent()
    return agent.run(query)


if __name__ == "__main__":
    # small interactive demo
    print("Starting ReAct agent demo (may require LangChain + LLM keys).\nExamples: 'Show important emails', 'Generate founder brief', 'Draft reply for top email'\n")
    while True:
        try:
            q = input("Query> ")
        except EOFError:
            break
        if not q:
            continue
        try:
            print(run_agent(q))
        except Exception as e:
            print("Error:", e)
