import { BarChart3 } from 'lucide-react'
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from 'recharts'
import { buildForecastChartData } from '../../utils/forecastData'
import { chartTheme, chartTooltipStyle } from '../../utils/chartTheme'
import { formatCurrency, getCurrency } from '../../utils/currency'

function PredictionCharts({ history = [], forecast = [], evaluation = [], market }) {
  const hasHistory = history.length > 0
  const hasForecast = forecast.length > 0
  const hasEvaluation = evaluation.length > 0
  const currency = getCurrency(market)
  const historicalChartData = buildForecastChartData(history, forecast)
  const previousClose = history.at(-1)?.actual
  const predictedClose = forecast[0]?.predicted
  const forecastColor = previousClose != null && predictedClose != null
    && Number.isFinite(Number(previousClose)) && Number.isFinite(Number(predictedClose))
    && Number(predictedClose) < Number(previousClose)
    ? chartTheme.negative
    : chartTheme.forecast
  const chart = (data, predictedKey, actualKey, label, forecastPoint = false) => (
    <div className="ui-inset rounded-xl border p-4">
      <p className="text-xs font-medium text-slate-300">{label} <span className="text-slate-500">({currency.code})</span></p>
      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}><CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" tick={{ fill: chartTheme.axis, fontSize: 10 }} minTickGap={32} /><YAxis tick={{ fill: chartTheme.axis, fontSize: 10 }} width={58} domain={['auto', 'auto']} tickFormatter={(value) => `${currency.symbol}${Number(value).toFixed(0)}`} /><Tooltip formatter={(value, name) => [formatCurrency(value, market), name]} contentStyle={chartTooltipStyle} /><Legend wrapperStyle={{ fontSize: 12, color: chartTheme.axis }} /><Line dataKey={actualKey} name="Actual close" stroke={chartTheme.actual} strokeWidth={2} dot={false} connectNulls={false} />{forecastPoint ? <Scatter dataKey={predictedKey} name="Predicted next close" fill={forecastColor} line={{ stroke: forecastColor, strokeDasharray: '4 4' }} shape="circle" /> : <Line dataKey={predictedKey} name="Predicted close" stroke={chartTheme.interactive} strokeWidth={2} dot={false} />}</LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-center gap-2 text-sm font-semibold text-slate-200"><BarChart3 size={17} className="text-emerald-400" /> Forecast visualization</div>
      <p className="mt-1 text-xs text-slate-400">Actual closes are muted; forecast color reflects its direction.</p>
      {hasHistory || hasForecast || hasEvaluation ? <div className="mt-5 grid gap-4 lg:grid-cols-2">{hasHistory || hasForecast ? chart(historicalChartData, 'predicted', 'actual', 'Historical closes and next-session forecast', true) : null}{hasEvaluation && chart(evaluation, 'predicted', 'actual', 'Chronological holdout evaluation')}</div> : <div className="mt-5 flex min-h-48 flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 px-6 text-center"><BarChart3 size={24} className="mb-3 text-slate-600" /><p className="text-sm font-medium text-slate-300">Charts will appear after a forecast</p><p className="mt-2 text-xs text-slate-500">No historical series or evaluation data has been supplied.</p></div>}
    </section>
  )
}

export default PredictionCharts
