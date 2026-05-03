"use client"

import React, { useEffect, useMemo, useState } from "react"
import { fetchBrief, fetchEmails, type Email, type FounderBrief } from "../lib/api"

type OutputMode = "daily_brief" | "investor_update" | "customer_incident" | "sales_followup"

type OutputBlock = {
  title: string
  description: string
  bullets: string[]
  actionLabel: string
}

function isCustomerIssue(email: Email) {
  const text = `${email.subject || ""} ${email.body || ""} ${email.category || ""} ${email.classification?.category || ""}`.toLowerCase()
  return text.includes("outage") || text.includes("blocked") || text.includes("issue") || text.includes("problem") || text.includes("customer")
}

function isInvestor(email: Email) {
  const text = `${email.subject || ""} ${email.body || ""} ${email.category || ""} ${email.classification?.category || ""}`.toLowerCase()
  return text.includes("invest") || text.includes("fund") || text.includes("term sheet") || text.includes("deadline") || text.includes("round")
}

function isSales(email: Email) {
  const text = `${email.subject || ""} ${email.body || ""} ${email.category || ""} ${email.classification?.category || ""}`.toLowerCase()
  return text.includes("demo") || text.includes("pricing") || text.includes("lead") || text.includes("convert") || text.includes("trial")
}

function scoreValue(email: Email) {
  if (typeof email.score === "number") return email.score
  if (email.score && typeof email.score === "object") return email.score.score || 0
  return 0
}

function renderDailyBrief(brief: FounderBrief): OutputBlock {
  return {
    title: "Daily Founder Brief",
    description: "A concise executive snapshot of today’s highest-impact work.",
    actionLabel: "Use as morning brief",
    bullets: [
      ...(brief.top_priorities || []).slice(0, 3).map((item) => `${item.subject || "Untitled"} - ${item.why_it_matters || "High impact"}`),
      ...(brief.suggested_action_plan || []).slice(0, 2),
      ...(brief.key_insights || []).slice(0, 2),
    ].filter(Boolean),
  }
}

function renderInvestorUpdate(emails: Email[], brief: FounderBrief): OutputBlock {
  const investorEmails = emails.filter(isInvestor).sort((a, b) => scoreValue(b) - scoreValue(a)).slice(0, 3)
  const deadlines = investorEmails
    .map((email) => `${email.subject || "Investor thread"}: ${email.body?.match(/\b(in\s+)?\d+\s+(days?|weeks?|hours?)\b/i)?.[0] || "deadline mentioned"}`)
    .filter(Boolean)

  return {
    title: "Investor Update Draft",
    description: "A clean update outline for fundraising progress, deadlines, and next steps.",
    actionLabel: "Draft investor update",
    bullets: [
      `Status: ${brief.suggested_focus || "Preserve fundraising momentum and respond quickly."}`,
      ...investorEmails.map((email) => `${email.subject || "Investor update"} - ${email.summary || email.body || "High-priority investor context"}`),
      ...deadlines,
      "Next step: send a concise progress note and schedule the follow-up call.",
    ],
  }
}

function renderCustomerIncident(emails: Email[]): OutputBlock {
  const issues = emails.filter(isCustomerIssue).sort((a, b) => scoreValue(b) - scoreValue(a)).slice(0, 3)
  return {
    title: "Customer Incident Summary",
    description: "A structured incident digest for outages, blockers, and support escalation.",
    actionLabel: "Escalate incident",
    bullets: [
      ...issues.map((email) => `${email.subject || "Incident"} - ${email.summary || email.body || "Customer issue"}`),
      "Impact: customer trust, retention risk, and support workload.",
      "Suggested resolution: assign an owner, confirm ETA, and send a status update.",
    ],
  }
}

function renderSalesFollowup(emails: Email[]): OutputBlock {
  const sales = emails.filter(isSales).sort((a, b) => scoreValue(b) - scoreValue(a)).slice(0, 3)
  return {
    title: "Sales Follow-up Draft",
    description: "A concise follow-up outline for leads, demos, and pricing conversations.",
    actionLabel: "Send sales follow-up",
    bullets: [
      ...sales.map((email) => `${email.subject || "Lead"} - ${email.summary || email.body || "Sales opportunity"}`),
      "Include pricing context, one clear CTA, and a demo time slot.",
      "Goal: convert warm interest into a scheduled conversation.",
    ],
  }
}

export default function GenerateOutputsView() {
  const [brief, setBrief] = useState<FounderBrief>({})
  const [emails, setEmails] = useState<Email[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedMode, setSelectedMode] = useState<OutputMode>("daily_brief")

  useEffect(() => {
    let mounted = true
    setLoading(true)
    setError(null)

    Promise.all([fetchBrief(), fetchEmails()])
      .then(([briefData, emailData]) => {
        if (!mounted) return
        setBrief(briefData)
        setEmails(emailData)
      })
      .catch((err) => {
        if (!mounted) return
        setError(err?.message || "Failed to generate outputs")
      })
      .finally(() => {
        if (!mounted) return
        setLoading(false)
      })

    return () => {
      mounted = false
    }
  }, [])

  const output = useMemo(() => {
    switch (selectedMode) {
      case "investor_update":
        return renderInvestorUpdate(emails, brief)
      case "customer_incident":
        return renderCustomerIncident(emails)
      case "sales_followup":
        return renderSalesFollowup(emails)
      default:
        return renderDailyBrief(brief)
    }
  }, [brief, emails, selectedMode])

  const modes: Array<{ key: OutputMode; label: string }> = [
    { key: "daily_brief", label: "Daily Founder Brief" },
    { key: "investor_update", label: "Investor Update Draft" },
    { key: "customer_incident", label: "Customer Incident Summary" },
    { key: "sales_followup", label: "Sales Follow-up Draft" },
  ]

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-24 rounded-3xl bg-slate-100" />
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-40 rounded-3xl bg-slate-100" />
          <div className="h-40 rounded-3xl bg-slate-100" />
        </div>
      </div>
    )
  }

  if (error) {
    return <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
  }

  return (
    <div className="space-y-6">
      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
        <div className="max-w-3xl">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Generate Outputs</div>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">Structured founder outputs from live email data.</h1>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            Generate clean, scannable outputs for the day, investor communication, support incidents, and sales follow-up.
          </p>
        </div>

        <div className="mt-5 flex flex-wrap gap-2">
          {modes.map((item) => {
            const active = selectedMode === item.key
            return (
              <button
                key={item.key}
                onClick={() => setSelectedMode(item.key)}
                className={`rounded-full px-4 py-2 text-sm font-medium transition ${active ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}
              >
                {item.label}
              </button>
            )
          })}
        </div>
      </section>

      <section className="rounded-[2rem] border border-slate-200 bg-gradient-to-br from-white via-slate-50 to-slate-100 p-6 shadow-sm">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{output.title}</div>
            <h2 className="mt-2 text-2xl font-semibold text-slate-950">{output.description}</h2>
          </div>
          <button className="rounded-full bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800">
            {output.actionLabel}
          </button>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {output.bullets.map((bullet) => (
            <article key={bullet} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-sm leading-6 text-slate-700">{bullet}</div>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}