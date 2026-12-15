import test from 'node:test'
import assert from 'node:assert/strict'
import { formatCurrency, getCurrency } from '../src/utils/currency.js'

test('formats US and Indian prices with their market currencies', () => {
  assert.equal(getCurrency('US').label, 'USD ($)')
  assert.equal(getCurrency('INDIA').label, 'INR (₹)')
  assert.equal(formatCurrency(123.4, 'US'), '$123.40')
  assert.equal(formatCurrency(9876.5, 'INDIA'), '₹9,876.50')
})
