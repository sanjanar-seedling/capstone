import json
import os
import threading
from typing import Any, Dict, Optional
import hashlib

_LOCK = threading.Lock()
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MEMORY_DIR = os.path.join(BASE_DIR, "data")
MEMORY_FILE = os.path.join(MEMORY_DIR, "memory.json")


def _ensure_file():
    os.makedirs(MEMORY_DIR, exist_ok=True)
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "w") as f:
            json.dump({"summaries": {}, "replies": {}, "decisions": {}, "preferences": {}}, f)


def _read() -> Dict[str, Any]:
    _ensure_file()
    with _LOCK:
        with open(MEMORY_FILE, "r") as f:
            try:
                return json.load(f)
            except Exception:
                return {"summaries": {}, "replies": {}, "preferences": {}}


def _write(data: Dict[str, Any]):
    _ensure_file()
    with _LOCK:
        with open(MEMORY_FILE, "w") as f:
            json.dump(data, f, indent=2)


def _make_id(text: str) -> str:
    if not text:
        return "unknown"
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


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
