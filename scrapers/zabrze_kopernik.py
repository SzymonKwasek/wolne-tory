"""Scraper for Aquarius Kopernik (Zabrze), sports pool, 6 lanes.

The opening-hours page has a WordPress timetable (MotoPress "mptt") with one
table per weekday, columns Tor 1-6. Every block is labelled in words:
"dostępny" (free), "rezerwacja" (reserved) or "nieczynny" (closed), with
<time> start and end. Each day has several filtered copies of its table;
only the one with id="#all" holds every block. There are no dates on the
page: it is a weekly template.

Usage:
    python scrapers/zabrze_kopernik.py [--days 14]
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, timedelta

from bs4 import BeautifulSoup

import common

POOL_ID = "zabrze-kopernik"
PAGE_URL = "https://zkr.miastozabrze.pl/godziny-otwarcia-kopernik/"
TOTAL_LANES = 6
FIRST_SLOT, END = 6 * 60, 22 * 60   # the timetable covers 06:00-22:00
DAY_NAMES = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
KNOWN_TYPES = {"dostępny", "rezerwacja", "nieczynny"}


def to_min(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_week(html: str) -> tuple[list[list[list[tuple]]], list[str]]:
    """Return week[day][lane] = [(type, start_min, end_min), ...] and warnings."""
    soup = BeautifulSoup(html, "html.parser")
    tables = [t for t in soup.find_all("table", id="#all")
              if "Tor 1" in t.find("tr").get_text()]
    if len(tables) != 7:
        raise ValueError(f"expected 7 lane tables (Mon-Sun), found {len(tables)}")

    week, warnings = [], []
    for day_name, table in zip(DAY_NAMES, tables):
        heading = table.find_previous(["h1", "h2", "h3", "h4", "h5"])
        if heading is None or heading.get_text(strip=True) != day_name:
            raise ValueError(f"table order changed: expected {day_name}, "
                             f"found heading {heading and heading.get_text(strip=True)!r}")

        # Map column ids to lane numbers using the header ("Tor 1" ... "Tor 6").
        lane_of = {}
        for cell in table.find("tr").find_all(["td", "th"]):
            m = re.fullmatch(r"Tor\s*(\d+)", cell.get_text(strip=True))
            if m:
                lane_of[cell.get("data-column-id")] = int(m.group(1))
        if sorted(lane_of.values()) != list(range(1, TOTAL_LANES + 1)):
            raise ValueError(f"{day_name}: unexpected lane header {lane_of}")

        lanes = [[] for _ in range(TOTAL_LANES)]
        for cell in table.select("td.mptt-shortcode-event"):
            title = cell.select_one(".event-title")
            if title is None:
                continue  # empty filler cell
            kind = title.get_text(strip=True).lower()
            start = cell.select_one("time.timeslot-start")["datetime"]
            end = cell.select_one("time.timeslot-end")["datetime"]
            if kind not in KNOWN_TYPES:
                warnings.append(f"{day_name}: unknown block type {kind!r} ({start}-{end}), "
                                f"treated as not free")
            lanes[lane_of[cell["data-column-id"]] - 1].append((kind, to_min(start), to_min(end)))
        week.append(lanes)
    return week, warnings


def template_day(lanes) -> list[dict]:
    slots = []
    for t in range(FIRST_SLOT, END, common.SLOT_MINUTES):
        # What covers this whole slot in each lane? (None = nothing listed)
        state = []
        for blocks in lanes:
            covering = [k for k, s, e in blocks if s <= t and e >= t + common.SLOT_MINUTES]
            state.append(covering[0] if covering else None)
        if all(k == "nieczynny" for k in state):
            slots.append({"time": fmt(t), "status": "closed"})
            continue
        free = [n + 1 for n, k in enumerate(state) if k == "dostępny"]
        slots.append({"time": fmt(t), "status": "open",
                      "free_min": len(free), "free_max": len(free), "lanes": free})
    return slots


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()

    week, warnings = parse_week(common.fetch_text(PAGE_URL))
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    template = [template_day(lanes) for lanes in week]

    start = common.today()
    days = [start + timedelta(days=i) for i in range(args.days)]
    slots_by_date: dict[date, list[dict]] = {d: template[d.weekday()] for d in days}
    out = common.write_pool_file(POOL_ID, PAGE_URL, "template", slots_by_date)
    common.print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
