import { ArrowDownRight, ArrowUpRight, CircleGauge, Target, TrendingUp } from 'lucide-react'
import { formatCurrency, getCurrency } from '../../utils/currency'

function formatReturn(value) {
  return value == null || !Number.isFinite(Number(value)) ? '—' : `${Number(value).toFixed(2)}%`
}

function SummaryCards({ point, forecast, market }) {
  const currency = getCurrency(market || forecast?.market)
  const returnValue = forecast?.predicted_percentage_return
  const isPositive = Number(returnValue) >= 0
  const cards = [
    {
      label: 'Latest close',
      value: formatCurrency(point?.close ?? forecast?.latest_available_closing_price, market || forecast?.market),
      detail: point?.date ? `As of ${point.date}` : 'Select a stock to load market data',
      icon: TrendingUp,
      accent: 'text-sky-300',
    },
    {
      label: 'Next-session target',
      value: formatCurrency(forecast?.predicted_next_trading_day_closing_price, market || forecast?.market),
      detail: forecast ? `XGBoost forecast · ${currency.label}` : 'Run a forecast to see the target',
      icon: Target,
      accent: 'text-emerald-300',
    },
    {
      label: 'Predicted change',
      value: formatReturn(returnValue),
      detail: forecast ? 'Expected next-session return' : 'Available after forecasting',
      icon: isPositive ? ArrowUpRight : ArrowDownRight,
      accent: forecast ? (isPositive ? 'text-emerald-300' : 'text-red-300') : 'text-slate-500',
    },
    {
      label: 'Model R²',
      value: forecast?.metrics?.r2 == null ? '—' : Number(forecast.metrics.r2).toFixed(3),
      detail: forecast?.metrics ? `${forecast.metrics.sample_count} chronological holdout sessions` : 'Provided with forecast evaluation',
      icon: CircleGauge,
      accent: 'text-cyan-300',
    },
  ]

  return (
    <section aria-label="Market summary" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map(({ label, value, detail, icon: Icon, accent }) => (
        <article key={label} className="ui-card ui-card--interactive rounded-2xl border p-4">
          <div className="flex items-start justify-between gap-3">
            <p className="text-xs font-medium text-slate-500">{label}</p>
            <Icon size={17} className={accent} />
          </div>
          <p className="mt-4 text-2xl font-semibold tracking-tight text-slate-100">{value}</p>
          <p className="mt-2 truncate text-[11px] text-slate-600">{detail}</p>
        </article>
      ))}
    </section>
  )
}

export default SummaryCards
