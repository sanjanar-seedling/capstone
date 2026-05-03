# Founders Intelligence Agent - Demo Guide

## 🎯 Demo Overview
**Purpose**: AI-powered email intelligence system that helps startup founders automatically prioritize and analyze incoming emails.

**Duration**: ~10-15 minutes

---

## 📋 Pre-Demo Checklist

### 1. **Setup Requirements**
```bash
# Terminal 1: Start FastAPI Server
cd /Users/rsanjana/Desktop/capstone_founders_inelligence_agent
source .venv/bin/activate
python3 main.py serve
# Wait for: INFO: Uvicorn running on http://127.0.0.1:8000
```

```bash
# Terminal 2: Use the API from curl, Postman, or your own frontend
cd /Users/rsanjana/Desktop/capstone_founders_inelligence_agent
source .venv/bin/activate
# Example: curl http://127.0.0.1:8000/api/health
```

### 2. **Environment Setup**
- Create `.env` file with:
  ```
  GOOGLE_API_KEY=your_google_api_key_here
  SEND_EMAILS=false
  APP_NAME=Founders Intelligence Agent
  PORT=8000
  ```

---

## 🎬 Demo Flow (10-15 minutes)

### **Competition Demo Mode (under 2 minutes)**

Run the compact scenario:
```bash
python3 demo.py competition
```

Use these three emails:
- Investor: funding deadline in two weeks
- Customer: dashboard outage blocking operations
- Lead: demo request with pricing question

Fast story to tell:
1. Show dashboard with the 3 emails.
2. Show AI prioritization: investor first, customer second, lead third.
3. Click each item and read the explanation card.
4. Show suggested action.
5. Generate reply.
6. Create Gmail draft.

Key line to use: "The app turns three emails into a prioritized action list, a reply, and a Gmail draft in under two minutes."

### **Part 1: Introduction (1-2 min)**

**Say**: "This is an AI email intelligence system built for startup founders. It automatically analyzes incoming emails and recommends actions based on business impact."

**Key Problem**: Founders get overwhelmed with emails from investors, customers, and sales. They need to prioritize fast.

**Our Solution**: Real-time email classification, scoring, and smart recommendations.

---

### **Part 2: Show the Web UI (2-3 min)**

**Navigate to**: http://localhost:8501

**Point out the interface**:
- Clean, intuitive dashboard
- Three main action buttons: "Fetch Emails", "Generate Founder Brief", "Clear"
- Email results table with key metrics

---

### **Part 3: Demo Feature 1 - Fetch & Display Emails (2-3 min)**

**Click**: "Fetch Emails" button

**What happens**:
- System loads 50 sample emails from database
- Each email is processed through AI pipeline
- Results displayed in a table

**Explain the table columns**:
```
ID        | Category         | Score | Priority | Summary
----------|------------------|-------|----------|--------
1         | Investor         | 92    | High     | "Investment offer ready..."
2         | Customer Issue   | 87    | High     | "Dashboard outage blocking..."
3         | Sales            | 45    | Low      | "Interested in pricing..."
```

**Talking Points**:
- **Category**: AI classifies into 6 types (Investor, Customer Issue, Sales, Partnership, Internal, Spam)
- **Score**: Business impact (1-10 scale)
- **Priority**: High/Medium/Low based on urgency and sentiment
- **Summary**: AI-generated concise summary of email content

---

### **Part 4: Demo Feature 2 - Email Classification (2 min)**

**Show the classification logic**:
- **Investor emails** → detected because of keywords like "funding", "closing", "terms", "investment"
- **Customer Issue** → detected from urgent language like "outage", "blocking", "broken", negative sentiment
- **Sales** → pricing requests, product interest
- **Spam** → irrelevant or low-value emails

**Example**:
```
Email: "We're ready to invest $500k in your company. Can we discuss terms?"
AI Output:
{
  "category": "Investor",
  "urgency": "High",
  "sentiment": "Positive",
  "intent": "Finalize investment terms",
  "confidence": 0.92
}
```

---

### **Part 5: Demo Feature 3 - Impact Scoring (2 min)**

**Explain the scoring rules**:

1. **Investor Communications** → Score 9-10 (Critical)
   - Any funding/closing signals = top priority
   
2. **Customer Issues** → Score 7-9 (High)
   - Revenue risk, outages, complaints
   
3. **Sales Opportunities** → Score 6-8 (Medium-High)
   - Positive leads with potential
   
4. **Internal/Spam** → Score 1-5 (Low-Medium)

**Example Scores**:
```
"Customer dashboard is down" → Impact: 9 (Critical - revenue blocking)
"Pricing inquiry from prospect" → Impact: 6 (High - sales opportunity)
"Team lunch tomorrow" → Impact: 2 (Low - internal FYI)
```

---

### **Part 6: Demo Feature 4 - AI Summaries (1 min)**

**Show the Summary column**:
- Raw emails are often long and noisy
- AI extracts key points (1-2 sentences)
- Founders get instant understanding without reading full email

**Example**:
```
Raw: "Following up on our conversation last week... [5 paragraphs] ...looking forward to your response"
AI Summary: "Follow-up on investment discussion. Investor ready to move forward pending terms confirmation."
```

---

### **Part 7: Demo Feature 5 - Generate Founder Brief (2-3 min)**

**Click**: "Generate Founder Brief" button

**What happens**:
- System analyzes all 50 emails
- Extracts top 3 most important emails
- Creates executive summary for founder

**Explain**:
```
FOUNDER BRIEF
=============
1. [CRITICAL] Investor Ready to Close
   Score: 10/10
   Action: Schedule terms discussion immediately
   
2. [URGENT] Customer Outage Blocking Revenue
   Score: 9/10
   Action: Escalate to engineering + customer service
   
3. [FOLLOW-UP] Major Customer Expansion Opportunity
   Score: 8/10
   Action: Schedule follow-up call
```

**Talking Point**: "This is what a founder needs to see in 2 minutes instead of reading 50 emails."

---

### **Part 8: Demo Feature 6 - Smart Replies (1-2 min)**

**Optional - via API or code demo**:

Show how the system can generate context-aware replies:

```
INVESTOR EMAIL:
"We're ready to close. Final terms needed this week."

AI-GENERATED REPLY:
"Thanks for moving fast. We're aligned on momentum.
Please send latest terms; I'll review today and
schedule closing call for tomorrow."

TONE: Confident, strategic, action-oriented
```

**Explain**:
- Different tone for each category (Investor ≠ Customer)
- Keeps reply under 120 words
- Pushes conversation forward with concrete next steps

---

### **Part 9: Demo Feature 7 - Decision Engine & Preferences (1 min)**

**Explain the workflow**:
```
Raw Email
   ↓
Classify (Investor/Customer/etc)
   ↓
Score Impact (1-10)
   ↓
Load User Preferences
   ↓
Adjust Priority
   ↓
Recommend Action + Confidence
```

**Example**:
```
User Preference: "I prioritize investors over sales leads"

Email: Sales opportunity
Original Score: 7 (High)
After Preference: 5 (Medium)
Reason: Deprioritized per user preference for investors
```

---

### **Part 10: Show Memory System (1 min)**

**Point to**: `data/memory.json`

**Explain**:
```
{
  "preferences": {
    "prioritize_investors": true,
    "ignore_sales": false,
    "respond_to_customers": true
  },
  "decisions": [
    {
      "email_id": "1",
      "action": "follow_up",
      "confidence": 92,
      "timestamp": "2026-05-01T10:30:00"
    }
  ]
}
```

**Talking Point**: "The system learns from founder decisions over time and adjusts recommendations."

---

## 🏗️ Technical Architecture (Optional - for technical audience)

**Show the pipeline**:
```
FastAPI Server (REST API)
    ↓
LangChain ReAct Agent
    ↓
Google Gemini AI
    ↓
Tool Execution Layer
    ├── Email Classifier
    ├── Impact Scorer
    ├── Summarizer
    ├── Smart Reply Generator
    └── Decision Engine
    ↓
Persistent Memory (JSON)
```

---

## 🔌 API Endpoints Reference

**For power users / developers**:

```bash
# Health check
curl http://localhost:8000/api/health

# Analyze single email
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "email": {
      "subject": "Investment interested",
      "body": "We want to invest in your company. When can we meet?",
      "sender": "investor@example.com"
    }
  }'

# Get founder brief
curl http://localhost:8000/api/brief

# Generate smart reply
curl -X POST http://localhost:8000/api/reply \
  -H "Content-Type: application/json" \
  -d '{
    "email": {...},
    "category": "Investor"
  }'
```

---

## ❓ FAQ During Demo

**Q: How does it know what's urgent?**
A: Combines NLP + keyword detection + business rules. Keywords like "urgent", "deadline", "down", "outage" + sentiment analysis + email category rules.

**Q: What if Gmail API keys aren't set?**
A: Currently uses sample emails for demo. For production, can integrate Gmail API to fetch real emails.

**Q: How accurate is the AI?**
A: Confidence scores show uncertainty. High score (>0.9) = very confident. Lower scores indicate ambiguous emails.

**Q: Can I customize categories?**
A: Yes - modify the categories in `tools/email_classifier.py` PROMPT_TEMPLATE.

**Q: Does it actually send emails?**
A: No - demo mode only (`SEND_EMAILS=false`). Set to `true` to enable.

---

## 🎁 Key Takeaways to Emphasize

1. **Automated Triage**: AI classifies 50 emails in seconds
2. **Smart Prioritization**: Founders focus on what matters (investors, critical issues)
3. **Time Savings**: 2-minute brief vs 1 hour reading emails
4. **Context-Aware Replies**: AI generates personalized responses
5. **Learnable**: System adapts to founder preferences over time
6. **Enterprise Ready**: REST APIs, secure authentication, persistent storage

---

## ⏱️ Timing Breakdown

- Introduction: 1-2 min
- Feature demos: 10-12 min
- Q&A: 2-3 min
- **Total: 13-17 minutes**

---

## 📸 Screenshots to Highlight

1. Email table with classifications
2. Impact scores heat map
3. Founder brief summary
4. Decision engine workflow
5. API endpoint responses

---

## 🚀 Next Steps

**After demo, discuss**:
- Integration with real Gmail/Outlook
- Custom email routing rules
- Team collaboration features
- Mobile app version
- Multi-language support
