import { Bookmark, CheckCircle2, LineChart } from 'lucide-react'

function HistorySummary({ savedStocks, totalForecasts, evaluated }) {
  const cards = [['Saved stocks', savedStocks, Bookmark], ['Total forecasts', totalForecasts, LineChart], ['Verified evaluations', evaluated, CheckCircle2]]
  return <div className="grid gap-3 md:grid-cols-3">{cards.map(([label, value, Icon]) => <div key={label} className="ui-card ui-card--interactive rounded-2xl border p-4"><div className="flex items-center justify-between"><p className="text-xs text-slate-400">{label}</p><Icon size={16} className="text-cyan-300" /></div><p className="mt-4 text-2xl font-semibold text-slate-100">{value == null ? '—' : value}</p><p className="mt-1 text-[11px] text-slate-400">{value == null ? 'Awaiting user data' : 'From verified user records'}</p></div>)}</div>
}

export default HistorySummary
