import time

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFRateLimitError, YFPricesMissingError, YFTickerMissingError

from src.utils.io import save_raw_csv

yf.config.debug.hide_exceptions = False

RAW_PATH = "data/raw/yfinance_data"


def get_stock_data(ticker_name: str, start_date="2006-09-01", end_date = None) -> pd.DataFrame:
    """
    Receives a ticker, period of time (start_date and end_date)
    Returns a DataFrame with the stock data for that period, with adjusted prices (auto_adjust=True).
    """
    for attempt in range(3):
        try:
            data = yf.Ticker(ticker_name).history(start=start_date, end=end_date, auto_adjust=True)
            break
        except YFRateLimitError:
            wait_time = 30 * (attempt + 1)
            time.sleep(wait_time)
        except YFPricesMissingError as e:
            raise ValueError(f"No data for {ticker_name}") from e
        except YFTickerMissingError as e:
            raise ValueError(f"Stocks name is invalid or delisted! {ticker_name}") from e

    else:
        raise RuntimeError(f"Rate limited persisted after 3 attempts, ticker_name: {ticker_name}")

    if data.empty:
        raise ValueError(f"The dataframe of {ticker_name} is empty.")

    return data


if __name__ == "__main__":
    suppliers_ticker = {
        "2330.TW": "Taiwan",
        "000660.KS": "South_Korea",
        "005930.KS": "South_Korea",
    } #  TSMC taipe,SK hynix, Samsung,

    sector_ticker = {
        "^GSPC": "USA",
        "^NDX": "USA",
        "^SOX": "USA",
        "^VIX": "USA"
    } # S&P 500, Nasdaq-100, PHLX Semiconductor, CBOE Volatility Index


    diferents_types = [suppliers_ticker,sector_ticker ]
    for group in diferents_types:
        for name, location in group.items():
            df = get_stock_data(name)
            # '^' is a yfinance rule for indices: it stays out of folder and file names
            # index=True: the dates are the DataFrame index
            save_raw_csv(df, name.removeprefix("^"), RAW_PATH, location, index=True)
            time.sleep(2) # helps to avoid a request error
