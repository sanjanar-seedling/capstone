export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000/api'
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || undefined

export type Email = {
  id?: string
  subject?: string
  body?: string
  sender?: string
  from?: string
  category?: string
  score?: number | {
    score?: number
    priority?: string
    reasons?: string[]
  }
  summary?: string
  priority?: string
  intent?: string
  urgency?: string
  sentiment?: string
  classification?: {
    category?: string
    urgency?: string
    sentiment?: string
    intent?: string
    confidence?: number
  }
  recommended_action?: {
    action?: 'reply' | 'schedule' | 'resolve' | 'follow_up' | string
    priority?: string
    adjusted_priority?: string
    adjustment_reason?: string
    confidence?: number
    reasons?: string[]
  }
}

export type BriefItem = {
  subject?: string
  body?: string
  sender?: string
  from?: string
  score?: number
  summary?: string
  category?: string
  priority?: string
}

export type FounderBrief = {
  urgent?: BriefItem[]
  opportunities?: BriefItem[]
  risks?: BriefItem[]
  suggested_focus?: string
  suggestedFocus?: string
  top_priorities?: Array<{
    subject?: string
    from?: string
    why_it_matters?: string
    impact?: { score?: number; priority?: string; reasons?: string[] }
  }>
  risks_alerts?: Array<{
    subject?: string
    risk?: string
    consequence_if_ignored?: string
  }>
  suggested_action_plan?: string[]
  key_insights?: string[]
}

export async function fetchEmails(): Promise<Email[]> {
  const headers: Record<string, string> = {}
  if (API_KEY) headers['x-api-key'] = API_KEY
  const response = await fetch(`${API_BASE}/emails`, { cache: 'no-store', headers })
  if (!response.ok) throw new Error('Failed to fetch emails')
  const data = await response.json()

  const rawItems = data.items ?? data.emails ?? data ?? []
  if (!Array.isArray(rawItems)) return []

  return rawItems.map((item: any) => {
    const emailObj = item?.email ?? {}
    const classification = item?.classification ?? {}
    const score = item?.score ?? {}
    const summaryObj = item?.summary

    const summaryText =
      typeof summaryObj === 'string'
        ? summaryObj
        : summaryObj?.summary || emailObj?.body || 'No summary available.'

    return {
      id: emailObj.id,
      subject: emailObj.subject,
      body: emailObj.body,
      sender: emailObj.from,
      from: emailObj.from,
      category: classification.category,
      urgency: classification.urgency,
      sentiment: classification.sentiment,
      intent: classification.intent,
      classification,
      recommended_action: item?.recommended_action,
      score,
      summary: summaryText,
      priority: score?.priority,
    } as Email
  })
}

export async function fetchBrief(): Promise<FounderBrief> {
  const headers: Record<string, string> = {}
  if (API_KEY) headers['x-api-key'] = API_KEY
  const response = await fetch(`${API_BASE}/brief`, { cache: 'no-store', headers })
  if (!response.ok) throw new Error('Failed to fetch brief')
  const data = await response.json()
  return {
    ...data,
    urgent: data.top_priorities?.map((item: any) => ({
      subject: item.subject,
      from: item.from,
      summary: item.why_it_matters,
      category: 'Urgent',
      score: item.impact?.score,
      priority: item.impact?.priority,
    })) || [],
    opportunities: data.opportunities?.map((item: any) => ({
      subject: item.subject,
      summary: item.signal || item.opportunity,
      category: 'Opportunity',
    })) || [],
    risks: data.risks_alerts?.map((item: any) => ({
      subject: item.subject,
      summary: `${item.risk}${item.consequence_if_ignored ? ` - ${item.consequence_if_ignored}` : ''}`,
      category: 'Risk',
    })) || [],
    suggested_focus:
      data.suggested_focus ||
      data.suggested_action_plan?.[0] ||
      data.key_insights?.[0] ||
      'Focus on the highest-impact threads first.',
  }
}

export async function createReply(email: Email, mode?: string): Promise<{ reply?: string } | string> {
  const category = email.classification?.category || email.category || ''
  const sentiment = email.classification?.sentiment || email.sentiment || 'Neutral'
  const emailText = email.body || email.summary || email.subject || ''
  const sender = email.sender || email.from || ''
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (API_KEY) headers['x-api-key'] = API_KEY
  const response = await fetch(`${API_BASE}/reply`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      email: emailText,
      category,
      sentiment,
      mode,
      sender,
      id: email.id || email.subject || email.sender,
    }),
  })
  if (!response.ok) throw new Error('Failed to generate reply')
  return response.json()
}

export async function createGmailDraft(to: string, subject: string, body: string, userId?: string): Promise<{ status: string; message: string; draft_id?: string }> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (API_KEY) headers['x-api-key'] = API_KEY
  const response = await fetch(`${API_BASE}/gmail/create-draft`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      to,
      subject,
      body,
      user_id: userId || 'default_user',
    }),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || 'Failed to create Gmail draft')
  }
  return response.json()
}
