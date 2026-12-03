#!/usr/bin/env python3
"""Buduje `docs/dzwiek.html` — stronę z odtwarzaczami wszystkich dźwięków.

Pliki są wstawione bezpośrednio w HTML (base64), więc strona działa od razu
po otwarciu z GitHuba i nie potrzebuje serwera ani uprawnień do plików.
Rozmiar: ~4 MB — GitHub radzi sobie z takim plikiem bez problemu.
"""

import base64
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
AUDIO = ROOT / "assets" / "audio"
OUT = ROOT / "docs" / "dzwiek.html"

GROUPS = [
    ("Broń — USA", "weapons", [
        ("rifle_us", "Karabin (M16)"),
        ("hmg_us", "Karabin maszynowy (M60)"),
        ("at_us", "Wyrzutnia ppanc (M72 LAW)"),
        ("gun_us", "Armata 105 mm (M60A1)"),
    ]),
    ("Broń — ZSRR", "weapons", [
        ("rifle_su", "Karabin (AKM)"),
        ("hmg_su", "Karabin maszynowy (PK)"),
        ("at_su", "Wyrzutnia ppanc (RPG-7)"),
        ("gun_su", "Armata 100 mm (T-62)"),
    ]),
    ("Efekty walki", "weapons", [
        ("dry_fire", "Pusty magazynek"),
        ("reload_rifle", "Przeładowanie karabinu"),
        ("reload_heavy", "Przeładowanie armaty"),
        ("hit_flesh", "Trafienie piechoty"),
        ("hit_metal", "Trafienie pancerza"),
        ("explosion_big", "Zniszczenie czołgu"),
        ("explosion_small", "Zniszczenie piechoty/wazu"),
    ]),
    ("Gracz", "weapons", [
        ("steps_ground", "Kroki — ziemia"),
        ("steps_urban", "Kroki — bruk"),
    ]),
    ("Silniki", "engines", [
        ("idle_tracked", "Bieg jałowy — gąsienice"),
        ("move_tracked", "Jazda — gąsienice"),
        ("track_clatter", "Klakot gąsienic"),
        ("idle_wheeled", "Bieg jałowy — koła"),
        ("move_wheeled", "Jazda — koła"),
        ("gear_shift", "Zmiana biegu"),
        ("brake", "Hamowanie"),
    ]),
    ("Otoczenie", "ambient", [
        ("forest", "Las"),
        ("field", "Otwarte pole"),
        ("urban", "Miasto"),
        ("rain", "Deszcz"),
        ("night", "Noc"),
    ]),
    ("Interfejs i kampania", "ui", [
        ("click", "Klik"),
        ("select", "Wybór"),
        ("error", "Błąd"),
        ("march", "Marsz"),
        ("battle_start", "Wejście w bitwę"),
        ("victory", "Zwycięstwo"),
        ("defeat", "Porażka"),
    ]),
    ("Muzyka (OGG, pętla)", "music", [
        ("march_base", "Marsz — warstwa podstawowa"),
        ("march_tension", "Marsz — warstwa napięcia"),
    ]),
]

CSS = """
:root { color-scheme: dark; }
body { margin: 0; background: #14171c; color: #e6e9ee;
       font: 15px/1.5 system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
main { max-width: 980px; margin: 0 auto; padding: 40px 24px 80px; }
h1 { font-size: 30px; margin: 0 0 6px; letter-spacing: -0.4px; }
.sub { color: #9aa3af; margin: 0 0 34px; }
h2 { font-size: 18px; margin: 38px 0 12px; color: #c8ced8;
     border-bottom: 1px solid #262b33; padding-bottom: 8px; }
.row { display: grid; grid-template-columns: 1fr 300px; gap: 16px;
       align-items: center; padding: 9px 0; border-bottom: 1px solid #1e2229; }
.row:last-of-type { border-bottom: none; }
.name { font-weight: 500; }
.meta { color: #717a87; font-size: 12.5px; }
audio { width: 100%; height: 34px; }
.note { background: #1b2028; border-left: 3px solid #4a7dbf; padding: 14px 18px;
        border-radius: 0 6px 6px 0; margin: 0 0 30px; color: #b9c1cc; font-size: 14px; }
code { background: #22272f; padding: 2px 6px; border-radius: 4px; font-size: 13px; }
footer { margin-top: 50px; color: #626b78; font-size: 13px;
         border-top: 1px solid #262b33; padding-top: 20px; }
"""


def render():
    rows_total = []
    sections = []
    for title, folder, items in GROUPS:
        rows = []
        for key, label in items:
            ext = ".ogg" if folder == "music" else ".wav"
            path = AUDIO / folder / f"{key}{ext}"
            if not path.exists():
                continue
            mime = "audio/ogg" if ext == ".ogg" else "audio/wav"
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            kb = path.stat().st_size / 1024
            rows.append(
                f'<div class="row"><div><div class="name">{label}</div>'
                f'<div class="meta">{folder}/{key}{ext} · {kb:.0f} kB</div></div>'
                f'<audio controls preload="none" src="data:{mime};base64,{data}"></audio></div>'
            )
            rows_total.append(kb)
        if rows:
            sections.append(f'<h2>{title}</h2>\n' + "\n".join(rows))

    html = f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zimna Wojna 1975 — dźwięk</title>
<style>{CSS}</style></head>
<body><main>
<h1>Zimna Wojna 1975 — dźwięk</h1>
<p class="sub">{len(rows_total)} plików · {sum(rows_total) / 1024:.1f} MB · 22 050 Hz mono ·
generowane proceduralnie przez <code>tools/audio/</code></p>
<div class="note">Wszystko powstaje z kodu — bez próbek z zewnątrz, bez problemów
z licencjami. Broń USA i ZSRR brzmi inaczej: amerykańska ostrzej i wyżej,
radziecka niżej i z dłuższym ogonem. Pliki są wgrane w tę stronę, więc
odtwarzacz działa od razu po otwarciu.</div>
{"".join(sections)}
<footer>Wygenerowano przez <code>python3 tools/audio/make_player.py</code>.
Zmiana parametru w generatorze → ponowne uruchomienie → ta strona się odświeża.</footer>
</main></body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    return OUT, len(rows_total), sum(rows_total)


if __name__ == "__main__":
    path, count, total = render()
    print(f"{path.relative_to(ROOT)} — {count} plików, {total / 1024:.1f} MB HTML")
