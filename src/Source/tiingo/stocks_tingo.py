import logging
import os
import time
from pathlib import Path 
from datetime import datetime

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("TIINGO_API_KEY")
if not API_KEY:
    raise RuntimeError("TIINGO_API_KEY not found. Check your .env file.")

BASE_URL = "https://api.tiingo.com/tiingo/daily"
HEADERS = {"Authorization": f"Token {API_KEY}"}
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class TiingoRateLimitError(Exception):
    """Raised when Tiingo keeps answering 429 after the retries."""

def _save_data_to_csv(df: pd.DataFrame, ticker: str, location: str, kind: str,
                      base_path: str = "data/raw/tiingo_data") -> None:    
    """
    Receives a DataFrame with stock data, a stock name, a location, and a file path.
    Saves the DataFrame to a CSV file at the specified file path.
    """
    folder = PROJECT_ROOT / Path(base_path) / location / ticker
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    df.to_csv(folder / f"{ticker}_{kind}_{timestamp}.csv", index=False)

def _get(url: str, params: dict | None = None, max_attempts: int = 3):
    for attempt in range(1, max_attempts + 1):
        response = requests.get(url, headers=HEADERS, params=params, timeout=30)

        if response.status_code == 429:
            # log the first time to learn the real message/headers
            logging.warning("429 | body: %s | headers: %s",
                            response.text[:200], dict(response.headers))
            time.sleep(10 * attempt)
            continue

        response.raise_for_status()   # 401 and others stop here
        return response.json()

    raise TiingoRateLimitError(f"Rate limit persisted for: {url}")

def download_all(groups: list[dict]) -> list[str]:
    failed = []
    for group in groups:
        for name, location in group.items():
            try:
                get_ticker_metadata(name, location)
                get_ticker_prices(name, location)
            except TiingoRateLimitError:
                logging.error("Rate limit reached at %s. Stopping, rerun later.", name)
                return failed + [name]
            except requests.exceptions.HTTPError as e:
                logging.error("%s failed: %s", name, e)
                failed.append(name)
    return failed

def get_ticker_metadata(ticker: str, location: str) -> pd.DataFrame:
    data = _get(f"{BASE_URL}/{ticker}")
    df = pd.DataFrame([data]) 
    _save_data_to_csv(df,ticker,location,"metadata")
    return df      # metadata is a single dict


def get_ticker_prices(ticker: str, location: str ,start_date="2006-09-01", end_date=None) -> pd.DataFrame:
    params = {"startDate": start_date, "format": "json"}
    if end_date:
        params["endDate"] = end_date
    data = _get(f"{BASE_URL}/{ticker}/prices", params)
    df = pd.DataFrame(data) 
    _save_data_to_csv(df,ticker,location,"prices")
    return df        # prices are a list of dicts




if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    nvidia = {"NVDA": "USA"}
    competitors_ticker = {"AMD": "USA", "AVGO": "USA", "INTC": "USA",
                          "MRVL": "USA", "QCOM": "USA"}
    suppliers_ticker = {"TSM": "USA", "MU": "USA"}
    hyperscalers_ticker = {"MSFT": "USA", "GOOGL": "USA", "AMZN": "USA",
                           "META": "USA", "ORCL": "USA"}
    customers_ticker = {"DELL": "USA", "SMCI": "USA", "HPE": "USA"}
    etf_ticker = {"RSP": "USA"}

    groups = [nvidia, competitors_ticker, suppliers_ticker,
              hyperscalers_ticker, customers_ticker, etf_ticker]

    pending = download_all(groups)
    if pending:
        logging.warning("Not downloaded: %s", pending)