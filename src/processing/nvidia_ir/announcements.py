"""Earnings-call announcements: when NVIDIA announced the date of each quarterly call.

Reads the latest data/raw/nvidia_ir_data/NVDA/NVDA_press_releases_*.csv (Source/nvidia_ir/newsroom.py)
and writes data/processed/calendar/NVDA_announcements.csv.

Releases whose summary lacks the call date are opened one by one (a few requests). Use --no-fetch to skip that.

announced_on   : publication day of 'NVIDIA Sets Conference Call...' (the index has no time of day)
available_date : first business day after announced_on = the earliest day a feature may use the call date
"""
import re
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
from pandas.tseries.offsets import BDay

PROJECT_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "requirements.txt").exists())
RAW_DIR = "data/raw/nvidia_ir_data/NVDA"
OUT_DIR = "data/processed/calendar"
HEADERS = {"User-Agent": "Nvidia-stock-model (study project)", "Accept-Encoding": "gzip, deflate"}

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun",
                                      "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
QUARTERS = {"first": 1, "second": 2, "third": 3, "fourth": 4}

RE_CALL = re.compile(r"conference call on\s+(?:(?P<wd>[A-Za-z]+day),?\s+)?(?P<mon>[A-Za-z]{3,9})\.?\s+(?P<day>\d{1,2})"
                     r"(?:,?\s+(?P<year>20\d{2}))?", re.I)
RE_QUARTER = re.compile(r"(?P<q>first|second|third|fourth)[\s-]+quarter", re.I)
RE_FY = re.compile(r"fiscal\s+(?:year\s+)?(?P<fy>20\d{2})", re.I)


def _latest_index(root: Path = PROJECT_ROOT) -> pd.DataFrame:
    files = sorted((root / RAW_DIR).glob("NVDA_press_releases_*.csv"))
    if not files:
        raise FileNotFoundError("No press release CSV. Run Source/nvidia_ir/newsroom.py first.")
    return pd.read_csv(files[-1], parse_dates=["date"]).fillna({"description": ""})


def parse_text(title: str, text: str, announced_on: pd.Timestamp) -> dict:
    """Call date, fiscal quarter and fiscal year from the release text. Missing pieces stay None."""
    out = {"call_date": pd.NaT, "weekday_ok": None, "quarter": None, "fiscal_year": None}

    m = RE_CALL.search(text)
    month = MONTHS.get(m.group("mon")[:3].lower()) if m else None
    if m and month:
        day = int(m.group("day"))
        years = [int(m.group("year"))] if m.group("year") else [announced_on.year, announced_on.year + 1]
        wd = m.group("wd").lower() if m.group("wd") else None
        for y in years:
            try:
                cand = pd.Timestamp(date(y, month, day))
            except ValueError:
                continue
            if cand < announced_on:
                continue
            if wd is None or WEEKDAYS[cand.weekday()] == wd:
                out["call_date"], out["weekday_ok"] = cand, wd is not None
                break

    q = RE_QUARTER.search(title) or RE_QUARTER.search(text)
    out["quarter"] = QUARTERS[q.group("q").lower()] if q else None
    fy = RE_FY.search(title) or RE_FY.search(text)
    out["fiscal_year"] = int(fy.group("fy")) if fy else None
    return out


def _fetch_body(url: str) -> str:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    time.sleep(1.0)
    body = BeautifulSoup(response.text, "html.parser").select_one(".article-body")
    return " ".join(body.get_text().split()) if body else ""


def build_announcements(index: pd.DataFrame, fetch_missing: bool = False) -> tuple[pd.DataFrame, list[str]]:
    title = index["title"].str.lower()
    is_call = title.str.contains("conference call") & title.str.contains("financial results")
    skipped = sorted(set(index.loc[title.str.contains("conference call") & ~is_call, "title"]))

    rows = []
    for _, r in index[is_call].iterrows():
        parsed = parse_text(r["title"], r["description"], r["date"])
        if fetch_missing and (pd.isna(parsed["call_date"]) or parsed["fiscal_year"] is None):
            try:  # the summary in the index was not enough: read the release page itself
                parsed = parse_text(r["title"], _fetch_body(r["url"]), r["date"])
            except requests.exceptions.RequestException as e:
                print(f"WARNING: could not open {r['url']} ({type(e).__name__})")
        rows.append({"announced_on": r["date"], **parsed, "title": r["title"], "source_url": r["url"]})

    out = pd.DataFrame(rows).sort_values("announced_on").reset_index(drop=True)
    out["lead_days"] = (out["call_date"] - out["announced_on"]).dt.days
    out["available_date"] = out["announced_on"] + BDay(1)
    out["fiscal_quarter"] = ("Q" + out["quarter"].astype("Int64").astype(str)
                             + " FY" + out["fiscal_year"].astype("Int64").astype(str))
    cols = ["announced_on", "available_date", "call_date", "lead_days", "fiscal_quarter",
            "weekday_ok", "title", "source_url"]
    return out[cols], skipped


if __name__ == "__main__":
    import sys
    index = _latest_index()
    ann, skipped = build_announcements(index, fetch_missing="--no-fetch" not in sys.argv)

    out_dir = PROJECT_ROOT / OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    ann.to_csv(out_dir / "NVDA_announcements.csv", index=False)

    print(f"index: {len(index)} releases, {index['date'].min().date()} -> {index['date'].max().date()}")
    print(f"announcements: {len(ann)}, {ann['announced_on'].min().date()} -> {ann['announced_on'].max().date()}")
    bad = ann[ann["call_date"].isna() | ann["fiscal_quarter"].str.contains("<NA>")]
    print("rows with a missing call date / quarter:", len(bad))
    if len(bad):
        print(bad[["announced_on", "title"]].to_string(index=False))
    print("weekday mismatch:", int((ann["weekday_ok"] == False).sum()))  # noqa: E712
    if skipped:
        print("\nother 'conference call' titles (not used):", *skipped[:15], sep="\n  ")

    print("\nlead time (days from announcement to call):")
    print(ann["lead_days"].describe().round(1).to_string())
    print("\nby year  (n / min / median):")
    g = ann.groupby(ann["announced_on"].dt.year)["lead_days"].agg(["count", "min", "median"])
    print(g.to_string())

    # cross-check with the earnings dates from EDGAR
    earn_path = PROJECT_ROOT / OUT_DIR / "NVDA_earnings.csv"
    if earn_path.exists():
        earn = pd.read_csv(earn_path, parse_dates=["date"])
        earn = earn[earn["kind"] == "regular"]
        edates = earn["date"].tolist()
        def near(d):  # EDGAR date equals the call date, or the day before (next-morning 8-Ks)
            return any(0 <= (e - d).days <= 1 for e in edates)
        ok = ann["call_date"].apply(lambda d: pd.notna(d) and near(d))
        print(f"\ncall date matches an EDGAR earnings date: {int(ok.sum())} of {len(ann)}")
        if (~ok).any():
            print(ann.loc[~ok, ["announced_on", "call_date", "title"]].to_string(index=False))
        window = earn[earn["date"] >= ann["announced_on"].min()]
        covered = set(ann["call_date"].dropna())
        miss = window[~window["date"].apply(lambda e: any(c - e in (pd.Timedelta(0), pd.Timedelta(days=1)) for c in covered))]
        print(f"regular earnings since {ann['announced_on'].min().date()} without an announcement: {len(miss)}")
        if len(miss):
            print(miss["date"].dt.date.astype(str).tolist())
        print(f"regular earnings before that date (no real announcement date): {int((earn['date'] < ann['announced_on'].min()).sum())}")