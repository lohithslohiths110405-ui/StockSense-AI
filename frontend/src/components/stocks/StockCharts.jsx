import { BarChart3, LineChart as LineChartIcon } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { chartTheme, chartTooltipStyle } from '../../utils/chartTheme'
import { formatCurrency, getCurrency } from '../../utils/currency'
import { STOCK_PERIODS } from '../../utils/stockPeriods'

function StockCharts({ points = [], loading = false, market, period = '1mo', onPeriodChange = () => {} }) {
  const hasData = points.length > 0
  const isPricePositive = !hasData || Number(points.at(-1)?.close) >= Number(points[0]?.close)
  const currency = getCurrency(market)
  const formatTooltip = (value, name) => [name === 'close' ? formatCurrency(value, market) : Number(value).toLocaleString(), name === 'close' ? `Close (${currency.code})` : 'Volume']

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-200"><LineChartIcon size={17} className="text-emerald-400" /> Historical performance</div>
          <p className="mt-1 text-xs text-slate-500">Closing price ({currency.label}) and trading volume by verified session</p>
        </div>
        <div className="flex gap-1 rounded-lg border border-slate-800 bg-slate-950/40 p-1">
          {STOCK_PERIODS.map((item) => <button key={item.value} type="button" onClick={() => onPeriodChange(item.value)} className={`rounded-md px-2.5 py-1 text-[11px] font-semibold ${period === item.value ? 'bg-emerald-400/15 text-emerald-300' : 'text-slate-500 hover:text-slate-300'}`}>{item.label}</button>)}
        </div>
      </div>
      {loading ? <div className="ui-inset mt-6 rounded-xl border p-4" role="status"><div className="flex h-10 items-center text-sm text-slate-400"><span className="mr-3 h-4 w-4 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-300" />Loading verified market data...</div><div className="mt-3 grid gap-4 md:grid-cols-2"><span className="ui-skeleton ui-skeleton-block h-48" /><span className="ui-skeleton ui-skeleton-block h-48" /></div></div> : hasData ? (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <div className="h-64 min-w-0"><ResponsiveContainer width="100%" height="100%"><LineChart data={points} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}><CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" tick={{ fill: chartTheme.axis, fontSize: 10 }} minTickGap={32} /><YAxis tick={{ fill: chartTheme.axis, fontSize: 10 }} width={52} domain={['auto', 'auto']} tickFormatter={(value) => `${currency.symbol}${Number(value).toFixed(0)}`} /><Tooltip formatter={formatTooltip} contentStyle={chartTooltipStyle} /><Line type="monotone" dataKey="close" name="Close" stroke={isPricePositive ? chartTheme.forecast : chartTheme.negative} strokeWidth={2.25} dot={false} activeDot={{ r: 4 }} /></LineChart></ResponsiveContainer></div>
          <div className="h-64 min-w-0"><ResponsiveContainer width="100%" height="100%"><BarChart data={points} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}><CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" tick={{ fill: chartTheme.axis, fontSize: 10 }} minTickGap={32} /><YAxis tick={{ fill: chartTheme.axis, fontSize: 10 }} width={58} /><Tooltip formatter={formatTooltip} contentStyle={chartTooltipStyle} /><Bar dataKey="volume" name="Volume" fill={chartTheme.interactive} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
        </div>
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          {['Closing-price chart', 'Trading-volume chart'].map((title) => <div key={title} className="ui-inset flex h-64 flex-col items-center justify-center rounded-xl border border-dashed px-6 text-center"><BarChart3 size={23} className="mb-3 text-slate-500" /><p className="text-sm font-medium text-slate-200">{title} unavailable</p><p className="mt-2 text-xs leading-5 text-slate-400">Search for a supported ticker to load this period&apos;s history.</p></div>)}
        </div>
      )}
    </section>
  )
}

export default StockCharts
