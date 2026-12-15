import api from './api'

export async function getStockHistory({ ticker, market, period }) {
  const { data } = await api.get('/stocks/history', { params: { ticker, market, period } })
  return data
}
