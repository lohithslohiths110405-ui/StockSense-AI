import { Activity, CircleAlert } from 'lucide-react'

const indicators = ['RSI (14)', 'MACD', 'SMA (20)', 'SMA (50)', 'EMA (20)', 'Bollinger Bands']

function TechnicalIndicators({ point }) {
  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-center gap-2 text-sm font-semibold text-slate-200"><Activity size={17} className="text-emerald-400" /> Technical indicators</div>
      <p className="mt-1 text-xs text-slate-500">Calculated values appear only when supplied by the backend.</p>
      <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {indicators.map((indicator) => { const key = { 'RSI (14)': 'RSI_14', MACD: 'MACD', 'SMA (20)': 'SMA_20', 'SMA (50)': 'SMA_50', 'EMA (20)': 'EMA_20', 'Bollinger Bands': 'Bollinger_Upper' }[indicator]; const value = point?.indicators?.[key]; return <div key={indicator} className="ui-inset flex items-center justify-between rounded-xl border p-4"><div><p className="text-xs font-medium text-slate-200">{indicator}</p><p className="mt-1 text-[11px] text-slate-400">{value == null ? 'Unavailable' : value.toFixed(2)}</p></div><CircleAlert size={16} className={value == null ? 'text-slate-500' : 'text-cyan-300'} /></div> })}
      </div>
    </section>
  )
}

export default TechnicalIndicators
