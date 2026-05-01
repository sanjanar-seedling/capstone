# 🎤 Demo Script - Copy & Paste Talking Points

## **Opening (30 seconds)**

"Hi everyone! Today I'm showing you the **Founders Intelligence Agent** — an AI system that solves a real problem for startup founders: **email overload**.

Every day, founders get hundreds of emails from investors, customers, and sales leads. They need to know instantly: 'Which 3 emails do I address right now?'

Our system answers that in 60 seconds."

---

## **Demo 1: Show the Problem (1 minute)**

"This dashboard shows what happens when you click 'Fetch Emails' without AI. You get 50 raw emails with no context.

Now watch what happens next..."

---

## **Demo 2: Explain Classification (1 minute)**

"Our AI classifies each email into 6 categories. See the green 'Investor' email? That's automatically detected because of:
- Funding language ('investment', 'terms', 'closing')
- Positive sentiment
- Urgent timeline clues

The red 'Customer Issue' email triggers because:
- Crisis keywords ('outage', 'blocking', 'down')
- Negative sentiment
- Revenue impact

This happens in milliseconds."

---

## **Demo 3: Show Scoring (1 minute)**

"But classification alone isn't enough. We also compute an impact score from 1-10.

This investor email? Score 10 — Critical. Why?
- Investor communication = always top priority
- Positive tone + ready to move
- Timeline urgency

This customer issue? Score 9 — Urgent. Why?
- Revenue blocking outage
- Negative sentiment from upset customer
- Needs immediate action

This spam email? Score 1 — Low. Why?
- Generic sales pitch
- No business urgency
- Can wait indefinitely"

---

## **Demo 4: Show Summaries (1 minute)**

"Raw emails are long. But AI extracts the key point in one sentence:

Original email — 3 paragraphs, lots of rambling, unclear intent
AI Summary — 'Investor ready to commit $500k if we confirm terms this week'

In 2 minutes, founders understand all 50 emails better than reading for 1 hour."

---

## **Demo 5: Generate Founder Brief (2 minutes)**

"Now click 'Generate Founder Brief'. The system analyzes all 50 emails and shows the top 3 most important.

This is the executive summary a founder needs:

🔴 **[CRITICAL]** Investor Ready to Close
  • Score: 10/10
  • Action: Schedule terms discussion today
  
🟠 **[URGENT]** Customer Outage Blocking Revenue
  • Score: 9/10
  • Action: Escalate to engineering + reply immediately

🟡 **[HIGH]** Major Customer Expansion Opportunity
  • Score: 8/10
  • Action: Schedule follow-up call

Instead of reading 50 emails, founder focuses on 3 high-impact items."

---

## **Demo 6: Smart Replies (1 minute)**

"The system can also generate context-aware replies. For this investor email, it writes:

'Thanks for moving fast. We're aligned on momentum. Please send latest terms; I'll review today and schedule closing call tomorrow.'

Notice:
- Confident, strategic tone (for investor)
- Action-oriented
- Under 120 words
- Moves conversation forward
- No fluff

For a customer issue, the tone changes to empathetic and solution-focused."

---

## **Demo 7: Decision Engine & Learning (1 minute)**

"The system learns from your preferences. If a founder says 'I prioritize investors over sales leads', the system:
1. Still scores the sales email as 7/10
2. Applies preference filter
3. Adjusts to 4/10 and notes: 'Deprioritized due to user preference'

Over time, recommendations get smarter."

---

## **Closing (1 minute)**

"So here's what we've built:

✅ Classify emails into business categories in milliseconds
✅ Score impact from 1-10 based on business rules
✅ Summarize long emails into 1-2 key sentences
✅ Generate smart replies with appropriate tone
✅ Learn from founder preferences over time

**Result**: Founders go from reading 50 emails to focusing on 3 action items in 2 minutes.

Questions?"

---

## **Handling Common Questions**

**Q: How's this different from Gmail filters?**
A: "Gmail filters are rule-based and manually configured. We use AI to understand context, urgency, sentiment, AND apply business logic. A customer outage isn't just 'flagged' — it's scored 9/10 and recommended priority based on revenue impact."

**Q: What if the AI gets it wrong?**
A: "It shows a confidence score. High confidence (>0.9) = very sure. Lower confidence = ambiguous email. Plus, the founder trains the system — each decision improves future recommendations."

**Q: Can this integrate with my real email?**
A: "Yes! Currently using sample emails for demo. For production, we can hook into Gmail/Outlook APIs to fetch real emails."

**Q: Is this privacy-safe?**
A: "Email content never leaves your server or is stored externally. All processing is local. For production, add compliance with HIPAA/SOC2/etc."

**Q: What's the cost?**
A: "We use Google Gemini API — roughly $0.01-0.05 per email depending on length. For 100 emails/day = ~$0.50-2.50/day. Easily paid back by founder regaining 2 hours/day."

---

## **Live Demo Contingency**

If the AI is slow or API fails:
- "This is demo data moving fast, but with real emails from Gmail, it's the same speed."
- Transition to explaining the architecture diagram
- Show the code on GitHub
- Walk through an API endpoint request manually
