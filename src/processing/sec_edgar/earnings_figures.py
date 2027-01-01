import re
from io import StringIO

import pandas as pd
from bs4 import BeautifulSoup

from src.utils.io import PROJECT_ROOT

ACCESSION_RAW = PROJECT_ROOT / "data/raw/sec_edgar_data/USA/NVDA/accessions"
CALENDAR_DIR = PROJECT_ROOT / "data/processed/calendar"
TYPES_TARGET = ("8-K", "EX-99", "EX-95.1")


def read_filing(file_name: str) -> str:
    """
    Receives the accession (file name without .txt)
    Returns the content inside the file
    """
    file_name = file_name + ".txt"
    file_path = ACCESSION_RAW / file_name
    text = file_path.read_text(encoding="utf-8")

    return text


def release_html(content: str) -> str:
    """
    Receives the content of an accession file
    and return the information in "8-K", "EX-99" or "EX-95.1" tags.
    """
    documents = content.split("<DOCUMENT>")[1:]
    selected_htmls = []

    for doc in documents:
        match = re.search(r"<TYPE>([^\n<]+)", doc)
        if not match:
            continue

        doc_type = match.group(1).strip()

        if doc_type.startswith(TYPES_TARGET):
            if "<TEXT>" in doc and "</TEXT>" in doc:
                after_start = doc.split("<TEXT>", 1)[1]
                html = after_start.rsplit("</TEXT>", 1)[0]
                selected_htmls.append(f"<!-- DOC {doc_type} -->\n{html}")

    return "\n".join(selected_htmls)


def clean_tables(html: str) -> list[list[list[str]]]:
    """
    Extracts and cleans HTML tables
    and returns a list of tables (list of rows of strings).
    """
    try:
        tables = pd.read_html(StringIO(html))
    except ValueError:
        return []

    cleaned_tables = []

    for df in tables:
        cleaned_rows = []

        # Check if column headers are actual text (not just 0, 1, 2...)
        if not all(isinstance(col, int) for col in df.columns):
            header_row = [col for col in df.columns]
            cleaned_header = _clean_row(header_row)
            if cleaned_header:
                cleaned_rows.append(cleaned_header)

        # Iterate through each row of the DataFrame
        for i in range(len(df)):
            raw_row = df.iloc[i].tolist()
            cleaned_row = _clean_row(raw_row)

            if cleaned_row:
                cleaned_rows.append(cleaned_row)

        if cleaned_rows:
            cleaned_tables.append(cleaned_rows)

    return cleaned_tables


def _clean_row(raw_row: list) -> list[str]:
    """
    Cleans cells in a single row
    and removes consecutive duplicates.
    """
    cleaned_cells = []

    for cell in raw_row:
        # Convert to string and normalize whitespace
        text = str(cell).replace("\xa0", " ")
        text = re.sub(r"\s+", " ", text).strip()

        if text in ("", "nan", "$", ")", "%"):
            continue

        if not cleaned_cells or text != cleaned_cells[-1]:
            cleaned_cells.append(text)

    return cleaned_cells


def _to_number(cell: str) -> float | None:
    """
    Converts a table cell string to a float
    and returns None if it is not a valid number.
    """
    text = cell.replace("$", "").replace(",", "").replace(" ", "")
    match = re.fullmatch(r"(\()?(\d+(?:\.\d+)?)\)?", text)
    if not match:
        return None

    value = float(match.group(2))
    if match.group(1):
        return -value
    return value


def _first_number(row: list[str]) -> float | None:
    """
    Iterates through cells after the label (row[1:])
    and returns the first valid number found.
    """
    for cell in row[1:]:
        number = _to_number(cell)
        if number is not None:
            return number
    return None


def release_text(html: str) -> str:
    """
    Receives the HTML string
    and returns normalized plain text for regex extraction.
    """
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


EPS_TEXT_PATTERNS = [
    # 2025-2026: "GAAP and non-GAAP earnings per diluted share were $X and $Y" / "were both $X"
    re.compile(
        r"GAAP and non-?GAAP earnings per diluted share (?:for the quarter )?(?:was|were)\s"
        r"(?:both\s)?\$?(?P<first>[\d.]+?),?(?: and \$?(?P<second>[\d.]+))?(?=[,\s;]|\.\s)",
        re.IGNORECASE,
    ),
    # 2014 onward: "Non-GAAP earnings per diluted share were $0.29"
    re.compile(
        r"non-?GAAP (?:net income, or )?earnings per diluted share(?: for the (?:\w+ )?quarter)?\s"
        r"(?:was|were)\s(?:a record\s)?\$?\s?(?P<first>\(?\d+\.\d+\)?)",
        re.IGNORECASE,
    ),
    # 2006-2012: "Non-GAAP net income ..., was $164.4 million, or $0.42 per diluted share"
    re.compile(
        r"non-?GAAP net (?:income|earnings|loss|income \(loss\))[^$]{0,260}?\$\s?[\d.,]+\s?"
        r"(?:million|billion)\s?,?\s?or\s\$?\s?(?P<first>\(?\d+\.\d+\)?)\s?(?:cents\s)?per (?:diluted )?share",
        re.IGNORECASE,
    ),
]


def _is_eps_label(label: str) -> bool:
    """A per-share row label, but not the 'shares used in ... per share computation' rows."""
    label = label.lower()
    return "per share" in label and not label.startswith("shares") and "computation" not in label


def eps_nongaap(tables: list[list[list[str]]], text: str) -> tuple[float | None, str | None]:
    """
    Extracts the non-GAAP diluted EPS of the current quarter.
    Sources, in order: reconciliation table, quarterly summary table, plain text.
    Returns (value, source), or (None, None) if nothing was found.
    """
    # 1. Reconciliation: a row labeled exactly "Non-GAAP" under a "diluted ... per share" row.
    #    Some years have a "GAAP" row in between, so look up to two rows above.
    for table in tables:
        for i, row in enumerate(table):
            if row[0].strip().lower() != "non-gaap":
                continue
            above = [table[j][0] for j in range(i - 1, max(i - 3, -1), -1)]
            if above and above[0].strip().lower() == "gaap":
                above = above[1:]
            if above and "diluted" in above[0].lower() and _is_eps_label(above[0]):
                value = _first_number(row)
                if value is not None:
                    return value, "reconciliation"

    # 2. Quarterly summary: a table with "Q1".."Q4" in the header.
    #    The EPS row must come after a row that starts with "Non-GAAP"
    #    (some years have the GAAP and non-GAAP blocks in the same table).
    for table in tables:
        header = " ".join(" ".join(row) for row in table[:5])
        if not re.search(r"\bQ[1-4]\b", header):
            continue
        in_nongaap_block = False
        for row in table:
            label = row[0].strip().lower()
            if label.startswith("non-gaap"):
                in_nongaap_block = True
                continue
            if label.startswith("gaap"):
                in_nongaap_block = False
                continue
            if in_nongaap_block and _is_eps_label(label):
                value = _first_number(row)
                if value is not None:
                    return value, "summary"

    # 3. Text (mainly 2006-2009, when non-GAAP was a column of the reconciliation).
    for pattern in EPS_TEXT_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw = match.group("second") if "second" in pattern.groupindex and match.group("second") else match.group("first")
        value = float(raw.strip("()"))
        # "Non-GAAP net loss ..., or $0.09 per share": the sign is in the words, not in parentheses
        if raw.startswith("(") or "net loss" in match.group(0).lower():
            value = -value
        return value, "text"

    return None, None



REVENUE_LABEL = re.compile(r"(?:net )?revenues?", re.IGNORECASE)
REVENUE_TEXT_PATTERN = re.compile(
    r"revenue[^$.]{0,120}?(?:of|was|were|to|at) (?:a record )?(?:approximately )?"
    r"\$(?P<value>[\d,]+(?:\.\d+)?) (?P<unit>billion|million)",
    re.IGNORECASE,
)
UNITS_TO_MILLIONS = {"in thousands": 1 / 1000, "in millions": 1.0, "in billions": 1000.0}
UNIT_WORDS_TO_MILLIONS = {"million": 1.0, "billion": 1000.0}


def _table_unit(table: list[list[str]]) -> float | None:
    """
    Looks for the unit note ("in thousands", "in millions", "in billions") in the first rows of a table.
    Returns the factor to convert the values to millions, or None if there is no note.
    """
    header = " ".join(" ".join(row) for row in table[:4]).lower()
    for note, factor in UNITS_TO_MILLIONS.items():
        if note in header:
            return factor
    return None


def _revenue_row_value(table: list[list[str]]) -> float | None:
    """Returns the first number of the first row labeled 'Revenue' in the table."""
    for row in table:
        if REVENUE_LABEL.fullmatch(row[0].strip()):
            value = _first_number(row)
            if value is not None:
                return value
    return None


def revenue(tables: list[list[list[str]]], text: str) -> tuple[float | None, str | None]:
    """
    Extracts the revenue of the current quarter, in millions of dollars.
    Sources, in order: quarterly summary table, income statement, plain text.
    Returns (value, source), or (None, None) if nothing was found.
    """
    approx = None  # a summary in billions is rounded ($115.8): kept only as a reference

    # 1. Quarterly summary: "Q1".."Q4" in the header.
    for table in tables:
        header = " ".join(" ".join(row) for row in table[:5])
        if not re.search(r"\bQ[1-4]\b", header):
            continue
        unit = _table_unit(table)
        value = _revenue_row_value(table)
        if unit is None or value is None:
            continue
        if unit == 1000.0:
            approx = approx or value * unit
            continue
        return value * unit, "summary"

    # 2. Income statement: the unit note is in the table or, when the HTML split it, in the table before.
    for i, table in enumerate(tables):
        unit = _table_unit(table)
        if unit is None and i > 0:
            unit = _table_unit(tables[i - 1])
        if unit is None or unit == 1000.0:
            continue
        value = _revenue_row_value(table)
        if value is not None:
            return value * unit, "income_statement"

    # 3. Only a rounded summary was found: look for a table without a unit note whose value matches it.
    if approx is not None:
        for table in tables:
            value = _revenue_row_value(table)
            if value is None:
                continue
            for unit in (1.0, 1 / 1000):
                if abs(value * unit / approx - 1) < 0.01:
                    return value * unit, "income_statement"
        return approx, "summary"

    # 4. Text: least reliable (it can pick the fiscal year or a segment), so it comes last.
    #    Sentences about the outlook ("lowering our revenue guidance ... to $2.2 billion")
    #    are not revenue: they are read by revised_guidance().
    for match in REVENUE_TEXT_PATTERN.finditer(text):
        if re.search(r"guidance|outlook|expected", match.group(0), re.IGNORECASE):
            continue
        return _to_millions(match.group("value"), match.group("unit")), "text"

    return None, None


def _to_millions(value: str, unit: str) -> float:
    """'6.70', 'billion' -> 6700.0"""
    return float(value.replace(",", "")) * UNIT_WORDS_TO_MILLIONS[unit.lower()]


PRELIMINARY_REVENUE_PATTERN = re.compile(
    r"preliminary[^$.]{0,80}?revenue[^$.]{0,20}?(?:of|was|is|to be)\s+(?:approximately\s+)?"
    r"\$(?P<value>[\d,.]+)\s+(?P<unit>billion|million)",
    re.IGNORECASE,
)
REVISED_GUIDANCE_PATTERN = re.compile(
    r"(?:lower|lowering|lowered|raise|raising|raised|revise|revising|revised|update|updating|updated)\s+"
    r"(?:its\s+|our\s+)?(?:revenue\s+)?(?:guidance|outlook)[^$]{0,120}?to\s+(?:approximately\s+)?"
    r"\$(?P<value>[\d,.]+)\s+(?P<unit>billion|million)",
    re.IGNORECASE,
)


def preliminary_revenue(text: str) -> float | None:
    """
    Revenue announced as preliminary, before the quarterly report
    ("Preliminary second quarter revenue of $6.70 billion", 2022-08-08). In millions of dollars.
    """
    match = PRELIMINARY_REVENUE_PATTERN.search(text)
    return _to_millions(match.group("value"), match.group("unit")) if match else None


def revised_guidance(text: str) -> float | None:
    """
    A revision of the outlook for the quarter in progress
    ("We are lowering our revenue guidance ... to $2.2 billion", 2019-01-28). In millions of dollars.
    """
    match = REVISED_GUIDANCE_PATTERN.search(text)
    return _to_millions(match.group("value"), match.group("unit")) if match else None



NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_PCT = r"(?:one|two|three|four|five|\d+(?:\.\d+)?)"

GUIDANCE_PATTERNS = [
    # 2013 onward: "Revenue is expected to be $8.10 billion, plus or minus 2 percent"
    ("point", re.compile(
        r"revenue is expected to be(?: approximately)? \$(?P<value>[\d,.]+) (?P<unit>billion|million),?"
        r" plus or minus (?P<band>" + _PCT + r") ?(?:percent|%)",
        re.IGNORECASE,
    )),
    # 2012: "Revenue is expected to be between $900 million and $930 million"
    ("range", re.compile(
        r"revenue is expected to be(?: in the range of| between)? \$(?P<low>[\d,.]+)(?: (?P<low_unit>billion|million))?"
        r" (?:and|to) \$(?P<high>[\d,.]+) (?P<high_unit>billion|million)",
        re.IGNORECASE,
    )),
    # 2009-2011: "Revenue is expected to be up 3 to 5 percent from the second quarter"
    ("pct_range", re.compile(
        r"revenue is expected to be (?P<direction>up|down)(?: seasonally| sequentially)?"
        r" (?P<low>\d+) (?:to|-) (?P<high>\d+) percent",
        re.IGNORECASE,
    )),
    # 2009: "Revenue is expected to be up slightly, approximately 2 percent"
    ("pct_point", re.compile(
        r"revenue is expected to be (?P<direction>up|down) slightly,? approximately (?P<pct>\d+) percent",
        re.IGNORECASE,
    )),
    # 2011: "Revenue is expected to be relatively flat, plus or minus two percent"
    ("flat", re.compile(
        r"revenue is expected to be (?:relatively )?flat",
        re.IGNORECASE,
    )),
]


def _word_number(text: str) -> float:
    """'two' -> 2.0, '1,050' -> 1050.0"""
    text = text.strip().lower()
    if text in NUMBER_WORDS:
        return float(NUMBER_WORDS[text])
    return float(text.replace(",", ""))


def guidance(text: str) -> tuple[float | None, float | None, str | None]:
    """
    Extracts the revenue outlook for the next quarter from the release text.
    Returns (value_musd, change_pct, rule):
      - "point" and "range" give a value in millions of dollars (the midpoint);
      - "pct_range", "pct_point" and "flat" give a percent change on the current quarter's revenue,
        which only becomes a value when multiplied by that revenue (done in the next step, not here).
    Returns (None, None, None) if the release has no outlook (before Nov 2009, and the preannouncements).
    """
    for rule, pattern in GUIDANCE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        groups = match.groupdict()

        if rule == "point":
            value = _word_number(groups["value"]) * UNIT_WORDS_TO_MILLIONS[groups["unit"].lower()]
            return value, None, rule

        if rule == "range":
            high_unit = UNIT_WORDS_TO_MILLIONS[groups["high_unit"].lower()]
            low_unit = UNIT_WORDS_TO_MILLIONS[groups["low_unit"].lower()] if groups["low_unit"] else high_unit
            value = (_word_number(groups["low"]) * low_unit + _word_number(groups["high"]) * high_unit) / 2
            return value, None, rule

        sign = -1 if groups.get("direction", "up").lower() == "down" else 1
        if rule == "pct_range":
            return None, sign * (_word_number(groups["low"]) + _word_number(groups["high"])) / 2, rule
        if rule == "pct_point":
            return None, sign * _word_number(groups["pct"]), rule
        if rule == "flat":
            return None, 0.0, rule

    return None, None, None


def extract_figures(accession: str) -> dict:
    """
    Reads one earnings filing and extracts its figures.
    Returns a dict with one value and one source for each figure.
    """
    html = release_html(read_filing(accession))
    tables = clean_tables(html)
    text = release_text(html)

    eps_value, eps_source = eps_nongaap(tables, text)
    revenue_value, revenue_source = revenue(tables, text)
    guide_value, guide_pct, guide_rule = guidance(text)

    return {
        "accession": accession,
        "eps_nongaap": eps_value,
        "eps_source": eps_source,
        "revenue_musd": revenue_value,
        "revenue_source": revenue_source,
        "guide_value_musd": guide_value,
        "guide_pct": guide_pct,
        "guide_rule": guide_rule,
        "preliminary_revenue_musd": preliminary_revenue(text),
        "revised_guide_musd": revised_guidance(text),
    }


if __name__ == "__main__":
    ticker = "NVDA"

    # the calendar defines which filings enter (and brings the date and the kind of each one)
    calendar_path = CALENDAR_DIR / f"{ticker}_earnings.csv"
    try:
        calendar = pd.read_csv(calendar_path, dtype=str)
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"{e}. Run: python -m src.processing.sec_edgar.event_calendar"
        ) from e

    rows = []
    missing_files = []
    for accession in calendar["accession"]:
        try:
            rows.append(extract_figures(accession))
        except FileNotFoundError:
            missing_files.append(accession)

    figures = pd.DataFrame(rows)
    output = calendar[["date", "accepted_et", "after_close", "kind", "accession"]].merge(
        figures, on="accession", how="inner"
    )

    output_path = CALENDAR_DIR / f"{ticker}_earnings_figures.csv"
    output.to_csv(output_path, index=False)

    print(f"{ticker}: {len(output)} of {len(calendar)} filings saved in {output_path}")
    if missing_files:
        print(f"filings not downloaded yet ({len(missing_files)}), run src.Source.sec_edgar.accession:")
        for accession in missing_files:
            print("  ", accession)

    print("\nsources:")
    for column in ("eps_source", "revenue_source", "guide_rule"):
        print(f"  {column:<15}", output[column].value_counts(dropna=False).to_dict())

    print("\nextra numbers (only in some preannouncements):")
    for column in ("preliminary_revenue_musd", "revised_guide_musd"):
        found = output.loc[output[column].notna(), ["date", column]]
        print(f"  {column}:", ", ".join(f"{d} = {v}" for d, v in zip(found["date"], found[column])) or "none")

    print("\nfilings without a value (expected: before Nov 2006 for EPS, before Nov 2009 for the outlook, "
          "and the preannouncements):")
    no_eps = output.loc[output["eps_nongaap"].isna(), "date"].tolist()
    no_guide = output.loc[output["guide_value_musd"].isna() & output["guide_pct"].isna(), "date"].tolist()
    print(f"  eps      ({len(no_eps)}):", ", ".join(no_eps))
    print(f"  guidance ({len(no_guide)}):", ", ".join(no_guide))
