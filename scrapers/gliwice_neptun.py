"""Scraper for Kryta Pływalnia Neptun (Gliwice).

The pool page links weekly PDFs named like
    Harmonogram_Neptun_21_12-27_12_2026.pdf
Each PDF holds one table over 2 pages: per 15-minute slot two rows,
"B. rekreacyjny" (leisure pool: "wolny", "1/3 wolna") and "B. sportowy"
(sports pool, 25 m: number of free lanes, 0..5). Only the sports pool counts.

Closed days are ONE merged cell spanning several days (vertical text such as
"PŁYWALNIA ZAMKNIĘTA"), so the number of table columns changes from page to
page. Cells are therefore read by POSITION: the day columns' x positions come
from the date row on page 1, and for every sports-pool row we read the cell
found at (day column centre, row centre).

Usage:
    python scrapers/gliwice_neptun.py
"""

from __future__ import annotations

import io
import re
import sys
from datetime import date, timedelta
from urllib.parse import urljoin

import pdfplumber

import common

POOL_ID = "gliwice-neptun"
PAGE_URL = "https://sport.gliwice.eu/neptun"

# Harmonogram_Neptun_21_12-27_12_2026.pdf -> 21.12 .. 27.12.2026
PDF_LINK_RE = re.compile(
    r'href="([^"]*Harmonogram_Neptun_(\d{1,2})_(\d{1,2})-(\d{1,2})_(\d{1,2})_(\d{4})[^"]*\.pdf)"'
)
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
DATE_CELL_RE = re.compile(r"^(\d{1,2})\s+\w+")      # "21 grudnia"
SPORT_LABEL = "B. sportowy"


def find_pdfs(html: str) -> list[tuple[str, date]]:
    """Return (absolute PDF url, week start date) for every schedule link."""
    found = {}
    for href, d1, m1, _d2, m2, yyyy in PDF_LINK_RE.findall(html):
        year = int(yyyy)
        if int(m1) > int(m2):       # 29_12-04_01_2027: the start is in the year before
            year -= 1
        found[urljoin(PAGE_URL, href)] = date(year, int(m1), int(d1))
    return sorted(found.items(), key=lambda item: item[1])


def _cell_text(page, bbox) -> str:
    """Text of the UPRIGHT characters whose CENTRE lies inside the cell.

    - centre: page.crop() also takes letters that only touch the cell, mixing
      the leisure-pool row "wolny" into the sports-pool "5" as "wo5lny".
    - upright: closed periods carry rotated text ("Pływalnia czynna od 8:00")
      whose letters spill into single cells; its last "0" would otherwise
      read as "open, 0 free lanes". Real lane counts are always upright.
    """
    x0, top, x1, bottom = bbox

    def inside(obj) -> bool:
        return (obj.get("object_type") == "char" and obj.get("upright", True)
                and x0 <= (obj["x0"] + obj["x1"]) / 2 <= x1
                and top <= (obj["top"] + obj["bottom"]) / 2 <= bottom)

    return " ".join((page.filter(inside).extract_text() or "").split())


def _cell_at(cells, x: float, y: float):
    """The table cell (bbox) that contains point (x, y), or None."""
    for c in cells:
        if c[0] - 0.5 <= x <= c[2] + 0.5 and c[1] - 0.5 <= y <= c[3] + 0.5:
            return c
    return None


def parse_cell(text: str) -> dict:
    """Sports-pool cell -> slot values. A number is the free lanes; anything
    else (empty, merged vertical "closed" text) means the pool is closed."""
    if re.fullmatch(r"\d+", text):
        n = int(text)
        return {"status": "open", "free_min": n, "free_max": n}
    return {"status": "closed"}


def parse_pdf(pdf_bytes: bytes, week_start: date) -> tuple[dict[date, list[dict]], list[str]]:
    """Parse one weekly PDF. Returns ({date: slots}, warnings)."""
    days = [week_start + timedelta(days=i) for i in range(7)]
    slots_by_date: dict[date, list[dict]] = {d: [] for d in days}
    warnings: list[str] = []
    centres: list[float] = []      # x centre of each day column, Mon..Sun

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            tables = page.find_tables()
            if not tables:
                continue
            table = tables[0]
            cells = table.cells
            time = None
            for row in table.rows:
                texts = [None if c is None else _cell_text(page, c) for c in row.cells]

                # The date row ("21 grudnia" x 7) gives the day columns.
                date_cells = [(c, t) for c, t in zip(row.cells, texts) if t and DATE_CELL_RE.match(t)]
                if len(date_cells) == 7 and not centres:
                    centres = [(c[0] + c[2]) / 2 for c, _ in date_cells]
                    for d, (_, t) in zip(days, date_cells):
                        if int(DATE_CELL_RE.match(t).group(1)) != d.day:
                            warnings.append(f"date row {[t for _, t in date_cells]} does not "
                                            f"match file week {week_start}")
                            break
                    continue

                first = texts[0] or ""
                m = TIME_RE.match(first)
                if m:
                    time = f"{int(m.group(1)):02d}:{m.group(2)}"
                if SPORT_LABEL not in texts or time is None:
                    continue
                if not centres:
                    warnings.append("no date row found before the first slot")
                    return slots_by_date, warnings

                y = (row.bbox[1] + row.bbox[3]) / 2
                for d, x in zip(days, centres):
                    cell = _cell_at(cells, x, y)
                    text = _cell_text(page, cell) if cell else ""
                    slots_by_date[d].append({"time": time, **parse_cell(text)})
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
        if any(week.values()):
            slots_by_date.update(week)
        else:
            print(f"WARNING ({url}): no slots read", file=sys.stderr)

    if not slots_by_date:
        print("ERROR: no slots read from any PDF", file=sys.stderr)
        return 1
    out = common.write_pool_file(POOL_ID, PAGE_URL, "dated", slots_by_date)
    common.print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
