"""Scraper for Kryta Pływalnia Delfin (Gliwice).

The pool page links ONE standing timetable, valid "from" a date, e.g.
    Harmonogram_Delfin_od_12_11_2026.pdf
It is a weekly template: rows = 15-minute slots, columns = Mon..Sun, and the
cells say how many lanes are TAKEN ("Ilość zajętych torów"):
    "dostępna"        -> pool available, no lanes taken
    "I tor zajęty"    -> 1 lane taken     "II tory zajęte" -> 2 lanes taken
    "niedostępna"     -> pool not available to the public (0 free)
    anything else     -> closed ("Pływalnia czynna od 8:00", empty cells)
The pool's total lane count is published nowhere, so we store "busy" (lanes
taken) instead of free counts; the website shows "wszystkie wolne" /
"1 tor zajęty".

Usage:
    python scrapers/gliwice_delfin.py [--days 14]
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from datetime import date, timedelta
from urllib.parse import urljoin

import pdfplumber

import common

POOL_ID = "gliwice-delfin"
PAGE_URL = "https://sport.gliwice.eu/delfin"

PDF_LINK_RE = re.compile(
    r'href="([^"]*Harmonogram_Delfin_od_(\d{1,2})_(\d{1,2})_(\d{4})[^"]*\.pdf)"'
)
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}
BUSY_RE = re.compile(r"^(I{1,3}|IV|V|VI)\s+tor(?:y|ów)?\s+zaj[ęe]t[ye]$", re.I)


def pick_pdf(html: str, today: date) -> tuple[str, date] | None:
    """The timetable in force today: latest 'from' date that is not in the
    future (or the earliest one, if all start later)."""
    links = sorted({(urljoin(PAGE_URL, h), date(int(y), int(m), int(d)))
                    for h, d, m, y in PDF_LINK_RE.findall(html)}, key=lambda x: x[1])
    if not links:
        return None
    current = [link for link in links if link[1] <= today]
    return current[-1] if current else links[0]


def parse_cell(cell: str | None) -> tuple[dict, str | None]:
    """Cell -> (slot values, warning or None)."""
    text = " ".join((cell or "").split())
    low = text.lower()
    if low == "dostępna":
        return {"status": "open", "busy": 0}, None
    if low == "niedostępna":
        return {"status": "open", "free_min": 0, "free_max": 0}, None
    m = BUSY_RE.match(text)
    if m:
        return {"status": "open", "busy": ROMAN[m.group(1).upper()]}, None
    if text and not low.startswith("pływalnia"):
        return {"status": "closed"}, f"unknown cell text {text!r}, treated as closed"
    return {"status": "closed"}, None


def parse_pdf(pdf_bytes: bytes) -> tuple[list[list[dict]], list[str]]:
    """Returns (template: 7 lists of slots, Mon..Sun; warnings)."""
    template: list[dict[str, dict]] = [{} for _ in range(7)]
    warnings: list[str] = []
    header_ok = False
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    first = (row[0] or "").strip()
                    if "Poniedziałek" in row and "Niedziela" in row:
                        header_ok = row[1:8] == ["Poniedziałek", "Wtorek", "Środa", "Czwartek",
                                                 "Piątek", "Sobota", "Niedziela"]
                        continue
                    m = TIME_RE.match(first)
                    if not m or len(row) < 8:
                        continue
                    # The last rows ("Czas wyjścia z wody", "Koniec pracy") are not slots.
                    if all(c is None for c in row[2:8]):
                        continue
                    time = f"{int(m.group(1)):02d}:{m.group(2)}"
                    for weekday, cell in enumerate(row[1:8]):
                        values, warning = parse_cell(cell)
                        if warning:
                            warnings.append(f"{time} weekday {weekday}: {warning}")
                        template[weekday][time] = {"time": time, **values}  # a repeated row overwrites
    if not header_ok:
        warnings.append("day header Poniedziałek..Niedziela not found in the expected order")
    return [list(day.values()) for day in template], warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()

    start = common.today()
    picked = pick_pdf(common.fetch_text(PAGE_URL), start)
    if not picked:
        print(f"ERROR: no timetable PDF found on {PAGE_URL}", file=sys.stderr)
        return 1
    url, valid_from = picked
    template, warnings = parse_pdf(common.fetch(url))
    for w in warnings:
        print(f"WARNING ({url}): {w}", file=sys.stderr)
    if not all(template):
        print("ERROR: some weekdays have no slots", file=sys.stderr)
        return 1

    # Days before the timetable starts are unknown.
    days = [start + timedelta(days=i) for i in range(args.days)]
    slots_by_date: dict[date, list[dict] | None] = {
        d: (template[d.weekday()] if d >= valid_from else None) for d in days}
    out = common.write_pool_file(POOL_ID, PAGE_URL, "template", slots_by_date)
    common.print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
