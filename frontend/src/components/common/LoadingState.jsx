function LoadingState({ label = 'Loading workspace data...' }) {
  return (
    <div className="ui-card rounded-2xl border p-5 sm:p-6" role="status">
      <div className="flex items-center gap-3 text-sm text-slate-400">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-300" />
        {label}
      </div>
      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <span className="ui-skeleton ui-skeleton-block" />
        <span className="ui-skeleton ui-skeleton-block" />
        <span className="ui-skeleton ui-skeleton-block" />
      </div>
    </div>
  )
}

export default LoadingState
