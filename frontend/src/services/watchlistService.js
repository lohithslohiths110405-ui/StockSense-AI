import api from './api'

export async function listWatchlist() {
  const { data } = await api.get('/watchlists/')
  return data
}

export async function addToWatchlist(payload) {
  const { data } = await api.post('/watchlists/', payload)
  return data
}

export async function removeFromWatchlist(id) {
  await api.delete(`/watchlists/${id}`)
}
