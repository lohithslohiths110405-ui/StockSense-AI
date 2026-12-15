import { ArrowRight, BrainCircuit, LoaderCircle } from 'lucide-react'
import { useState } from 'react'

function ForecastPanel() {
  const [ticker, setTicker] = useState('')
  const [market, setMarket] = useState('India')
  const [isLoading, setIsLoading] = useState(false)

  function handleSubmit(event) {
    event.preventDefault()
    setIsLoading(true)
    window.setTimeout(() => setIsLoading(false), 500)
  }

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <div className="rounded-xl bg-cyan-400/10 p-2.5 text-cyan-300"><BrainCircuit size={19} /></div>
        <div>
          <h2 className="text-sm font-semibold text-slate-200">Next-session forecast</h2>
          <p className="mt-1 text-xs text-slate-500">XGBoost Regressor · next trading day closing price</p>
        </div>
      </div>
      <form className="mt-6 grid gap-3 sm:grid-cols-[1fr_150px_auto]" onSubmit={handleSubmit}>
        <label className="sr-only" htmlFor="forecast-ticker">Stock ticker</label>
        <input id="forecast-ticker" value={ticker} onChange={(event) => setTicker(event.target.value)} placeholder="Enter ticker, e.g. AAPL" className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-200 placeholder:text-slate-600 outline-none focus:border-emerald-400/50" />
        <label className="sr-only" htmlFor="forecast-market">Market</label>
        <select id="forecast-market" value={market} onChange={(event) => setMarket(event.target.value)} className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-300 outline-none focus:border-emerald-400/50">
          <option>India</option>
          <option>US</option>
        </select>
        <button type="submit" disabled={!ticker.trim() || isLoading} className="flex items-center justify-center gap-2 rounded-xl bg-emerald-400 px-5 py-3 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-500">
          {isLoading ? <LoaderCircle size={16} className="animate-spin" /> : <>Forecast <ArrowRight size={16} /></>}
        </button>
      </form>
      <div className="ui-inset mt-5 rounded-xl border border-dashed px-4 py-5 text-center">
        <p className="text-sm font-medium text-slate-300">{isLoading ? 'Preparing forecast request...' : 'No forecast result yet'}</p>
        <p className="mt-2 text-xs leading-5 text-slate-500">Forecast results will come from the FastAPI service. No prediction is generated in the frontend.</p>
      </div>
    </section>
  )
}

export default ForecastPanel
