# Region 1: Gliwice, Zabrze, Bytom, Tarnowskie Góry, Knurów, Radzionków (checked 2026-12-21)

No public indoor pool found in: Pyskowice, Toszek, Sośnicowice, Rudziniec, Kalety, Miasteczko Śląskie (search only).
No live occupancy counters seen.

| # | Pool | City / address | Operator | Official page | Lane schedule source | Format | Update | Lanes / length | Confidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Olimpijczyk | Gliwice, ul. Oriona 120 | GOS | https://sport.gliwice.eu/olimpijczyk | weekly `Harmonogram_Olimpijczyk_<dates>.pdf` linked from page | PDF, text extractable | weekly | 50 m, 10 lanes (+25 m training pool) | verified, PDF opened |
| 2 | Neptun | Gliwice, ul. Dzionkarzy 29 | GOS | https://sport.gliwice.eu/neptun | weekly PDF linked from page | PDF | weekly | 25 m | page verified |
| 3 | Delfin | Gliwice, ul. Warszawska 35 | GOS | https://sport.gliwice.eu/delfin | PDF "od <date>" | PDF | irregular | 25 m | page verified |
| 4 | Mewa | Gliwice, ul. Mewy 36 | GOS | https://sport.gliwice.eu/mewa | weekly PDF | PDF | weekly | 25 m | page verified |
| 5 | Aquarius Kopernik | Zabrze, al. Korfantego 18 | ZKR | https://zkr.miastozabrze.pl/ | https://zkr.miastozabrze.pl/godziny-otwarcia-kopernik/ | HTML tables, per lane, 15-min | static weekly template | 25 m, 6 lanes | verified, HTML parsed |
| 6 | Aquarius Krakowski | Zabrze, Pl. Krakowski 10 | ZKR | https://zkr.miastozabrze.pl/aquarius-krakowski/ | none | – | – | ? | hours unclear |
| 7 | Park Wodny | Tarnowskie Góry, Obwodnica 8 | TOSiR | https://parkwodny.com.pl/ | https://strefa-klienta.parkwodny.com.pl/grafik-dostepnosci-torow-na-basenie-sportowym?date=YYYY-MM-DD | booking system HTML (Fitnet SPORTIT), per lane | daily/live | 25 m, 6 lanes | verified, HTML fetched |
| 8 | Pływalnia Kryta OSiR | Bytom, ul. Parkowa 1 | OSiR Bytom | https://osir.bytom.pl/plywalnia-kryta/ | static PDF (Word, garbled text) | PDF | static template | 25 m | verified |
| 9 | Szczygłowice | Knurów, ul. Górnicza 2 | MOSiR Knurów | https://mosirknurow.pl/obiekty-mosir-knurow/plywalnia-kryta-w-szczyglowicach/ | PDF every 1–3 weeks (find via WP media API) | PDF, garbled fonts | 1–3 weeks | 25 m, 5 lanes | file list verified |
| 10 | aQuaRelax | Knurów, ul. Szpitalna 23 | MOSiR Knurów | https://mosirknurow.pl/obiekty-mosir-knurow/plywalnia-kryta-aquarelax/ | none | – | – | 25 m, 6 lanes | page verified |
| 11 | Kryta Pływalnia MOSiR | Radzionków, ul. Norwida 2A (directory) | MOSiR Radzionków | https://mosir.radzionkow.pl/kryta-plywalnia/ | weekly JPG | image | weekly | 25 m, 6 lanes | page verified |

## Format notes
- **Gliwice GOS**: grid of 15-min slots × dates; each cell = number of free lanes ("10x25m", "10x50m"). Header "Ilość wolnych torów". Best source. File names vary → scrape links from page HTML.
  - Closed 24, 25, 31 Dec 2026 and 1 Jan 2027 (Neptun & Delfin open 26 Dec 14–22). Summer 2027 breaks listed on https://sport.gliwice.eu/plywalnie.
- **Kopernik**: cells `dostępny` / `rezerwacja` / `nieczynny`, columns Tor 1–6. Hours Mon 6–20, Tue–Sat 6–22, Sun 8–22.
- **Park Wodny**: one day per page; occupied blocks are `div.i-table-event` with `data-start` minutes + pixel height. Blue = free, grey = occupied.
- **Bytom**: recurring Mon–Sun hourly grid with clubs/schools; public slots like "(2 tory)". Transcribe by hand.
- **Knurów**: 45-min slots, legend unavailable/public/closed, pool halves/quarters. Needs OCR or manual.
- **Radzionków**: weekly image; hours 6–21.
