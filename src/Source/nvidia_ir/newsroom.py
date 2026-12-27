"""Downloads the index of NVIDIA press releases (date, title, link, summary).

Source: https://nvidianews.nvidia.com/news?c=21926&page=N  (c=21926 is the 'Press releases' category).
Output: data/raw/nvidia_ir_data/NVDA/NVDA_press_releases_<timestamp>.csv

The index shows only the publication DAY (no time of day).
Use --max-pages 3 for a quick update; without it, all pages are read (1 request per second).
"""
import argparse
import logging
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

PROJECT_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "requirements.txt").exists())
BASE_URL = "https://nvidianews.nvidia.com"
LIST_URL = BASE_URL + "/news"
CATEGORY_PRESS_RELEASES = 21926
HEADERS = {"User-Agent": "Nvidia-stock-model (study project)", "Accept-Encoding": "gzip, deflate"}
PAUSE_SECONDS = 1.0
SAFETY_MAX_PAGES = 300


class NewsroomAccessError(Exception):
    """403/429: blocked or rate limited. Retrying right away makes it worse."""


def _save_data_to_csv(df: pd.DataFrame, ticker: str, kind: str,
                      base_path: str = "data/raw/nvidia_ir_data") -> Path:
    folder = PROJECT_ROOT / Path(base_path) / ticker
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = folder / f"{ticker}_{kind}_{timestamp}.csv"
    df.to_csv(path, index=False)
    return path


def _get(url: str, params: dict | None = None, max_attempts: int = 3) -> str:
    for attempt in range(1, max_attempts + 1):
        response = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if response.status_code in (403, 429):
            raise NewsroomAccessError(f"HTTP {response.status_code}: wait ~10 minutes before trying again")
        if response.status_code >= 500:
            time.sleep(5 * attempt)
            continue
        response.raise_for_status()
        time.sleep(PAUSE_SECONDS)
        return response.text
    raise RuntimeError(f"Server error persisted for: {url}")


def parse_date(text: str):
    """'May 08, 2026' (index) or 'October 28, 2026' (release page) -> Timestamp."""
    text = " ".join(text.split())
    for fmt in ("%B %d, %Y", "%b %d, %Y", "%b. %d, %Y"):
        try:
            return pd.Timestamp(datetime.strptime(text, fmt))
        except ValueError:
            continue
    return pd.NaT


def parse_index(html: str, page: int) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for art in soup.select("article.index-item"):
        date_tag = art.select_one(".index-item-text-info-date")
        link = art.select_one("h3.index-item-text-title a")
        if date_tag is None or link is None:
            continue
        desc = art.select_one(".index-item-text-description")
        rows.append({
            "date": parse_date(date_tag.get_text()),
            "title": " ".join(link.get_text().split()),
            "url": urljoin(BASE_URL, link["href"]),
            "description": " ".join(desc.get_text().split()) if desc else "",
            "page": page,
        })
    return rows


def last_page(html: str) -> int | None:
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.select_one('a[title="Last page of results"]')
    match = re.search(r"page=(\d+)", tag["href"]) if tag and tag.get("href") else None
    return int(match.group(1)) if match else None


def get_press_release_index(max_pages: int | None = None) -> pd.DataFrame:
    params = {"c": CATEGORY_PRESS_RELEASES, "page": 1}
    html = _get(LIST_URL, params)
    total = last_page(html) or SAFETY_MAX_PAGES
    limit = min(total, max_pages or SAFETY_MAX_PAGES)
    logging.info("pages: %s (reading %s)", total, limit)

    rows = parse_index(html, 1)
    for page in range(2, limit + 1):
        params["page"] = page
        page_rows = parse_index(_get(LIST_URL, params), page)
        if not page_rows:
            logging.warning("page %s returned no items, stopping", page)
            break
        rows.extend(page_rows)
        if page % 10 == 0:
            logging.info("page %s/%s", page, limit)

    df = pd.DataFrame(rows).drop_duplicates("url").sort_values("date", ascending=False).reset_index(drop=True)
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=None, help="read only the first N pages")
    args = ap.parse_args()

    try:
        index = get_press_release_index(args.max_pages)
    except NewsroomAccessError as e:
        raise SystemExit(f"blocked: {e}")
    except requests.exceptions.RequestException as e:
        raise SystemExit(f"request failed: {type(e).__name__}")

    path = _save_data_to_csv(index, "NVDA", "press_releases")
    print(f"{len(index)} press releases, {index['date'].min().date()} -> {index['date'].max().date()}")
    print("saved:", path)
