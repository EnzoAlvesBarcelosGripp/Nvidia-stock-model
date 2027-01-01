import pandas as pd

from src.utils.io import PROJECT_ROOT, latest_file

RAW_DIR = "data/raw/sec_edgar_data/USA"
OUT_DIR = "data/processed/calendar"
MARKET_TZ = "America/New_York"
PREANNOUNCEMENT_GAP_DAYS = 60   # an off-hours release followed by another one within this window is an extra


def _latest_submissions(ticker: str) -> pd.DataFrame:
    try:
        path = latest_file(f"{RAW_DIR}/{ticker}", f"{ticker}_submissions_*.csv")
    except FileNotFoundError as e:
        raise FileNotFoundError(f"{e}. Run: python -m src.Source.sec_edgar.filings") from e
    # dtype=str keeps 'items' as text ("2.02") and the leading zeros of the accession numbers
    return pd.read_csv(path, dtype=str)


def earnings_dates(submissions: pd.DataFrame) -> pd.DataFrame:
    """Earnings releases = 8-K filings that carry item 2.02 (Results of Operations).

    date        : day the 8-K was accepted by the SEC, in US Eastern time
    after_close : accepted at or after 16:00 ET -> the market reacts on the next trading day
    """
    d = submissions[submissions["form"] == "8-K"].copy()
    has_202 = d["items"].fillna("").str.split(",").apply(lambda xs: "2.02" in [x.strip() for x in xs])
    d = d[has_202]

    accepted = pd.to_datetime(d["acceptanceDateTime"], utc=True).dt.tz_convert(MARKET_TZ)
    out = pd.DataFrame({
        "date": accepted.dt.tz_localize(None).dt.normalize(),
        "accepted_et": accepted.dt.strftime("%Y-%m-%d %H:%M:%S"),
        "after_close": accepted.dt.hour >= 16,
        "filing_date": pd.to_datetime(d["filingDate"]),
        "accession": d["accessionNumber"],
    })
    out = out.sort_values("date").reset_index(drop=True)

    # kind: 'regular' = the quarterly release; 'preannouncement' = an extra item-2.02 8-K
    # (accepted outside the after-close slot AND followed by another release within 60 days).
    # Regular releases filed the next morning (e.g. 2010-11-12, 2012-05-11) have no release
    # right after them, so they stay 'regular'.
    gap_to_next = out["date"].shift(-1) - out["date"]
    is_extra = (~out["after_close"]) & (gap_to_next < pd.Timedelta(days=PREANNOUNCEMENT_GAP_DAYS))
    out["kind"] = is_extra.map({True: "preannouncement", False: "regular"})
    out["type"] = "earnings"
    out["source"] = "sec_edgar_8k_item_2.02"
    return out


if __name__ == "__main__":
    ticker = "NVDA"
    cal = earnings_dates(_latest_submissions(ticker))

    out = PROJECT_ROOT / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    cal.to_csv(out / f"{ticker}_earnings.csv", index=False)

    reg = cal[cal["kind"] == "regular"]
    per_year = reg.groupby(reg["date"].dt.year).size()
    odd = per_year[(per_year != 4) & (per_year.index > per_year.index.min()) & (per_year.index < per_year.index.max())]

    # check against the dates in docs/business understanding/value chain/03-calendar.md
    known_2026 = pd.to_datetime(["2026-02-25", "2026-05-20", "2026-08-26", "2026-11-17"])
    found_2026 = pd.DatetimeIndex(cal.loc[(cal["date"].dt.year == 2026) & (cal["kind"] == "regular"), "date"])