import { describe, expect, it } from 'vitest'
import api from '../src/services/api.js'
import { requestPasswordReset, resetPassword } from '../src/services/authService.js'
import { listPredictionHistory } from '../src/services/predictionHistoryService.js'
import { requestForecast } from '../src/services/predictionService.js'
import { getStockHistory } from '../src/services/stockService.js'

describe('frontend API service contracts', () => {
it('forwards selected history period and market to the stock API', async () => {
  const originalGet = api.get
  let request
  api.get = async (path, config) => {
    request = { path, config }
    return { data: { points: [] } }
  }

  try {
    await getStockHistory({ ticker: 'AAPL', market: 'US', period: '3mo' })
  } finally {
    api.get = originalGet
  }

  expect(request).toEqual({
    path: '/stocks/history',
    config: { params: { ticker: 'AAPL', market: 'US', period: '3mo' } },
  })
})

it('uses the existing authenticated forecast and history endpoints', async () => {
  const originalGet = api.get
  const originalPost = api.post
  const requests = []
  api.get = async (path, config) => {
    requests.push({ method: 'GET', path, config })
    return { data: [] }
  }
  api.post = async (path, data) => {
    requests.push({ method: 'POST', path, data })
    return { data: { ticker: 'AAPL', market: 'US' } }
  }

  try {
    await requestForecast({ ticker: 'AAPL', market: 'US', historical_period: '1y' })
    await listPredictionHistory({ limit: 5, offset: 0 })
  } finally {
    api.get = originalGet
    api.post = originalPost
  }

  expect(requests).toEqual([
    { method: 'POST', path: '/predictions/forecast', data: { ticker: 'AAPL', market: 'US', historical_period: '1y' } },
    { method: 'GET', path: '/predictions/history', config: { params: { limit: 5, offset: 0 } } },
  ])
})

it('uses the password-reset request and completion endpoints', async () => {
  const originalPost = api.post
  const requests = []
  api.post = async (path, data) => {
    requests.push({ path, data })
    return { data: { message: 'ok' } }
  }

  try {
    await requestPasswordReset('person@example.com')
    await resetPassword({ token: 'opaque-token', new_password: 'StrongPass1' })
  } finally {
    api.post = originalPost
  }

  expect(requests).toEqual([
    { path: '/auth/forgot-password', data: { email: 'person@example.com' } },
    { path: '/auth/reset-password', data: { token: 'opaque-token', new_password: 'StrongPass1' } },
  ])
})
})
