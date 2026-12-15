import { ArrowUpRight } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import RecentActivity from '../components/dashboard/RecentActivity'
import SummaryCards from '../components/dashboard/SummaryCards'
import PageHeader from '../components/common/PageHeader'
import ModelInformation from '../components/predictions/ModelInformation'
import PredictionCharts from '../components/predictions/PredictionCharts'
import PredictionForm from '../components/predictions/PredictionForm'
import PredictionResults from '../components/predictions/PredictionResults'
import StockCharts from '../components/stocks/StockCharts'
import StockSearch from '../components/stocks/StockSearch'
import StockSummary from '../components/stocks/StockSummary'
import TechnicalIndicators from '../components/stocks/TechnicalIndicators'
import { useAuth } from '../context/AuthContext'
import { requestForecast } from '../services/predictionService'
import { listPredictionHistory } from '../services/predictionHistoryService'
import { getStockHistory } from '../services/stockService'
import { addToWatchlist, listWatchlist } from '../services/watchlistService'

function Dashboard() {
  const { user } = useAuth()
  const [selection, setSelection] = useState(null)
  const [points, setPoints] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [forecastResult, setForecastResult] = useState(null)
  const [forecastError, setForecastError] = useState('')
  const [forecastLoading, setForecastLoading] = useState(false)
  const [watchlistCount, setWatchlistCount] = useState(null)
  const [recentHistory, setRecentHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [historyError, setHistoryError] = useState('')
  const [historyPeriod, setHistoryPeriod] = useState('1mo')

  const loadRecentHistory = useCallback(async () => {
    setHistoryLoading(true)
    setHistoryError('')
    try {
      const items = await listPredictionHistory({ limit: 5, offset: 0 })
      setRecentHistory(items)
    } catch (requestError) {
      setHistoryError(requestError.response?.data?.detail || 'Prediction history is unavailable.')
    } finally {
      setHistoryLoading(false)
    }
  }, [])

  useEffect(() => {
    listWatchlist().then((items) => setWatchlistCount(items.length)).catch(() => setWatchlistCount(null))
    listPredictionHistory({ limit: 5, offset: 0 })
      .then(setRecentHistory)
      .catch((requestError) => setHistoryError(requestError.response?.data?.detail || 'Prediction history is unavailable.'))
      .finally(() => setHistoryLoading(false))
  }, [loadRecentHistory])

  async function searchStock(value) {
    const market = value.market === 'India' ? 'INDIA' : 'US'
    setSelection(value)
    setPoints([])
    setError('')
    setFeedback('')
    setForecastResult(null)
    setForecastError('')
    setHistoryPeriod('1mo')
    setLoading(true)
    try {
      const data = await getStockHistory({ ticker: value.ticker, market, period: '1mo' })
      setPoints(data.points)
      setSelection({ ...value, market, exchange: data.exchange })
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Historical market data is unavailable.')
    } finally {
      setLoading(false)
    }

  }

  async function changeHistoryPeriod(period) {
    if (!selection || period === historyPeriod) return
    setHistoryPeriod(period)
    setError('')
    setLoading(true)
    try {
      const data = await getStockHistory({ ticker: selection.ticker, market: selection.market, period })
      setPoints(data.points)
      setSelection((current) => ({ ...current, exchange: data.exchange }))
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Historical market data is unavailable.')
    } finally {
      setLoading(false)
    }
  }

  async function submitForecast(payload) {
    setForecastError('')
    setForecastResult(null)
    setForecastLoading(true)
    try {
      const result = await requestForecast(payload)
      setForecastResult(result)
      await loadRecentHistory()
    } catch (requestError) {
      setForecastError(requestError.response?.data?.detail || 'The forecast service is unavailable. No prediction was generated.')
    } finally {
      setForecastLoading(false)
    }
  }

  async function saveToWatchlist() {
    try {
      await addToWatchlist({ ticker: selection.ticker, market: selection.market })
      setFeedback(`${selection.ticker} was added to your watchlist.`)
    } catch (requestError) {
      setFeedback(requestError.response?.data?.detail || 'Unable to add this stock to your watchlist.')
    }
  }

  return (
    <>
      <PageHeader title="Market dashboard" description={`Welcome${user?.full_name ? `, ${user.full_name}` : ''}. Monitor verified market data, forecasts, and model performance in one workspace.`} action={<Link to="/stocks" className="flex items-center gap-2 rounded-xl bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-emerald-300">Explore markets <ArrowUpRight size={16} /></Link>} />
      <div className="space-y-6">
        <StockSearch onSearch={searchStock} />
        {error && <p role="alert" className="rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-300">{error}</p>}
        {feedback && <p role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 px-4 py-3 text-sm text-emerald-300">{feedback}</p>}
        <StockSummary selection={selection} point={points.at(-1)} exchange={selection?.exchange} onWatchlist={saveToWatchlist} />
        <SummaryCards point={points.at(-1)} forecast={forecastResult} market={selection?.market || forecastResult?.market} />
        <StockCharts points={points} loading={loading} market={selection?.market || forecastResult?.market} period={historyPeriod} onPeriodChange={changeHistoryPeriod} />
        <TechnicalIndicators point={points.at(-1)} />
        <div className="ui-card rounded-2xl border p-4 text-sm text-slate-400">Saved watchlist stocks: <span className="font-semibold text-slate-100">{watchlistCount == null ? '—' : watchlistCount}</span></div>
        <PredictionForm onSubmit={submitForecast} isLoading={forecastLoading} />
        {forecastError && <p role="alert" className="rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-300">{forecastError}</p>}
        {forecastResult && <><p role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 px-4 py-3 text-sm text-emerald-300">Forecast received from the model service.</p><PredictionResults result={forecastResult} /><PredictionCharts history={forecastResult.historical_data} forecast={forecastResult.forecast_data} evaluation={forecastResult.evaluation_data} market={forecastResult.market} /><ModelInformation metrics={forecastResult.metrics} market={forecastResult.market} /></>}
        <RecentActivity items={recentHistory} loading={historyLoading} error={historyError} />
      </div>
    </>
  )
}

export default Dashboard
