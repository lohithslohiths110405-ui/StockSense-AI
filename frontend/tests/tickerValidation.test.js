import test from 'node:test'
import assert from 'node:assert/strict'
import { normalizeTicker, validateTickerForMarket } from '../src/utils/tickerValidation.js'

test('normalizes valid US and Indian tickers without changing symbols', () => {
  assert.equal(normalizeTicker('  aapl '), 'AAPL')
  assert.equal(normalizeTicker(' reliance.ns '), 'RELIANCE.NS')
  assert.equal(validateTickerForMarket(' aapl ', 'US').error, '')
  assert.equal(validateTickerForMarket(' reliance.ns ', 'INDIA').error, '')
})

test('rejects ticker and market mismatches before submission', () => {
  assert.match(validateTickerForMarket('RELIANCE.NS', 'US').error, /US ticker/)
  assert.match(validateTickerForMarket('AAPL', 'INDIA').error, /Indian ticker/)
  assert.match(validateTickerForMarket('TCS', 'INDIA').error, /\.NS or \.BO/)
  assert.match(validateTickerForMarket('AAPL.US', 'US').error, /without an exchange suffix/)
})
