import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import PageHeader from '../components/common/PageHeader'
import StockCharts from '../components/stocks/StockCharts'
import StockSearch from '../components/stocks/StockSearch'
import StockSummary from '../components/stocks/StockSummary'
import TechnicalIndicators from '../components/stocks/TechnicalIndicators'
import { getStockHistory } from '../services/stockService'
import { addToWatchlist as addToWatchlistService } from '../services/watchlistService'

function Stocks() {
  const [selection, setSelection] = useState(null)
  const [feedback, setFeedback] = useState('')
  const [points, setPoints] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [historyPeriod, setHistoryPeriod] = useState('1mo')
  const [searchParams] = useSearchParams()

  async function searchStock(value) {
    const market = value.market === 'India' ? 'INDIA' : value.market
    setSelection(value); setPoints([]); setError(''); setHistoryPeriod('1mo'); setLoading(true)
    try { const data = await getStockHistory({ ticker: value.ticker, market, period: '1mo' }); setPoints(data.points); setSelection({ ...value, market, exchange: data.exchange }) } catch (requestError) { setError(requestError.response?.data?.detail || 'Historical market data is unavailable.') } finally { setLoading(false) }
  }
  async function changeHistoryPeriod(period) {
    if (!selection || period === historyPeriod) return
    setHistoryPeriod(period); setError(''); setLoading(true)
    try { const data = await getStockHistory({ ticker: selection.ticker, market: selection.market, period }); setPoints(data.points); setSelection((current) => ({ ...current, exchange: data.exchange })) } catch (requestError) { setError(requestError.response?.data?.detail || 'Historical market data is unavailable.') } finally { setLoading(false) }
  }
  useEffect(() => { const ticker = searchParams.get('ticker'); if (ticker) searchStock({ ticker, market: ticker.endsWith('.NS') ? 'INDIA' : 'US' }) }, [searchParams])

  async function addToWatchlist() {
    try { await addToWatchlistService({ ticker: selection.ticker, market: selection.market }); setFeedback(`${selection.ticker} was added to your watchlist.`) } catch (requestError) { setFeedback(requestError.response?.data?.detail || 'Unable to add this stock to your watchlist.') }
  }

  return (
    <>
      <PageHeader title="Stock Explorer" description="Explore supported Indian and US equities using verified market data." />
      <div className="space-y-6">
        <StockSearch onSearch={(value) => { setFeedback(''); searchStock(value) }} />
        {error && <p role="alert" className="rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-300">{error}</p>}
        {feedback && <p role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 px-4 py-3 text-sm text-emerald-300">{feedback}</p>}
        <StockSummary selection={selection} point={points.at(-1)} exchange={selection?.exchange} onWatchlist={addToWatchlist} />
        <StockCharts points={points} loading={loading} market={selection?.market} period={historyPeriod} onPeriodChange={changeHistoryPeriod} />
        <TechnicalIndicators point={points.at(-1)} />
      </div>
    </>
  )
}

export default Stocks
