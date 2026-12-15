import { CalendarDays, Database, Globe2, Tag } from 'lucide-react'

const cards = [
  { label: 'Selected market', value: 'Not selected', icon: Globe2 },
  { label: 'Selected stock', value: 'No ticker', icon: Tag },
  { label: 'Latest close', value: '—', icon: Database },
  { label: 'Latest trading date', value: '—', icon: CalendarDays },
]

function MarketOverview() {
  return (
    <section>
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-200">Market overview</h2>
          <p className="mt-1 text-xs text-slate-500">Only verified market data is shown</p>
        </div>
        <span className="rounded-full border border-amber-400/20 bg-amber-400/5 px-3 py-1 text-[11px] font-medium text-amber-300">Awaiting data</span>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(({ label, value, icon: Icon }) => (
          <div key={label} className="ui-card ui-card--interactive rounded-2xl border p-4">
            <div className="flex items-center justify-between">
              <p className="text-xs text-slate-500">{label}</p>
              <Icon size={16} className="text-cyan-300" />
            </div>
            <p className="mt-5 text-lg font-semibold text-slate-300">{value}</p>
            {label === 'Latest close' && <p className="mt-1 text-[11px] text-slate-600">No verified price available</p>}
          </div>
        ))}
      </div>
    </section>
  )
}

export default MarketOverview
