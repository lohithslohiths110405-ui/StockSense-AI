"""Download real historical data, clean it, and generate EDA charts."""

import argparse
from datetime import date, timedelta
from pathlib import Path

from ml.data_collection.stock_data import get_historical_data
from ml.eda.stock_analysis import generate_eda_report
from ml.preprocessing.data_cleaning import clean_stock_data
from ml.preprocessing.data_validation import validate_stock_data


def main() -> None:
    today = date.today()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", default="AAPL", help="Yahoo Finance ticker symbol.")
    parser.add_argument("--start", default=(today - timedelta(days=730)).isoformat())
    parser.add_argument("--end", default=today.isoformat())
    parser.add_argument(
        "--output",
        default=str(Path("artifacts") / "eda"),
        help="Directory for generated charts.",
    )
    args = parser.parse_args()

    raw_data = get_historical_data(args.ticker, args.start, args.end)
    cleaned_data = clean_stock_data(raw_data)
    report = validate_stock_data(cleaned_data)
    if not report.is_valid:
        raise RuntimeError("Cleaned data failed validation: " + "; ".join(report.errors))
    result = generate_eda_report(cleaned_data, args.output)
    print(f"Processed {len(cleaned_data)} records for {args.ticker.upper()}.")
    print(f"Charts saved to {result['output_directory']}.")
    print(result["data"].tail().to_string())


if __name__ == "__main__":
    main()
