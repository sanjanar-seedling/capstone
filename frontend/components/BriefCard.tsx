import { BriefItem } from '@/lib/api'

export default function BriefCard({
  title,
  items,
  tone,
}: {
  title: string
  items: BriefItem[]
  tone: 'urgent' | 'opportunity' | 'risk' | 'focus'
}) {
  const palette = {
    urgent: 'from-rose-50 to-white border-rose-200 text-rose-700',
    opportunity: 'from-emerald-50 to-white border-emerald-200 text-emerald-700',
    risk: 'from-amber-50 to-white border-amber-200 text-amber-700',
    focus: 'from-sky-50 to-white border-sky-200 text-sky-700',
  }[tone]

  if (tone === 'focus') {
    return (
      <section className={`rounded-3xl border bg-gradient-to-br p-6 shadow-soft ${palette}`}>
        <div className="flex items-center gap-3">
          <span className="text-2xl">🧠</span>
          <h3 className="text-lg font-semibold text-slate-950">{title}</h3>
        </div>
        <p className="mt-4 text-sm leading-6 text-slate-700">
          {items[0]?.summary || 'Focus on the highest-impact customer, investor, and revenue conversations first.'}
        </p>
      </section>
    )
  }

  return (
    <section className={`rounded-3xl border bg-gradient-to-br p-6 shadow-soft ${palette}`}>
      <div className="flex items-center justify-between gap-4">
        <h3 className="text-lg font-semibold text-slate-950">{title}</h3>
        <span className="rounded-full bg-white/80 px-3 py-1 text-xs font-semibold text-slate-600">
          {items.length} item{items.length === 1 ? '' : 's'}
        </span>
      </div>
      <div className="mt-5 space-y-3">
        {items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 p-4 text-sm text-slate-500">
            No items in this section.
          </div>
        ) : (
          items.map((item, index) => (
            <div key={`${item.subject || item.summary || index}`} className="rounded-2xl bg-white/90 p-4 text-sm text-slate-700 shadow-sm ring-1 ring-black/5">
              <p className="font-semibold text-slate-950">{item.subject || 'Untitled'}</p>
              <p className="mt-2 line-clamp-3 leading-6">{item.summary || item.body || 'No summary available.'}</p>
            </div>
          ))
        )}
      </div>
    </section>
  )
}
