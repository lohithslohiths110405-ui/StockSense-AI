export const chartTheme = {
  actual: 'var(--app-muted)',
  axis: 'var(--app-muted)',
  forecast: 'var(--app-positive)',
  grid: 'var(--app-border)',
  interactive: 'var(--app-interactive)',
  negative: 'var(--app-negative)',
  tooltipBackground: 'var(--app-surface-raised)',
  tooltipBorder: 'var(--app-border)',
  tooltipText: 'var(--app-text)',
}

export const chartTooltipStyle = {
  backgroundColor: chartTheme.tooltipBackground,
  border: `1px solid ${chartTheme.tooltipBorder}`,
  borderRadius: 12,
  color: chartTheme.tooltipText,
}
