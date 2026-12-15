import { AlertCircle, LoaderCircle } from 'lucide-react'

function DataState({ loading = false, error = '', empty = false, emptyMessage = 'No records available.' }) {
  if (loading) {
    return (
      <div className="ui-card rounded-2xl border p-5 sm:p-6" role="status" aria-label="Loading verified data">
        <div className="flex items-center gap-3 text-sm text-slate-400">
          <LoaderCircle size={17} className="animate-spin text-cyan-300" />
          Loading verified data...
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <span className="ui-skeleton ui-skeleton-block" />
          <span className="ui-skeleton ui-skeleton-block" />
          <span className="ui-skeleton ui-skeleton-block" />
        </div>
      </div>
    )
  }
  if (error) {
    return <div role="alert" className="flex min-h-40 items-center justify-center gap-3 rounded-2xl border border-red-400/20 bg-red-400/5 px-6 text-center text-sm text-red-300"><AlertCircle size={17} />{error}</div>
  }
  if (empty) {
    return <div className="ui-card flex min-h-40 items-center justify-center rounded-2xl border border-dashed px-6 text-center text-sm text-slate-400">{emptyMessage}</div>
  }
  return null
}

export default DataState
