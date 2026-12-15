import { BrainCircuit, Gauge } from 'lucide-react'
import { formatCurrency, getCurrency } from '../../utils/currency'

function ModelInformation({ metrics = {}, market }) {
  const metricItems = [['MAE', metrics.mae, true], ['RMSE', metrics.rmse, true], ['R²', metrics.r2, false]]
  const availableMetrics = metricItems.filter(([, value]) => value != null)
  const currency = getCurrency(market)
  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-center gap-2 text-sm font-semibold text-slate-100"><BrainCircuit size={17} className="text-cyan-300" /> Model information</div>
      <p className="mt-4 text-sm leading-6 text-slate-400">XGBoost Regressor uses technical indicators and historical price features to estimate the next trading day&apos;s closing-price percentage return.</p>
      <div className="mt-4 flex flex-wrap gap-2 text-[11px] text-slate-400"><span className="rounded-lg bg-slate-800 px-2.5 py-1.5">Technical indicators</span><span className="rounded-lg bg-slate-800 px-2.5 py-1.5">Historical price features</span><span className="rounded-lg bg-slate-800 px-2.5 py-1.5">Next-session target</span></div>
      {availableMetrics.length > 0 ? <><div className="mt-6 grid grid-cols-2 gap-3">{availableMetrics.map(([label, value, isPriceMetric]) => <div key={label} className="ui-inset rounded-xl border p-3"><div className="flex items-center gap-1 text-[11px] text-slate-400"><Gauge size={13} /> {label}</div><p className="mt-3 text-sm font-semibold text-slate-100">{isPriceMetric ? formatCurrency(value, market) : Number(value).toFixed(4)}</p></div>)}</div><p className="mt-4 text-xs text-slate-400">Chronological holdout: {metrics.evaluation_start} to {metrics.evaluation_end} ({metrics.sample_count} sessions). Price metrics: {currency.label} closing-price units.</p></> : <p className="ui-inset mt-6 rounded-xl border border-dashed p-4 text-xs text-slate-400">Evaluation metrics were not provided by the forecast service.</p>}
    </section>
  )
}

export default ModelInformation
