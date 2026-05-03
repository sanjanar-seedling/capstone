import json
import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import hashlib

_LOCK = threading.Lock()
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MEMORY_DIR = os.path.join(BASE_DIR, "data")
MEMORY_FILE = os.path.join(MEMORY_DIR, "memory.json")

CONTACT_IMPORTANCE = {
    "investor": 95,
    "customer": 90,
    "lead": 80,
    "partner": 70,
}


def _ensure_file():
    os.makedirs(MEMORY_DIR, exist_ok=True)
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "w") as f:
            json.dump({"summaries": {}, "replies": {}, "decisions": {}, "preferences": {}, "contacts": {}}, f)


def _read() -> Dict[str, Any]:
    _ensure_file()
    with _LOCK:
        with open(MEMORY_FILE, "r") as f:
            try:
                data = json.load(f)
                data.setdefault("summaries", {})
                data.setdefault("replies", {})
                data.setdefault("decisions", {})
                data.setdefault("preferences", {})
                data.setdefault("contacts", {})
                return data
            except Exception:
                return {"summaries": {}, "replies": {}, "decisions": {}, "preferences": {}, "contacts": {}}


def _write(data: Dict[str, Any]):
    _ensure_file()
    with _LOCK:
        with open(MEMORY_FILE, "w") as f:
            json.dump(data, f, indent=2)


def _make_id(text: str) -> str:
    if not text:
        return "unknown"
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _normalize_contact_key(sender: Optional[str]) -> str:
    return (sender or "unknown").strip().lower()


def _contact_name_from_sender(sender: str) -> str:
    local_part = sender.split("@")[0] if "@" in sender else sender
    pretty = local_part.replace(".", " ").replace("_", " ").strip()
    return pretty.title() if pretty else sender


def _normalize_contact_category(value: Optional[str]) -> str:
    text = (value or "").strip().lower()
    if "investor" in text or "funding" in text or "investor communication" in text:
        return "investor"
    if "customer" in text or "issue" in text or "support" in text or "complaint" in text:
        return "customer"
    if "partner" in text or "partnership" in text:
        return "partner"
    if "lead" in text or "sales" in text or "opportunity" in text:
        return "lead"
    return "lead"


def _importance_from_score(score: Any) -> int:
    if score is None:
        return 0
    try:
        value = int(score)
    except Exception:
        return 0
    if 1 <= value <= 10:
        return max(0, min(100, int((value - 1) * 10)))
    return max(0, min(100, value))


def _category_importance(category: str) -> int:
    return CONTACT_IMPORTANCE.get(_normalize_contact_category(category), 75)


def get_contact(sender: str) -> Optional[Dict[str, Any]]:
    data = _read()
    return data.get("contacts", {}).get(_normalize_contact_key(sender))


def get_all_contacts() -> Dict[str, Dict[str, Any]]:
    data = _read()
    return data.get("contacts", {})


def save_contact(
    sender: Optional[str],
    category: Optional[str] = None,
    last_interaction: Optional[str] = None,
    importance_score: Optional[int] = None,
    name: Optional[str] = None,
    subject: Optional[str] = None,
    classification: Optional[str] = None,
    summary: Optional[str] = None,
) -> Dict[str, Any]:
    data = _read()
    contact_key = _normalize_contact_key(sender)
    sender_value = sender.strip().lower() if sender else "unknown"
    existing = data.setdefault("contacts", {}).get(contact_key, {})

    inferred_category = _normalize_contact_category(category or classification or existing.get("category"))
    base_importance = _category_importance(inferred_category)
    classification_importance = _importance_from_score(importance_score)
    existing_importance = _importance_from_score(existing.get("importance_score"))
    normalized_importance = max(base_importance, classification_importance, existing_importance)

    contact = {
        "name": name or existing.get("name") or _contact_name_from_sender(sender_value),
        "email": sender_value,
        "category": inferred_category,
        "last_interaction": last_interaction or _now_iso(),
        "importance_score": normalized_importance,
        "last_subject": subject or existing.get("last_subject", ""),
        "last_classification": classification or existing.get("last_classification", ""),
        "last_summary": summary or existing.get("last_summary", ""),
        "interaction_count": int(existing.get("interaction_count", 0)) + 1,
    }

    data["contacts"][contact_key] = contact
    _write(data)
    return contact


def register_contact_interaction(
    sender: Optional[str],
    *,
    classification: Optional[str] = None,
    subject: Optional[str] = None,
    summary: Optional[str] = None,
    importance_score: Optional[int] = None,
    last_interaction: Optional[str] = None,
    name: Optional[str] = None,
) -> Dict[str, Any]:
    return save_contact(
        sender=sender,
        category=classification,
        last_interaction=last_interaction,
        importance_score=importance_score,
        name=name,
        subject=subject,
        classification=classification,
        summary=summary,
    )


def save_summary(email_id: Optional[str], summary: Dict[str, Any]):
    data = _read()
    key = email_id or _make_id(json.dumps(summary.get("summary", "")))
    data.setdefault("summaries", {})[key] = summary
    _write(data)
    return key


def get_summary(email_id: str) -> Optional[Dict[str, Any]]:
    data = _read()
    return data.get("summaries", {}).get(email_id)


def get_all_summaries() -> Dict[str, Dict[str, Any]]:
    data = _read()
    return data.get("summaries", {})


def save_reply(email_id: Optional[str], reply_text: str):
    data = _read()
    key = email_id or _make_id(reply_text)
    data.setdefault("replies", {})[key] = {"reply": reply_text}
    _write(data)
    return key


def get_reply(email_id: str) -> Optional[Dict[str, Any]]:
    data = _read()
    return data.get("replies", {}).get(email_id)


def get_all_replies() -> Dict[str, Dict[str, Any]]:
    data = _read()
    return data.get("replies", {})


def save_decision(email_id: Optional[str], classification: str, score: int, summary: str, decision: Dict[str, Any]) -> str:
    """Save a full email analysis decision.
    
    Persists the complete analysis including classification, score, summary, and recommended action.
    
    Args:
        email_id: optional email identifier. If not provided, generates a hash from summary.
        classification: email category (e.g., "Investor Communication", "Customer Issue").
        score: impact score (0-100).
        summary: email summary text.
        decision: dict with keys: action, priority, confidence, reasons (from recommend_action).
    
    Returns:
        The key (email_id or generated) under which the decision was stored.
    """
    data = _read()
    key = email_id or _make_id(summary)
    
    decision_record = {
        "classification": classification,
        "score": score,
        "summary": summary,
        "decision": decision
    }
    
    data.setdefault("decisions", {})[key] = decision_record
    _write(data)
    return key


def get_decision(email_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve a stored decision by email ID.
    
    Returns:
        Dict with keys: classification, score, summary, decision. None if not found.
    """
    data = _read()
    return data.get("decisions", {}).get(email_id)


def get_all_decisions() -> Dict[str, Dict[str, Any]]:
    """Retrieve all stored decisions.
    
    Returns:
        Dictionary mapping email_id -> decision records.
    """
    data = _read()
    return data.get("decisions", {})


def set_preference(key: str, value: Any):
    data = _read()
    data.setdefault("preferences", {})[key] = value
    _write(data)


def get_preference(key: str, default: Any = None) -> Any:
    data = _read()
    return data.get("preferences", {}).get(key, default)


def get_all_preferences() -> Dict[str, Any]:
    data = _read()
    return data.get("preferences", {})
