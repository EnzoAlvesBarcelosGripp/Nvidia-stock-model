import logging
import time

import pandas as pd
import requests

from src.utils.config import require_env
from src.utils.io import save_raw_csv

API_KEY = require_env("TIINGO_API_KEY")

BASE_URL = "https://api.tiingo.com/tiingo/daily"
HEADERS = {"Authorization": f"Token {API_KEY}"}
RAW_PATH = "data/raw/tiingo_data"


class TiingoRateLimitError(Exception):
    """Raised when Tiingo keeps answering 429 after the retries."""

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
    save_raw_csv(df, ticker, RAW_PATH, location, kind="metadata")
    return df      # metadata is a single dict


def get_ticker_prices(ticker: str, location: str ,start_date="2006-09-01", end_date=None) -> pd.DataFrame:
    params = {"startDate": start_date, "format": "json"}
    if end_date:
        params["endDate"] = end_date
    data = _get(f"{BASE_URL}/{ticker}/prices", params)
    df = pd.DataFrame(data) 
    save_raw_csv(df, ticker, RAW_PATH, location, kind="prices")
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