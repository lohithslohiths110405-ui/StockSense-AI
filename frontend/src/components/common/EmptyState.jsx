import { BarChart3 } from 'lucide-react'

function EmptyState({ title = 'No data available yet', description = 'Connect a data source to see this view.' }) {
  return (
    <div className="ui-card flex min-h-56 flex-col items-center justify-center rounded-2xl border border-dashed px-6 text-center">
      <div className="mb-4 rounded-full bg-slate-800 p-3 text-slate-500">
        <BarChart3 size={22} />
      </div>
      <h3 className="text-sm font-semibold text-slate-200">{title}</h3>
      <p className="mt-2 max-w-md text-sm text-slate-500">{description}</p>
    </div>
  )
}

export default EmptyState
