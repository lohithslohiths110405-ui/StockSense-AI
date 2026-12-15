export function normalizeTicker(value) {
  return value.trim().toUpperCase()
}

export function validateTickerForMarket(value, market) {
  const ticker = normalizeTicker(value)
  if (!ticker) {
    return { ticker, error: 'Enter a stock ticker.' }
  }

  if (market === 'US' && !/^[A-Z0-9-]+$/.test(ticker)) {
    return {
      ticker,
      error: 'Use a US ticker such as AAPL, MSFT, GOOGL, or TSLA without an exchange suffix.',
    }
  }

  if (market === 'INDIA' && !/^[A-Z0-9-]+\.(NS|BO)$/.test(ticker)) {
    return {
      ticker,
      error: 'Use an Indian ticker with .NS or .BO, such as RELIANCE.NS or TCS.NS.',
    }
  }

  return { ticker, error: '' }
}
