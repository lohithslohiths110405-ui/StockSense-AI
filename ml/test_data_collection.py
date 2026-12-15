"""Small manual check for the stock-data collection module."""

from ml.data_collection.stock_data import get_historical_data


if __name__ == "__main__":
    historical_data = get_historical_data("AAPL", "2024-01-02", "2024-01-10")
    print(historical_data.head(5).to_string())
