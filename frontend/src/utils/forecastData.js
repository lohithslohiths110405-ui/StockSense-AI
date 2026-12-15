export function buildForecastChartData(historicalData = [], forecastData = []) {
  return [
    ...historicalData.map(({ date, actual }) => ({ date, actual })),
    ...forecastData.map(({ date, predicted, is_forecast: isForecast = true }) => ({
      date,
      predicted,
      isForecast,
    })),
  ]
}
