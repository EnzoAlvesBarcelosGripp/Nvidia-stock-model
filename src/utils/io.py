from datetime import datetime
from pathlib import Path

import pandas as pd


def get_root_project() -> Path:
    """
    Walks up from this file until the folder that holds requirements.txt.
    The marker is requirements.txt: change it here if that file is replaced (e.g. by pyproject.toml).
    """
    folder = Path(__file__).resolve()
    while not (folder / "requirements.txt").exists():
        folder = folder.parent
    return folder


PROJECT_ROOT = get_root_project()


def save_raw_csv(df: pd.DataFrame, ticker: str, base_path: str,
                 location: str = "USA", kind: str | None = None,
                 index: bool = False) -> Path:
    """
    Saves a DataFrame in <base_path>/<location>/<ticker>/, with the time of the download in the name:
    <ticker>_<kind>_<timestamp>.csv, or <ticker>_<timestamp>.csv when there is no kind.
    Returns the path of the saved file.
    """
    folder = PROJECT_ROOT / Path(base_path) / location / ticker
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if kind is not None:
        name = f"{ticker}_{kind}_{timestamp}.csv"
    else:
        name = f"{ticker}_{timestamp}.csv"

    path = folder / name
    df.to_csv(path, index=index)
    return path


def latest_file(folder: str, pattern: str) -> Path:
    """
    Receives a folder (relative to the project root) and a name pattern, e.g. "NVDA_submissions_*.csv".
    Returns the newest file: the timestamp in the name (YYYYmmdd_HHMMSS) sorts in time order.
    """
    path = PROJECT_ROOT / folder
    files = sorted(path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No file matching {pattern} in {path}")
    return files[-1]
