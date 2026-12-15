const currencies = {
  US: { code: 'USD', label: 'USD ($)', symbol: '$' },
  INDIA: { code: 'INR', label: 'INR (₹)', symbol: '₹' },
}

export function getCurrency(market) {
  return currencies[market === 'India' ? 'INDIA' : market] || currencies.US
}

export function formatCurrency(value, market) {
  if (value == null || !Number.isFinite(Number(value))) return '—'
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: getCurrency(market).code,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value))
}
