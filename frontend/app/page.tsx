'use client'

import { useMemo, useState } from 'react'
import BriefCard from '@/components/BriefCard'
import EmailCard from '@/components/EmailCard'
import { createReply, fetchBrief, fetchEmails, Email, FounderBrief } from '@/lib/api'

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-3xl border border-white/60 bg-white/80 p-5 shadow-soft backdrop-blur">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">{value}</p>
      <p className="mt-1 text-sm text-slate-500">{hint}</p>
    </div>
  )
}

export default function Page() {
  const [emails, setEmails] = useState<Email[]>([])
  const [brief, setBrief] = useState<FounderBrief | null>(null)
  const [loadingEmails, setLoadingEmails] = useState(false)
  const [loadingBrief, setLoadingBrief] = useState(false)
  const [replyLoadingId, setReplyLoadingId] = useState<string | null>(null)
  const [status, setStatus] = useState<string>('')
  const [replyPreview, setReplyPreview] = useState<string>('')

  const totalEmails = emails.length
  const urgentEmails = useMemo(
    () => emails.filter((email) => (typeof email.score === 'number' ? email.score : email.score?.score ?? 0) >= 8).length,
    [emails],
  )
  const opportunities = useMemo(
    () => emails.filter((email) => ['sales', 'investor'].some((value) => (email.classification?.category || email.category || '').toLowerCase().includes(value))).length,
    [emails],
  )

  async function handleFetchEmails() {
    setLoadingEmails(true)
    setStatus('')
    try {
      const data = await fetchEmails()
      setEmails(data)
      setReplyPreview('')
      setBrief(null)
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Failed to fetch emails')
    } finally {
      setLoadingEmails(false)
    }
  }

  async function handleFetchBrief() {
    setLoadingBrief(true)
    setStatus('')
    try {
      const data = await fetchBrief()
      setBrief(data)
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Failed to fetch brief')
    } finally {
      setLoadingBrief(false)
    }
  }

  async function handleGenerateReply(email: Email) {
    const id = email.subject || email.sender || 'reply'
    setReplyLoadingId(id)
    setStatus('')
    try {
      const result = await createReply(email)
      const reply = typeof result === 'string' ? result : result.reply || ''
      setReplyPreview(reply)
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Failed to generate reply')
    } finally {
      setReplyLoadingId(null)
    }
  }

  return (
    <main className="min-h-screen">
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-6 lg:px-8">
        <div className="rounded-[2rem] border border-white/70 bg-white/70 p-6 shadow-soft backdrop-blur-xl sm:p-8">
          <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <p className="inline-flex rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-brand-700 ring-1 ring-brand-100">
                Founders Intelligence Agent
              </p>
              <h1 className="mt-4 text-4xl font-semibold tracking-tight text-slate-950 text-balance sm:text-5xl">
                A modern inbox cockpit for founders.
              </h1>
              <p className="mt-4 max-w-2xl text-base leading-7 text-slate-600">
                Fetch email intelligence, review high-impact opportunities, and generate replies from a clean SaaS-style dashboard connected to your FastAPI backend.
              </p>
            </div>

            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={handleFetchEmails}
                disabled={loadingEmails}
                className="rounded-2xl bg-slate-950 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-slate-950/15 transition hover:-translate-y-0.5 hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loadingEmails ? 'Fetching...' : 'Fetch Emails'}
              </button>
              <button
                type="button"
                onClick={handleFetchBrief}
                disabled={loadingBrief}
                className="rounded-2xl bg-white px-5 py-3 text-sm font-semibold text-slate-900 ring-1 ring-slate-200 transition hover:-translate-y-0.5 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loadingBrief ? 'Building...' : 'Generate Founder Brief'}
              </button>
            </div>
          </div>

          {status ? (
            <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {status}
            </div>
          ) : null}

          <div className="mt-8 grid gap-4 md:grid-cols-3">
            <Metric label="Total Emails" value={String(totalEmails)} hint="Loaded from the API" />
            <Metric label="Urgent Emails" value={String(urgentEmails)} hint="Score 8 or higher" />
            <Metric label="Opportunities" value={String(opportunities)} hint="Sales + Investor emails" />
          </div>
        </div>

        <div className="mt-10 grid gap-6 xl:grid-cols-[1.6fr_1fr]">
          <section>
            <div className="mb-4 flex items-center justify-between gap-4">
              <h2 className="text-xl font-semibold text-slate-950">Inbox</h2>
              <p className="text-sm text-slate-500">{emails.length ? `${emails.length} items` : 'No emails yet'}</p>
            </div>

            {emails.length === 0 ? (
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white/80 p-10 text-center text-slate-500 shadow-soft">
                No emails yet. Click <span className="font-semibold text-slate-700">Fetch Emails</span> to load sample data.
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2 2xl:grid-cols-2">
                {emails.map((email, index) => {
                  const key = email.subject || email.sender || String(index)
                  return (
                    <EmailCard
                      key={key}
                      email={email}
                      generating={replyLoadingId === key}
                      onGenerateReply={handleGenerateReply}
                    />
                  )
                })}
              </div>
            )}
          </section>

          <aside className="space-y-6">
            <div className="rounded-3xl border border-white/70 bg-slate-950 p-6 text-white shadow-soft">
              <p className="text-sm font-medium text-slate-300">Reply Preview</p>
              <div className="mt-4 min-h-40 rounded-2xl bg-white/5 p-4 text-sm leading-6 text-slate-100 ring-1 ring-white/10">
                {replyPreview || 'Click Generate Reply on any card to preview an AI response here.'}
              </div>
              <p className="mt-4 text-xs leading-5 text-slate-400">
                The reply is generated from the FastAPI backend at http://localhost:8000/api.
              </p>
            </div>

            {brief ? (
              <div className="space-y-6">
                <BriefCard title="🔥 Urgent" items={brief.urgent || []} tone="urgent" />
                <BriefCard title="💰 Opportunities" items={brief.opportunities || []} tone="opportunity" />
                <BriefCard title="⚠️ Risks" items={brief.risks || []} tone="risk" />
                <BriefCard
                  title="🧠 Suggested Focus"
                  items={[{ summary: brief.suggested_focus || brief.suggestedFocus || '' }]}
                  tone="focus"
                />
              </div>
            ) : (
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white/80 p-6 text-slate-500 shadow-soft">
                Founder Brief will appear here after you click <span className="font-semibold text-slate-700">Generate Founder Brief</span>.
              </div>
            )}
          </aside>
        </div>
      </section>
    </main>
  )
}
