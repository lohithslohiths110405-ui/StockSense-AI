import { Bookmark, CalendarDays, Globe2 } from 'lucide-react'

function StockSummary({ selection, point, exchange, onWatchlist }) {
  const [ticker, market] = selection ? [selection.ticker, selection.market] : ['No stock selected', '—']

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500"><Globe2 size={14} /> {market} market <span className="text-slate-700">•</span> {exchange || 'Exchange pending'}</div>
          <h2 className="mt-3 text-2xl font-semibold text-white">{ticker}</h2>
          <p className="mt-1 text-xs text-slate-500">{point?.date ? `Latest verified session: ${point.date}` : 'Search a supported ticker to load verified market data.'}</p>
        </div>
        <button type="button" onClick={onWatchlist} disabled={!selection} className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm font-medium text-slate-300 hover:border-emerald-400/40 hover:text-emerald-300 disabled:cursor-not-allowed disabled:opacity-40"><Bookmark size={16} /> Add to watchlist</button>
      </div>
      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        {[['Coverage', point ? `${point.date}` : 'Awaiting selection', CalendarDays], ['Data status', point ? 'Verified market data' : 'No data loaded', Globe2]].map(([label, value, Icon]) => (
          <div key={label} className="ui-inset rounded-xl border p-4">
            <div className="flex items-center justify-between"><p className="text-xs text-slate-500">{label}</p><Icon size={15} className="text-slate-600" /></div>
            <p className="mt-4 text-lg font-semibold text-slate-100">{value}</p>
            <p className="mt-1 text-[11px] text-slate-400">{point ? `Source: ${exchange || market}` : 'Select a stock to begin'}</p>
          </div>
        ))}
      </div>
    </section>
  )
}

export default StockSummary
