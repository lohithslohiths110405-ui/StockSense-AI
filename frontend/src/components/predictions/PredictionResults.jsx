import { ArrowDownRight, ArrowUpRight, CalendarDays, Cpu, Target, TrendingUp } from 'lucide-react'
import { formatCurrency } from '../../utils/currency'

function PredictionResults({ result }) {
  const returnValue = Number(result.predicted_percentage_return)
  const isPositive = returnValue >= 0
  const cards = [
    ['Latest close', formatCurrency(result.latest_available_closing_price, result.market), TrendingUp],
    ['Predicted next close', formatCurrency(result.predicted_next_trading_day_closing_price, result.market), Target],
    ['Last trading date', result.last_available_trading_date, CalendarDays],
    ['Model', result.model_name, Cpu],
  ]

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
        <div>
          <p className="text-xs text-slate-500">{result.market} · {result.ticker}</p>
          <h2 className="mt-2 text-lg font-semibold text-slate-100">Forecast result</h2>
        </div>
        <span className={`flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ${isPositive ? 'bg-green-500/10 text-green-400' : 'bg-red-400/10 text-red-300'}`}>
          {isPositive ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
          {Number.isFinite(returnValue) ? `${returnValue.toFixed(2)}%` : '—'}
        </span>
      </div>
      <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value, Icon]) => <div key={label} className="ui-inset rounded-xl border p-4"><div className="flex items-center justify-between"><p className="text-xs text-slate-400">{label}</p><Icon size={15} className="text-cyan-300" /></div><p className="mt-4 truncate text-lg font-semibold text-slate-100">{value ?? '—'}</p></div>)}
      </div>
      <div className={`mt-4 rounded-xl border p-4 ${isPositive ? 'border-green-500/20 bg-green-500/5' : 'border-red-400/20 bg-red-400/5'}`}>
        <p className="text-xs font-medium text-emerald-300">Forecast target</p>
        <p className="mt-1 text-sm text-slate-300">{result.forecast_target_description}</p>
      </div>
    </section>
  )
}

export default PredictionResults
