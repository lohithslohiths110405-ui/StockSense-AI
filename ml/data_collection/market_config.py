"""Supported market metadata and example ticker symbols."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Market:
    """Configuration metadata for a supported stock exchange."""

    name: str
    country: str
    ticker_suffix: str


MARKETS: dict[str, Market] = {
    "NSE": Market(name="National Stock Exchange of India", country="India", ticker_suffix=".NS"),
    "BSE": Market(name="BSE Ltd.", country="India", ticker_suffix=".BO"),
    "NASDAQ": Market(name="Nasdaq Stock Market", country="United States", ticker_suffix=""),
    "NYSE": Market(name="New York Stock Exchange", country="United States", ticker_suffix=""),
}

EXAMPLE_TICKERS: dict[str, tuple[str, ...]] = {
    "India": ("RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS"),
    "United States": ("AAPL", "MSFT", "NVDA", "GOOGL"),
}
