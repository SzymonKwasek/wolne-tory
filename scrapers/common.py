"""Shared code for all pool scrapers.

- fetch():            download a page with an honest User-Agent, OS certificates
- polish_holidays():  Polish public holidays for a year (own code, no library)
- slots_to_intervals(): merge 15-minute slots into time ranges
- write_pool_file():  apply the holiday rule and save site/data/<pool-id>.json

Every scraper hands over, per date, a list of 15-minute slots like
    {"time": "06:00", "status": "open", "free_min": 3, "free_max": 3,
     "lanes": [4, 5, 6]}          # "lanes", "length_m", "mix" are optional
or None when the source says nothing usable about that day ("unknown").
"""

from __future__ import annotations

import json
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import truststore

# Use the operating system's certificate store instead of Python's bundled
# one. Works behind company proxies and on CI; certificates are still checked.
truststore.inject_into_ssl()

# Honest name. Some sites refuse curl's default but accept this; never
# pretend to be a browser. If a site blocks it, drop that pool.
USER_AGENT = "pool-lanes-scraper/0.1"
TZ = ZoneInfo("Europe/Warsaw")
SLOT_MINUTES = 15
# Inside the published site folder, so the website can read the files directly.
DATA_DIR = Path(__file__).resolve().parent.parent / "site" / "data"

# Fields that must be equal for two neighbouring slots to merge.
# "busy" = lanes taken, for pools that publish only that and not their total
# lane count (Delfin); such intervals have no free_min/free_max.
MERGE_KEYS = ("status", "free_min", "free_max", "busy", "lanes", "length_m", "mix")


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_text(url: str) -> str:
    return fetch(url).decode("utf-8", errors="replace")


def today() -> date:
    """Today's date in Poland (not in UTC, not on the machine's clock zone)."""
    return datetime.now(TZ).date()


# --- Holidays ---------------------------------------------------------------

def easter_sunday(year: int) -> date:
    """Gregorian Easter Sunday ("Anonymous Gregorian algorithm",
    a.k.a. Meeus/Jones/Butcher). Pure arithmetic, valid for any year."""
    a = year % 19                 # position in the 19-year moon cycle
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30   # days from March 21 to the full moon
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # days from the full moon to Sunday
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def polish_holidays(year: int) -> dict[date, str]:
    """Polish statutory public holidays (dni ustawowo wolne od pracy)."""
    easter = easter_sunday(year)
    days = {
        date(year, 1, 1): "Nowy Rok",
        date(year, 1, 6): "Trzech Króli",
        easter: "Wielkanoc",
        easter + timedelta(days=1): "Poniedziałek Wielkanocny",
        date(year, 5, 1): "Święto Pracy",
        date(year, 5, 3): "Święto Konstytucji 3 Maja",
        easter + timedelta(days=49): "Zielone Świątki",
        easter + timedelta(days=60): "Boże Ciało",
        date(year, 8, 15): "Wniebowzięcie NMP",
        date(year, 11, 1): "Wszystkich Świętych",
        date(year, 11, 11): "Święto Niepodległości",
        date(year, 12, 25): "Boże Narodzenie (1. dzień)",
        date(year, 12, 26): "Boże Narodzenie (2. dzień)",
    }
    if year >= 2025:  # Wigilia became a public holiday from 2025
        days[date(year, 12, 24)] = "Wigilia"
    return days


def holiday_name(day: date) -> str | None:
    return polish_holidays(day.year).get(day)


# --- Slots -> intervals -----------------------------------------------------

def _to_min(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def _fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def slots_to_intervals(slots: list[dict]) -> list[dict]:
    """Merge consecutive 15-minute slots with equal values into ranges.

    [{"time": "06:00", "status": "open", "free_min": 3, ...},
     {"time": "06:15", "status": "open", "free_min": 3, ...}]
    -> [{"from": "06:00", "to": "06:30", "status": "open", "free_min": 3, ...}]

    A gap in time (missing slots) always starts a new range.
    """
    intervals: list[dict] = []
    for slot in sorted(slots, key=lambda s: s["time"]):
        start = _to_min(slot["time"])
        values = {k: slot[k] for k in MERGE_KEYS if slot.get(k) is not None}
        if values.get("status") == "closed":
            values = {"status": "closed"}  # free counts mean nothing when closed
        last = intervals[-1] if intervals else None
        if (last and _to_min(last["to"]) == start
                and {k: v for k, v in last.items() if k not in ("from", "to")} == values):
            last["to"] = _fmt(start + SLOT_MINUTES)
        else:
            intervals.append({"from": slot["time"], "to": _fmt(start + SLOT_MINUTES), **values})
    return intervals


def day_status(intervals: list[dict]) -> str:
    if not intervals:
        return "unknown"
    return "open" if any(i["status"] == "open" for i in intervals) else "closed"


# --- Output -----------------------------------------------------------------

def build_days(slots_by_date: dict[date, list[dict] | None], source_type: str) -> list[dict]:
    """Turn {date: slots or None} into the "days" list, applying the holiday rule:
    a weekly *template* says nothing about holidays, so those days are "unknown".
    Dated sources keep their data; the flag is added for information."""
    days = []
    for day in sorted(slots_by_date):
        slots = slots_by_date[day]
        holiday = holiday_name(day)
        entry: dict = {"date": day.isoformat(), "flags": []}
        if holiday:
            entry["flags"].append("public_holiday")
            entry["holiday"] = holiday
        if slots is None or (holiday and source_type == "template"):
            entry["status"] = "unknown"
            entry["intervals"] = []
        else:
            entry["intervals"] = slots_to_intervals(slots)
            entry["status"] = day_status(entry["intervals"])
        days.append(entry)
    return days


def write_pool_file(pool_id: str, source_url: str, source_type: str,
                    slots_by_date: dict[date, list[dict] | None],
                    out_dir: Path = DATA_DIR) -> Path:
    """Save data/<pool_id>.json in the shared format and return its path."""
    assert source_type in ("dated", "template"), source_type
    # Past days are of no use on the site (a PDF may still cover last week).
    slots_by_date = {d: s for d, s in slots_by_date.items() if d >= today()}
    out = Path(out_dir) / f"{pool_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "pool": pool_id,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": {"url": source_url, "type": source_type},
        "days": build_days(slots_by_date, source_type),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def print_summary(path: Path) -> None:
    """One line per day, so a run's output can be checked at a glance."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    print(f"{data['pool']}: {len(data['days'])} days -> {path}")
    for d in data["days"]:
        extra = f" ({d['holiday']})" if d.get("holiday") else ""
        open_iv = [i for i in d["intervals"] if i["status"] == "open"]
        if open_iv:
            counted = [i for i in open_iv if "free_min" in i]
            busy = sorted({i["busy"] for i in open_iv if "busy" in i})
            counts = (f"free {min(i['free_min'] for i in counted)}-{max(i['free_max'] for i in counted)}"
                      if counted else "")
            if busy:
                counts += f"{', ' if counts else ''}busy {busy}"
            print(f"  {d['date']}: open {open_iv[0]['from']}-{open_iv[-1]['to']}, "
                  f"{len(d['intervals'])} ranges, {counts}{extra}")
        else:
            print(f"  {d['date']}: {d['status']}{extra}")
