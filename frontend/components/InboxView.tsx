"use client"

import React, { useEffect, useRef, useState } from "react"
import { fetchEmails, createReply, Email, createGmailDraft } from "../lib/api"

function formatTimestamp(ts: number) {
  try {
    const d = new Date(ts)
    return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })
  } catch {
    return ""
  }
}

type Message = {
  id: string
  from: "sender" | "ai"
  text: string
  timestamp?: number
}

type Thread = {
  id: string
  sender: string
  subject: string
  priority: string
  emailObj?: Email
  messages: Message[]
  analyzedAt: number
  replyGeneratedAt?: number
  draftCreatedAt?: number
}

export default function InboxView({ mode = "investor" }: { mode?: string }) {
  const [threads, setThreads] = useState<Thread[]>([])
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null)
  const [input, setInput] = useState("")
  const [messages, setMessages] = useState<Message[]>([])
  const [replyLoading, setReplyLoading] = useState<boolean>(false)
  const [replyError, setReplyError] = useState<string | null>(null)
  const [draftLoading, setDraftLoading] = useState<boolean>(false)
  const [draftSuccess, setDraftSuccess] = useState<string | null>(null)
  const messagesRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    let mounted = true
    setLoading(true)
    setError(null)
    const analyzedAt = Date.now()
    fetchEmails()
      .then((items) => {
        if (!mounted) return
        const mapped: Thread[] = items.map((it) => ({
          id: it.id || `${it.subject}-${Math.random().toString(36).slice(2, 7)}`,
          sender: it.from || it.sender || "Unknown",
          subject: it.subject || "(no subject)",
          priority: (typeof it.priority === "string" ? it.priority : (it.score && (it.score as any).priority)) || "Low",
          emailObj: it,
          analyzedAt,
          messages: [
            { id: `m_${Math.random().toString(36).slice(2, 7)}`, from: "sender", text: it.body || it.summary || "", timestamp: it.date ? new Date(it.date).getTime() : Date.now() },
          ],
        }))
        setThreads(mapped)
        if (mapped.length) {
          setSelectedThreadId(mapped[0].id)
          setMessages(mapped[0].messages)
        }
      })
      .catch((err) => {
        if (!mounted) return
        setError(err.message || "Failed to fetch emails")
      })
      .finally(() => {
        if (!mounted) return
        setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [])

  useEffect(() => {
    const t = threads.find((t) => t.id === selectedThreadId)
    setMessages(t ? t.messages : [])
    setInput("")
  }, [selectedThreadId, threads])

  useEffect(() => {
    // scroll to bottom
    if (messagesRef.current) {
      messagesRef.current.scrollTop = messagesRef.current.scrollHeight
    }
  }, [messages])

  const generateReply = async () => {
    if (!selectedThreadId) return
    const thread = threads.find((t) => t.id === selectedThreadId)
    if (!thread || !thread.emailObj) return
    setReplyLoading(true)
    setReplyError(null)
    try {
      const resp = await createReply(thread.emailObj, mode)
      const replyText = (resp && (resp as any).reply) || (typeof resp === "string" ? resp : "(no reply)")
      const replyTimestamp = Date.now()
      const reply: Message = { id: `r_${replyTimestamp}`, from: "ai", text: replyText, timestamp: replyTimestamp }
      setMessages((m) => [...m, reply])
      setThreads((currentThreads) =>
        currentThreads.map((item) => (item.id === selectedThreadId ? { ...item, replyGeneratedAt: replyTimestamp } : item))
      )
    } catch (err: any) {
      setReplyError(err?.message || "Failed to generate reply")
    } finally {
      setReplyLoading(false)
      setInput("")
    }
  }

  const selectedThread = threads.find((t) => t.id === selectedThreadId)

  function truncate(text?: string, n = 140) {
    if (!text) return ""
    return text.length > n ? text.slice(0, n - 1) + "…" : text
  }

  function deriveImpact(email?: Email) {
    if (!email) return ""
    const body = (email.body || "").toLowerCase()
    if (body.includes("blocks") || body.includes("unable to") || body.includes("outage")) return "Operational outage — high impact"
    if (body.includes("pricing") || body.includes("demo") || body.includes("interested")) return "Sales opportunity — potential ARR impact"
    if (body.includes("terms") || body.includes("investment")) return "Fundraising / investor follow-up — strategic impact"
    return "General customer inquiry — normal priority"
  }

  function priorityBadge(priority?: string, email?: Email) {
    const p = (priority || "").toLowerCase()
    if (p === "high" || p === "urgent") return <span className="px-2 py-0.5 rounded-md bg-red-100 text-red-700 text-xs">Urgent</span>
    // opportunistic mapping: investor/lead -> Opportunity
    const from = (email?.from || "").toLowerCase()
    if (from.includes("investor") || from.includes("lead") || p === "opportunity") return <span className="px-2 py-0.5 rounded-md bg-green-100 text-green-700 text-xs">Opportunity</span>
    if (p === "risk" || from.includes("complaint") ) return <span className="px-2 py-0.5 rounded-md bg-yellow-100 text-yellow-700 text-xs">Risk</span>
    return <span className="px-2 py-0.5 rounded-md bg-gray-100 text-gray-700 text-xs">Normal</span>
  }

  function getSuggestedAction(email?: Email) {
    const recommendation = email?.recommended_action
    const action = (recommendation?.action || "follow_up").toString().toLowerCase()
    const titleMap: Record<string, string> = {
      reply: "Reply",
      schedule: "Schedule",
      resolve: "Resolve",
      follow_up: "Follow-up",
    }
    const modeTitleMap: Record<string, Record<string, string>> = {
      investor: { reply: "Send Update", schedule: "Schedule Call", resolve: "Escalate", follow_up: "Follow-up" },
      customer: { reply: "Reply", schedule: "Escalate", resolve: "Resolve", follow_up: "Follow-up" },
      sales: { reply: "Send Pricing", schedule: "Schedule Demo", resolve: "Follow-up", follow_up: "Follow-up" },
    }
    const title = modeTitleMap[mode]?.[action] || titleMap[action] || "Follow-up"
    const reasons = recommendation?.reasons || []
    const reason = recommendation?.adjustment_reason || reasons[0] || "Use the current priority and context to decide the next step."
    const confidence = typeof recommendation?.confidence === "number" ? recommendation.confidence : undefined
    const timeSensitivity =
      title === "Resolve"
        ? "High"
        : title === "Schedule"
          ? "Medium"
          : title === "Reply"
            ? "High"
            : "Medium"

    return { title, reason, timeSensitivity, action }
  }

  function getDecisionExplanation(email?: Email) {
    const scoreReasons = Array.isArray(email?.score) ? [] : (typeof email?.score === "object" && email?.score ? email.score.reasons || [] : [])
    const recommendation = email?.recommended_action
    const action = (recommendation?.action || "follow_up").toString().toLowerCase()
    const bodyText = `${email?.subject || ""} ${email?.body || ""} ${email?.summary || ""}`.toLowerCase()
    const calendarSignal = ["meeting", "demo", "deadline", "schedule a call", "schedule a meeting", "book a call"].some((keyword) => bodyText.includes(keyword))

    const outcomeMap: Record<string, string> = {
      reply: "Reply",
      schedule: "Schedule",
      resolve: "Resolve",
      follow_up: "Follow-up",
    }

    const reasonItems = (scoreReasons || []).slice(0, 3)
    const signalItems = [
      email?.classification?.category ? `Category: ${email.classification.category}` : null,
      email?.classification?.urgency ? `Urgency: ${email.classification.urgency}` : null,
      email?.classification?.sentiment ? `Sentiment: ${email.classification.sentiment}` : null,
      email?.sender || email?.from ? `Sender: ${email.sender || email.from}` : null,
    ].filter(Boolean) as string[]

    return {
      whyItMatters: [
        ...(reasonItems.length ? reasonItems : ["High business impact based on current email signals."]),
        ...(calendarSignal ? ["This requires scheduling"] : []),
      ],
      signalsUsed: [
        ...(signalItems.length ? signalItems : ["Email content and sender context"]),
        ...(calendarSignal ? ["Calendar cue detected: meeting / demo / deadline"] : []),
      ],
      suggestedOutcome: `${outcomeMap[action] || "Follow-up"}: ${recommendation?.adjustment_reason || recommendation?.reasons?.[0] || "Move forward with the recommended action."}`,
    }
  }

  async function handleExecuteSuggestedAction() {
    const suggestion = getSuggestedAction(selectedThread?.emailObj)
    if (suggestion.action === "reply" || suggestion.action === "follow_up") {
      await generateReply()
      return
    }
    if (suggestion.action === "resolve" || suggestion.action === "schedule") {
      await generateReply()
      return
    }
    await generateReply()
  }

  function getPrimaryLabel(thread?: Thread | undefined) {
    if (!thread) return "Generate Reply"
    const modeMap: Record<string, string> = {
      investor: "Send Update",
      customer: "Resolve",
      sales: "Schedule Demo",
    }
    return modeMap[mode] || "Generate Reply"
  }

  async function handlePrimaryAction(thread?: Thread | undefined) {
    if (!thread) return
    const label = getPrimaryLabel(thread)
    // Default behaviour: generate reply. Replace with custom flows as needed.
    if (label === "Schedule Demo") {
      // placeholder: in future open scheduling modal
      await generateReply()
      return
    }
    if (label === "Resolve Issue" || label === "Resolve") {
      // placeholder: trigger resolution flow
      await generateReply()
      return
    }
    // Reply Now / Generate Reply
    await generateReply()
  }

  function handleSecondary(action: string) {
    // placeholder: wire up assign/done actions
    console.log("secondary action:", action)
  }

  async function handleCreateGmailDraft() {
    if (!selectedThread) return

    // Get the last AI-generated reply message
    const lastAiMessage = [...messages].reverse().find((m) => m.from === "ai")
    const replyBody = lastAiMessage?.text || ""

    if (!replyBody) {
      setDraftSuccess("No reply to create a draft from")
      setTimeout(() => setDraftSuccess(null), 3000)
      return
    }

    const to = selectedThread.sender
    const subject = `Re: ${selectedThread.subject}`

    setDraftLoading(true)
    try {
      const result = await createGmailDraft(to, subject, replyBody)
      setDraftSuccess("success") // Use "success" as a flag instead of message text
      setThreads((currentThreads) =>
        currentThreads.map((item) => (item.id === selectedThreadId ? { ...item, draftCreatedAt: Date.now() } : item))
      )
      // Keep success state visible for user to interact with button
      // Auto-dismiss after 8 seconds if user doesn't click Open Gmail
      setTimeout(() => setDraftSuccess(null), 8000)
    } catch (err: any) {
      setDraftSuccess(`error: ${err.message || "Failed to create draft"}`)
      setTimeout(() => setDraftSuccess(null), 4000)
    } finally {
      setDraftLoading(false)
    }
  }

  function getTimeline(thread?: Thread) {
    if (!thread) return []
    return [
      { action: "Draft created", timestamp: thread.draftCreatedAt, status: thread.draftCreatedAt ? "Completed" : "Pending" },
      { action: "Reply generated", timestamp: thread.replyGeneratedAt || thread.messages.find((message) => message.from === "ai")?.timestamp, status: thread.replyGeneratedAt || thread.messages.some((message) => message.from === "ai") ? "Completed" : "Pending" },
      { action: "AI analyzed", timestamp: thread.analyzedAt, status: "Completed" },
      { action: "Email received", timestamp: thread.emailObj?.date ? new Date(thread.emailObj.date).getTime() : undefined, status: "Completed" },
    ]
      .filter((item) => item.timestamp || item.status === "Pending")
      .sort((left, right) => (right.timestamp || 0) - (left.timestamp || 0))
  }

  function PrimaryActionButton({ label, onClick, busy }: { label: string; onClick: () => void | Promise<void>; busy?: boolean }) {
    return (
      <button
        onClick={() => void onClick()}
        disabled={!!busy}
        className={`px-4 py-2 rounded-lg text-white font-medium transition ${busy ? "bg-indigo-400" : "bg-indigo-600 hover:bg-indigo-700"}`}
      >
        {busy ? "Working…" : label}
      </button>
    )
  }

  return (
    <div className="flex h-[70vh] bg-transparent rounded-md overflow-hidden shadow-sm">
      {/* Left: thread list */}
      <div className="w-80 bg-white/60 border-r border-gray-100 p-3 overflow-auto">
        <div className="text-sm font-medium mb-3">Conversations</div>
        {loading ? (
          <div className="space-y-3">
            <div className="skeleton h-4 w-3/4 rounded-md" />
            <div className="skeleton h-4 w-4/5 rounded-md" />
            <div className="skeleton h-4 w-2/3 rounded-md" />
          </div>
        ) : error ? (
          <div className="space-y-2 text-sm">
            <div className="text-red-600">{error}</div>
            <button
              onClick={() => {
                setLoading(true)
                setError(null)
                fetchEmails()
                  .then((items) => {
                    const mapped: Thread[] = items.map((it) => ({
                      id: it.id || `${it.subject}-${Math.random().toString(36).slice(2, 7)}`,
                      sender: it.from || it.sender || "Unknown",
                      subject: it.subject || "(no subject)",
                      priority: (typeof it.priority === "string" ? it.priority : (it.score && (it.score as any).priority)) || "Low",
                      emailObj: it,
                      messages: [
                        { id: `m_${Math.random().toString(36).slice(2, 7)}`, from: "sender", text: it.body || it.summary || "", timestamp: it.date ? new Date(it.date).getTime() : Date.now() },
                      ],
                    }))
                    setThreads(mapped)
                    if (mapped.length) {
                      setSelectedThreadId(mapped[0].id)
                      setMessages(mapped[0].messages)
                    }
                  })
                  .catch((err) => setError(err.message || "Failed to fetch emails"))
                  .finally(() => setLoading(false))
              }}
              className="px-3 py-1 bg-blue-600 text-white rounded-md text-sm"
            >
              Retry
            </button>
          </div>
        ) : (
          <ul className="space-y-3">
            {threads.map((t) => (
              <li key={t.id}>
                <button
                  onClick={() => setSelectedThreadId(t.id)}
                  className={`w-full text-left p-3 rounded-lg transition-shadow flex items-start gap-3 ${
                    t.id === selectedThreadId ? "bg-slate-100 shadow-sm" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <div className="text-sm font-medium truncate">{t.sender}</div>
                      <div className="text-xs text-slate-400">{t.emailObj?.date ? new Date(t.emailObj.date).toLocaleDateString() : ''}</div>
                    </div>
                    <div className="text-xs text-slate-600 truncate mt-1 font-medium">{t.subject}</div>
                    <div className="text-xs text-slate-500 truncate mt-1">{t.emailObj?.summary || (t.emailObj?.body ? t.emailObj.body.slice(0, 120) : '')}</div>
                  </div>

                  <div className="flex-shrink-0 self-start ml-2">
                    {t.priority && (
                      <div className="text-right">
                        {t.priority.toLowerCase() === 'high' || t.priority.toLowerCase() === 'urgent' ? (
                          <span className="px-2 py-0.5 rounded-md bg-red-100 text-red-700 text-xs">Urgent</span>
                        ) : t.priority.toLowerCase() === 'opportunity' ? (
                          <span className="px-2 py-0.5 rounded-md bg-green-100 text-green-700 text-xs">Opportunity</span>
                        ) : t.priority.toLowerCase() === 'risk' ? (
                          <span className="px-2 py-0.5 rounded-md bg-yellow-100 text-yellow-700 text-xs">Risk</span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-md bg-gray-100 text-gray-700 text-xs">{t.priority}</span>
                        )}
                      </div>
                    )}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Center: chat area */}
      <div className="flex-1 p-4 bg-[#f8fafc] flex flex-col">
        {!selectedThread ? (
          <div className="flex-1 flex items-center justify-center text-slate-500">Select a conversation to view</div>
        ) : (
          <>
            <div className="space-y-3 mb-4">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="text-sm text-slate-600">{selectedThread.sender} — <span className="font-medium">{selectedThread.subject}</span></div>
                  <div className="mt-2 text-sm text-slate-700">{selectedThread.emailObj?.summary || truncate(selectedThread.emailObj?.body, 160)}</div>
                </div>
                <div className="ml-3">{priorityBadge(selectedThread.priority, selectedThread.emailObj)}</div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Suggested Action Card</div>
                    <div className="mt-1 text-base font-semibold text-slate-900">{getSuggestedAction(selectedThread.emailObj).title}</div>
                    <p className="mt-2 text-sm leading-6 text-slate-600">{getSuggestedAction(selectedThread.emailObj).reason}</p>
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                        Time sensitivity: {getSuggestedAction(selectedThread.emailObj).timeSensitivity}
                      </span>
                      {selectedThread.emailObj?.recommended_action?.confidence !== undefined ? (
                        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                          Confidence: {Math.round((selectedThread.emailObj?.recommended_action?.confidence || 0) as number)}%
                        </span>
                      ) : null}
                    </div>
                  </div>
                  <button
                    onClick={() => void handleExecuteSuggestedAction()}
                    className="shrink-0 rounded-full bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
                  >
                    Execute
                  </button>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">AI Decision Explanation</div>
                <div className="mt-1 text-base font-semibold text-slate-900">Why this email was prioritized</div>

                <div className="mt-4 grid gap-4 md:grid-cols-3">
                  <div>
                    <div className="text-xs font-semibold text-slate-500">Why this matters</div>
                    <ul className="mt-2 space-y-1 text-sm text-slate-700">
                      {getDecisionExplanation(selectedThread.emailObj).whyItMatters.map((item) => (
                        <li key={item} className="flex gap-2">
                          <span className="mt-1 h-1.5 w-1.5 rounded-full bg-slate-400" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <div className="text-xs font-semibold text-slate-500">What signals were used</div>
                    <ul className="mt-2 space-y-1 text-sm text-slate-700">
                      {getDecisionExplanation(selectedThread.emailObj).signalsUsed.map((item) => (
                        <li key={item} className="flex gap-2">
                          <span className="mt-1 h-1.5 w-1.5 rounded-full bg-slate-400" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <div className="text-xs font-semibold text-slate-500">Suggested outcome</div>
                    <p className="mt-2 text-sm leading-6 text-slate-700">{getDecisionExplanation(selectedThread.emailObj).suggestedOutcome}</p>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Action Timeline</div>
                <div className="mt-1 text-base font-semibold text-slate-900">Latest to oldest</div>

                <div className="mt-4 space-y-3">
                  {getTimeline(selectedThread).map((item) => (
                    <div key={item.action} className="flex items-start justify-between gap-4 rounded-xl bg-slate-50 px-4 py-3">
                      <div>
                        <div className="text-sm font-medium text-slate-900">{item.action}</div>
                        <div className="text-xs text-slate-500">{item.timestamp ? formatTimestamp(item.timestamp) : "Not yet"}</div>
                      </div>
                      <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${item.status === "Completed" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-700"}`}>
                        {item.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex items-center gap-3">
                <div className="rounded-md bg-white p-3 shadow-sm flex-1">
                  <div className="text-xs font-semibold text-slate-700">Business Impact</div>
                  <div className="text-sm text-slate-600 mt-1">{selectedThread.emailObj?.impact || deriveImpact(selectedThread.emailObj)}</div>
                </div>
                <div className="w-44 text-right text-xs text-slate-500">{selectedThread.emailObj?.date ? new Date(selectedThread.emailObj.date).toLocaleDateString() : ''}</div>
              </div>
            </div>

            <div ref={messagesRef} className="flex-1 overflow-auto pb-4">
                  <div className="flex flex-col gap-4 p-2">
                    {messages.map((m) => (
                      <div key={m.id} className={`max-w-[80%] ${m.from === "ai" ? "ml-auto items-end" : "mr-auto items-start"} flex flex-col`}>
                        <div className={`px-4 py-3 rounded-2xl shadow-sm leading-relaxed whitespace-pre-wrap break-words ${
                          m.from === "ai" ? "bg-sky-600 text-white" : "bg-white border border-gray-200 text-slate-800"
                        }`}>
                          {m.text}
                        </div>
                        <div className={`text-xs text-slate-500 mt-2 ${m.from === "ai" ? "text-right" : "text-left"}`}>
                          <span className="block font-medium text-[13px] text-slate-700">{m.from === "ai" ? "AI" : selectedThread.sender}</span>
                          <span className="text-[11px] text-slate-500">{m.timestamp ? formatTimestamp(m.timestamp) : ""}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

            <div className="mt-4">
              <div className="flex gap-3 items-center">
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Draft a reply..."
                  className="flex-1 p-3 rounded-lg border border-gray-200 bg-white shadow-sm focus:outline-none focus:ring-1 focus:ring-sky-400 transition"
                />

                <div className="flex items-center gap-2">
                  <PrimaryActionButton
                    label={getPrimaryLabel(selectedThread)}
                    onClick={async () => await handlePrimaryAction(selectedThread)}
                    busy={replyLoading}
                  />

                  <button
                    onClick={() => handleCreateGmailDraft()}
                    disabled={draftLoading}
                    className="px-3 py-2 text-sm border border-green-200 rounded-md text-green-700 hover:bg-green-50 disabled:opacity-60 transition"
                  >
                    {draftLoading ? "Creating…" : "Create Draft"}
                  </button>

                  <button onClick={() => handleSecondary('assign')} className="px-3 py-2 text-sm border border-gray-200 rounded-md text-slate-700 hover:bg-gray-50">
                    Assign
                  </button>
                  <button onClick={() => handleSecondary('done')} className="px-3 py-2 text-sm border border-gray-200 rounded-md text-slate-700 hover:bg-gray-50">
                    Done
                  </button>
                </div>
              </div>
              {replyError && <div className="mt-2 text-sm text-red-600">{replyError}</div>}
              {draftSuccess && (
                <div className="mt-3 p-3 rounded-lg border-l-4 flex items-center justify-between gap-3 transition-all animate-in fade-in slide-in-from-bottom-2"
                  style={{
                    borderLeftColor: draftSuccess.startsWith("error") ? "#ef4444" : "#10b981",
                    backgroundColor: draftSuccess.startsWith("error") ? "#fee2e2" : "#f0fdf4",
                  }}
                >
                  <div className="flex items-center gap-2">
                    {draftSuccess.startsWith("error") ? (
                      <>
                        <span className="text-red-600 text-lg">✕</span>
                        <span className="text-sm text-red-700">{draftSuccess.replace("error: ", "")}</span>
                      </>
                    ) : (
                      <>
                        <span className="text-green-600 text-lg">✓</span>
                        <span className="text-sm font-medium text-green-700">Draft created in Gmail</span>
                      </>
                    )}
                  </div>
                  {draftSuccess === "success" && (
                    <button
                      onClick={() => {
                        window.open("https://mail.google.com/mail/u/0/#drafts", "_blank")
                        setDraftSuccess(null)
                      }}
                      className="px-3 py-1.5 bg-green-600 text-white text-sm rounded-md hover:bg-green-700 transition-colors whitespace-nowrap"
                    >
                      Open Gmail
                    </button>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {/* Right: AI insights panel (sticky + scrollable) */}
      <div className="w-80 p-3 bg-[#f1f5f9] border-l border-gray-200 overflow-auto">
        <div className="sticky top-4 space-y-4">
          <div className="bg-white rounded-lg p-4 shadow-sm hover:shadow-md transition">
            <h3 className="text-sm font-semibold">Opportunities</h3>
            <p className="text-xs text-slate-600 mt-2">High-value deals and warm leads identified from recent conversations.</p>
          </div>

          <div className="bg-white rounded-lg p-4 shadow-sm hover:shadow-md transition">
            <h3 className="text-sm font-semibold">Risks</h3>
            <p className="text-xs text-slate-600 mt-2">Potential issues flagged by AI — items to monitor or escalate.</p>
          </div>

          <div className="bg-white rounded-lg p-4 shadow-sm hover:shadow-md transition">
            <h3 className="text-sm font-semibold">Suggested Focus</h3>
            <p className="text-xs text-slate-600 mt-2">Recommended next actions based on priority, impact, and timing.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
