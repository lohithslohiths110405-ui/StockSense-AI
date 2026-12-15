import { Search, SlidersHorizontal, X } from 'lucide-react'
import { useState } from 'react'
import { validateTickerForMarket } from '../../utils/tickerValidation'

const suggestedTickers = {
  India: ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS'],
  US: ['AAPL', 'MSFT', 'NVDA', 'GOOGL'],
}

function StockSearch({ onSearch }) {
  const [market, setMarket] = useState('India')
  const [ticker, setTicker] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  function submit(event) {
    event.preventDefault()
    const validation = validateTickerForMarket(ticker, market === 'India' ? 'INDIA' : 'US')
    if (validation.error) {
      setError(validation.error.replace('Enter a stock ticker.', 'Enter a ticker symbol.'))
      return
    }

    setError('')
    setIsLoading(true)
    Promise.resolve(onSearch({ ticker: validation.ticker, market })).finally(() => setIsLoading(false))
  }

  function chooseTicker(value) {
    setTicker(value)
    setError('')
  }

  function clearSearch() {
    setTicker('')
    setError('')
  }

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <div className="rounded-xl bg-cyan-400/10 p-2.5 text-cyan-300"><SlidersHorizontal size={18} /></div>
        <div>
          <h2 className="text-sm font-semibold text-slate-200">Find a stock</h2>
          <p className="mt-1 text-xs text-slate-500">Search supported Indian and US tickers</p>
        </div>
      </div>
      <form className="mt-5 grid gap-3 md:grid-cols-[minmax(0,1fr)_140px_auto]" onSubmit={submit} noValidate>
        <label className="sr-only" htmlFor="stock-search-ticker">Stock ticker</label>
        <div className="relative">
          <input id="stock-search-ticker" value={ticker} onChange={(event) => { setTicker(event.target.value); setError('') }} aria-invalid={Boolean(error)} aria-describedby={error ? 'stock-search-error' : 'stock-search-help'} placeholder={market === 'India' ? 'Try RELIANCE.NS or TCS.NS' : 'Try AAPL or MSFT'} className="w-full rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 pr-10 text-sm text-slate-200 placeholder:text-slate-600 outline-none focus:border-emerald-400/50" />
          {ticker && <button type="button" onClick={clearSearch} aria-label="Clear ticker search" className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-600 hover:text-slate-300"><X size={15} /></button>}
        </div>
        <label className="sr-only" htmlFor="stock-search-market">Market</label>
        <select id="stock-search-market" value={market} onChange={(event) => setMarket(event.target.value)} className="rounded-xl border border-slate-700 bg-slate-950/50 px-4 py-3 text-sm text-slate-300 outline-none focus:border-emerald-400/50">
          <option>India</option>
          <option>US</option>
        </select>
        <button type="submit" disabled={isLoading} className="flex items-center justify-center gap-2 rounded-xl bg-emerald-400 px-5 py-3 text-sm font-semibold text-slate-950 disabled:cursor-wait disabled:opacity-70">
          {isLoading ? <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-900/30 border-t-slate-950" /> : <Search size={16} />}
          {isLoading ? 'Searching' : 'Search'}
        </button>
      </form>
      <p id="stock-search-help" className="mt-3 text-xs text-slate-600">Indian symbols must include .NS or .BO. US symbols use the plain ticker.</p>
      {error && <p id="stock-search-error" role="alert" className="mt-2 text-xs leading-5 text-red-300 sm:text-sm">{error}</p>}
      <div className="mt-5">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-600">Suggested {market} tickers</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {suggestedTickers[market].map((value) => (
            <button key={value} type="button" onClick={() => chooseTicker(value)} className="rounded-lg border border-slate-800 px-2.5 py-1.5 text-xs text-slate-400 hover:border-emerald-400/30 hover:text-emerald-300">{value}</button>
          ))}
        </div>
      </div>
    </section>
  )
}

export default StockSearch
