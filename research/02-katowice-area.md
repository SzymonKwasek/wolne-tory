# Region 2: Katowice, Chorzów, Ruda Śląska, Świętochłowice, Siemianowice, Sosnowiec, Będzin (checked 2026-12-21)

No public indoor pool found in: Piekary Śląskie (indoor pool planned), Czeladź, Mysłowice (one unverified directory listing).
No live occupancy counters seen. No online lane-booking systems found.

| # | Pool | City / address | Operator | Official page | Lane schedule source | Format | Update | Lanes / size | Confidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Brynów | Katowice, ul. Kościuszki 104 | Wodociągi Katowice | https://brynow.wodociagi.katowice.pl/ | https://brynow.wodociagi.katowice.pl/rezerwacje-torow | HTML, booked lanes per weekday | recurring template | 25 m, 6 lanes | verified |
| 2 | Burowiec | Katowice, ul. Konna 2 | Wodociągi Katowice | https://burowiec.wodociagi.katowice.pl/ | https://burowiec.wodociagi.katowice.pl/rezerwacje/rezerwacja-torow | HTML, same template | recurring | 25 m, 6 lanes | verified |
| 3 | Zadole | Katowice, ul. Wczasowa 8a | Wodociągi Katowice | https://zadole.wodociagi.katowice.pl/ | https://zadole.wodociagi.katowice.pl/rezerwacje/rezerwacja-torow | HTML, same template | recurring | 25 m, 6 lanes | site verified |
| 4 | KS Hajduki | Chorzów, ul. Graniczna 92 | MORiS Chorzów | https://moris.chorzow.pl/baseny/ks-hajduki/ | PDF linked from page (name changes) | PDF from Excel; reservations likely shown by cell colour | when needed | 25 m, 6 lanes | PDF decoded |
| 5 | pl. Powstańców | Chorzów, pl. Powstańców Śl. 1 | MORiS Chorzów | https://moris.chorzow.pl/baseny/powstancow/ | PDF linked from page | PDF from Excel | when needed | 25 m, 5 lanes | PDF decoded |
| 6 | Nowy Bytom | Ruda Śl., ul. Pokoju 13 | MOSiR Ruda Śl. | https://mosir.rsl.pl/obiekty-mosir/basen-kryty-nowy-bytom | PDF | PDF, text not extractable | occasional | 25 m | contents unread |
| 7 | Ruda | Ruda Śl., ul. Chryzantem 10 | MOSiR Ruda Śl. | https://mosir.rsl.pl/obiekty-mosir/basen-kryty-ruda | PDF per school year | PDF, text not extractable | yearly | 25 m | contents unread |
| 8 | Kochłowice | Ruda Śl., ul. Oświęcimska 90 | MOSiR Ruda Śl. | https://mosir.rsl.pl/obiekty-mosir/basen-kryty-kochlowice | PDF school timetable | PDF, garbled | yearly | 25 m, 5 lanes | partly unread |
| 9 | Aquadrom | Ruda Śl., ul. Kłodnicka 95 | Aquadrom | https://aquadrom.pl/ | https://aquadrom.pl/grafik → weekly PDF | PDF from Word ("BS 2 TORY" = lanes booked) | weekly | lanes not stated | PDF decoded |
| 10 | Skałka | Świętochłowice, ul. Zubrzyckiego 38 | OSiR Skałka | https://osir-skalka.pl/obiekt/basen-kryty/ | PDF "Grafik rezerwacji torów" | PDF, text not extractable | unknown | ? | contents unread |
| 11 | Michał | Siemianowice Śl., ul. Orzeszkowej 1 | MOSiR Siemianowice | https://mosir.siemianowice.pl/kompleks-sportowy-michal/ | https://mosir.siemianowice.pl/kompleks-sportowy-michal-harmonogram/ | PDF from Excel: 30-min × lanes 1–6, "REZERWACJA" cells | when needed | 25 m, 6 lanes | PDF decoded |
| 12 | BMC | Sosnowiec, ul. Bohaterów Monte Cassino 46A | MOSiR Sosnowiec | https://www.mosir.sosnowiec.pl/obiekty-mosir/plywalnia-kryta-1.html | PDF grafik_basen_BMC.pdf | PDF, text not extractable | occasional | 25 m, 8 lanes | contents unread |
| 13 | CAR ŻeromPark | Sosnowiec, ul. Żeromskiego 4D | MOSiR Sosnowiec | https://www.mosir.sosnowiec.pl/obiekty-mosir/plywalnia-kryta-i-silownia.html | none | – | – | 25 m, 6 lanes | page verified |
| 14 | Klimontów | Sosnowiec, ul. Hubala-Dobrzańskiego 99A | MOSiR Sosnowiec | – | none | – | – | 25 m | partly verified |
| 15 | OSiR Będzin | Będzin, ul. Sportowa 4A | OSiR Będzin | https://osirbedzin.pl/ | https://osirbedzin.pl/harmonogram-basenu/ | JPG photos | ad hoc | ? | images unread |

## Format notes
- **Katowice (Wodociągi)**: lists the groups that booked lanes (time, "N tory", group). Free lanes = 6 − booked. The page says individual swimmers keep at least 4–5 lanes during classes. Easiest to scrape.
- **Chorzów**: reservations probably shown by cell colour, which text extraction loses → read by eye / render.
- **Aquadrom**: weekly file `/static/upload/store/<DDMM>Harmonogram_-_Strefa_Sportu_<n>.pdf`.
- **Siemianowice**: cleanest lane grid among PDFs.
- **Ruda MOSiR, Sosnowiec BMC, Skałka**: need `pdftotext` or a manual look.
- **Będzin**: photos only → manual.

## Closures
- **Brynów**: technical break 4–31 Jan 2027.
- Holiday hours are posted for Chorzów, Siemianowice, Ruda MOSiR and Aquadrom.
- Planned: new 25 m pool in Katowice-Kostuchna (tender); 8-lane pool in Piekary Śl. (status unclear).
