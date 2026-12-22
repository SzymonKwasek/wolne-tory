# Pools around Gliwice (~50 km): research summary (2026-12-21)

Details per region: [01-north-gliwice.md](01-north-gliwice.md), [02-katowice-area.md](02-katowice-area.md), [03-south-west.md](03-south-west.md).

## Big picture
- **~37 public indoor pools** found. 1 is closed for a rebuild (Tychy ul. Edukacji).
- **No pool publishes a live occupancy counter.** Scheduled lanes are the only realistic data.
- Every operator publishes in its own way. The data comes in **three shapes**:
  1. **Per-lane status** (lane 3 at 18:00 = free/reserved): Zabrze Kopernik, Tarnowskie Góry, Siemianowice, Żory, Kędzierzyn-Koźle, Strzelce, Wodzisław.
  2. **Number of free lanes per time slot**: Gliwice (4 pools).
  3. **Number of booked lanes per time slot** (free = total − booked): Katowice (3), Aquadrom, Mikołów, Czerwionka, Bytom.
  → The data model can store everything as **"free lanes per time slot"**, with per-lane detail where we have it.

## Pools grouped by how hard their data is

### A. Can be automated (structured HTML, text PDF, booking system, Google Sheet)
| Pool | City | Source | Format |
|---|---|---|---|
| Olimpijczyk, Neptun, Delfin, Mewa | Gliwice | weekly PDF | text PDF, free-lane count per 15 min |
| Aquarius Kopernik | Zabrze | web page | HTML per lane (template) |
| Park Wodny | Tarnowskie Góry | booking system | HTML per lane, per date |
| Brynów, Burowiec, Zadole | Katowice | web page | HTML booked lanes (template) |
| Michał | Siemianowice | PDF | text PDF per lane |
| Aquadrom | Ruda Śląska | weekly PDF | text PDF, booked lanes |
| Aqua Plant | Mikołów | monthly PDF | text PDF, booked lanes |
| MANTA | Wodzisław | Google Sheet | colours per lane |
| MOSiR | Kędzierzyn-Koźle | weekly PDF | per lane, colours |
| Aquarion | Żory | seasonal PDF | per lane, colour blocks |

### B. Manual entry (scanned/garbled PDF, photo, colour-only, or coarse text)
Bytom, Knurów Szczygłowice, Radzionków, Chorzów ×2, Ruda Śląska MOSiR ×3, Świętochłowice Skałka, Sosnowiec BMC, Będzin, Czerwionka-Leszczyny, Strzelce Opolskie, Rybnik Yntka, Jastrzębie Laguna.
Several of these are static templates (per season or school year), so entering them by hand once is fine.

### C. No lane schedule published (we can show only address and opening hours)
Zabrze Aquarius Krakowski, Knurów aQuaRelax, Sosnowiec ŻeromPark and Klimontów, Tychy Wodny Park, Rybnik Akwarium, Racibórz H2Ostróg.

## Things the site must handle
- **Holidays and closures** override the normal schedule. Most pools are closed 24–25 Dec, and there are maintenance breaks (e.g. Brynów 4–31 Jan 2027).
- **Changing file URLs**: a new PDF name each week or month, so a scraper has to find the link on the pool's page.
- **"Template" vs dated schedules**: some repeat every week, others are valid only for given dates.
- **Freshness**: show "schedule valid from … / last checked …" so friends know how much to trust it.

## Suggested MVP scope
Start with the closest, cleanest group: **Gliwice ×4, Zabrze Kopernik, Tarnowskie Góry, Katowice ×3** (9 pools, all tier A). Add tier B pools by hand later.
