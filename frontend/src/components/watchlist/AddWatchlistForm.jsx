function AddWatchlistForm({ onSubmit, onCancel }) {
  return (
    <form className="ui-card ui-card--accent grid gap-3 rounded-2xl border p-4 sm:grid-cols-[1fr_150px_auto_auto]" onSubmit={(event) => { event.preventDefault(); onSubmit(event.currentTarget.ticker.value, event.currentTarget.market.value) }}>
      <input name="ticker" required pattern="[A-Za-z0-9.-]+" placeholder="Ticker, e.g. AAPL" aria-label="Ticker to add" className="rounded-xl border border-slate-700 bg-slate-950/50 px-3 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 outline-none focus:border-cyan-300/50" />
      <select name="market" defaultValue="INDIA" aria-label="Market to add" className="rounded-xl border border-slate-700 bg-slate-950/50 px-3 py-2.5 text-sm text-slate-100 outline-none"><option value="INDIA">India</option><option value="US">US</option></select>
      <button className="rounded-xl bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-slate-950">Save</button>
      <button type="button" onClick={onCancel} className="rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-400">Cancel</button>
    </form>
  )
}

export default AddWatchlistForm
