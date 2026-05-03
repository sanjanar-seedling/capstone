from fastapi import APIRouter, HTTPException, Query, Body, Depends, Header
from fastapi.responses import RedirectResponse, JSONResponse
import json
from .schemas import (
    ReplyRequest, BriefRequest, EmailsResponse, BriefResponse, ReplyResponse,
    AnalyzeRequest, AnalyzeResponse, RecommendationModel, GmailDraftRequest, GmailDraftResponse
)
import os
import time

# In-memory token storage (use a database in production)
_oauth_tokens = {}

def store_oauth_tokens(user_id: str, tokens: dict):
    """Store OAuth tokens in memory with expiration timestamp."""
    # Add expiration timestamp if not present
    if "expires_at" not in tokens and "expires_in" in tokens:
        tokens["expires_at"] = time.time() + tokens["expires_in"]
    _oauth_tokens[user_id] = tokens

def get_oauth_tokens(user_id: str):
    """Retrieve OAuth tokens from memory."""
    return _oauth_tokens.get(user_id)

async def refresh_oauth_token(user_id: str) -> dict | None:
    """Refresh OAuth token using refresh_token if access_token is expired.
    
    Returns:
        Updated tokens dict if successful, None if refresh failed.
    """
    tokens = get_oauth_tokens(user_id)
    if not tokens or not tokens.get("refresh_token"):
        return None
    
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        return None
    
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": tokens["refresh_token"],
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
            new_tokens = response.json()
    except Exception:
        return None
    
    # Update tokens with new access_token
    updated_tokens = {
        **tokens,
        "access_token": new_tokens.get("access_token"),
        "token_type": new_tokens.get("token_type", "Bearer"),
    }
    
    # Update expiration timestamp
    if "expires_in" in new_tokens:
        updated_tokens["expires_at"] = time.time() + new_tokens["expires_in"]
    
    # Store updated tokens
    store_oauth_tokens(user_id, updated_tokens)
    
    return updated_tokens


def _require_api_key(x_api_key: str = Header(None)):
    """Simple API key check. Set API_KEY env var to enable protection."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        # no API key configured -> allow access (developer mode)
        return True
    if not x_api_key or x_api_key != api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return True

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_email(payload: AnalyzeRequest = Body(...), _=Depends(_require_api_key)):
    """Analyze an email: classify, score, summarize, and recommend action.
    
    Orchestrates the full analysis pipeline:
    1. Classify the email
    2. Compute impact score with reasons
    3. Generate summary
    4. Recommend an action
    
    Returns comprehensive analysis with recommended action.
    """
    try:
        from agents.react_agent import classify_email_tool, score_email_tool, summarize_email_tool
        from decision_engine import recommend_action
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"tools not available: {e}")
    
    email = payload.email
    email_dict = {
        "subject": email.subject,
        "body": email.body,
        "from": email.sender or "Unknown"
    }
    
    # Step 1: Classify
    try:
        cls_raw = classify_email_tool(json.dumps({"email": email.body}))
        cls = json.loads(cls_raw)
        classification = cls.get("category", "Spam")
        urgency = cls.get("urgency", "Low")
        sentiment = cls.get("sentiment", "Neutral")
        intent = cls.get("intent", "No clear intent detected")
    except Exception:
        classification = "Spam"
        urgency = "Low"
        sentiment = "Neutral"
        intent = "No clear intent detected"
    
    # Step 2: Score (with reasons)
    try:
        score_raw = score_email_tool(json.dumps({
            "email": email.body,
            "category": classification,
            "urgency": urgency,
            "sentiment": sentiment
        }))
        score_obj = json.loads(score_raw)
    except Exception:
        score_obj = {"score": 1, "priority": "low", "reasons": ["scoring unavailable"]}
    
    # Normalize score to 0-100 range
    score_value = score_obj.get("score") or score_obj.get("impact_score")
    if isinstance(score_value, int) and score_value <= 10:
        # convert from 1-10 scale to 0-100
        score_value = int((score_value - 1) * 10) if score_value >= 1 else 0
    score_value = max(0, min(100, int(score_value or 1)))
    
    # Normalize priority
    priority_raw = (score_obj.get("priority") or "medium").lower()
    if priority_raw.startswith("critic"):
        priority = "high"
    else:
        priority = priority_raw if priority_raw in ("low", "medium", "high") else "medium"
    
    # Get reasons (list)
    score_reasons = score_obj.get("reasons", [])
    if not isinstance(score_reasons, list):
        reason_str = score_obj.get("reason", "")
        score_reasons = [reason_str] if reason_str else []
    
    # Step 3: Summarize
    try:
        summ_raw = summarize_email_tool(json.dumps({"email": email.body}))
        summ_obj = json.loads(summ_raw)
        summary = summ_obj.get("summary", "(summary unavailable)")
    except Exception:
        summary = "(summary unavailable)"

    # Step 3.5: Store contact memory and apply sender-aware priority influence
    try:
        from utils.persistent_memory import register_contact_interaction

        contact = register_contact_interaction(
            email_dict.get("from"),
            classification=classification,
            subject=email.subject,
            summary=summary,
            importance_score=score_value,
            name=email.sender,
        )
        contact_category = (contact.get("category") or "").strip().lower()
        contact_importance = int(contact.get("importance_score", 0) or 0)
        if contact_importance > score_value:
            score_value = contact_importance
        if contact_category == "investor":
            priority = "high"
            score_reasons.append("Known investor contact from memory")
        elif contact_category == "customer":
            priority = "high"
            score_reasons.append("Known customer contact from memory")
        elif contact_category in ("lead", "partner") and priority == "low":
            priority = "medium"
            score_reasons.append(f"Known {contact_category} contact from memory")
    except Exception:
        pass
    
    # Step 4: Recommend action
    try:
        from decision_engine import load_preferences
        user_preferences = load_preferences()
        recommendation = recommend_action(
            email=email_dict,
            classification=classification,
            score_data=score_obj,
            summary=summary,
            preferences=user_preferences
        )
    except Exception:
        # Fallback recommendation if decision_engine fails
        recommendation = {
            "action": "follow_up",
            "priority": priority,
            "adjusted_priority": priority,
            "adjustment_reason": "No preferences applied due to fallback path.",
            "confidence": 50,
            "reasons": ["Unable to generate recommendation"]
        }
    
    # Build response
    response_data = {
        "classification": classification,
        "score": score_value,
        "priority": priority,
        "score_reasons": score_reasons,
        "summary": summary,
        "recommended_action": RecommendationModel(
            action=recommendation.get("action", "follow_up"),
            priority=recommendation.get("priority", priority),
            adjusted_priority=recommendation.get("adjusted_priority", recommendation.get("priority", priority)),
            adjustment_reason=recommendation.get("adjustment_reason", "No preference-based adjustment available."),
            confidence=recommendation.get("confidence", 50),
            reasons=recommendation.get("reasons", [])
        )
    }
    
    # Save decision to persistent memory
    try:
        from utils.persistent_memory import save_decision
        decision_to_save = {
            "action": recommendation.get("action", "follow_up"),
            "priority": recommendation.get("priority", priority),
            "adjusted_priority": recommendation.get("adjusted_priority", recommendation.get("priority", priority)),
            "adjustment_reason": recommendation.get("adjustment_reason", ""),
            "confidence": recommendation.get("confidence", 50),
            "reasons": recommendation.get("reasons", [])
        }
        save_decision(
            email_id=None,  # auto-generate ID from summary
            classification=classification,
            score=score_value,
            summary=summary,
            decision=decision_to_save
        )
    except Exception:
        # Silently ignore persistence errors to avoid breaking the response
        pass
    
    return AnalyzeResponse(**response_data)


@router.get("/emails", response_model=EmailsResponse)
async def get_emails(top: int = Query(10, description="Number of emails to fetch"), _=Depends(_require_api_key)):
    """Fetch recent emails and run classification, scoring and summarization."""
    try:
        from agents.react_agent import fetch_emails, classify_email_tool, score_email_tool, summarize_email_tool
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"tools not available: {e}")

    raw = fetch_emails(f"top={top}")
    try:
        emails = json.loads(raw)
    except Exception:
        raise HTTPException(status_code=500, detail="failed to parse emails")

    processed = []
    for e in emails:
        body = e.get("body", "")
        sender = e.get("from", "")

        # classify
        try:
            cls_raw = classify_email_tool(json.dumps({"email": body}))
            cls = json.loads(cls_raw)
        except Exception:
            cls = {"category": "Spam", "urgency": "Low", "sentiment": "Neutral", "intent": "No clear intent detected", "confidence": "0.0"}

        classification = {
            "category": cls.get("category", "Spam"),
            "urgency": cls.get("urgency", "Low"),
            "sentiment": cls.get("sentiment", "Neutral"),
            "intent": cls.get("intent", "No clear intent detected"),
            "confidence": str(cls.get("confidence", "0.0"))
        }

        # score
        try:
            score_raw = score_email_tool(json.dumps({"email": body, "category": classification["category"], "urgency": classification["urgency"], "sentiment": classification["sentiment"]}))
            score = json.loads(score_raw)
        except Exception:
            score = {"score": 1, "priority": "low", "reasons": ["scoring unavailable"]}

        # normalize to new explainable format: score (0-100), priority (low/medium/high), reasons (list)
        # handle both new format and legacy 1-10 format for backward compatibility
        score_value = score.get("score") or score.get("impact_score")
        if isinstance(score_value, int) and score_value <= 10:
            # convert from 1-10 scale to 0-100
            score_value = int((score_value - 1) * 10) if score_value >= 1 else 0
        score_value = max(0, min(100, int(score_value or 1)))
        
        # normalize priority to lowercase
        priority_raw = (score.get("priority") or "medium").lower()
        if priority_raw.startswith("critic"):
            priority_norm = "high"
        else:
            priority_norm = priority_raw if priority_raw in ("low", "medium", "high") else "medium"
        
        # get reasons (list) or convert reason (string) to list
        reasons = score.get("reasons", [])
        if not isinstance(reasons, list):
            reason_str = score.get("reason", "")
            reasons = [reason_str] if reason_str else []
        
        score_safe = {
            "score": score_value,
            "priority": priority_norm,
            "reasons": reasons
        }

        # summarize
        try:
            summ_raw = summarize_email_tool(json.dumps({"email": body, "id": e.get("id")}))
            summ = json.loads(summ_raw)
        except Exception:
            summ = {"summary": "(summary unavailable)", "key_points": [], "action_items": [], "business_impact": "Impact unknown due to summarization failure."}

        summary_safe = {
            "summary": summ.get("summary", "(summary unavailable)"),
            "key_points": summ.get("key_points", []) or [],
            "action_items": summ.get("action_items", []) or [],
            "business_impact": summ.get("business_impact", "")
        }

        try:
            from utils.persistent_memory import register_contact_interaction
            from decision_engine import load_preferences, recommend_action

            contact = register_contact_interaction(
                sender,
                classification=classification["category"],
                subject=e.get("subject"),
                summary=summary_safe["summary"],
                importance_score=score_value,
                name=sender,
            )
            contact_category = (contact.get("category") or "").lower()
            contact_importance = int(contact.get("importance_score", 0) or 0)
            if contact_importance > score_value:
                score_value = contact_importance
            if contact_category == "investor":
                priority_norm = "high"
                reasons.append("Known investor contact from memory")
            elif contact_category == "customer":
                priority_norm = "high"
                reasons.append("Known customer contact from memory")
            elif contact_category in ("lead", "partner") and priority_norm == "low":
                priority_norm = "medium"
                reasons.append(f"Known {contact_category} contact from memory")
        except Exception:
            pass

        try:
            from decision_engine import load_preferences, recommend_action

            recommendation = recommend_action(
                email={
                    "subject": e.get("subject"),
                    "body": e.get("body"),
                    "from": e.get("from"),
                },
                classification=classification["category"],
                score_data=score_safe,
                summary=summary_safe["summary"],
                preferences=load_preferences(),
            )
        except Exception:
            recommendation = {
                "action": "follow_up",
                "priority": priority_norm,
                "adjusted_priority": priority_norm,
                "adjustment_reason": "Fallback recommendation",
                "confidence": 50,
                "reasons": reasons[:3] or ["Unable to generate recommendation"],
            }

        email_model = {
            "id": e.get("id"),
            "from": e.get("from"),
            "subject": e.get("subject"),
            "body": e.get("body"),
            "date": e.get("date")
        }

        processed_item = {
            "email": email_model,
            "classification": classification,
            "score": score_safe,
            "summary": summary_safe,
            "recommended_action": recommendation,
        }
        processed.append(processed_item)

    return {"count": len(processed), "items": processed}


@router.get("/brief", response_model=BriefResponse)
async def get_brief(top_n: int = Query(3, description="Number of top emails to include"), _=Depends(_require_api_key)):
    """Return daily founder brief (top N)."""
    try:
        from agents.react_agent import generate_brief_tool
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"tool not available: {e}")

    out_raw = generate_brief_tool(json.dumps({"top_n": top_n}))
    try:
        out = json.loads(out_raw)
    except Exception:
        raise HTTPException(status_code=500, detail="failed to parse brief output")

    items = []
    for it in out.get("items", []):
        impact = it.get("impact") or {"score": 1, "priority": "low", "reasons": []}
        summary = it.get("summary") or {"summary": "", "key_points": [], "action_items": []}
        
        # normalize impact to new format
        score_value = impact.get("score") or impact.get("impact_score")
        if isinstance(score_value, int) and score_value <= 10:
            # convert from 1-10 scale to 0-100
            score_value = int((score_value - 1) * 10) if score_value >= 1 else 0
        score_value = max(0, min(100, int(score_value or 1)))
        
        priority_raw = (impact.get("priority") or "medium").lower()
        if priority_raw.startswith("critic"):
            priority_norm = "high"
        else:
            priority_norm = priority_raw if priority_raw in ("low", "medium", "high") else "medium"
        
        reasons = impact.get("reasons", [])
        if not isinstance(reasons, list):
            reason_str = impact.get("reason", "")
            reasons = [reason_str] if reason_str else []
        
        item = {
            "id": it.get("id"),
            "subject": it.get("subject"),
            "from": it.get("from"),
            "impact": {"score": score_value, "priority": priority_norm, "reasons": reasons},
            "summary": {
                "summary": summary.get("summary", ""),
                "key_points": summary.get("key_points", []) or [],
                "action_items": summary.get("action_items", []) or [],
                "business_impact": summary.get("business_impact", "")
            }
        }
        items.append(item)

    top_priorities = []
    for tp in out.get("top_priorities", []) or []:
        tp_impact = tp.get("impact") or {}
        tp_score = tp_impact.get("score") or tp_impact.get("impact_score")
        if isinstance(tp_score, int) and tp_score <= 10:
            tp_score = int((tp_score - 1) * 10) if tp_score >= 1 else 0
        tp_score = max(0, min(100, int(tp_score or 0)))

        tp_priority_raw = (tp_impact.get("priority") or "medium").lower()
        if tp_priority_raw.startswith("critic"):
            tp_priority = "high"
        else:
            tp_priority = tp_priority_raw if tp_priority_raw in ("low", "medium", "high") else "medium"

        top_priorities.append({
            "id": tp.get("id"),
            "subject": tp.get("subject"),
            "from": tp.get("from"),
            "why_it_matters": tp.get("why_it_matters", ""),
            "impact": {
                "score": tp_score,
                "priority": tp_priority,
                "reasons": tp_impact.get("reasons", []) if isinstance(tp_impact.get("reasons", []), list) else []
            }
        })

    brief_out = {
        "top_count": out.get("top_count", len(items)),
        "items": items,
        "note": out.get("note"),
        "persisted_summaries_count": out.get("persisted_summaries_count"),
        "top_priorities": top_priorities,
        "risks_alerts": out.get("risks_alerts", []) or [],
        "opportunities": out.get("opportunities", []) or [],
        "suggested_action_plan": out.get("suggested_action_plan", []) or [],
        "key_insights": out.get("key_insights", []) or [],
        "trends": out.get("trends", []) or [],
        "red_flags": out.get("red_flags", []) or [],
        "strategic_insights": out.get("strategic_insights", []) or [],
        "growth_signals": out.get("growth_signals", []) or [],
    }
    return brief_out


@router.post("/reply")
async def post_reply(payload: ReplyRequest = Body(...), _=Depends(_require_api_key)):
    """Generate a reply for an email. Expects JSON with keys: email, category, sentiment, id (optional)."""
    try:
        from agents.react_agent import generate_reply_tool
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"tool not available: {e}")

    email = payload.email
    category = payload.category or ""
    sentiment = payload.sentiment or "Neutral"
    mode = payload.mode or ""
    sender = payload.sender or ""
    if not email:
        raise HTTPException(status_code=400, detail="missing email in request body")

    inp = {"email": email, "category": category, "sentiment": sentiment, "mode": mode, "sender": sender}
    if payload.id:
        inp["id"] = payload.id

    reply = generate_reply_tool(json.dumps(inp))
    return {"reply": reply}


@router.get("/auth/google/login")
async def google_oauth_login(_=Depends(_require_api_key)):
    """Redirect user to Google OAuth consent screen.

    Requires environment variables:
    - GOOGLE_CLIENT_ID
    - GOOGLE_REDIRECT_URI

    Requests scopes: Gmail readonly and compose.
    Returns a redirect response to Google's OAuth endpoint.
    """
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise HTTPException(status_code=500, detail="GOOGLE_CLIENT_ID or GOOGLE_REDIRECT_URI not configured")

    scopes = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
    ]

    base = "https://accounts.google.com/o/oauth2/v2/auth"
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(scopes),
        "access_type": "offline",
        "prompt": "consent",
    }

    # Build query string safely
    from urllib.parse import urlencode

    url = f"{base}?{urlencode(params)}"
    return RedirectResponse(url)


@router.get("/auth/google/callback")
async def google_oauth_callback(code: str = Query(...), state: str = Query(None)):
    """Handle Google OAuth callback.

    Exchange authorization code for access_token and refresh_token.
    Stores tokens in memory.

    Query params:
    - code: Authorization code from Google
    - state: Optional state param for CSRF protection

    Redirects to frontend with success status.
    """
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")

    if not client_id or not client_secret or not redirect_uri:
        raise HTTPException(
            status_code=500,
            detail="GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, or GOOGLE_REDIRECT_URI not configured"
        )

    # Exchange code for tokens
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            response.raise_for_status()
            tokens = response.json()
    except Exception as e:
        error_url = f"{frontend_url}?gmail_error={str(e)}"
        return RedirectResponse(url=error_url, status_code=302)

    # Extract tokens
    access_token = tokens.get("access_token")
    refresh_token = tokens.get("refresh_token")
    expires_in = tokens.get("expires_in")

    if not access_token:
        error_url = f"{frontend_url}?gmail_error=No access_token received"
        return RedirectResponse(url=error_url, status_code=302)

    # Store tokens in memory (use a simple user ID or session ID)
    user_id = "default_user"  # In production, use actual user ID from JWT or session
    token_data = {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": expires_in,
        "token_type": tokens.get("token_type", "Bearer"),
    }
    store_oauth_tokens(user_id, token_data)

    # Redirect back to frontend with success
    success_url = f"{frontend_url}?gmail_connected=true"
    return RedirectResponse(url=success_url, status_code=302)


@router.post("/auth/google/refresh")
async def refresh_google_token(user_id: str = Query("default_user"), _=Depends(_require_api_key)):
    """Refresh Google OAuth access token using refresh_token.

    Query params:
    - user_id: User ID for token lookup (defaults to "default_user")

    Returns refreshed token data or error if refresh fails.
    """
    tokens = await refresh_oauth_token(user_id)
    
    if not tokens:
        raise HTTPException(
            status_code=401,
            detail="Token refresh failed. User may need to re-authenticate."
        )
    
    return {
        "status": "success",
        "message": "Token refreshed successfully",
        "access_token": tokens.get("access_token"),
        "expires_in": tokens.get("expires_in"),
        "expires_at": tokens.get("expires_at"),
    }


@router.post("/gmail/create-draft", response_model=GmailDraftResponse)
async def create_gmail_draft(payload: GmailDraftRequest = Body(...), _=Depends(_require_api_key)):
    """Create a Gmail draft message.

    Uses stored OAuth token to authenticate with Gmail API.
    Requires:
    - Stored access_token in token storage
    - Gmail API enabled in Google Cloud project

    Request body:
    - to: Recipient email address
    - subject: Email subject line
    - body: Email body (plain text)
    - user_id: User ID for token lookup (defaults to "default_user")

    Automatically refreshes token if expired and retries.
    Returns draft_id and success status.
    """
    from utils.gmail_draft import create_gmail_draft as build_draft
    import httpx

    # Get stored access token
    user_id = payload.user_id or "default_user"
    tokens = get_oauth_tokens(user_id)
    if not tokens or not tokens.get("access_token"):
        raise HTTPException(
            status_code=401,
            detail=f"No access_token found for user {user_id}. Please authenticate via /api/auth/google/login first."
        )

    # Build the draft message
    try:
        draft_data = build_draft(payload.to, payload.subject, payload.body)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to build draft message: {str(e)}"
        )

    # Helper function to call Gmail API
    async def call_gmail_api(access_token: str) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
                json={
                    "message": {
                        "raw": draft_data["raw"]
                    }
                },
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
            )
            response.raise_for_status()
            return response.json()

    # Call Gmail API (with automatic retry on 401)
    access_token = tokens["access_token"]
    retry_count = 0
    max_retries = 1
    
    while retry_count <= max_retries:
        try:
            result = await call_gmail_api(access_token)
            break  # Success, exit loop
        except httpx.HTTPStatusError as e:
            # If 401 (Unauthorized) and we haven't retried yet, try to refresh token
            if e.response.status_code == 401 and retry_count < max_retries:
                refreshed_tokens = await refresh_oauth_token(user_id)
                if refreshed_tokens and refreshed_tokens.get("access_token"):
                    access_token = refreshed_tokens["access_token"]
                    retry_count += 1
                    continue  # Retry with new token
                else:
                    raise HTTPException(
                        status_code=401,
                        detail="Token expired and refresh failed. Please re-authenticate."
                    )
            
            # Other HTTP errors
            error_detail = "Failed to create draft"
            try:
                error_body = e.response.json()
                error_detail = error_body.get("error", {}).get("message", error_detail)
            except Exception:
                pass
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Gmail API error: {error_detail}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to call Gmail API: {str(e)}"
            )

    draft_id = result.get("id")
    return GmailDraftResponse(
        status="success",
        message=f"Draft created successfully",
        draft_id=draft_id,
        to=payload.to,
        subject=payload.subject,
    )
