function PageHeader({ eyebrow = 'STOCKSENSE AI', title, description, action }) {
  return (
    <div className="app-page-header mb-8 flex flex-col justify-between gap-5 md:flex-row md:items-end">
      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-400">{eyebrow}</p>
        <h1 className="text-3xl font-semibold tracking-tight text-white">{title}</h1>
        {description && <p className="mt-2 max-w-2xl text-sm text-slate-400">{description}</p>}
      </div>
      {action}
    </div>
  )
}

export default PageHeader
