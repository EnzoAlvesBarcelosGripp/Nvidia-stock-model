import logging
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("FRED_API_KEY")
if not API_KEY:
    raise RuntimeError("FRED_API_KEY not found. Check your .env file.")

BASE_URL = "https://api.stlouisfed.org/fred"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class FredAPIError(Exception):
    """Non-200 answer from FRED. The message never includes the API key."""


class FredRateLimitError(Exception):
    """Raised when FRED keeps answering 429 after the retries."""


def _save_data_to_csv(df: pd.DataFrame, series_id: str, category: str, kind: str,
                      base_path: str = "data/raw/fred_data") -> None:
    folder = PROJECT_ROOT / Path(base_path) / category / series_id / kind
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    df.to_csv(folder / f"{series_id}_{timestamp}.csv", index=False)


def _get(endpoint: str, params: dict, max_attempts: int = 3) -> dict:
    full_params = {**params, "api_key": API_KEY, "file_type": "json"}
    for attempt in range(1, max_attempts + 1):
        response = requests.get(f"{BASE_URL}/{endpoint}", params=full_params, timeout=30)

        if response.status_code == 429:
            logging.warning("429 | body: %s", response.text[:200])
            time.sleep(30 * attempt)          # per-minute limit: short waits work
            continue

        if response.status_code != 200:
            # not raise_for_status(): its message contains the URL, and the api_key
            raise FredAPIError(f"{endpoint} {params.get('series_id')}: "
                               f"HTTP {response.status_code} | {response.text[:200]}")
        return response.json()

    raise FredRateLimitError(f"Rate limit persisted for: {endpoint}")


def get_series_metadata(series_id: str, category: str) -> pd.DataFrame:
    data = _get("series", {"series_id": series_id})
    df = pd.DataFrame(data["seriess"])
    _save_data_to_csv(df, series_id, category, "metadata")
    return df


def get_series_observations(series_id: str, category: str,
                            start_date: str = "2005-01-01",
                            all_vintages: bool = False) -> pd.DataFrame:
    params = {"series_id": series_id, "observation_start": start_date}
    if all_vintages:
        params["realtime_start"] = "1776-07-04"
        params["realtime_end"] = "9999-12-31"

    rows, offset = [], 0
    while True:
        data = _get("series/observations", {**params, "offset": offset})
        page = data["observations"]
        rows.extend(page)
        offset += len(page)
        if not page or offset >= data["count"]:
            break

    df = pd.DataFrame(rows)               # raw: value stays as text
    kind = "observations_vintages" if all_vintages else "observations"
    _save_data_to_csv(df, series_id, category, kind)
    return df


def download_all(series: dict) -> list[str]:
    failed = []
    for category, items in series.items():
        for series_id, all_vintages in items.items():
            try:
                get_series_metadata(series_id, category)
                get_series_observations(series_id, category, all_vintages=all_vintages)
            except FredRateLimitError:
                logging.error("Rate limit reached at %s. Stopping, rerun later.", series_id)
                return failed + [series_id]
            except (FredAPIError, requests.exceptions.RequestException) as e:
                # log only the type: network errors can carry the URL with the key
                logging.error("%s failed: %s", series_id, type(e).__name__)
                failed.append(series_id)
    return failed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    series = {
        "fx":         {"DEXTAUS": False, "DEXKOUS": False},
        "rates":      {"DGS10": False},
        "volatility": {"VIXCLS": False},
        "inflation":  {"CPIAUCSL": True, "PCEPILFE": True},   # True = all vintages
    }

    pending = download_all(series)
    if pending:
        logging.warning("Not downloaded: %s", pending)