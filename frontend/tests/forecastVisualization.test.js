import assert from 'node:assert/strict'
import test from 'node:test'
import { buildForecastChartData } from '../src/utils/forecastData.js'

test('keeps historical actuals and the next-session forecast as distinct chart points', () => {
  const chartData = buildForecastChartData(
    [{ date: '2026-01-02', actual: 100 }],
    [{ date: 'Next trading session', predicted: 101, is_forecast: true }],
  )

  assert.deepEqual(chartData, [
    { date: '2026-01-02', actual: 100 },
    { date: 'Next trading session', predicted: 101, isForecast: true },
  ])
})
