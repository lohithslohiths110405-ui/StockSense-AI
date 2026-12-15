import axios from 'axios'

export const TOKEN_KEY = 'stocksense_access_token'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})

api.interceptors.request.use((config) => {
  const token = window.localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      window.localStorage.removeItem(TOKEN_KEY)
      window.dispatchEvent(new Event('stocksense:unauthorized'))
    }
    if (!error.response) error.message = 'Unable to reach the backend service.'
    return Promise.reject(error)
  },
)

export default api
