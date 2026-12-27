"""Earnings calendar: one row per regular quarterly release, with the date it became known.

Inputs  (data/processed/calendar/):
  NVDA_earnings.csv       from processing/sec_edgar/event_calendar.py   (EDGAR 8-K item 2.02)
  NVDA_announcements.csv  from processing/nvidia_ir/announcements.py    ('Sets Conference Call' releases)
Output: data/processed/calendar/NVDA_earnings_calendar.csv

date                 : day the 8-K was accepted (US Eastern); the call/release day, or the morning after it
reaction_offset_bdays: 1 if the release came after the close (the market reacts on the next trading day), else 0
available_date       : first day a feature may know this date
origin               : 'real' = from NVIDIA's announcement | 'rule' = no announcement found, floor rule
Rule rows: available_date = date - RULE_LEAD_DAYS (observed minimum lead is 14 days, minus a 4-day margin).
Preannouncements are NOT here (they were not scheduled); they stay in NVDA_earnings.csv for validation.
"""
import argparse
from pathlib import Path

import pandas as pd

PROJECT_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "requirements.txt").exists())
CAL_DIR = "data/processed/calendar"
RULE_LEAD_DAYS = 10


def build_earnings_calendar(earnings: pd.DataFrame, announcements: pd.DataFrame,
                            rule_lead_days: int = RULE_LEAD_DAYS) -> tuple[pd.DataFrame, pd.DataFrame]:
    reg = earnings[earnings["kind"] == "regular"].sort_values("date").reset_index(drop=True)
    ann = announcements.dropna(subset=["call_date"]).sort_values("announced_on")

    rows, used = [], set()
    for _, e in reg.iterrows():
        # the 8-K date equals the call date, or the day after it (8-K accepted the next morning)
        gap = (e["date"] - ann["call_date"]).dt.days
        match = ann[gap.isin([0, 1])]
        row = {
            "date": e["date"],
            "accepted_et": e["accepted_et"],
            "after_close": bool(e["after_close"]),
            "reaction_offset_bdays": 1 if e["after_close"] else 0,
        }
        if len(match):
            a = match.iloc[0]                      # earliest announcement of that date
            used.add(a.name)
            row.update(call_date=a["call_date"], announced_on=a["announced_on"],
                       available_date=a["available_date"], lead_days=a["lead_days"],
                       fiscal_quarter=a["fiscal_quarter"], origin="real", source_url=a["source_url"])
        else:
            row.update(call_date=pd.NaT, announced_on=pd.NaT,
                       available_date=e["date"] - pd.Timedelta(days=rule_lead_days), lead_days=pd.NA,
                       fiscal_quarter=pd.NA, origin="rule", source_url=pd.NA)
        rows.append(row)

    cal = pd.DataFrame(rows)
    unmatched = ann[~ann.index.isin(used)]
    return cal, unmatched


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rule-lead-days", type=int, default=RULE_LEAD_DAYS)
    args = ap.parse_args()

    d = PROJECT_ROOT / CAL_DIR
    earnings = pd.read_csv(d / "NVDA_earnings.csv", parse_dates=["date"])
    announcements = pd.read_csv(d / "NVDA_announcements.csv", parse_dates=["announced_on", "available_date", "call_date"])
    no_date = announcements["call_date"].isna().sum()
    if no_date:
        print(f"WARNING: {no_date} announcement(s) without a call date -> run announcements.py --fetch-missing first\n")

    cal, unmatched = build_earnings_calendar(earnings, announcements, args.rule_lead_days)
    cal.to_csv(d / "NVDA_earnings_calendar.csv", index=False)

    print(f"{len(cal)} regular releases, {cal['date'].min().date()} -> {cal['date'].max().date()}")
    print("origin:", cal["origin"].value_counts().to_dict())
    first_real = cal.loc[cal["origin"] == "real", "date"].min()
    before = cal[(cal["origin"] == "rule") & (cal["date"] < first_real)]
    after = cal[(cal["origin"] == "rule") & (cal["date"] >= first_real)]
    print(f"rule rows before the first real announcement ({first_real.date()}): {len(before)}")
    print(f"rule rows after it: {len(after)}", after["date"].dt.date.astype(str).tolist())
    print("announcements not matched to any earnings date:", len(unmatched))
    if len(unmatched):
        print(unmatched[["announced_on", "call_date", "title"]].to_string(index=False))

    lead = (cal["date"] - cal["available_date"]).dt.days
    print(f"\ndays between available_date and the release: min {lead.min()}, median {lead.median():.0f}")
    print("rows where available_date is after the release date:", int((lead < 0).sum()))
    print("after_close:", int(cal["after_close"].sum()), "of", len(cal),
          "| reaction on the same day:", int((cal["reaction_offset_bdays"] == 0).sum()))
