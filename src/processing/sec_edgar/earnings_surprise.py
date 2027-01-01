"""
Earnings surprises, one row per announcement (long format).

Inputs
  data/processed/calendar/<TICKER>_earnings_figures.csv   (src.processing.sec_edgar.earning_figures)
  data/raw/yfinance_data/USA/<TICKER>/<TICKER>_earnings_dates_*.csv   (src.Source.yahoo_finance.stocks)

Output
  data/processed/calendar/<TICKER>_earnings_surprise.csv

Rule: each number is a surprise the first time it becomes public, against the last public
reference before it. This handles the extra filings (early results, preliminary revenue,
guidance revisions) without dates in the code. Only one case needs a manual row (2006, below).
"""
import numpy as np
import pandas as pd

from src.utils.io import PROJECT_ROOT, latest_file

CALENDAR_DIR = PROJECT_ROOT / "data/processed/calendar"
YAHOO_DIR = "data/raw/yfinance_data/USA"

# Stock splits: the EPS in a release is in the shares of its date.
# EPS / (product of the later splits) puts every quarter in today's shares.
SPLITS = {
    "NVDA": [("2006-04-07", 2.0), ("2007-09-11", 1.5), ("2021-07-20", 4.0), ("2024-06-10", 10.0)],
}

# Cases the rules cannot see. Each row says why.
MANUAL_ANNOUNCEMENTS = {
    "NVDA": [
        {
            "quarter_id": "2006-08-10",
            "metric": "eps",
            "value": 0.29,
            "public_date": "2006-11-09",
            "accession": "0001193125-06-230536",
            "yahoo_surprise_pct": -7.56,
            "note": "manual: Q2 FY07 release (2006-08-10) had revenue only, during the stock option "
                    "review; its non-GAAP EPS was first published in the 2006-11-09 release "
                    "(Yahoo lists it as a second 2006-11-09 row)",
        },
    ],
}

# Alerts already checked: they stay in the output, but are not listed as new problems.
KNOWN_ALERTS = {
    "NVDA": {
        "2015-05-07: EPS without a Yahoo estimate":
            "Yahoo has no surprise for this quarter; its rounded estimate (0.01) cannot replace it",
    },
}

# Extra filing types, decided by what the filing contains (see classify_filings).
EXTRA_TYPES = ("early_results", "preliminary_revenue", "guidance_revision", "no_news")


# ---------------------------------------------------------------- loading

def load_figures(ticker: str) -> pd.DataFrame:
    """Reads the figures extracted from each earnings filing."""
    path = CALENDAR_DIR / f"{ticker}_earnings_figures.csv"
    try:
        figures = pd.read_csv(path, dtype={"accession": str})
    except FileNotFoundError as e:
        raise FileNotFoundError(f"{e}. Run: python -m src.processing.sec_edgar.earning_figures") from e
    figures["date"] = pd.to_datetime(figures["date"])
    figures["after_close"] = figures["after_close"].astype(str).str.lower() == "true"
    return figures.sort_values(["date", "accepted_et"]).reset_index(drop=True)


def load_yahoo(ticker: str) -> pd.DataFrame:
    """Reads the newest Yahoo earnings dates file: one row per quarter, with the EPS surprise."""
    try:
        path = latest_file(f"{YAHOO_DIR}/{ticker}", f"{ticker}_earnings_dates_*.csv")
    except FileNotFoundError as e:
        raise FileNotFoundError(f"{e}. Run: python -m src.Source.yahoo_finance.stocks") from e
    yahoo = pd.read_csv(path)
    yahoo = yahoo.rename(columns={
        "EPS Estimate": "yahoo_eps_estimate",
        "Reported EPS": "yahoo_eps_reported",
        "Surprise(%)": "yahoo_surprise_pct",
    })
    # "2026-11-17 16:00:00-05:00": only the day matters (the hour is rounded by Yahoo)
    yahoo["yahoo_date"] = pd.to_datetime(yahoo["Earnings Date"].str[:10])
    return yahoo.drop(columns="Earnings Date").sort_values("yahoo_date").reset_index(drop=True)


# ---------------------------------------------------------------- filings

def split_factor(date: pd.Timestamp, splits: list[tuple[str, float]]) -> float:
    """Product of the splits after the date: divides an EPS of that date into today's shares."""
    factor = 1.0
    for split_date, ratio in splits:
        if date < pd.Timestamp(split_date):
            factor *= ratio
    return factor


def assign_quarters(figures: pd.DataFrame) -> pd.DataFrame:
    """
    quarter_id = the date of the quarterly (regular) report the filing belongs to.
    A regular report is its own quarter; an extra filing belongs to the next regular report
    (the calendar marks a filing as extra when a regular one follows within 60 days).
    """
    figures = figures.copy()
    regular_dates = figures.loc[figures["kind"] == "regular", "date"].sort_values().to_numpy()
    positions = np.searchsorted(regular_dates, figures["date"].to_numpy(), side="left")
    next_regular = [regular_dates[p] if p < len(regular_dates) else pd.NaT for p in positions]
    figures["quarter_id"] = np.where(figures["kind"] == "regular", figures["date"], next_regular)
    figures["quarter_id"] = pd.to_datetime(figures["quarter_id"])
    return figures


def classify_filings(figures: pd.DataFrame) -> pd.DataFrame:
    """
    filing_type: "regular" for quarterly reports. For extra filings, by what they contain:
      early_results        - has an EPS (the full results came out before the report, 2014-05-06)
      preliminary_revenue  - "Preliminary ... revenue of $X" (2022-08-08)
      guidance_revision    - "lowering/raising our revenue guidance ... to $X" (2019-01-28)
      no_news              - none of these (e.g. the 2006-09-12 late 10-Q notice)
      ambiguous            - more than one of them: reported as an alert, not used
    """
    figures = figures.copy()
    signals = pd.DataFrame({
        "early_results": figures["eps_nongaap"].notna(),
        "preliminary_revenue": figures["preliminary_revenue_musd"].notna(),
        "guidance_revision": figures["revised_guide_musd"].notna(),
    })
    count = signals.sum(axis=1)
    extra_type = np.select(
        [count == 0, count > 1, signals["early_results"], signals["preliminary_revenue"]],
        ["no_news", "ambiguous", "early_results", "preliminary_revenue"],
        default="guidance_revision",
    )
    figures["filing_type"] = np.where(figures["kind"] == "regular", "regular", extra_type)
    return figures


def guide_for_next_quarter(figures: pd.DataFrame) -> pd.Series:
    """The outlook in millions: the value, or the percent applied to the revenue of the same release."""
    from_pct = figures["revenue_musd"] * (1 + figures["guide_pct"] / 100)
    return figures["guide_value_musd"].fillna(from_pct)


# ---------------------------------------------------------------- announcements

def build_announcements(figures: pd.DataFrame) -> pd.DataFrame:
    """One row per number made public by a filing: eps, revenue, guidance_revision, new_guidance."""
    figures = figures.assign(guide_next_musd=guide_for_next_quarter(figures))
    keep = ["quarter_id", "date", "accepted_et", "after_close", "accession", "filing_type"]
    parts = []

    def add(mask: pd.Series, metric: str, column: str) -> None:
        part = figures.loc[mask & figures[column].notna(), keep + [column]]
        parts.append(part.rename(columns={column: "value", "date": "public_date"}).assign(metric=metric))

    regular = figures["filing_type"] == "regular"
    add(regular | (figures["filing_type"] == "early_results"), "eps", "eps_nongaap")
    add(regular | (figures["filing_type"] == "early_results"), "revenue", "revenue_musd")
    add(figures["filing_type"] == "preliminary_revenue", "revenue", "preliminary_revenue_musd")
    add(figures["filing_type"] == "guidance_revision", "guidance_revision", "revised_guide_musd")
    add(regular, "new_guidance", "guide_next_musd")

    announcements = pd.concat(parts, ignore_index=True)
    announcements["note"] = ""
    return announcements


def add_manual(announcements: pd.DataFrame, figures: pd.DataFrame, manual: list[dict]) -> pd.DataFrame:
    """Adds the manual rows, with the time data of the filing they came from."""
    rows = []
    for item in manual:
        source = figures.loc[figures["accession"] == item["accession"]].iloc[0]
        rows.append({
            "quarter_id": pd.Timestamp(item["quarter_id"]),
            "public_date": pd.Timestamp(item["public_date"]),
            "accepted_et": source["accepted_et"],
            "after_close": source["after_close"],
            "accession": item["accession"],
            "filing_type": "manual",
            "value": item["value"],
            "metric": item["metric"],
            "note": item["note"],
            "manual_yahoo_surprise_pct": item.get("yahoo_surprise_pct"),
        })
    if not rows:
        return announcements
    return pd.concat([announcements, pd.DataFrame(rows)], ignore_index=True)


def mark_repeats(announcements: pd.DataFrame) -> pd.DataFrame:
    """A number already public in the same quarter (same metric and value) is not a new surprise."""
    announcements = announcements.sort_values(["quarter_id", "metric", "public_date", "accepted_et"])
    repeated = announcements.duplicated(["quarter_id", "metric", "value"], keep="first")
    announcements.loc[repeated, "note"] = "repeat"
    return announcements.reset_index(drop=True)


def add_revenue_references(announcements: pd.DataFrame) -> pd.DataFrame:
    """
    Revenue and guidance revisions are compared with the last public outlook for that quarter:
    the new_guidance of the previous quarter, replaced by a guidance_revision or a preliminary
    revenue when one came out before. new_guidance is compared with the revenue of the same
    release (the growth the company promises).
    """
    announcements = announcements.copy()
    announcements["reference"] = np.nan
    order = announcements.sort_values(["public_date", "accepted_et"]).index

    last_outlook = {}   # quarter_id -> last public expectation for that quarter's revenue
    quarters = sorted(announcements["quarter_id"].dropna().unique())
    previous_quarter = {q: quarters[i - 1] if i > 0 else None for i, q in enumerate(quarters)}

    for i in order:
        row = announcements.loc[i]
        quarter = row["quarter_id"]
        metric = row["metric"]

        if metric == "new_guidance":
            same_release = announcements[
                (announcements["accession"] == row["accession"]) & (announcements["metric"] == "revenue")
            ]
            if not same_release.empty:
                announcements.loc[i, "reference"] = same_release["value"].iloc[0]
            # this outlook is the expectation for the next quarter
            following = [q for q in quarters if q > quarter]
            if following:
                last_outlook[following[0]] = row["value"]
            continue

        if metric not in ("revenue", "guidance_revision") or row["note"] == "repeat":
            continue

        if quarter not in last_outlook:
            prev = previous_quarter.get(quarter)
            prev_guides = announcements[
                (announcements["quarter_id"] == prev) & (announcements["metric"] == "new_guidance")
            ] if prev is not None else pd.DataFrame()
            if not prev_guides.empty:
                last_outlook[quarter] = prev_guides["value"].iloc[0]

        reference = last_outlook.get(quarter)
        if reference is not None:
            announcements.loc[i, "reference"] = reference
        # what the market knows from now on about this quarter's revenue
        last_outlook[quarter] = row["value"]

    return announcements


def add_eps_estimates(announcements: pd.DataFrame, yahoo: pd.DataFrame,
                      splits: list[tuple[str, float]]) -> pd.DataFrame:
    """
    EPS: divided by the split factor of its date, and compared with the analysts' estimate
    implied by Yahoo's surprise: estimate = reported / (1 + surprise%)  (reported / (1 - surprise%)
    when the estimate was negative). Yahoo is matched by the quarter's report date (3 days tolerance).
    """
    announcements = announcements.copy()
    is_eps = announcements["metric"] == "eps"

    announcements["split_factor"] = announcements["public_date"].apply(lambda d: split_factor(d, splits))
    announcements.loc[is_eps, "eps_split_adj"] = announcements["value"] / announcements["split_factor"]

    # Yahoo rows used by manual announcements leave the automatic match
    used = announcements.get("manual_yahoo_surprise_pct", pd.Series(dtype=float)).dropna()
    yahoo = yahoo[~yahoo["yahoo_surprise_pct"].isin(used.tolist())]

    eps = announcements.loc[is_eps].copy()
    eps["quarter_id"] = pd.to_datetime(eps["quarter_id"])
    matched = pd.merge_asof(
        eps.sort_values("quarter_id").reset_index(),
        yahoo[["yahoo_date", "yahoo_surprise_pct", "yahoo_eps_estimate", "yahoo_eps_reported"]],
        left_on="quarter_id", right_on="yahoo_date",
        direction="nearest", tolerance=pd.Timedelta(days=3),
    ).set_index("index")

    if "manual_yahoo_surprise_pct" in matched:
        matched["yahoo_surprise_pct"] = matched["manual_yahoo_surprise_pct"].fillna(matched["yahoo_surprise_pct"])

    for column in ("yahoo_date", "yahoo_surprise_pct", "yahoo_eps_estimate", "yahoo_eps_reported"):
        announcements.loc[matched.index, column] = matched[column]

    reported = announcements["eps_split_adj"]
    surprise = announcements["yahoo_surprise_pct"] / 100
    positive = reported / (1 + surprise)
    negative = reported / (1 - surprise)
    estimate = np.where(positive > 0, positive, np.where(negative < 0, negative, np.nan))
    announcements.loc[is_eps, "eps_estimate"] = estimate[is_eps.to_numpy()]
    # reference in the shares of the release, like value (eps_estimate is in today's shares)
    announcements.loc[is_eps, "reference"] = announcements["eps_estimate"] * announcements["split_factor"]
    return announcements


def add_surprise(announcements: pd.DataFrame) -> pd.DataFrame:
    """
    surprise_pct = (value - reference) / |reference|, except for repeats (no new information).
    value and reference are in the same units (for the EPS, the shares of the release date).
    """
    announcements = announcements.copy()
    announcements["surprise_pct"] = (
        (announcements["value"] - announcements["reference"]) / announcements["reference"].abs() * 100
    )
    announcements.loc[announcements["note"] == "repeat", "surprise_pct"] = np.nan
    return announcements


# ---------------------------------------------------------------- checks

def check_against_yahoo(announcements: pd.DataFrame, since: str = "2021-01-01") -> pd.DataFrame:
    """From 2021 Yahoo's EPS is precise enough: rounded to 2 decimals, ours must match."""
    eps = announcements[
        (announcements["metric"] == "eps") & (announcements["public_date"] >= since)
        & announcements["yahoo_eps_reported"].notna() & (announcements["note"] != "repeat")
    ]
    reported_ok = (eps["eps_split_adj"] - eps["yahoo_eps_reported"]).abs() <= 0.005 + 1e-9
    estimate_ok = (eps["eps_estimate"] - eps["yahoo_eps_estimate"]).abs() <= 0.005 + 1e-9
    return eps.loc[~(reported_ok & estimate_ok),
                   ["public_date", "eps_split_adj", "yahoo_eps_reported", "eps_estimate", "yahoo_eps_estimate"]]


def alerts(figures: pd.DataFrame, announcements: pd.DataFrame, first_eps: str = "2006-11-01") -> list[str]:
    """Cases the rules did not resolve. In a normal run the list is empty."""
    messages = []

    ambiguous = figures[figures["filing_type"] == "ambiguous"]
    for _, row in ambiguous.iterrows():
        messages.append(f"{row['date'].date()} {row['accession']}: extra filing with more than one kind of news")

    no_quarter = figures[(figures["kind"] != "regular") & figures["quarter_id"].isna()]
    for _, row in no_quarter.iterrows():
        messages.append(f"{row['date'].date()} {row['accession']}: extra filing with no quarterly report after it")

    regular = figures[(figures["filing_type"] == "regular") & (figures["date"] >= first_eps)]
    quarters_with_eps = set(announcements.loc[announcements["metric"] == "eps", "quarter_id"])
    for _, row in regular.iterrows():
        if row["quarter_id"] not in quarters_with_eps:
            messages.append(f"{row['date'].date()} {row['accession']}: quarterly report without EPS")
        if pd.isna(row["revenue_musd"]):
            messages.append(f"{row['date'].date()} {row['accession']}: quarterly report without revenue")

    eps = announcements[(announcements["metric"] == "eps") & (announcements["note"] != "repeat")]
    for _, row in eps[eps["eps_estimate"].isna()].iterrows():
        messages.append(f"{row['public_date'].date()}: EPS without a Yahoo estimate")

    first_outlook = announcements.loc[announcements["metric"] == "new_guidance", "public_date"].min()
    revenue = announcements[
        (announcements["metric"] == "revenue") & (announcements["note"] != "repeat")
        & (announcements["public_date"] > first_outlook)
    ]
    for _, row in revenue[revenue["reference"].isna()].iterrows():
        messages.append(f"{row['public_date'].date()}: revenue without an outlook to compare with")

    return messages


# ---------------------------------------------------------------- main

COLUMNS = [
    "quarter_id", "metric", "public_date", "accepted_et", "after_close", "accession", "filing_type",
    "value", "reference", "surprise_pct", "split_factor", "eps_split_adj", "eps_estimate",
    "yahoo_surprise_pct", "yahoo_eps_estimate", "yahoo_eps_reported", "yahoo_date", "note",
]


def compute_surprises(figures: pd.DataFrame, yahoo: pd.DataFrame, ticker: str,
                      splits: list[tuple[str, float]] | None = None,
                      manual: list[dict] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Runs every step on data already loaded (the tests call this with small tables).
    splits and manual default to the ticker's entries in SPLITS and MANUAL_ANNOUNCEMENTS.
    Returns (figures with quarter and type, announcements with surprises).
    """
    splits = SPLITS.get(ticker, []) if splits is None else splits
    manual = MANUAL_ANNOUNCEMENTS.get(ticker, []) if manual is None else manual
    figures = classify_filings(assign_quarters(figures))
    announcements = build_announcements(figures)
    announcements = add_manual(announcements, figures, manual)
    announcements = mark_repeats(announcements)
    announcements = add_revenue_references(announcements)
    announcements = add_eps_estimates(announcements, yahoo, splits)
    announcements = add_surprise(announcements)
    announcements = announcements.sort_values(["public_date", "accepted_et", "metric"]).reset_index(drop=True)
    return figures, announcements[COLUMNS]


def build_surprises(ticker: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Loads the figures and Yahoo files and runs every step."""
    return compute_surprises(load_figures(ticker), load_yahoo(ticker), ticker)


if __name__ == "__main__":
    ticker = "NVDA"
    figures, surprises = build_surprises(ticker)

    output_path = CALENDAR_DIR / f"{ticker}_earnings_surprise.csv"
    surprises.to_csv(output_path, index=False, date_format="%Y-%m-%d")
    print(f"{ticker}: {len(surprises)} announcements saved in {output_path}\n")

    print("extra filings:")
    extras = figures[figures["filing_type"] != "regular"]
    for _, row in extras.iterrows():
        print(f"  {row['date'].date()}  {row['filing_type']:<20} quarter {row['quarter_id'].date()}")

    print("\nannouncements per metric (new / repeat):")
    for metric, group in surprises.groupby("metric"):
        repeats = (group["note"] == "repeat").sum()
        with_surprise = group["surprise_pct"].notna().sum()
        print(f"  {metric:<18} {len(group) - repeats:3d} / {repeats}   with a surprise: {with_surprise}")

    mismatches = check_against_yahoo(surprises)
    print(f"\nEPS vs Yahoo since 2021 (rounded to 2 decimals): "
          f"{'all match' if mismatches.empty else f'{len(mismatches)} mismatches'}")
    if not mismatches.empty:
        print(mismatches.to_string(index=False))

    known = KNOWN_ALERTS.get(ticker, {})
    messages = alerts(figures, surprises)
    new_messages = [m for m in messages if m not in known]
    print(f"\nknown alerts ({len(messages) - len(new_messages)}), already checked:")
    for message in messages:
        if message in known:
            print(f"   {message}  ({known[message]})")
    print(f"\nNEW alerts ({len(new_messages)}):" + ("" if new_messages else " none"))
    for message in new_messages:
        print("  ", message)
