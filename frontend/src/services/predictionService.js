import api from './api'

export async function requestForecast(payload) {
  const { data } = await api.post('/predictions/forecast', payload)
  return data
}
