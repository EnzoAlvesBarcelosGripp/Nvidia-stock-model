import logging
from pathlib import Path
import time

import requests
import pandas as pd

from src.source.sec_edgar.filings import _get, RAW_PATH, SecAPIError, SecAccessError

URL_ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
EARNINGS = Path(r"data\processed\calendar")


def get_accession(ticker: str, cik: int, location: str = "USA") -> None:
    """

    """
    try: 
        df = pd.read_csv(EARNINGS/ f"{ticker}_earnings.csv", dtype=str) 
        acessions = df['accession']
    except FileNotFoundError as e:
        raise RuntimeError(f"No files found in {EARNINGS}: {e}") from e
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as e:
        raise RuntimeError(f"CSV inválido em {EARNINGS}: {e}") from e

    folder = RAW_PATH/ location / ticker / "accessions"
    folder.mkdir(parents=True,exist_ok=True)

    for acession in acessions:
        code = acession.replace("-", "") # code is the acession with only number
        
        file_path = folder /  f"{acession}.txt"
        if not file_path.exists():
            print(f"{URL_ARCHIVES}/{cik}/{code}/{acession}.txt")
            main = _get(f"{URL_ARCHIVES}/{cik}/{code}/{acession}.txt").text
            file_path.write_text(main, encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    tickers = {"NVDA": 1045810}
    for ticker, cik in tickers.items():
        try:
            get_accession(ticker,cik)

        except SecAccessError as e:
            logging.error("%s blocked: %s", ticker, e)
            break
        except SecAPIError as e:
            logging.error("%s failed: %s", ticker, e)
        except requests.exceptions.RequestException as e:
            logging.error("%s failed: %s", ticker, type(e).__name__)