"""Scraper for the 3 Katowice pools run by Wodociągi Katowice
(Brynów, Burowiec, Zadole).

Each pool's "rezerwacja torów" page shows a weekly calendar: 7 day columns,
one block per booking, e.g. "UKS 06:00 - 08:00 / 2 tory" or
"Projekt ... 08:00 - 14:00 1-3 tory". The page has no dates: it is a template
that repeats every week. Free lanes = 6 - lanes booked in that slot.

Usage:
    python scrapers/katowice_wodociagi.py [--days 14]
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, timedelta

from bs4 import BeautifulSoup

import common

POOLS = {
    "katowice-brynow": "https://brynow.wodociagi.katowice.pl/rezerwacje-torow",
    "katowice-burowiec": "https://burowiec.wodociagi.katowice.pl/rezerwacje/rezerwacja-torow",
    "katowice-zadole": "https://zadole.wodociagi.katowice.pl/rezerwacje/rezerwacja-torow",
}
TOTAL_LANES = 6          # "Basen sportowy (25 m) zawiera 6 torów pływackich"
FIRST_SLOT = 6 * 60      # pool opens 06:00
LAST_SLOT = 21 * 60 + 15  # last exit from the water 21:30

TIME_RANGE_RE = re.compile(r"(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})")
# "1 tor", "2 tory", "1-3 tory"
LANES_RE = re.compile(r"(\d+)(?:\s*-\s*(\d+))?\s*tor(?:y|ów)?\b")
DAY_COLUMN_STYLE = re.compile(r"position:\s*relative;\s*width:\s*14\.2857%")


def to_minutes(hh: str, mm: str) -> int:
    return int(hh) * 60 + int(mm)


def fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_bookings(html: str) -> tuple[list[list[dict]], list[str]]:
    """Return bookings for Mon..Sun of the sports pool, plus warnings."""
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.find(string=re.compile("NA BASENIE SPORTOWYM"))
    if heading is None:
        raise ValueError("sports pool calendar ('NA BASENIE SPORTOWYM') not found")

    # The first 7 day columns after the sports heading belong to the sports
    # pool; the next 7 belong to the recreation pool, which we skip.
    columns = heading.find_all_next("div", style=DAY_COLUMN_STYLE, limit=7)
    if len(columns) != 7:
        raise ValueError(f"expected 7 day columns, found {len(columns)}")

    week, warnings = [], []
    for day_index, column in enumerate(columns):
        bookings = []
        for block in column.find_all("div", style=re.compile(r"position:\s*absolute"),
                                     recursive=False):
            text = " ".join(block.get_text(" ", strip=True).split())
            time_match = TIME_RANGE_RE.search(text)
            # Look for lanes only after the time range, so digits in a group
            # name cannot be mistaken for lanes.
            lanes_match = LANES_RE.search(text, time_match.end()) if time_match else None
            if not time_match or not lanes_match:
                warnings.append(f"day {day_index}: could not read block {text!r}")
                continue
            low = int(lanes_match.group(1))
            bookings.append({
                "start": to_minutes(*time_match.group(1, 2)),
                "end": to_minutes(*time_match.group(3, 4)),
                "lanes_min": low,
                "lanes_max": int(lanes_match.group(2) or low),
            })
        week.append(bookings)
    return week, warnings


def template_day(bookings: list[dict]) -> tuple[list[dict], list[str]]:
    """15-minute slots for one weekday of the template."""
    slots, warnings = [], []
    for t in range(FIRST_SLOT, LAST_SLOT + 1, common.SLOT_MINUTES):
        active = [b for b in bookings if b["start"] <= t < b["end"]]
        booked_min = sum(b["lanes_min"] for b in active)
        booked_max = sum(b["lanes_max"] for b in active)
        if booked_max > TOTAL_LANES:
            warnings.append(f"{fmt(t)}: {booked_max} lanes booked > {TOTAL_LANES}")
        slots.append({
            "time": fmt(t),
            "status": "open",
            # Cautious number (most lanes booked) and the optimistic one.
            "free_min": max(0, TOTAL_LANES - booked_max),
            "free_max": max(0, TOTAL_LANES - booked_min),
        })
    return slots, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()

    start = common.today()
    failed = False
    for pool_id, url in POOLS.items():
        try:
            week, warnings = parse_bookings(common.fetch_text(url))
        except Exception as exc:  # one broken pool should not stop the others
            print(f"ERROR {pool_id}: {exc}", file=sys.stderr)
            failed = True
            continue

        template = []
        for weekday, bookings in enumerate(week):
            slots, day_warnings = template_day(bookings)
            template.append(slots)
            warnings += [f"weekday {weekday}: {w}" for w in day_warnings]
        for w in warnings:
            print(f"WARNING {pool_id}: {w}", file=sys.stderr)

        days = [start + timedelta(days=i) for i in range(args.days)]
        slots_by_date: dict[date, list[dict]] = {d: template[d.weekday()] for d in days}
        out = common.write_pool_file(pool_id, url, "template", slots_by_date)
        common.print_summary(out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
