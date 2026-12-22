# Wolne tory

Which swimming pools around Gliwice have free lanes right now (or at the time
you pick)? A small website for friends, built from the pools' own published
lane schedules, updated automatically.

## How it works

```
scrapers/*.py  ──►  site/data/<pool>.json  ──►  site/ (static website, PWA)
   (twice a day on GitHub Actions)                  (GitHub Pages)
```

- **Scrapers** read each pool's official schedule (PDF, HTML page or booking
  system) and write free lanes per time range in one shared format.
  `scrapers/common.py` holds the shared code: downloading, Polish public
  holidays, merging 15-minute slots into ranges, saving.
- **`site/pools.json`** lists the pools: name, address, coordinates, lanes.
- **`site/`** is the whole website: plain HTML, CSS and JavaScript, no build
  step. It works offline with the last downloaded data.

Weekly-template pools (Katowice, Zabrze) show public holidays as "unknown",
because their template says nothing about holidays.

## Pools

| Pool | Source | Kind |
|---|---|---|
| Olimpijczyk, Neptun, Gliwice | weekly PDF | dated |
| Delfin, Gliwice | standing PDF (lanes taken) | weekly template |
| Brynów, Burowiec, Zadole, Katowice | HTML booking list | weekly template |
| Park Wodny, Tarnowskie Góry | booking system | dated |
| Aquarius Kopernik, Zabrze | HTML timetable | weekly template |

Research on ~37 pools within 50 km, and why only these are included, is in
[`research/`](research/README.md). Rule: a pool is added only if its free
lanes can be collected automatically.

## Running locally

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

# update the data (each scraper can also be run on its own)
for s in gliwice_olimpijczyk gliwice_neptun gliwice_delfin katowice_wodociagi tarnowskie_gory zabrze_kopernik; do
  ./.venv/bin/python scrapers/$s.py
done

# tests
./.venv/bin/python -m unittest discover -s tests -v

# view the site at http://localhost:8000/
./.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory site
```

## Good manners

Scrapers identify themselves honestly (`pool-lanes-scraper/0.1`), never pose
as a browser, and pause between requests. If a site blocks them, that pool is
dropped rather than worked around.

Coordinates © OpenStreetMap contributors (ODbL). Lane schedules belong to the
pools; always check the pool's own page before going.
