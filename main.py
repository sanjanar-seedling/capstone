from dotenv import load_dotenv
import os
import json
from typing import List, Dict, Any

load_dotenv()

try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from services.api_service import router as api_router
    HAS_FASTAPI = True
except Exception:
    HAS_FASTAPI = False

if HAS_FASTAPI:
    app = FastAPI(title=os.getenv("APP_NAME", "Founders Intelligence Agent"))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix="/api")


def run_cli():
    print("Founders Intelligence Agent — CLI workflow\n")
    try:
        from agents.react_agent import fetch_emails, classify_email_tool, score_email_tool, summarize_email_tool, generate_brief_tool, generate_reply_tool
    except Exception as e:
        print("Required agent tools not available:", e)
        return

    base_dir = os.path.dirname(__file__)
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    processed_path = os.path.join(data_dir, "processed.json")

    def save_processed(items: List[Dict[str, Any]]):
        try:
            with open(processed_path, "w") as f:
                json.dump(items, f, indent=2)
            print(f"Saved processed results to {processed_path}\n")
        except Exception as ex:
            print("Failed to save processed results:", ex)

    # 1) Fetch emails
    print("1) Fetching emails...")
    try:
        raw = fetch_emails("top=50")
        emails = json.loads(raw)
        print(f"Fetched {len(emails)} emails")
    except Exception as e:
        print("Failed to fetch emails:", e)
        return

    # 2) Process each email
    print("\n2) Processing emails (classify → score → summarize) ...")
    processed = []
    for e in emails:
        eid = e.get("id")
        subj = e.get("subject")
        sender = e.get("from")
        body = e.get("body", "")

        # classify
        try:
            cls_raw = classify_email_tool(json.dumps({"email": body}))
            cls = json.loads(cls_raw)
        except Exception:
            cls = {"category": "Spam / Low Priority", "urgency": "Low", "sentiment": "Neutral", "confidence": "0.0"}

        # score
        try:
            score_raw = score_email_tool(json.dumps({"email": body, "category": cls.get("category", ""), "urgency": cls.get("urgency", "Low"), "sentiment": cls.get("sentiment", "Neutral")}))
            score = json.loads(score_raw)
        except Exception:
            score = {"impact_score": 1, "priority": "Low", "reason": "scoring failed"}

        # summarize
        try:
            summ_raw = summarize_email_tool(json.dumps({"email": body, "id": eid}))
            summ = json.loads(summ_raw)
        except Exception:
            summ = {"summary": "(summary unavailable)", "key_points": [], "action_items": []}

        processed_item = {"email": e, "classification": cls, "score": score, "summary": summ}
        processed.append(processed_item)

        # Print concise line for each
        print(f"- [{eid}] {subj} — from {sender}\n    category={cls.get('category')} priority={score.get('priority')} impact={score.get('impact_score')}\n    summary: {summ.get('summary') if isinstance(summ, dict) else summ}")

    # 3) Store results
    print("\n3) Storing results...")
    save_processed(processed)

    # 4) Generate founder brief
    print("4) Generating founder brief (top 3)...")
    try:
        brief_raw = generate_brief_tool(json.dumps({"top_n": 3}))
        brief = json.loads(brief_raw)
        print("\nFounder Brief:")
        print(json.dumps(brief, indent=2))
    except Exception as e:
        print("Failed to generate brief:", e)

    # 5) Allow reply generation
    print("\n5) Reply generation — choose an email id (or press Enter to skip):")
    try:
        ids = [it.get('email', {}).get('id') for it in processed]
        print("Available email ids:", ids)
        sel = input("Email id> ").strip()
        if sel:
            sel_item = next((it for it in processed if it.get('email', {}).get('id') == sel), None)
            if not sel_item:
                print("Email id not found")
            else:
                payload = {"email": sel_item.get('email', {}).get('body'), "category": sel_item.get('classification', {}).get('category', ''), "sentiment": sel_item.get('classification', {}).get('sentiment', 'Neutral'), "id": sel}
                reply = generate_reply_tool(json.dumps(payload))
                print("\nGenerated reply:\n")
                print(reply)
        else:
            print("Skipping reply generation.")
    except Exception as e:
        print("Reply generation failed:", e)

    print("\nWorkflow complete.")


if __name__ == "__main__":
    import sys
    if "serve" in sys.argv and HAS_FASTAPI:
        import uvicorn
        uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
    else:
        run_cli()
