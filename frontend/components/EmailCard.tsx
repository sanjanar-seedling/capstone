'use client'

import { Email } from '@/lib/api'

function getScoreClass(score: number) {
  if (score >= 8) return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
  if (score >= 5) return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
  return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
}

function getCategoryClass(category?: string) {
  const value = (category || 'Unknown').toLowerCase()
  if (value.includes('investor')) return 'bg-violet-50 text-violet-700 ring-1 ring-violet-200'
  if (value.includes('customer')) return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
  if (value.includes('sales')) return 'bg-sky-50 text-sky-700 ring-1 ring-sky-200'
  if (value.includes('partner')) return 'bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200'
  if (value.includes('spam')) return 'bg-slate-100 text-slate-600 ring-1 ring-slate-200'
  return 'bg-slate-100 text-slate-700 ring-1 ring-slate-200'
}

export default function EmailCard({
  email,
  onGenerateReply,
  generating,
}: {
  email: Email
  onGenerateReply: (email: Email) => void
  generating?: boolean
}) {
  const category = email.classification?.category || email.category || 'Unknown'
  const score = typeof email.score === 'number' ? email.score : email.score?.score ?? 0
  const summary = email.summary || email.body || 'No summary available.'
  const sender = email.sender || email.from || 'Unknown sender'

  return (
    <article className="group rounded-3xl border border-slate-200/70 bg-white/90 p-6 shadow-soft backdrop-blur transition duration-300 hover:-translate-y-1 hover:shadow-[0_28px_80px_rgba(15,23,42,0.12)]">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">{sender}</p>
          <h3 className="mt-2 line-clamp-2 text-lg font-semibold text-slate-950">{email.subject || 'Untitled email'}</h3>
        </div>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${getScoreClass(score)}`}>
          Score {score}
        </span>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${getCategoryClass(category)}`}>
          {category}
        </span>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
          {email.urgency || email.classification?.urgency || 'Medium'} urgency
        </span>
      </div>

      <p className="mt-4 line-clamp-4 text-sm leading-6 text-slate-600">{summary}</p>

      <button
        type="button"
        onClick={() => onGenerateReply(email)}
        disabled={generating}
        className="mt-6 inline-flex w-full items-center justify-center rounded-2xl bg-slate-950 px-4 py-3 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {generating ? 'Generating...' : 'Generate Reply'}
      </button>
    </article>
  )
}
