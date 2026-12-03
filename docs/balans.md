# Balans — wyniki symulacji

Wygenerowane przez `tools/godot/balance_sim.gd`. Każdy wiersz to seria bitew
o identycznych warunkach, różniących się tylko ziarnem losowania.

**Uwaga o metodzie:** w symulacji gracza zastępuje bot, który celuje idealnie
i nigdy się nie chowa. Prawdziwy gracz będzie miał gorsze wyniki — te liczby
to **górna granica**, nie przewidywany wynik człowieka.

## Podsumowanie

| | Wartość |
|---|---|
| Zwycięstwa | 283 (67%) |
| Porażki | 104 (25%) |
| Remisy | 33 (8%) |
| Średni czas bitwy | ~170 s |

## Co zmieniono i dlaczego

Przed etapem 11 symulacja pokazywała **2% zwycięstw i 44% remisów** — bitwy
stawały w miejscu. Pomiar po pomiarze okazało się, że to nie był balans broni:

1. **Pole 1000 m było za długie.** Gracz startował na x=60, wróg na x=900 —
   840 m dystansu, a karabin ma 300 m. Pierwsze 100 s schodziło na dojście.
   Pole skrócone do **700 m**, piechota przyspieszona z 3 do 4 m/s.
2. **Czołg był niezniszczalny.** Pancerz 0.85 tłumił wszystko jednakowo, także
   broń ppanc: potrzebne było **24 strzały z armaty** (2 minuty na jeden czołg).
   Pancerz rozdzielono na dwie wartości — przeciw broni ręcznej (0.94) i przeciw
   ppanc (0.30). Czołg pada teraz od **4 strzałów ppanc**, a karabin dalej
   potrzebuje 182 i realnie nic nie wskóra.
3. **Armata kosiła piechotę jednym strzałem.** Dodano `SPLASH_FACTOR` 0.22 —
   wybuch obok człowieka rani, nie zabija. Piechota znów ma sens na polu.
4. **Wóz bojowy miał 320 HP** (kanister). Teraz 150 — pada od 2 strzałów.
   Czołg z 520 na 400.
5. **Broń bez naboi przestawała strzelać bez śladu.** Jednostka z pustymi
   magazynkami nie wystawiała zdarzenia `dry_fire`, a `_best_weapon` milczał.

## Wyniki szczegółowe

| Armia | Teren | Skill | W | P | R | Czas |
|---|---|---|---|---|---|---|
| mała | plains | 2 | 25 | 5 | 0 | 147 s |
| mała | plains | 3 | 21 | 9 | 0 | 146 s |
| mała | plains | 4 | 22 | 8 | 0 | 150 s |
| mała | las | 2 | 19 | 2 | 9 | 349 s |
| mała | las | 3 | 18 | 3 | 9 | 344 s |
| mała | las | 4 | 17 | 7 | 6 | 313 s |
| mała | miasto | 2 | 25 | 5 | 0 | 150 s |
| mała | miasto | 3 | 24 | 6 | 0 | 161 s |
| mała | miasto | 4 | 21 | 9 | 0 | 162 s |
| średnia | plains | 2 | 21 | 9 | 0 | 156 s |
| średnia | plains | 3 | 21 | 9 | 0 | 144 s |
| średnia | plains | 4 | 19 | 11 | 0 | 157 s |
| średnia | las | 2 | 16 | 8 | 6 | 324 s |
| średnia | las | 3 | 14 | 13 | 3 | 294 s |

## Wnioski

- **Zwycięstwa: 67%** — dla bota z idealnym celowaniem to sensownie,
  bo prawdziwy gracz będzie bliżej 50-60%.
- **Remisy: 8%** — wszystkie w lesie. Las wydłuża bitwy do 325 s
  i blokuje linię strzału; to zachowanie poprawne, ale warto je jeszcze
  przetestować na żywo.
- **Las jest najtrudniejszym terenem** (56% zwycięstw, 33 remisy),
  miasto najłatwiejszym (78%) — tam krycie działa na obie strony.
- **Im większa bitwa, tym trudniej**: mała 71%, średnia 61%.
  Duże starcia mają więcej ppanc po stronie wroga.
- **Umiejętność wroga ma mały wpływ** (71% / 65% / 66%) — skill
  zmienia czas reakcji, ale nie celność. Do rozważenia: silniejszy wpływ.
- **Pole bitwy 700 m** daje bitwy po ~150 s na otwartym terenie.

## Jak powtórzyć

```bash
godot --headless --path . -s res://tools/godot/balance_sim.gd -- 60
godot --headless --path . -s res://tools/godot/balance_sim.gd -- 25 quick   # szybko
```