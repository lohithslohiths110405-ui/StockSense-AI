import { CalendarClock, ChartNoAxesCombined, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { validateTickerForMarket } from '../../utils/tickerValidation'

const periods = [
  { value: '6mo', label: '6 months' },
  { value: '1y', label: '1 year' },
  { value: '2y', label: '2 years' },
]

function PredictionForm({ onSubmit, isLoading }) {
  const [ticker, setTicker] = useState('')
  const [market, setMarket] = useState('INDIA')
  const [period, setPeriod] = useState('2y')
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    const validation = validateTickerForMarket(ticker, market)
    if (validation.error) {
      setError(validation.error)
      return
    }
    setError('')
    onSubmit({ ticker: validation.ticker, market, historical_period: period })
  }

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <div className="rounded-xl bg-cyan-400/10 p-2.5 text-cyan-300"><ChartNoAxesCombined size={19} /></div>
        <div>
          <h2 className="text-sm font-semibold text-slate-200">Create a forecast</h2>
          <p className="mt-1 text-xs text-slate-500">Forecast the next available trading session using verified historical data.</p>
        </div>
      </div>
      <form className="mt-6 grid gap-3 md:grid-cols-[minmax(0,1.3fr)_140px_160px_auto]" onSubmit={submit} noValidate>
        <label className="sr-only" htmlFor="prediction-ticker">Stock ticker</label>
        <input id="prediction-ticker" value={ticker} onChange={(event) => { setTicker(event.target.value); setError('') }} aria-invalid={Boolean(error)} aria-describedby={error ? 'prediction-ticker-error' : 'prediction-ticker-help'} placeholder={market === 'US' ? 'Try AAPL or MSFT' : 'Try RELIANCE.NS or TCS.NS'} className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-200 placeholder:text-slate-600 outline-none focus:border-emerald-400/50" />
        <label className="sr-only" htmlFor="prediction-market">Market</label>
        <select id="prediction-market" value={market} onChange={(event) => setMarket(event.target.value)} className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-300 outline-none focus:border-emerald-400/50">
          <option value="INDIA">INDIA</option>
          <option value="US">US</option>
        </select>
        <label className="sr-only" htmlFor="prediction-period">Historical period</label>
        <select id="prediction-period" value={period} onChange={(event) => setPeriod(event.target.value)} className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-300 outline-none focus:border-emerald-400/50">
          {periods.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
        </select>
        <button type="submit" disabled={isLoading} className="flex items-center justify-center gap-2 rounded-xl bg-emerald-400 px-5 py-3 text-sm font-semibold text-slate-950 disabled:cursor-wait disabled:opacity-70">
          {isLoading ? <LoaderCircle size={16} className="animate-spin" /> : <CalendarClock size={16} />}
          {isLoading ? 'Forecasting' : 'Forecast'}
        </button>
      </form>
      <p id="prediction-ticker-help" className="mt-3 text-xs text-slate-600">US symbols use the plain ticker. Indian symbols must end in .NS or .BO.</p>
      {error && <p id="prediction-ticker-error" role="alert" className="mt-2 text-xs leading-5 text-red-300 sm:text-sm">{error}</p>}
    </section>
  )
}

export default PredictionForm
