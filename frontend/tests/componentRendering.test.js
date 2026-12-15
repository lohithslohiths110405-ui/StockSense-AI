import { describe, expect, it } from 'vitest'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import SummaryCards from '../src/components/dashboard/SummaryCards.jsx'
import RecentActivity from '../src/components/dashboard/RecentActivity.jsx'
import StockCharts from '../src/components/stocks/StockCharts.jsx'
import PredictionCharts from '../src/components/predictions/PredictionCharts.jsx'
import HistoryTable from '../src/components/predictions/HistoryTable.jsx'

describe('dashboard component states', () => {
it('renders summary cards with real USD and forecast values', () => {
  const html = renderToStaticMarkup(createElement(SummaryCards, {
    market: 'US',
    point: { close: 100.25, date: '2026-11-16' },
    forecast: {
      market: 'US',
      predicted_next_trading_day_closing_price: 101.5,
      predicted_percentage_return: 1.25,
      metrics: { r2: 0.84, sample_count: 20 },
    },
  }))

  expect(html).toContain('Latest close')
  expect(html).toContain('$100.25')
  expect(html).toContain('$101.50')
  expect(html).toContain('Model R²')
})

it('renders loading, empty, error, chart, and history states', () => {
  const loading = renderToStaticMarkup(createElement(StockCharts, { loading: true, market: 'INDIA' }))
  const empty = renderToStaticMarkup(createElement(PredictionCharts))
  const error = renderToStaticMarkup(createElement(RecentActivity, { error: 'History unavailable.' }))
  const history = renderToStaticMarkup(createElement(HistoryTable, {
    items: [{
      id: 1,
      ticker: 'RELIANCE.NS',
      market: 'INDIA',
      prediction_date: '2026-11-16',
      target_date: null,
      predicted_closing_price: 2500,
      predicted_return: 0.01,
      actual_closing_price: null,
    }],
  }))

  expect(loading).toContain('Loading verified market data')
  expect(empty).toContain('Charts will appear after a forecast')
  expect(error).toContain('History unavailable')
  expect(history).toContain('₹2,500.00')
  expect(history).toContain('Pending')

  const completedHistory = renderToStaticMarkup(createElement(HistoryTable, {
    items: [{
      id: 2,
      ticker: 'AAPL',
      market: 'US',
      prediction_date: '2026-11-16',
      target_date: '2026-11-17',
      predicted_closing_price: 353.79,
      predicted_return: 0.005,
      actual_closing_price: 351.91,
      status: 'Completed',
      difference_amount: 1.88,
      difference_percentage: 0.534228,
    }],
  }))
  expect(completedHistory).toContain('Difference amount')
  expect(completedHistory).toContain('$1.88')
  expect(completedHistory).toContain('0.53%')
})
})
