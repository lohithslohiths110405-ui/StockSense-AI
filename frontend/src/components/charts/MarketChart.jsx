import { BarChart3, LineChart as LineChartIcon } from 'lucide-react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { chartTheme, chartTooltipStyle } from '../../utils/chartTheme'

const ranges = ['1M', '3M', '6M', '1Y']

function MarketChart({ data = [], range = '1M', onRangeChange = () => {} }) {
  const hasData = data.length > 0
  const isPositive = !hasData || Number(data.at(-1)?.close) >= Number(data[0]?.close)

  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <LineChartIcon size={17} className="text-emerald-400" />
            Price performance
          </div>
          <p className="mt-1 text-xs text-slate-500">Historical closing price and verified market sessions</p>
        </div>
        <div className="flex gap-1 rounded-lg border border-slate-800 bg-slate-950/40 p-1">
          {ranges.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => onRangeChange(item)}
              className={`rounded-md px-2.5 py-1 text-[11px] font-semibold ${range === item ? 'bg-emerald-400/15 text-emerald-300' : 'text-slate-500 hover:text-slate-300'}`}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      {hasData ? (
        <div className="mt-6 h-72 w-full min-w-0">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
              <YAxis stroke={chartTheme.axis} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={chartTooltipStyle} />
              <Line type="monotone" dataKey="close" stroke={isPositive ? chartTheme.forecast : chartTheme.negative} strokeWidth={2.25} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="ui-inset mt-6 flex h-72 flex-col items-center justify-center rounded-xl border border-dashed px-6 text-center">
          <BarChart3 size={24} className="mb-3 text-slate-600" />
          <p className="text-sm font-medium text-slate-300">Historical chart unavailable</p>
          <p className="mt-2 max-w-sm text-xs leading-5 text-slate-500">Verified closing prices will appear here when the market data service is connected.</p>
        </div>
      )}
    </section>
  )
}

export default MarketChart
