"""Scraper for Park Wodny Tarnowskie Góry (sports pool, 6 lanes).

The club's booking system (Fitnet) shows one day per page:
    https://strefa-klienta.parkwodny.com.pl/grafik-dostepnosci-torow-na-basenie-sportowym?date=YYYY-MM-DD
Each lane (TOR 1-6) is a column. The grey background means "tor zajęty"
(occupied); each coloured block is a FREE window, e.g.
    <div class="i-table-event" data-start="725" style="height:415px;top:365px">
(The legend says free is blue, but the blocks are drawn magenta; checked in a
browser on 2026-12-22: Sunday shows one block per lane for the whole day.)
data-start = minutes since midnight; height = length in pixels. The grid's
pixel height and its hour labels tell us how many pixels one minute is.

A day with "Brak zajęć w wybranym terminie" has no grid at all. That page
looks the same on Christmas Day, so we store it as "unknown", not "all free".

Usage:
    python scrapers/tarnowskie_gory.py [--days 14]
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import date, timedelta

from bs4 import BeautifulSoup

import common

POOL_ID = "tarnowskie-gory-park-wodny"
PAGE_URL = ("https://strefa-klienta.parkwodny.com.pl/"
            "grafik-dostepnosci-torow-na-basenie-sportowym?date={date}")
TOTAL_LANES = 6
PAUSE_SECONDS = 1.0  # be polite: one request per second

PX_RE = re.compile(r"height:\s*(\d+(?:\.\d+)?)px")


def fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_day(html: str) -> dict | None:
    """Return {"open": min, "close": min, "lanes": [[(start, end) of each FREE
    window, ...] x 6]} for one day's page, or None for "Brak zajęć"."""
    soup = BeautifulSoup(html, "html.parser")
    columns = soup.select("#i-table-col2 > .i-table-events")
    if not columns:
        if soup.find(string=re.compile("Brak zajęć")):
            return None
        raise ValueError("no lane grid and no 'Brak zajęć' message: page layout changed?")
    if len(columns) != TOTAL_LANES:
        raise ValueError(f"expected {TOTAL_LANES} lane columns, found {len(columns)}")

    # Opening hours from the hour labels in the grid ("06:00" ... "21:00").
    hours = [h.get_text(strip=True) for h in soup.select("#i-table-col1 .i-table-hour")]
    if not hours:
        raise ValueError("no hour labels found")
    open_min = int(hours[0][:2]) * 60 + int(hours[0][3:5])
    close_min = int(hours[-1][:2]) * 60 + int(hours[-1][3:5]) + 60

    # Pixels per minute: grid height / minutes the grid covers.
    body = columns[0].select_one(".i-table-event-body")
    grid_px = float(PX_RE.search(body["style"]).group(1))
    px_per_min = grid_px / (close_min - open_min)

    lanes = []
    for column in columns:
        windows = []
        for event in column.select(".i-table-event"):
            start = int(event["data-start"])
            length = round(float(PX_RE.search(event["style"]).group(1)) / px_per_min)
            windows.append((start, start + length))
        lanes.append(windows)
    return {"open": open_min, "close": close_min, "lanes": lanes}


def day_slots(parsed: dict) -> list[dict]:
    slots = []
    for t in range(parsed["open"], parsed["close"], common.SLOT_MINUTES):
        free = [
            n + 1 for n, windows in enumerate(parsed["lanes"])
            # A lane is free if one free window covers the whole slot.
            if any(s <= t and e >= t + common.SLOT_MINUTES for s, e in windows)
        ]
        slots.append({"time": fmt(t), "status": "open",
                      "free_min": len(free), "free_max": len(free), "lanes": free})
    return slots


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()

    start = common.today()
    slots_by_date: dict[date, list[dict] | None] = {}
    for offset in range(args.days):
        day = start + timedelta(days=offset)
        if offset:
            time.sleep(PAUSE_SECONDS)
        try:
            parsed = parse_day(common.fetch_text(PAGE_URL.format(date=day.isoformat())))
        except Exception as exc:  # one bad day should not lose the others
            print(f"ERROR {day}: {exc}", file=sys.stderr)
            continue  # a failed day is simply missing from the file
        slots_by_date[day] = None if parsed is None else day_slots(parsed)

    if not slots_by_date:
        print("ERROR: every day failed", file=sys.stderr)
        return 1
    out = common.write_pool_file(POOL_ID, PAGE_URL.format(date=""), "dated", slots_by_date)
    common.print_summary(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
