import yfinance as yf 
from yfinance.exceptions import YFRateLimitError, YFPricesMissingError,YFTickerMissingError
from pathlib import Path 
from datetime import datetime
import time
import pandas as pd

yf.config.debug.hide_exceptions = False

PROJECT_ROOT = Path(__file__).resolve().parents[2]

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

def save_data_to_csv(df_stock: pd.DataFrame, stock_name: str, location: str, file_path: str = "data/raw/yfinance_data") -> None:
    """
    Receives a DataFrame with stock data, a stock name, a location, and a file path.
    Saves the DataFrame to a CSV file at the specified file path.
    """
    if stock_name[0] != '^':
        file_path = PROJECT_ROOT / Path(file_path) / location / stock_name
    else:
        stock_name = stock_name[1:]
        file_path = PROJECT_ROOT / Path(file_path) / location / stock_name
    file_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_name = stock_name + '_' + timestamp + ".csv"
    file_path = file_path / file_name
    df_stock.to_csv(file_path)

if __name__ == "__main__":
    competitors_ticker = {
        "AMD": "USA",
        "AVGO": "USA",
        "INTC": "USA",
        "MRVL": "USA",
        "QCOM": "USA",
    } # AMD, Broadcom, Intel, Marvell, Qualcomm
    suppliers_ticker = {
        "TSM": "USA",
        "2330.TW": "Taiwan",
        "000660.KS": "South_Korea",
        "005930.KS": "South_Korea",
        "MU": "USA",
    } # TSMC, TSMC taipe,SK hynix, Samsung, Micron

    nvidia = {"NVDA":"USA"}

    hyperscalers_ticker = {
        "MSFT" : "USA",
        "GOOGL": "USA",
        "AMZN": "USA",
        "META":"USA",
        "ORCL" : "USA"
    } # Microsoft, Alphabet, Amazon, Meta, Oracle

    sector_ticker = {
        "^GSPC": "USA",
        "^NDX": "USA",
        "^SOX": "USA",
        "^VIX": "USA",
        "RSP": "USA"
    } # S&P 500, Nasdaq-100, PHLX Semiconductor, CBOE Volatility Index, Invesco S&P 500 Equal Weight ETF 

    custumer_ticker = {
        "DELL" : "USA",
        "SMCI" : "USA",
        "HPE" : "USA",
    } # Dell, Supermicro, Hewlett Packard Enterprise

    rate_ticker = {
        "^TNX": "USA"
    } # CBOE 10 Year Treasury Note Yield Index

    fx_ticker = {
        "TWD=X": "Taiwan",
        "KRW=X": "South_Korea"
    } # Foreign Exchange Taiwan, Foreign Exchange South Korea

    diferents_types = [competitors_ticker, suppliers_ticker, nvidia,custumer_ticker,sector_ticker, hyperscalers_ticker, rate_ticker, fx_ticker ]
    for group in diferents_types:
        for name, location in group.items():
            df = get_stock_data(name)
            save_data_to_csv(df, name, location)
            time.sleep(2) # helps to avoid a request error