import logging
import time

import pandas as pd
import requests

from src.utils.config import require_env
from src.utils.io import save_raw_csv

USER_AGENT = require_env("SEC_USER_AGENT")

URL_SEC = "https://data.sec.gov/submissions"
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Encoding": "gzip, deflate"
}
RAW_PATH = "data/raw/sec_edgar_data"


class SecAPIError(Exception):
    """Unexpected answer from the SEC. The message never includes the User-Agent."""

class SecAccessError(Exception):
    """403/429: blocked or rate limited. Retrying right away makes it worse."""


def _get(url: str) -> dict:
    """
    Auxiliary method to make the SEC requests, receives a URL
    Returns the request response as a dict
    """
    for attempt in range(1, 4):
        response = requests.get(url, headers=HEADERS, timeout=30)

        if response.status_code in (403, 429):
            raise SecAccessError(f"HTTP {response.status_code} | check SEC_USER_AGENT")
        elif response.status_code >= 500:
            time.sleep(5 * attempt)
            continue
        elif response.status_code != 200:
            raise SecAPIError(f"HTTP {response.status_code} | {url} | {response.text[:200]}")

        time.sleep(0.2)
        return response.json()

    raise SecAPIError(f"Server error persisted for: {url}")


def get_submissions(ticker: str, cik: int, location: str = "USA") -> pd.DataFrame:
    """
    Every filing of the company: the 'recent' block plus the older files it lists
    Receives the ticker name, cik code, and the location
    Returns a DataFrame
    """
    main = _get(f"{URL_SEC}/CIK{cik:010d}.json")

    frames = [pd.DataFrame(main["filings"]["recent"])]
    for extra in main["filings"].get("files", []):
        data = _get(f"{URL_SEC}/{extra['name']}")
        block = data["filings"]["recent"] if "filings" in data else data
        frames.append(pd.DataFrame(block))

    df = (pd.concat(frames, ignore_index=True)
            .drop_duplicates("accessionNumber")
            .sort_values("filingDate")
            .reset_index(drop=True))
    save_raw_csv(df, ticker, RAW_PATH, location, kind="submissions")
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    nvidia = {"NVDA": 1045810}
    for ticker, cik in nvidia.items():
        try:
            df = get_submissions(ticker, cik)
            print(f"{ticker}: {len(df)} filings, {df['filingDate'].min()} -> {df['filingDate'].max()}")
        except SecAccessError as e:
            logging.error("%s blocked: %s", ticker, e)
            break
        except SecAPIError as e:
            logging.error("%s failed: %s", ticker, e)
        except requests.exceptions.RequestException as e:
            logging.error("%s failed: %s", ticker, type(e).__name__)
