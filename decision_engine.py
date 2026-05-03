from typing import Any, Dict, List, Optional
import json
import os


URGENCY_KEYWORDS = ["urgent", "asap", "immediately", "right away", "as soon as possible"]
CALENDAR_KEYWORDS = ["meeting", "demo", "deadline", "schedule a call", "schedule a meeting", "book a call", "calendar"]
COMPLAINT_KEYWORDS = [
    "complaint",
    "not satisfied",
    "unhappy",
    "issue",
    "problem",
    "broken",
    "refund",
    "cancel",
    "doesn't work",
    "does not work",
]


def load_preferences() -> Dict[str, Any]:
    """Load user preferences from data/memory.json.
    
    Expected format in memory.json:
    {
        "preferences": {
            "ignore_sales": bool,
            "prioritize_investors": bool,
            ... other preferences
        }
    }
    
    Returns:
        Dictionary of preferences. Returns empty dict if file not found or preferences not set.
    """
    try:
        base_dir = os.path.dirname(os.path.dirname(__file__))
        memory_file = os.path.join(base_dir, "data", "memory.json")
        
        if not os.path.exists(memory_file):
            return {}
        
        with open(memory_file, "r") as f:
            data = json.load(f)
            prefs = data.get("preferences", {})
            return prefs if isinstance(prefs, dict) else {}
    except Exception:
        # Silently return empty dict if file cannot be read or parsed
        return {}


def _clamp_confidence(value: int) -> int:
    return max(0, min(100, int(value)))


def detect_urgency(text: str) -> bool:
    """Return True if any urgency keyword appears in the text.

    Matching is case-insensitive and checks for substring presence which is
    simple and robust for short email bodies.
    """
    if not text:
        return False
    lowered = text.lower()
    for kw in URGENCY_KEYWORDS:
        if kw in lowered:
            return True
    return False


def contains_complaint(text: str) -> bool:
    """Return True if the text contains complaint-related keywords.

    This is a lightweight heuristic intended for rule-based routing.
    """
    if not text:
        return False
    lowered = text.lower()
    for kw in COMPLAINT_KEYWORDS:
        if kw in lowered:
            return True
    return False


def _bump_priority(priority: str) -> str:
    order = ["low", "medium", "high"]
    try:
        idx = order.index(priority)
        return order[min(len(order) - 1, idx + 1)]
    except ValueError:
        return priority


def _priority_from_classification(classification: str) -> str:
    cls = (classification or "").strip().lower()
    if "investor" in cls:
        return "high"
    if "customer" in cls:
        return "medium"
    if "sales" in cls or "spam" in cls:
        return "low"
    return "medium"


def _priority_rank(priority: str) -> int:
    order = {"low": 1, "medium": 2, "high": 3}
    return order.get((priority or "").lower(), 2)


def _set_priority_by_rank(rank: int) -> str:
    if rank >= 3:
        return "high"
    if rank <= 1:
        return "low"
    return "medium"


def _normalize_pref_categories(raw_value: Any) -> List[str]:
    if isinstance(raw_value, list):
        return [str(v).strip().lower() for v in raw_value if str(v).strip()]
    if isinstance(raw_value, str):
        return [v.strip().lower() for v in raw_value.split(",") if v.strip()]
    return []


def _category_matches_pref(classification_norm: str, pref_category: str) -> bool:
    if not pref_category:
        return False
    # allow loose matching (e.g., "sales" against "sales opportunity")
    return pref_category in classification_norm or classification_norm in pref_category


def recommend_action(email: Dict[str, Any], classification: str, score_data: Dict[str, Any], summary: str, preferences: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Recommend an action a founder should take for the given email.

    Applies user preferences (if available) to refine recommendations.

    Args:
        email: dict with keys like `subject`, `body`, `from`, `date` (not required).
        classification: high-level category string (e.g. "investor", "customer").
        score_data: dictionary containing numeric scoring information. Preferred
            keys: `score` or `impact_score` with numeric values 0-100.
        summary: short text summary of the email.
        preferences: optional dict of user preferences. If None, loads from memory.json.
            Recognized keys: `ignore_sales` (bool), `prioritize_investors` (bool).

    Returns:
        A dict with keys: `action`, `priority`, `confidence`, `reasons`.
    """
    reasons: List[str] = []

    # Load preferences if not provided
    if preferences is None:
        preferences = load_preferences()

    # Normalize inputs
    classification_norm = (classification or "").strip().lower()
    body = ""
    if isinstance(email, dict):
        body = (email.get("body") or "")
        subject = (email.get("subject") or "")
        sender = (email.get("from") or email.get("sender") or "")
    else:
        subject = ""
        sender = ""

    combined_text = " ".join([subject, body, summary or ""]).strip()
    combined_text_lower = combined_text.lower()

    contact_category = ""
    contact_importance = 0
    if sender:
        try:
            from utils.persistent_memory import get_contact

            contact = get_contact(sender)
            if contact:
                contact_category = (contact.get("category") or "").strip().lower()
                contact_importance = int(contact.get("importance_score", 0) or 0)
        except Exception:
            contact_category = ""
            contact_importance = 0

    # Baseline priority and action
    base_priority = _priority_from_classification(classification_norm)
    priority = base_priority
    action: str = "follow_up"
    preference_influence: List[str] = []

    # Strong rule-based mappings
    if "investor" in classification_norm:
        action = "schedule"
        priority = "high"
        reasons.append("Investor identified: prioritize scheduling a meeting")
    elif "customer" in classification_norm and contains_complaint(combined_text):
        action = "reply"
        priority = "high"
        reasons.append("Customer complaint detected: reply promptly")
    elif "sales" in classification_norm or "spam" in classification_norm:
        action = "ignore"
        priority = "low"
        reasons.append(f"Classified as {classification_norm}: low priority / ignore")

    if contact_category == "investor":
        action = "schedule"
        priority = "high"
        reasons.append("Contact memory marks this sender as an investor")
    elif contact_category == "customer":
        action = "reply"
        priority = "high"
        reasons.append("Contact memory marks this sender as a customer")
    elif contact_category == "lead":
        if action == "ignore":
            action = "follow_up"
        if priority == "low":
            priority = "medium"
        reasons.append("Contact memory marks this sender as a lead opportunity")
    elif contact_category == "partner":
        if action == "ignore":
            action = "follow_up"
        if priority == "low":
            priority = "medium"
        reasons.append("Contact memory marks this sender as a partner")

    calendar_signal = any(keyword in combined_text_lower for keyword in CALENDAR_KEYWORDS)
    if calendar_signal:
        action = "schedule"
        priority = "high" if priority != "low" else "medium"
        reasons.append("Meeting, demo, or deadline language detected")
        reasons.append("This requires scheduling")

    if contact_importance >= 90:
        priority = "high"
    elif contact_importance >= 75 and priority == "low":
        priority = "medium"

    # Apply user preference: ignore_sales
    if preferences.get("ignore_sales") and "sales" in classification_norm:
        old_priority = priority
        action = "ignore"
        priority = "low"
        reasons.clear()
        reasons.append("User preference: ignore all sales emails")
        if priority != old_priority:
            preference_influence.append(f"ignore_sales set priority {old_priority} -> {priority}")

    # Generic preference: deprioritize specific categories
    deprioritize_categories = _normalize_pref_categories(preferences.get("deprioritize_categories"))
    for pref_cat in deprioritize_categories:
        if _category_matches_pref(classification_norm, pref_cat):
            old_priority = priority
            new_rank = max(1, _priority_rank(priority) - 1)
            priority = _set_priority_by_rank(new_rank)
            preference_influence.append(f"deprioritize_categories matched '{pref_cat}' ({old_priority} -> {priority})")
            break

    # Generic preference: prioritize specific categories
    prioritize_categories = _normalize_pref_categories(preferences.get("prioritize_categories"))
    for pref_cat in prioritize_categories:
        if _category_matches_pref(classification_norm, pref_cat):
            old_priority = priority
            new_rank = min(3, _priority_rank(priority) + 1)
            priority = _set_priority_by_rank(new_rank)
            preference_influence.append(f"prioritize_categories matched '{pref_cat}' ({old_priority} -> {priority})")
            break

    # Score-based adjustments: accept either `score` or `impact_score`
    score_value: Optional[float] = None
    if isinstance(score_data, dict):
        if "score" in score_data:
            try:
                score_value = float(score_data.get("score") or 0)
            except Exception:
                score_value = None
        elif "impact_score" in score_data:
            try:
                score_value = float(score_data.get("impact_score") or 0)
            except Exception:
                score_value = None

    if score_value is not None:
        # If the score is very high, bump priority and record reason
        if score_value > 80:
            old = priority
            priority = _bump_priority(priority)
            reasons.append(f"High impact score ({int(score_value)}): priority {old} -> {priority}")

    # Apply user preference: prioritize_investors
    if preferences.get("prioritize_investors") and "investor" in classification_norm:
        old_priority = priority
        priority = "high"
        if priority != old_priority:
            reasons.append(f"User preference: prioritize investors (priority {old_priority} -> {priority})")
            preference_influence.append(f"prioritize_investors set priority {old_priority} -> {priority}")
        # Ensure investor emails get scheduled
        if action != "schedule":
            action = "schedule"
            reasons.append("User preference: schedule investor emails")

    # Urgency detection
    if detect_urgency(combined_text):
        old = priority
        priority = _bump_priority(priority)
        reasons.append("Urgency keyword detected in message: escalate priority")
        # If not already scheduled/reply and priority high, prefer reply or follow_up
        if action == "ignore":
            action = "follow_up"

    # If the action is still the default and the priority is high, make a reasonable action
    if action == "follow_up":
        if priority == "high":
            # choose reply as the default for high-priority items
            action = "reply"
            reasons.append("High priority without explicit action: defaulting to reply")
        elif priority == "low":
            action = "ignore"
            reasons.append("Low priority without explicit action: defaulting to ignore")

    # Confidence calculation: derive from score if present, otherwise heuristic
    if score_value is not None:
        confidence = _clamp_confidence(int(score_value))
    else:
        # heuristics: strong classification rules raise confidence
        conf = 50
        if "investor" in classification_norm:
            conf += 30
        if "customer" in classification_norm and contains_complaint(combined_text):
            conf += 25
        if "sales" in classification_norm or "spam" in classification_norm:
            conf += 10
        if detect_urgency(combined_text):
            conf += 10
        confidence = _clamp_confidence(conf)
    
    # Boost confidence if preferences are applied
    if preferences.get("prioritize_investors") and "investor" in classification_norm:
        confidence = min(100, confidence + 15)
        reasons.append("Confidence boosted by user preference")

    # Map internal action to explicit advisor action labels expected by clients.
    if action == "reply":
        recommended_action = "REPLY_IMMEDIATELY"
    elif action == "schedule":
        recommended_action = "SCHEDULE_MEETING"
    elif action == "ignore":
        recommended_action = "IGNORE"
    else:
        recommended_action = "DELEGATE"

    # Build business-focused rationale.
    if "investor" in classification_norm:
        why_this_matters = (
            "This affects fundraising momentum and negotiating leverage. "
            "Fast, precise response helps protect capital access and round timeline."
        )
        risk_if_ignored = (
            "Investor confidence may drop, slowing or derailing the round and reducing financing options."
        )
    elif "customer" in classification_norm and contains_complaint(combined_text):
        why_this_matters = (
            "This impacts retention and brand trust with existing customers. "
            "Immediate handling protects revenue and reduces churn risk."
        )
        risk_if_ignored = (
            "Unresolved issues can escalate to churn, public complaints, and expansion loss."
        )
    elif "sales" in classification_norm:
        why_this_matters = (
            "This is pipeline and near-term revenue signal. "
            "Quick response increases conversion probability and shortens deal cycle."
        )
        risk_if_ignored = (
            "Opportunity can go cold or move to a competitor, shrinking projected growth."
        )
    elif "hiring" in classification_norm or "talent" in classification_norm:
        why_this_matters = (
            "Talent responsiveness affects execution speed on product and go-to-market goals."
        )
        risk_if_ignored = (
            "Strong candidates may drop out, increasing hiring delay and execution drag."
        )
    else:
        why_this_matters = (
            "This influences operational focus and leadership bandwidth allocation."
        )
        risk_if_ignored = (
            "Low-signal messages can still create hidden process debt if triage is inconsistent."
        )

    urgency_reasons: List[str] = []
    if detect_urgency(combined_text):
        urgency_reasons.append("Urgent language detected in subject/body")
    if score_value is not None and score_value >= 80:
        urgency_reasons.append(f"High business impact score ({int(score_value)})")
    if priority == "high":
        urgency_reasons.append("Priority is high after classification and rules")
    urgency_justification = "; ".join(urgency_reasons) if urgency_reasons else "No hard urgency signals; standard SLA handling is acceptable."

    adjusted_priority = priority
    if preference_influence:
        adjustment_reason = "Preference-influenced decision: " + "; ".join(preference_influence)
    else:
        adjustment_reason = "No matching preference applied; priority based on category, urgency, and impact signals."

    return {
        "action": recommended_action,
        "priority": priority,
        "adjusted_priority": adjusted_priority,
        "adjustment_reason": adjustment_reason,
        "confidence": confidence,
        "reasons": reasons,
        "why_this_matters": why_this_matters,
        "risk_if_ignored": risk_if_ignored,
        "urgency_justification": urgency_justification,
    }


__all__ = ["recommend_action", "detect_urgency", "contains_complaint", "load_preferences"]


if __name__ == "__main__":
    # Example: show how preferences affect recommendations
    
    email = {
        "subject": "Limited-time sales offer",
        "body": "We have an exclusive deal on our enterprise plan this week only.",
    }
    
    classification = "Sales Opportunity"
    score_data = {"score": 60}
    summary = "Sales offer for enterprise plan."
    
    print("=" * 60)
    print("Example 1: Without preferences (default)")
    print("=" * 60)
    rec1 = recommend_action(email, classification, score_data, summary, preferences={})
    print(json.dumps(rec1, indent=2))
    
    print("\n" + "=" * 60)
    print("Example 2: With ignore_sales preference")
    print("=" * 60)
    rec2 = recommend_action(
        email,
        classification,
        score_data,
        summary,
        preferences={"ignore_sales": True}
    )
    print(json.dumps(rec2, indent=2))
    
    print("\n" + "=" * 60)
    print("Example 3: Investor email with prioritize_investors preference")
    print("=" * 60)
    investor_email = {
        "subject": "Ready to invest",
        "body": "We want to lead your round. Can we finalize terms this week?"
    }
    rec3 = recommend_action(
        investor_email,
        "Investor Communication",
        {"score": 85},
        "Investor ready to commit funding.",
        preferences={"prioritize_investors": True}
    )
    print(json.dumps(rec3, indent=2))
