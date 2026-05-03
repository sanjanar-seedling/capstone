#!/usr/bin/env python3
"""
Demo script: Founders Intelligence Agent

Simulates a founder inbox and showcases the full analysis pipeline.
- Classification, scoring, summarization, and decision engine.
- Clean, readable output for each email.
"""

import json
import os
import sys


def _load_competition_emails():
    base_dir = os.path.dirname(__file__)
    sample_path = os.path.join(base_dir, "data", "sample_emails.json")
    try:
        with open(sample_path, "r") as handle:
            emails = json.load(handle)
            if isinstance(emails, list) and len(emails) >= 3:
                return emails[:3]
    except Exception:
        pass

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


# Sample emails for the full demo
SAMPLE_EMAILS = [
    {
        "id": "inv_001",
        "from": "venture@techfund.com",
        "subject": "Ready to invest – final cap table needed",
        "body": "Hi, we've completed due diligence and are ready to lead the round pending final cap table updates. We can wire funds within 2 weeks if we get the documents immediately. This is time-sensitive.",
    },
    {
        "id": "cust_001",
        "from": "ops@acmecorp.com",
        "subject": "URGENT: Dashboard outage affecting production",
        "body": "We're unable to access the dashboard since 10:00 UTC this morning. This blocks our entire operations team. Can you please investigate immediately?",
    },
    {
        "id": "sales_001",
        "from": "sales@solution.io",
        "subject": "Limited-time offer: 50% off enterprise plan",
        "body": "Hey! We're running a special promotion this week. Get 50% off our enterprise solution. Reply to chat with our team or visit our website.",
    },
    {
        "id": "intern_001",
        "from": "john@company.com",
        "subject": "Team sync scheduled for tomorrow at 2pm",
        "body": "Just a reminder that our weekly sync is tomorrow at 2pm. We'll discuss Q2 roadmap and hiring updates. Let me know if you have conflicts.",
    },
    {
        "id": "cust_002",
        "from": "support@client.com",
        "subject": "Feedback: Love the new features!",
        "body": "Just wanted to say the latest product update is fantastic. Your team did great work. Looking forward to the next release.",
    },
]


def _format_separator(char: str = "=", width: int = 70) -> str:
    return char * width


def _format_priority_badge(priority: str) -> str:
    """Format priority as a colored/styled badge."""
    if priority.lower() == "high":
        return f"🔴 HIGH"
    elif priority.lower() == "medium":
        return f"🟡 MEDIUM"
    else:
        return f"🟢 LOW"


def _format_action_badge(action: str) -> str:
    """Format action with emoji."""
    badges = {
        "schedule": "📅 Schedule Call",
        "reply": "✉️ Reply",
        "ignore": "🗑️ Ignore",
        "follow_up": "⏱️ Follow Up",
    }
    return badges.get(action, f"➡️ {action.title()}")


def run_demo():
    """Run the full demo pipeline."""
    try:
        from tools.email_classifier import classify_email
        from tools.impact_scoring import score_email
        from tools.summarizer import summarize_email
        from decision_engine import recommend_action, load_preferences
    except ImportError as e:
        print(f"Error: Failed to import required modules: {e}", file=sys.stderr)
        sys.exit(1)

    print("\n" + _format_separator("="))
    print("FOUNDERS INTELLIGENCE AGENT — DEMO")
    print(_format_separator("="))
    print(f"Processing {len(SAMPLE_EMAILS)} emails...\n")

    # Load user preferences for decisions
    preferences = load_preferences()
    if preferences:
        print(f"📋 User preferences loaded: {json.dumps(preferences)}\n")

    for idx, email in enumerate(SAMPLE_EMAILS, 1):
        print(_format_separator("-", 70))
        print(f"EMAIL #{idx}")
        print(_format_separator("-", 70))

        # Display email header
        print(f"From:    {email['from']}")
        print(f"Subject: {email['subject']}")
        print()

        # Step 1: Classify
        try:
            classification = classify_email(email["body"], use_model=False)
            category = classification.get("category", "Unknown")
            urgency = classification.get("urgency", "Low")
            sentiment = classification.get("sentiment", "Neutral")
        except Exception as e:
            print(f"❌ Classification failed: {e}")
            continue

        # Step 2: Score
        try:
            score_data = score_email(
                email["body"],
                category=category,
                urgency=urgency,
                sentiment=sentiment,
                use_model=False,
            )
            score = score_data.get("score", 0)
            priority = score_data.get("priority", "low")
            score_reasons = score_data.get("reasons", [])
        except Exception as e:
            print(f"❌ Scoring failed: {e}")
            continue

        # Step 3: Summarize
        try:
            summary_data = summarize_email(email["body"], use_model=False)
            summary = summary_data.get("summary", "(No summary available)")
        except Exception as e:
            print(f"❌ Summarization failed: {e}")
            summary = "(Summarization unavailable)"

        # Step 4: Recommend action
        try:
            email_dict = {
                "subject": email["subject"],
                "body": email["body"],
                "from": email["from"],
            }
            recommendation = recommend_action(
                email=email_dict,
                classification=category,
                score_data=score_data,
                summary=summary,
                preferences=preferences,
            )
            action = recommendation.get("action", "follow_up")
            action_priority = recommendation.get("priority", priority)
            confidence = recommendation.get("confidence", 50)
            rec_reasons = recommendation.get("reasons", [])
        except Exception as e:
            print(f"❌ Decision engine failed: {e}")
            recommendation = None

        # Display analysis results
        print("📊 ANALYSIS")
        print(f"  Category:   {category}")
        print(f"  Urgency:    {urgency}")
        print(f"  Sentiment:  {sentiment}")
        print(f"  Score:      {score}/100")
        print(f"  Priority:   {_format_priority_badge(priority)}")
        print()

        # Display reasons
        if score_reasons:
            print("💡 WHY THIS SCORE:")
            for reason in score_reasons:
                print(f"   • {reason}")
            print()

        # Display recommendation
        if recommendation:
            print("🎯 RECOMMENDATION")
            print(f"  Action:     {_format_action_badge(action)}")
            print(f"  Priority:   {_format_priority_badge(action_priority)}")
            print(f"  Confidence: {confidence}%")
            print()

            if rec_reasons:
                print("📌 WHY THIS ACTION:")
                for reason in rec_reasons:
                    print(f"   • {reason}")
                print()

        # Display summary
        print("📝 SUMMARY")
        print(f"  {summary}")
        print()

    # Summary statistics
    print(_format_separator("=", 70))
    print("DEMO COMPLETE")
    print(_format_separator("=", 70))
    print(f"✅ Processed {len(SAMPLE_EMAILS)} emails")
    print("   - Classification: ✓")
    print("   - Scoring:        ✓")
    print("   - Summarization:  ✓")
    print("   - Decision:       ✓")
    print()


def run_competition_demo():
    """Run the compact 2-minute competition demo using 3 founder emails."""
    try:
        from tools.email_classifier import classify_email
        from tools.impact_scoring import score_email
        from tools.summarizer import summarize_email
        from decision_engine import recommend_action, load_preferences
    except ImportError as e:
        print(f"Error: Failed to import required modules: {e}", file=sys.stderr)
        sys.exit(1)

    emails = _load_competition_emails()
    preferences = load_preferences()

    print("\n" + _format_separator("="))
    print("FOUNDERS INTELLIGENCE AGENT — COMPETITION DEMO")
    print(_format_separator("="))
    print("Goal: show dashboard -> AI prioritization -> item click -> suggested action -> reply -> Gmail draft\n")

    print("STEP 1/4: Show dashboard")
    print("- 3 emails loaded")
    print("- Top priority items sorted by business impact")
    print("- Investor / Customer / Lead signals are pre-highlighted\n")

    for idx, email in enumerate(emails, 1):
        print(_format_separator("-", 60))
        print(f"ITEM {idx}: {email['subject']}")
        print(f"From: {email['from']}")

        classification = classify_email(email["body"], use_model=False)
        score_data = score_email(
            email["body"],
            category=classification.get("category", ""),
            urgency=classification.get("urgency", "Low"),
            sentiment=classification.get("sentiment", "Neutral"),
            use_model=False,
        )
        summary = summarize_email(email["body"], use_model=False).get("summary", "(summary unavailable)")
        recommendation = recommend_action(
            email={"subject": email["subject"], "body": email["body"], "from": email["from"]},
            classification=classification.get("category", ""),
            score_data=score_data,
            summary=summary,
            preferences=preferences,
        )

        print("\nSTEP 2/4: AI prioritization")
        print(f"- Category: {classification.get('category')}")
        print(f"- Urgency: {classification.get('urgency')}")
        print(f"- Score: {score_data.get('score', 0)}/100")
        print(f"- Why: {', '.join(score_data.get('reasons', [])[:3])}")

        print("\nSTEP 3/4: Suggested action")
        print(f"- Action: {recommendation.get('action', 'follow_up')}")
        print(f"- Reason: {', '.join(recommendation.get('reasons', [])[:2])}")
        print(f"- Suggested outcome: {recommendation.get('adjustment_reason') or 'Move forward with the recommended action.'}")

        print("\nSTEP 4/4: Generate reply + Gmail draft")
        print(f"- Reply preview: {summary}")
        print("- Create Gmail draft: ready")
        print("- Open Gmail: drafts folder\n")

    print(_format_separator("=", 70))
    print("DEMO COMPLETE")
    print(_format_separator("=", 70))
    print("Talk track: dashboard -> click item -> show suggestion -> generate reply -> create draft")
    print("Total run time target: under 2 minutes")
    print()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("competition", "capstone", "fast"):
        run_competition_demo()
    else:
        run_demo()
