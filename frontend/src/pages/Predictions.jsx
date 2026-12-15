import { useEffect, useMemo, useState } from 'react'
import DataState from '../components/common/DataState'
import HistorySummary from '../components/predictions/HistorySummary'
import HistoryTable from '../components/predictions/HistoryTable'
import HistoryToolbar from '../components/predictions/HistoryToolbar'
import ModelInformation from '../components/predictions/ModelInformation'
import PredictionCharts from '../components/predictions/PredictionCharts'
import PredictionForm from '../components/predictions/PredictionForm'
import PredictionResults from '../components/predictions/PredictionResults'
import { requestForecast } from '../services/predictionService'
import { listPredictionHistory } from '../services/predictionHistoryService'
import PageHeader from '../components/common/PageHeader'

function Predictions() {
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [history, setHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [historyError, setHistoryError] = useState('')
  const [historySearch, setHistorySearch] = useState('')
  const [historyMarket, setHistoryMarket] = useState('ALL')
  const [dateRange, setDateRange] = useState('ALL')
  const [historyOffset, setHistoryOffset] = useState(0)
  const pageSize = 20

  async function loadHistory(offset = 0) {
    setHistoryLoading(true)
    setHistoryError('')
    try {
      const records = await listPredictionHistory({ limit: pageSize, offset })
      setHistory(records)
      setHistoryOffset(offset)
    } catch (requestError) {
      setHistoryError(requestError.response?.data?.detail || 'Prediction history is unavailable. Sign in to view saved forecasts.')
    } finally {
      setHistoryLoading(false)
    }
  }

  useEffect(() => { loadHistory() }, [])

  const filteredHistory = useMemo(() => {
    const cutoff = dateRange === 'ALL' ? null : Date.now() - Number(dateRange) * 86400000
    return history.filter((item) => item.ticker.toLowerCase().includes(historySearch.toLowerCase()) && (historyMarket === 'ALL' || item.market === historyMarket) && (!cutoff || new Date(item.created_at).getTime() >= cutoff))
  }, [history, historySearch, historyMarket, dateRange])
  const evaluatedCount = history.filter((item) => item.actual_closing_price != null).length

  async function submitForecast(payload) {
    setError('')
    setResult(null)
    setIsLoading(true)
    try {
      const forecast = await requestForecast(payload)
      setResult(forecast)
      await loadHistory()
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'The forecast service is unavailable. No prediction was generated.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <>
      <PageHeader title="Stock Predictions" description="Generate a next-trading-day forecast from the verified FastAPI model service." />
      <div className="space-y-6">
        <PredictionForm onSubmit={submitForecast} isLoading={isLoading} />
        {error && <p role="alert" className="rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-300">{error}</p>}
        {result ? <><p role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 px-4 py-3 text-sm text-emerald-300">Forecast received from the model service.</p><PredictionResults result={result} /><PredictionCharts history={result.historical_data} forecast={result.forecast_data} evaluation={result.evaluation_data} market={result.market} /></> : <PredictionCharts />}
        <ModelInformation metrics={result?.metrics} market={result?.market} />
        <div className="border-t border-slate-800 pt-8">
          <PageHeader title="Prediction History" description="Review saved forecasts and verified outcomes. Predicted and actual values are kept distinct." />
          <div className="space-y-5">
            <HistorySummary savedStocks={null} totalForecasts={historyError ? null : history.length} evaluated={historyError ? null : evaluatedCount} />
            <HistoryToolbar search={historySearch} market={historyMarket} dateRange={dateRange} onSearch={setHistorySearch} onMarket={setHistoryMarket} onDateRange={setDateRange} />
            {historyError || historyLoading ? <DataState loading={historyLoading} error={historyError} /> : filteredHistory.length === 0 ? <DataState empty emptyMessage="No prediction history matches the current filters." /> : <HistoryTable items={filteredHistory} />}
            {!historyError && !historyLoading && <div className="flex items-center justify-between text-xs text-slate-500"><button type="button" disabled={historyOffset === 0} onClick={() => loadHistory(Math.max(0, historyOffset - pageSize))} className="rounded-lg border border-slate-700 px-3 py-2 disabled:cursor-not-allowed disabled:opacity-40">Previous</button><span>Showing {historyOffset + 1}–{historyOffset + filteredHistory.length}</span><button type="button" disabled={history.length < pageSize} onClick={() => loadHistory(historyOffset + pageSize)} className="rounded-lg border border-slate-700 px-3 py-2 disabled:cursor-not-allowed disabled:opacity-40">Next</button></div>}
          </div>
        </div>
      </div>
    </>
  )
}

export default Predictions
