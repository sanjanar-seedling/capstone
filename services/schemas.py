from pydantic import BaseModel, Field
from typing import Optional


class EmailInput(BaseModel):
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body content")
    sender: Optional[str] = Field(None, description="Email sender address or name")


class AnalyzeRequest(BaseModel):
    email: EmailInput = Field(..., description="Email data to analyze")


class ReplyRequest(BaseModel):
    email: str = Field(..., description="Raw email body to reply to")
    category: Optional[str] = Field(None, description="Detected category (optional)")
    sentiment: Optional[str] = Field(None, description="Detected sentiment (optional)")
    mode: Optional[str] = Field(None, description="Workflow mode (investor, customer, sales)")
    sender: Optional[str] = Field(None, description="Email sender address or name")
    id: Optional[str] = Field(None, description="Optional email id to persist reply against")


class BriefRequest(BaseModel):
    top_n: int = Field(3, ge=1, le=50, description="Number of top emails to include in the brief")


# Response models


class ClassificationModel(BaseModel):
    category: str = Field(...)
    urgency: str = Field(...)
    sentiment: str = Field(...)
    intent: Optional[str] = Field(None)
    confidence: Optional[str] = Field(None)


class ScoreModel(BaseModel):
    score: int = Field(..., ge=0, le=100, description="Impact score (0-100)")
    priority: str = Field(..., description="Priority level (low/medium/high)")
    reasons: Optional[list[str]] = Field(default_factory=list, description="List of reasons for the score")


class SummaryModel(BaseModel):
    summary: str = Field(...)
    key_points: Optional[list[str]] = Field(default_factory=list)
    action_items: Optional[list[str]] = Field(default_factory=list)
    business_impact: Optional[str] = Field(None, description="Business impact on revenue, growth, or risk")


class EmailModel(BaseModel):
    id: Optional[str]
    from_: Optional[str] = Field(None, alias="from")
    subject: Optional[str]
    body: Optional[str]
    date: Optional[str]


class ProcessedItemModel(BaseModel):
    email: EmailModel
    classification: ClassificationModel
    score: ScoreModel
    summary: SummaryModel
    recommended_action: Optional["RecommendationModel"] = Field(None, description="Suggested action for the email")


class EmailsResponse(BaseModel):
    count: int
    items: list[ProcessedItemModel]


class BriefItemModel(BaseModel):
    id: Optional[str]
    subject: Optional[str]
    from_: Optional[str] = Field(None, alias="from")
    impact: ScoreModel
    summary: SummaryModel


class TopPriorityModel(BaseModel):
    id: Optional[str] = None
    subject: Optional[str] = None
    from_: Optional[str] = Field(None, alias="from")
    why_it_matters: str = Field(...)
    impact: Optional[ScoreModel] = None


class RiskAlertModel(BaseModel):
    subject: Optional[str] = None
    risk: str = Field(...)
    consequence_if_ignored: str = Field(...)


class OpportunityModel(BaseModel):
    subject: Optional[str] = None
    opportunity: str = Field(...)
    signal: str = Field(...)


class BriefResponse(BaseModel):
    top_count: int
    items: list[BriefItemModel]
    note: Optional[str]
    persisted_summaries_count: Optional[int] = None
    top_priorities: Optional[list[TopPriorityModel]] = Field(default_factory=list)
    risks_alerts: Optional[list[RiskAlertModel]] = Field(default_factory=list)
    opportunities: Optional[list[OpportunityModel]] = Field(default_factory=list)
    suggested_action_plan: Optional[list[str]] = Field(default_factory=list)
    key_insights: Optional[list[str]] = Field(default_factory=list)
    trends: Optional[list[str]] = Field(default_factory=list)
    red_flags: Optional[list[str]] = Field(default_factory=list)
    strategic_insights: Optional[list[str]] = Field(default_factory=list)
    growth_signals: Optional[list[str]] = Field(default_factory=list)


class ReplyResponse(BaseModel):
    reply: str


class RecommendationModel(BaseModel):
    action: str = Field(..., description="Recommended action (reply|ignore|schedule|follow_up)")
    priority: str = Field(..., description="Priority level (low|medium|high)")
    adjusted_priority: Optional[str] = Field(None, description="Priority after applying user preferences")
    adjustment_reason: Optional[str] = Field(None, description="Reason explaining preference influence on priority")
    confidence: int = Field(..., ge=0, le=100, description="Confidence in recommendation (0-100)")
    reasons: Optional[list[str]] = Field(default_factory=list, description="Reasons for the recommendation")


class AnalyzeResponse(BaseModel):
    classification: str = Field(..., description="Email category")
    score: int = Field(..., ge=0, le=100, description="Impact score (0-100)")
    priority: str = Field(..., description="Priority level")
    score_reasons: Optional[list[str]] = Field(default_factory=list, description="Reasons for the score")
    summary: str = Field(..., description="Email summary")
    recommended_action: RecommendationModel = Field(..., description="Recommended action for the email")


class GmailDraftRequest(BaseModel):
    to: str = Field(..., description="Recipient email address")
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body (plain text)")
    user_id: Optional[str] = Field(default="default_user", description="User ID for token lookup")


class GmailDraftResponse(BaseModel):
    status: str = Field(..., description="Status of draft creation (success/error)")
    message: str = Field(..., description="Success or error message")
    draft_id: Optional[str] = Field(None, description="Gmail draft ID if successful")
    to: str = Field(..., description="Draft recipient")
    subject: str = Field(..., description="Draft subject")
