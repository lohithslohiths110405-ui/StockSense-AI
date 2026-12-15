import { ExternalLink, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'

function WatchlistTable({ items, onRemove }) {
  return (
    <div className="ui-card overflow-hidden rounded-2xl border">
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full min-w-[700px] text-left text-sm">
          <thead className="border-b border-slate-800 text-xs text-slate-500"><tr><th className="px-5 py-4 font-medium">Ticker</th><th className="px-5 py-4 font-medium">Market</th><th className="px-5 py-4 font-medium">Latest close</th><th className="px-5 py-4 font-medium">Trading date</th><th className="px-5 py-4 text-right font-medium">Actions</th></tr></thead>
          <tbody className="divide-y divide-slate-800/80">{items.map((item) => <tr key={item.id}><td className="px-5 py-4 font-semibold text-slate-100">{item.ticker}</td><td className="px-5 py-4 text-slate-300">{item.market}</td><td className="px-5 py-4 text-slate-400">Unavailable</td><td className="px-5 py-4 text-slate-400">Unavailable</td><td className="px-5 py-4"><div className="flex justify-end gap-2"><Link to={`/stocks?ticker=${encodeURIComponent(item.ticker)}`} className="flex items-center gap-1 rounded-lg border border-cyan-300/20 px-3 py-2 text-xs text-cyan-300 hover:bg-cyan-400/10">View <ExternalLink size={13} /></Link><button type="button" onClick={() => onRemove(item)} className="flex items-center gap-1 rounded-lg border border-red-400/20 px-3 py-2 text-xs text-red-300 hover:bg-red-400/10"><Trash2 size={13} /> Remove</button></div></td></tr>)}</tbody>
        </table>
      </div>
      <div className="divide-y divide-slate-800/80 md:hidden">{items.map((item) => <article key={item.id} className="p-4"><div className="flex items-start justify-between"><div><p className="font-semibold text-slate-100">{item.ticker}</p><p className="mt-1 text-xs text-slate-400">{item.market}</p></div><span className="text-xs text-slate-500">No price data</span></div><div className="mt-4 flex gap-2"><Link to={`/stocks?ticker=${encodeURIComponent(item.ticker)}`} className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-200 hover:border-cyan-300/30 hover:text-cyan-300">View <ExternalLink size={13} /></Link><button type="button" onClick={() => onRemove(item)} className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-red-400/20 px-3 py-2 text-xs text-red-300 hover:bg-red-400/10"><Trash2 size={13} /> Remove</button></div></article>)}</div>
    </div>
  )
}

export default WatchlistTable
