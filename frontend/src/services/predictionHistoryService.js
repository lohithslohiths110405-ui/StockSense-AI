import api from './api'

export async function listPredictionHistory(params = {}) {
  const { data } = await api.get('/predictions/history', { params })
  return data
}

export async function getPredictionHistory(id) {
  const { data } = await api.get(`/predictions/history/${id}`)
  return data
}
