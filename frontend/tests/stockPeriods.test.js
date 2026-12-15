import test from 'node:test'
import assert from 'node:assert/strict'
import { STOCK_PERIODS } from '../src/utils/stockPeriods.js'

test('exposes the backend-supported historical periods', () => {
  assert.deepEqual(STOCK_PERIODS.map(({ value }) => value), ['1mo', '3mo', '6mo', '1y'])
  assert.deepEqual(STOCK_PERIODS.map(({ label }) => label), ['1M', '3M', '6M', '1Y'])
})
