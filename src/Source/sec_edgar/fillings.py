import logging
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
USER_AGENT = os.getenv("SEC_USER_AGENT")
if not USER_AGENT:
    raise RuntimeError("SEC_USER_AGENT not found. Check your .env file.")

BASE_URL = "https://data.sec.gov/submissions"
HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"}
PROJECT_ROOT = Path(__file__).resolve().parents[3]
PAUSE_SECONDS = 0.2           # the SEC limit is 10 requests/second

COMPANIES = {"NVDA": 1045810}  # ticker -> CIK


class SecAPIError(Exception):
    """Unexpected answer from the SEC. The message never includes the User-Agent."""


class SecAccessError(Exception):
    """403/429: blocked or rate limited. Retrying right away makes it worse."""


def _save_data_to_csv(df: pd.DataFrame, ticker: str, kind: str, location: str = "USA",
                      base_path: str = "data/raw/sec_edgar_data") -> None:
    folder = PROJECT_ROOT / Path(base_path) / location / ticker
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    df.to_csv(folder / f"{ticker}_{kind}_{timestamp}.csv", index=False)


def _get(url: str, max_attempts: int = 3) -> dict:
    for attempt in range(1, max_attempts + 1):
        response = requests.get(url, headers=HEADERS, timeout=30)

        if response.status_code in (403, 429):
            raise SecAccessError(f"HTTP {response.status_code} | check SEC_USER_AGENT, "
                                 f"wait ~10 minutes before trying again | {response.text[:200]}")
        if response.status_code >= 500:
            time.sleep(5 * attempt)
            continue
        if response.status_code != 200:
            raise SecAPIError(f"HTTP {response.status_code} | {url} | {response.text[:200]}")

        time.sleep(PAUSE_SECONDS)
        return response.json()

    raise SecAPIError(f"Server error persisted for: {url}")


def get_submissions(ticker: str, cik: int | None = None, location: str = "USA") -> pd.DataFrame:
    """Every filing of the company: the 'recent' block plus the older files it lists."""
    cik = cik or COMPANIES[ticker]
    main = _get(f"{BASE_URL}/CIK{cik:010d}.json")

    frames = [pd.DataFrame(main["filings"]["recent"])]
    for extra in main["filings"].get("files", []):
        data = _get(f"{BASE_URL}/{extra['name']}")
        # older files hold the same columnar arrays; accept them with or without the wrapper
        block = data["filings"]["recent"] if "filings" in data else data
        frames.append(pd.DataFrame(block))

    df = (pd.concat(frames, ignore_index=True)
            .drop_duplicates("accessionNumber")
            .sort_values("filingDate")
            .reset_index(drop=True))
    _save_data_to_csv(df, ticker, "submissions", location)
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    for ticker, cik in COMPANIES.items():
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