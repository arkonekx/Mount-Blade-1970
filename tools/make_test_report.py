#!/usr/bin/env python3
"""Zamienia wyniki testów w czytelną stronę HTML: docs/testy.html.

Dlaczego: użytkownik nie widzi terminala ani plików w workspace. Testy wypisują
`RESULT: PASS` do logu, którego nikt nie ogląda. Ten skrypt uruchamia
`run_tests.sh`, czyta jego wyjście i zapisuje raport, który można otworzyć
w przeglądarce z GitHuba.

Użycie:
    python3 tools/make_test_report.py
    python3 tools/make_test_report.py --godot /ścieżka/do/godot

Wynik: `docs/testy.html` (kilkanaście kB — lekki, otwiera się od razu).
"""

import argparse
import datetime
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "testy.html"

TESTS = [
    ("test_map", "Mapa", "Generator mapy, mgła wojny, determinizm z ziarna."),
    ("test_campaign", "Kampania", "Ekonomia, ruch, zwiadowcy, promy, decyzje wroga."),
    ("test_battle", "Bitwa", "Broń, zdrowie, pancerz, amunicja, dowódca, zakończenie."),
    ("test_save", "Zapis", "Wczytanie i odtworzenie stanu kampanii."),
    ("test_playthrough", "Pełna rozgrywka", "Cała kampania od startu do rozstrzygnięcia."),
    ("test_textures", "Tekstury", "Komplet tekstur AI: teren, otoczenie, ikony."),
    ("test_audio", "Dźwięk", "Pliki dźwiękowe, parser WAV, zdarzenia symulacji."),
    ("test_views", "Widoki", "Obie sceny, sylwetki pojazdów, HUD bitwy."),
]
SCENES = [
    ("campaign", "Scena kampanii", "Mapa 2D startuje bez błędów skryptów."),
    ("battle", "Scena bitwy", "Widok 3D startuje bez błędów skryptów."),
]

CSS = """
:root { color-scheme: dark; }
body { margin:0; background:#14171c; color:#e6e9ee;
       font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }
main { max-width:880px; margin:0 auto; padding:36px 22px 70px; }
h1 { font-size:27px; margin:0 0 6px; letter-spacing:-0.3px; }
.sub { color:#9aa3af; margin:0 0 26px; font-size:13.5px; }
.pass { color:#5fd08a; } .fail { color:#ef6b6b; }
.badge { display:inline-block; padding:3px 11px; border-radius:12px; font-size:12.5px;
         font-weight:600; letter-spacing:.02em; }
.badge.ok { background:#1d3a2a; color:#7ee0a5; }
.badge.bad { background:#3d2024; color:#ff9a9a; }
.row { display:grid; grid-template-columns:26px 1fr auto; gap:12px; align-items:start;
       padding:11px 0; border-bottom:1px solid #1e2229; }
.row:last-of-type { border-bottom:none; }
.mark { font-size:15px; line-height:1.4; }
.name { font-weight:500; }
.desc { color:#7f8895; font-size:12.5px; margin-top:1px; }
.time { color:#626b78; font-size:12px; font-variant-numeric:tabular-nums; padding-top:2px; }
pre { background:#1a1e24; border:1px solid #262b33; border-radius:7px; padding:14px;
      overflow-x:auto; font-size:12px; line-height:1.45; color:#aab3c0;
      white-space:pre-wrap; word-break:break-word; }
h2 { font-size:16px; margin:30px 0 8px; color:#c8ced8;
     border-bottom:1px solid #262b33; padding-bottom:7px; }
code { background:#22272f; padding:2px 6px; border-radius:4px; font-size:12.5px; }
footer { margin-top:40px; color:#626b78; font-size:12.5px;
         border-top:1px solid #262b33; padding-top:16px; }
"""


def run_tests(godot: str) -> str:
    env = {"GODOT": godot} if godot else {}
    env.update({"PATH": "/usr/local/bin:/usr/bin:/bin"})
    proc = subprocess.run(["bash", str(ROOT / "run_tests.sh")], cwd=ROOT,
                          capture_output=True, text=True, env={**__import__("os").environ, **env},
                          timeout=1800)
    return proc.stdout + proc.stderr


def parse(output: str):
    """Zwraca {nazwa: (ok, czas_kropek)} oraz pełny tekst per krok."""
    results = {}
    blocks = re.split(r"^--- (.+?) ---$", output, flags=re.MULTILINE)
    # blocks: [pre, name, body, name, body, ...]
    for i in range(1, len(blocks) - 1, 2):
        name = blocks[i]
        body = blocks[i + 1]
        ok = "RESULT: PASS" in body or "[OK]" in body
        # sceny mają nagłówek "scena campaign", testy — "test_map"
        results[name.replace("scena ", "")] = (ok, body.strip())
    return results


def build(results) -> str:
    total = len(TESTS) + len(SCENES)
    passed = sum(1 for n, _, _ in TESTS if results.get(n, (False, ""))[0])
    passed += sum(1 for n, _, _ in SCENES if results.get(n, (False, ""))[0])
    all_ok = passed == total

    rows = []
    for key, title, desc in TESTS + SCENES:
        ok, body = results.get(key, (False, "brak wyniku"))
        mark = '<span class="pass">✓</span>' if ok else '<span class="fail">✗</span>'
        rows.append(
            f'<div class="row"><div class="mark">{mark}</div>'
            f'<div><div class="name">{html.escape(title)}</div>'
            f'<div class="desc">{html.escape(desc)}</div></div>'
            f'<div class="time">{"OK" if ok else "BŁĄD"}</div></div>'
        )

    # szczegóły: tylko linie, które coś mówią
    details = []
    for key, title, _ in TESTS + SCENES:
        ok, body = results.get(key, (False, ""))
        keywords = ("jednostek", "brył", "BŁĄD", "RESULT", "== ", "PASS", "Błąd")
        interesting = [line for line in body.splitlines()
                       if any(k in line for k in keywords)]
        if not interesting:
            continue
        details.append(f"<h2>{html.escape(title)}</h2><pre>{html.escape(chr(10).join(interesting[-25:]))}</pre>")

    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    badge = ('<span class="badge ok">WSZYSTKIE PRZECHODZĄ</span>' if all_ok
             else f'<span class="badge bad">NIEPOWODZENIA: {total - passed}</span>')

    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Testy — Zimna Wojna 1975</title>
<style>{CSS}</style></head>
<body><main>
<h1>Testy — Zimna Wojna 1975</h1>
<p class="sub">{passed} z {total} kroków przeszło · uruchomione {when} · Godot 4.7.2</p>
<p>{badge}</p>
{"".join(rows)}
{''.join(details)}
<footer>Wygenerowano przez <code>python3 tools/make_test_report.py</code>.
Uruchom ponownie po zmianach w kodzie.</footer>
</main></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Raport HTML z testów.")
    parser.add_argument("--godot", default="", help="ścieżka do binarki Godota")
    args = parser.parse_args()
    godot = args.godot
    if not godot:
        candidate = ROOT / "tools" / "godot" / "bin" / "Godot_v4.7.2-stable_linux.x86_64"
        godot = str(candidate) if candidate.exists() else ""
    if not godot:
        print("Nie znaleziono binarki. Podaj --godot albo rozpakuj tools/godot/bin/*.gz")
        return 1
    print("Uruchamiam testy…")
    output = run_tests(godot)
    results = parse(output)
    OUT.write_text(build(results), encoding="utf-8")
    ok = sum(1 for n, _, _ in TESTS + SCENES if results.get(n, (False, ""))[0])
    total = len(TESTS) + len(SCENES)
    print(f"{OUT.relative_to(ROOT)} — {ok}/{total} OK, {OUT.stat().st_size // 1024} kB")
    return 0 if ok == total else 2


if __name__ == "__main__":
    sys.exit(main())
