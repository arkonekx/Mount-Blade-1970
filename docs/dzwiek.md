# Dźwięk — Zimna Wojna 1975

Wszystkie dźwięki w grze powstają **z kodu**: nie ma ani jednej próbki z
zewnątrz, więc nie ma problemu z licencjami, a każdy parametr (wysokość,
ogon, długość) można zmienić jedną liczbą i przegenerować komplet.

## Odsłuchiwanie

Otwórz **[`docs/dzwiek.html`](dzwiek.html)** — strona z odtwarzaczami
wszystkich 38 plików. Pliki są wgrane w HTML, więc działają od razu po
kliknięciu „Raw” czy „Download” na GitHubie; nie trzeba niczego instalować.

## Jak to jest zrobione

| Katalog | Co zawiera | Generator |
|---|---|---|
| `assets/audio/weapons/` | 4 bronie × 2 strony, przeładowania, trafienia, wybuchy, kroki | `tools/audio/gen_weapons.py` |
| `assets/audio/engines/` | bieg jałowy i jazda (gąsienice i koła), klakot, zmiana biegu, hamowanie | `tools/audio/gen_engines.py` |
| `assets/audio/ambient/` | las, pole, miasto, deszcz, noc (pętle 8 s) | `tools/audio/gen_ambient.py` |
| `assets/audio/ui/` | klik, wybór, błąd, marsz, wejście w bitwę, zwycięstwo, porażka | `tools/audio/gen_ambient.py` |
| `assets/audio/music/` | marsz wojskowy w dwóch warstwach (OGG) | `tools/audio/gen_music.py` |

Wspólny warsztat DSP (`tools/audio/dsp.py`) daje wszystkim plikom ten sam
charakter: szum różowy i brunatny, pogłos splotowy, miękka saturacja i
normalizacja. Bez tego każdy generator brzmiałby jak z innej gry.

## Decyzje, które to ukształtowały

- **Format:** efekty WAV 22 050 Hz mono (bezstratne, krótkie), muzyka OGG Vorbis
  (mniejsza). Godot czyta oba natywnie.
- **Broń warstwowo:** tąpnięcie + szum prochu + klik mechaniki + ogon odbicia.
  Dzięki temu strzał ma głębię, a nie jest jednym „pstryknięciem”.
- **Strony brzmią inaczej:** USA — wyżej, ostrzej, jaśniejsza góra;
  ZSRR — niżej, z dłuższym ogonem i ciemniejszym pogłosem.
- **Płaskie 2D, nie 3D:** wybrana opcja; różnicę robi głośność i barwa,
  nie kierunek.
- **Muzyka tylko na mapie kampanii**, marsz z bębnami. Bitwa zostaje czysta —
  słychać tylko walkę i otoczenie. Warstwa napięcia (`march_tension.ogg`)
  wchodzi, gdy widoczny wróg jest bliżej niż 8 pól (w kampanii nie ma zdrowia,
  więc „sytuacja” to zagrożenie na mapie, nie HP).
- **Otoczenie zależne od terenu i pory dnia:** noc ma pierwszeństwo, potem
  miasto, las, a na końcu otwarte pole. Deszcz jest osobną warstwą gotową do
  włączenia, gdy pogoda wejdzie do bitwy.
- **Jedna szyna Master**, głośność w ekranie ustawień i klawiszami `M`, `+`, `−`.
  Wartość trafia do `user://ustawienia.cfg`.

## Regeneracja

```bash
python3 -m pip install --break-system-packages numpy scipy soundfile
cd tools/audio
python3 gen_weapons.py && python3 gen_engines.py && python3 gen_ambient.py && python3 gen_music.py
cd ../.. && python3 tools/audio/make_player.py   # odświeża docs/dzwiek.html
```

Po regeneracji uruchom `./run_tests.sh` — `test_audio` sprawdza, że każdy plik
się wczytuje, ma właściwy format, nie jest ciszą i że symulacja wystawia
zdarzenia dźwiękowe.

## Znane ograniczenia

- Silniki są generowane, nie nagrane — przy dłuższym słuchaniu słychać, że to
  synteza. Realistyczne próbki wymagałyby nagrań z zewnątrz.
- Muzyka to 12 taktów zapętlone; przy dłuższej sesji pętla jest słyszalna.
- Deszcz i noc mają pliki, ale bitwa wybiera tylko jeden ambient na start —
  warstwy pogodowe czekają na system pogody.
