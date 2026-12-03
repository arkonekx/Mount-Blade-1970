# Dźwięk — Zimna Wojna 1975

Wszystkie dźwięki w grze powstają **z kodu**: nie ma ani jednej próbki z
zewnątrz, więc nie ma problemu z licencjami, a każdy parametr (wysokość,
ogon, długość) można zmienić jedną liczbą i przegenerować komplet.

## Odsłuchiwanie

Otwórz **[`docs/dzwiek/index.html`](dzwiek/index.html)** — spis kategorii,
z którego wchodzi się w osobne, lekkie podstrony:

| Strona | Pliki | Rozmiar |
|---|---|---|
| [`bron.html`](dzwiek/bron.html) | 8 (4 bronie × 2 strony) | 620 kB |
| [`efekty.html`](dzwiek/efekty.html) | 9 | 575 kB |
| [`silniki.html`](dzwiek/silniki.html) | 7 | 598 kB |
| [`otoczenie.html`](dzwiek/otoczenie.html) | 5 pętli | 6 kB* |
| [`interfejs.html`](dzwiek/interfejs.html) | 7 | 517 kB |
| [`muzyka.html`](dzwiek/muzyka.html) | 2 | 4 kB* |

\* Otoczenie i muzyka to duże pętle, więc ich odtwarzacze korzystają z plików
w repo (Raw URL), zamiast wgrywać je w HTML. Dzięki temu żadna strona nie
przekracza ~620 kB i otwiera się od razu.

**Dlaczego nie jeden plik:** pierwsza wersja miała wszystkie 38 plików wgranych
w jeden HTML — 4,8 MB, którego przeglądarka nie chciała otworzyć.

## Jak to jest zrobione

| Katalog | Co zawiera | Generator |
|---|---|---|
| `assets/audio/weapons/` | 4 bronie × 2 strony, przeładowania, trafienia, wybuchy, kroki | `tools/audio/gen_weapons.py` |
| `assets/audio/engines/` | bieg jałowy i jazda (gąsienice i koła), klakot, zmiana biegu, hamowanie | `tools/audio/gen_engines.py` |
| `assets/audio/ambient/` | las, pole, miasto, deszcz, noc (pętle 8 s) | `tools/audio/gen_ambient.py` |
| `assets/audio/ui/` | klik, wybór, błąd, marsz, wejście w bitwę, zwycięstwo, porażka | `tools/audio/gen_ambient.py` |
| `assets/audio/music/` | marsz wojskowy w dwóch warstwach (WAV, pętla 29 s) | `tools/audio/gen_music.py` |

Wspólny warsztat DSP (`tools/audio/dsp.py`) daje wszystkim plikom ten sam
charakter: szum różowy i brunatny, pogłos splotowy, miękka saturacja i
normalizacja. Bez tego każdy generator brzmiałby jak z innej gry.

## Decyzje, które to ukształtowały

- **Format: wszystko WAV 22 050 Hz mono.** Muzyka miała być w OGG Vorbis
  (mniejsza), ale okazało się, że **bez zaimportowanych zasobów Godot nie
  potrafi wczytać Vorbisa w locie** — w trybie headless `ResourceLoader.exists`
  zwraca `false`, a próba czytania OGG jako RIFF daje cichy `null`. Muzyka
  grała w pliku i milczała w grze. WAV czytamy własnym parserem i działa
  wszędzie, także bez importu.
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
cd ../.. && python3 tools/audio/make_player.py   # odświeża docs/dzwiek/
```

Po regeneracji uruchom `./run_tests.sh` — `test_audio` sprawdza, że każdy plik
się wczytuje, ma właściwy format, nie jest ciszą i że symulacja wystawia
zdarzenia dźwiękowe.

## Znane ograniczenia

- Silniki są generowane, nie nagrane — przy dłuższym słuchaniu słychać, że to
  synteza. Realistyczne próbki wymagałyby nagrań z zewnątrz.
- Muzyka to 12 taktów (29 s) zapętlone; przy dłuższej sesji pętla jest słyszalna.
- Muzyka waży 1,3 MB na warstwę, bo WAV. Gdyby projekt doczekał się importu
  zasobów (`.godot/imported/`), można wrócić do OGG i zbić to dziesięciokrotnie.
- Deszcz i noc mają pliki, ale bitwa wybiera tylko jeden ambient na start —
  warstwy pogodowe czekają na system pogody.
