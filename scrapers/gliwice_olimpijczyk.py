"""Scraper for Kryta Pływalnia Olimpijczyk (Gliwice).

The pool page links weekly PDFs named like
    Harmonogram_Olimpijczyk_21.12.2026_-_27.12.2026.pdf
Each PDF holds one table: rows = 15-minute slots, columns = Mon..Sun,
cells = free lanes, e.g. "20x25m", "10x50m", "9x50m, 1x25m i wypł" or "0".

Usage:
    python scrapers/gliwice_olimpijczyk.py
"""

from __future__ import annotations

import io
import re
import sys
from datetime import date, timedelta
from urllib.parse import urljoin

import pdfplumber

import common

POOL_ID = "gliwice-olimpijczyk"
PAGE_URL = "https://sport.gliwice.eu/olimpijczyk"

# Links to the weekly schedule PDFs; the first date is the Monday.
PDF_LINK_RE = re.compile(
    r'href="([^"]*Harmonogram_Olimpijczyk_(\d{2})\.(\d{2})\.(\d{4})[^"]*\.pdf)"'
)
TIME_RE = re.compile(r"^\d{2}:\d{2}$")
# One group of free lanes inside a cell: "20x25m" -> count 20, length 25.
LANES_RE = re.compile(r"(\d+)\s*x\s*(\d+)\s*m")


def find_pdfs(html: str) -> list[tuple[str, date]]:
    """Return (absolute PDF url, week start date) for every schedule link."""
    found = {}
    for href, dd, mm, yyyy in PDF_LINK_RE.findall(html):
        found[urljoin(PAGE_URL, href)] = date(int(yyyy), int(mm), int(dd))
    return sorted(found.items(), key=lambda item: item[1])


def parse_cell(cell: str | None) -> dict:
    """Turn one table cell into slot values (without "time").

    - "20x25m"              -> open, 20 free, length 25
    - "9x50m, 1x25m i wypł" -> open, 10 free, length 50, mix "9×50 m + 1×25 m"
    - "0"                   -> open, but no free lanes
    - anything else (None, letters of a vertical "Pływalnia nieczynna",
      "Pływalnia czynna od 8:00", ...) -> closed
    """
    text = (cell or "").replace("\n", " ").strip()
    groups = [(int(n), int(l)) for n, l in LANES_RE.findall(text)]
    if not groups and text != "0":
        return {"status": "closed"}
    free = sum(n for n, _ in groups)
    values = {"status": "open", "free_min": free, "free_max": free}
    if groups:
        values["length_m"] = max(l for _, l in groups)
    if len(groups) > 1:
        values["mix"] = " + ".join(f"{n}×{l} m" for n, l in groups)
    return values


def parse_pdf(pdf_bytes: bytes, week_start: date) -> tuple[dict[date, list[dict]], list[str]]:
    """Parse one weekly PDF. Returns ({date: slots}, warnings)."""
    days = [week_start + timedelta(days=i) for i in range(7)]
    slots_by_date: dict[date, list[dict]] = {d: [] for d in days}
    warnings = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    first = (row[0] or "").strip()

                    # Sanity check: the "Data" row must match the file name dates.
                    if first == "Data":
                        for d, cell in zip(days, row[1:8]):
                            m = re.match(r"\d+", cell or "")
                            if not m or int(m.group()) != d.day:
                                warnings.append(f"date row {row[1:8]} does not match "
                                                f"file week {week_start}")
                                break
                        continue

                    if not TIME_RE.match(first):
                        continue  # header rows, titles, etc.

                    # Last rows ("Czas wyjścia z wody", "Koniec pracy pływalni")
                    # say nothing about lanes; skip them.
                    if row[1] and not LANES_RE.search(row[1]) and row[1].strip() != "0" \
                            and all(c is None for c in row[2:8]):
                        continue

                    for d, cell in zip(days, row[1:8]):
                        slots_by_date[d].append({"time": first, **parse_cell(cell)})
    return slots_by_date, warnings


def main() -> int:
    html = common.fetch_text(PAGE_URL)
    pdfs = find_pdfs(html)
    if not pdfs:
        print(f"ERROR: no schedule PDFs found on {PAGE_URL}", file=sys.stderr)
        return 1

    slots_by_date: dict[date, list[dict]] = {}
    for url, week_start in pdfs:
        week, warnings = parse_pdf(common.fetch(url), week_start)
        for w in warnings:
            print(f"WARNING ({url}): {w}", file=sys.stderr)
        slots_by_date.update(week)

    out = common.write_pool_file(POOL_ID, PAGE_URL, "dated", slots_by_date)
    common.print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
