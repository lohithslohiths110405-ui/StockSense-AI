"""Download real history, build leakage-safe features, and save a dataset."""

import argparse
from datetime import date, timedelta
from pathlib import Path

from ml.data_collection.stock_data import get_historical_data
from ml.feature_engineering.feature_pipeline import build_feature_dataset
from ml.preprocessing.data_cleaning import clean_stock_data


def main() -> None:
    today = date.today()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", default="AAPL")
    parser.add_argument("--start", default=(today - timedelta(days=730)).isoformat())
    parser.add_argument("--end", default=today.isoformat())
    parser.add_argument(
        "--output",
        default=str(Path("artifacts") / "features" / "features.csv"),
    )
    args = parser.parse_args()

    raw_data = get_historical_data(args.ticker, args.start, args.end)
    cleaned_data = clean_stock_data(raw_data)
    feature_data = build_feature_dataset(cleaned_data)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    feature_data.to_csv(output_path, index_label="Date")
    print(f"Saved {len(feature_data)} feature rows for {args.ticker.upper()} to {output_path}.")
    print(f"Target columns: Target_Next_Day_Return, Target_Next_Day_Close")


if __name__ == "__main__":
    main()
