import { Search, Plus } from 'lucide-react'

function WatchlistToolbar({ search, market, onSearch, onMarket, onAdd }) {
  return (
    <div className="ui-card flex flex-col gap-3 rounded-2xl border p-4 sm:flex-row">
      <div className="relative min-w-0 flex-1">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-600" />
        <input value={search} onChange={(event) => onSearch(event.target.value)} placeholder="Search saved tickers..." aria-label="Search watchlist" className="w-full rounded-xl border border-slate-700 bg-slate-950/50 py-2.5 pl-9 pr-3 text-sm text-slate-100 placeholder:text-slate-500 outline-none focus:border-cyan-300/50" />
      </div>
      <select value={market} onChange={(event) => onMarket(event.target.value)} aria-label="Filter watchlist market" className="rounded-xl border border-slate-700 bg-slate-950/50 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-cyan-300/50">
        <option value="ALL">All markets</option>
        <option value="INDIA">India</option>
        <option value="US">US</option>
      </select>
      <button type="button" onClick={onAdd} className="flex items-center justify-center gap-2 rounded-xl border border-cyan-300/25 px-4 py-2.5 text-sm font-medium text-cyan-300 hover:bg-cyan-400/10"><Plus size={16} /> Add stock</button>
    </div>
  )
}

export default WatchlistToolbar
