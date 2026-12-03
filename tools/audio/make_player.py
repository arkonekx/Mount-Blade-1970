#!/usr/bin/env python3
"""Buduje stronę odsłuchową dźwięku: indeks + podstrony na kategorię.

Dlaczego nie jeden plik: strona z 38 plikami wgranymi w HTML (base64) miała
4,8 MB i nie chciała się otworzyć w przeglądarce. Teraz każda podstrona ma
tylko swoje pliki i waży poniżej 1 MB, a indeks jest lekki i linkuje do nich.

Podstrony (`docs/dzwiek/`):
  bron.html         — 8 plików, ~350 kB
  efekty.html       — 7 plików, ~350 kB
  silniki.html      — 7 plików, ~450 kB
  otoczenie.html    — 5 plików, ~1,6 MB (najcięższa — pętle 8 s)
  interfejs.html    — 7 plików, ~400 kB
  muzyka.html       — 2 pliki, ~300 kB

Otwieraj z GitHuba przez „Raw”/„Download”, albo sklonuj repo i otwórz lokalnie.
"""

import base64
import html
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
AUDIO = ROOT / "assets" / "audio"
OUT_DIR = ROOT / "docs" / "dzwiek"

PAGES = [
    ("bron", "Broń", "weapons", [
        ("rifle_us", "Karabin (M16A1)", "USA"),
        ("hmg_us", "Karabin maszynowy (M60)", "USA"),
        ("at_us", "Wyrzutnia ppanc (M72 LAW)", "USA"),
        ("gun_us", "Armata 105 mm (M60A1)", "USA"),
        ("rifle_su", "Karabin (AKM)", "ZSRR"),
        ("hmg_su", "Karabin maszynowy (PK)", "ZSRR"),
        ("at_su", "Wyrzutnia ppanc (RPG-7)", "ZSRR"),
        ("gun_su", "Armata 100 mm (T-62)", "ZSRR"),
    ]),
    ("efekty", "Efekty walki i gracz", "weapons", [
        ("dry_fire", "Pusty magazynek", ""),
        ("reload_rifle", "Przeładowanie karabinu", ""),
        ("reload_heavy", "Przeładowanie armaty", ""),
        ("hit_flesh", "Trafienie piechoty", ""),
        ("hit_metal", "Trafienie pancerza", ""),
        ("explosion_big", "Zniszczenie czołgu", ""),
        ("explosion_small", "Zniszczenie piechoty lub wozu", ""),
        ("steps_ground", "Kroki — ziemia", ""),
        ("steps_urban", "Kroki — bruk", ""),
    ]),
    ("silniki", "Silniki pojazdów", "engines", [
        ("idle_tracked", "Bieg jałowy — gąsienice", "pętla"),
        ("move_tracked", "Jazda — gąsienice", "pętla"),
        ("track_clatter", "Klakot gąsienic", "pętla"),
        ("idle_wheeled", "Bieg jałowy — koła", "pętla"),
        ("move_wheeled", "Jazda — koła", "pętla"),
        ("gear_shift", "Zmiana biegu", ""),
        ("brake", "Hamowanie", ""),
    ]),
    ("otoczenie", "Otoczenie bitwy", "ambient", [
        ("forest", "Las", "pętla 8 s"),
        ("field", "Otwarte pole", "pętla 8 s"),
        ("urban", "Miasto", "pętla 8 s"),
        ("rain", "Deszcz", "pętla 8 s"),
        ("night", "Noc", "pętla 8 s"),
    ]),
    ("interfejs", "Interfejs i kampania", "ui", [
        ("click", "Klik", ""),
        ("select", "Wybór", ""),
        ("error", "Błąd", ""),
        ("march", "Marsz", ""),
        ("battle_start", "Wejście w bitwę", ""),
        ("victory", "Zwycięstwo", ""),
        ("defeat", "Porażka", ""),
    ]),
    ("muzyka", "Muzyka", "music", [
        ("march_base", "Marsz — warstwa podstawowa", "pętla"),
        ("march_tension", "Marsz — warstwa napięcia", "pętla"),
    ]),
]

CSS = """
:root { color-scheme: dark; }
body { margin: 0; background: #14171c; color: #e6e9ee;
       font: 15px/1.55 system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
main { max-width: 900px; margin: 0 auto; padding: 36px 22px 70px; }
h1 { font-size: 27px; margin: 0 0 6px; letter-spacing: -0.3px; }
.sub { color: #9aa3af; margin: 0 0 28px; font-size: 14px; }
a { color: #7fb0ea; }
h2 { font-size: 17px; margin: 34px 0 10px; color: #c8ced8;
     border-bottom: 1px solid #262b33; padding-bottom: 8px; }
.row { display: grid; grid-template-columns: 1fr 290px; gap: 14px;
       align-items: center; padding: 10px 0; border-bottom: 1px solid #1e2229; }
.row:last-of-type { border-bottom: none; }
.name { font-weight: 500; }
.meta { color: #717a87; font-size: 12px; margin-top: 1px; }
.tag { display: inline-block; font-size: 11px; padding: 1px 7px; border-radius: 9px;
       background: #26303c; color: #9dc0e8; margin-left: 7px; vertical-align: 1px; }
.tag.su { background: #3a2528; color: #e8a99d; }
audio { width: 100%; height: 32px; }
.note { background: #1b2028; border-left: 3px solid #4a7dbf; padding: 13px 16px;
        border-radius: 0 6px 6px 0; margin: 0 0 26px; color: #b9c1cc; font-size: 13.5px; }
code { background: #22272f; padding: 2px 6px; border-radius: 4px; font-size: 12.5px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(255px, 1fr)); gap: 14px; }
.card { display: block; background: #1b2028; border: 1px solid #262b33; border-radius: 9px;
        padding: 16px 18px; text-decoration: none; color: inherit; transition: border-color .15s; }
.card:hover { border-color: #4a7dbf; }
.card b { display: block; font-size: 16px; margin-bottom: 3px; color: #e6e9ee; }
.card span { color: #7f8895; font-size: 13px; }
.back { display: inline-block; margin-bottom: 18px; font-size: 13.5px; text-decoration: none; }
footer { margin-top: 44px; color: #626b78; font-size: 12.5px;
         border-top: 1px solid #262b33; padding-top: 18px; }
"""


def _page_files(slug, folder, items):
    """Zwraca (nazwa, opis, ext, rozmiar_kb, base64) dla istniejących plików."""
    out = []
    for key, label, tag in items:
        ext = ".wav"
        path = AUDIO / folder / f"{key}{ext}"
        if not path.exists():
            continue
        # Długie pliki (pętle otoczenia, muzyka) linkujemy zamiast wgrywać:
        # base64 puchnie o 33%, a podstrona nie może przekraczać ~1 MB,
        # inaczej przeglądarka odmawia otwarcia.
        if SPECIAL_LINK.get(slug):
            out.append((key, label, tag, ext, path.stat().st_size / 1024, None))
        else:
            out.append((key, label, tag, ext, path.stat().st_size / 1024,
                        base64.b64encode(path.read_bytes()).decode("ascii")))
    return out


def _wrap(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Zimna Wojna 1975</title>
<style>{CSS}</style></head>
<body><main>
{body}
<footer>Wygenerowano przez <code>python3 tools/audio/make_player.py</code>.
Zmiana parametru w generatorze → ponowne uruchomienie → ta strona się odświeża.</footer>
</main></body></html>"""


## Podstrony, których pliki są za duże na base64 — tam odtwarzacz dostaje
## bezpośredni link do pliku w repo (GitHub → Raw).
SPECIAL_LINK: dict[str, bool] = {"otoczenie": True, "muzyka": True}

RAW_BASE = "https://raw.githubusercontent.com/arkonekx/Mount-Blade-1970/arena/7989ab24-mount-blade-1970/assets/audio"


def build_subpage(slug: str, title: str, folder: str, items) -> tuple[str, int, float]:
    rows = []
    total_kb = 0.0
    for key, label, tag, ext, kb, b64 in _page_files(slug, folder, items):
        total_kb += kb
        mime = "audio/ogg" if ext == ".ogg" else "audio/wav"
        tag_html = ""
        if tag:
            cls = " su" if tag == "ZSRR" else ""
            tag_html = f'<span class="tag{cls}">{html.escape(tag)}</span>'
        if b64 is not None:
            src = f"data:{mime};base64,{b64}"
            hint = ""
        else:
            src = f"{RAW_BASE}/{folder}/{key}{ext}"
            hint = (f'<div class="meta" style="margin-top:5px">'
                    f'<a href="{src}">otwórz plik w repo</a> — jeśli odtwarzacz '
                    f'milczy, pobierz i odtwórz lokalnie</div>')
        rows.append(
            f'<div class="row"><div><div class="name">{html.escape(label)}{tag_html}</div>'
            f'<div class="meta">{folder}/{key}{ext} · {kb:.0f} kB</div>{hint}</div>'
            f'<audio controls preload="none" src="{src}"></audio></div>'
        )
    if SPECIAL_LINK.get(slug):
        note = ('<div class="note">Ta kategoria trzyma duże pętle, więc odtwarzacze '
                'korzystają z plików w repo, a nie z wgranych kopii — dzięki temu '
                'strona jest lekka i otwiera się od razu. Jeśli przeglądarka blokuje '
                'podgląd, kliknij „otwórz plik w repo”.</div>')
    else:
        note = ''
    body = (f'<a class="back" href="index.html">← wróć do spisu</a>'
            f'<h1>{html.escape(title)}</h1>'
            f'<p class="sub">{len(rows)} plików · 22 050 Hz mono · synteza proceduralna</p>'
            + note + "\n".join(rows))
    path = OUT_DIR / f"{slug}.html"
    path.write_text(_wrap(title, body), encoding="utf-8")
    return slug, len(rows), total_kb


def build_index(summary) -> pathlib.Path:
    cards = []
    for slug, title, folder, items in PAGES:
        info = summary.get(slug)
        if not info:
            continue
        count, kb = info
        cards.append(
            f'<a class="card" href="{slug}.html"><b>{html.escape(title)}</b>'
            f'<span>{count} plików · {kb / 1024:.1f} MB · otwórz</span></a>'
        )
    body = f"""<h1>Zimna Wojna 1975 — dźwięk</h1>
<p class="sub">38 plików · 3,5 MB łącznie · 22 050 Hz mono ·
generowane proceduralnie przez <code>tools/audio/</code></p>
<div class="note">Każda kategoria to osobna, lekka strona — celowo, bo jeden plik
z całym dźwiękiem ważył 4,8 MB i nie chciał się otworzyć. Otwieraj przez
<b>Raw</b> / <b>Download</b> na GitHubie albo sklonuj repo i otwórz lokalnie.</div>
<div class="cards">{"".join(cards)}</div>"""
    path = OUT_DIR / "index.html"
    path.write_text(_wrap("Dźwięk", body), encoding="utf-8")
    return path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {}
    for slug, title, folder, items in PAGES:
        slug, count, kb = build_subpage(slug, title, folder, items)
        summary[slug] = (count, kb)
        path = OUT_DIR / f"{slug}.html"
        size_kb = path.stat().st_size / 1024
        print(f"  {slug:11s} {count:2d} plików  {size_kb:7.0f} kB")
    index = build_index(summary)
    print(f"\n{index.relative_to(ROOT)}  {index.stat().st_size / 1024:.0f} kB")


if __name__ == "__main__":
    main()
