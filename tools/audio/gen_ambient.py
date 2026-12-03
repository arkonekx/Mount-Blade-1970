"""Otoczenie bitwy i interfejs.

Odpowiedzi użytkownika:
  - otoczenie: teren + pogoda/pora dnia (las, miasto, pole, deszcz, noc)
  - kampania: muzyka + interfejs + marsz

Wszystkie pętle mają 8 s i przechodzą przez `loopify`, więc nie klikają przy
zawijaniu. Warstwy (wiatr + deszcz) miksuje już gra — dzięki temu deszcz można
włączyć tylko wtedy, gdy faktycznie pada, a nie trzymać w jednym pliku.
"""

import numpy as np

from dsp import (SR, band, brown, env, fade, highpass, layer, loopify,
                 lowpass, pink, save_wav, sweep, tt, white)

LOOP = 8.0


def wind(rng, strength=1.0):
    """Wiatr: różowy szum z wolno falującą obwiednią."""
    n = int(SR * LOOP)
    t = np.arange(n) / SR
    x = pink(n, rng)
    x = lowpass(x, 1800) * strength
    # podmuchy: dwie wolne sinusoidy o niewspółmiernych okresach
    gust = 0.55 + 0.3 * np.sin(2 * np.pi * t / 5.3) + 0.15 * np.sin(2 * np.pi * t / 2.1)
    return loopify(fade(x * gust * 0.7, 0.05, 0.05), 0.6)


def forest(rng):
    """Las: wiatr + pojedyncze ptaki (krótkie, wysoko, nieregularnie)."""
    n = int(SR * LOOP)
    base = wind(rng, 0.55)
    out = np.zeros(n)
    out[: len(base)] += base[:n]
    for at in (1.2, 2.9, 3.4, 5.1, 6.6):
        m = int(SR * 0.16)
        chirp = np.sin(2 * np.pi * np.cumsum(np.linspace(2400, 3800, m)) / SR)
        chirp *= env(m, 0.004, 0.03) * 0.12
        start = int(SR * at + SR * rng.uniform(-0.1, 0.1))
        start = max(0, min(n - m, start))
        out[start:start + m] += chirp
    return loopify(out, 0.6)


def field(rng):
    """Otwarte pole: sam wiatr, szerszy i mocniejszy."""
    return wind(rng, 1.0)


def urban(rng):
    """Miasto: dudnienie, dalekie echo, pojedyncze piski opon."""
    n = int(SR * LOOP)
    out = lowpass(brown(n, rng), 220) * 0.55
    out += band(white(n, rng), 200, 900) * 0.05
    for at in (2.2, 5.8):
        m = int(SR * 0.9)
        seg = band(white(m, rng), 900, 3200) * env(m, 0.15, 0.25) * 0.06
        start = int(SR * at)
        out[start:start + m] += seg
    return loopify(fade(out, 0.1, 0.1), 0.6)


def rain(rng):
    """Deszcz: gęsty szum wysokiego pasma z kroplami."""
    n = int(SR * LOOP)
    x = highpass(white(n, rng), 1400) * 0.35
    drops = np.zeros(n)
    for _ in range(220):
        m = int(SR * 0.02)
        seg = highpass(white(m, rng), 2500) * env(m, 0.0005, 0.004) * rng.uniform(0.05, 0.18)
        start = rng.integers(0, n - m)
        drops[start:start + m] += seg
    return loopify(fade(x + drops, 0.3, 0.3), 0.6)


def night(rng):
    """Noc: ciszej, cykady i pojedyncze odgłosy."""
    n = int(SR * LOOP)
    out = wind(rng, 0.35)
    out = np.concatenate([out, np.zeros(n - len(out))])[:n]
    for at in (0.8, 1.6, 3.0, 4.4, 5.2, 6.9):
        m = int(SR * 0.12)
        seg = band(white(m, rng), 3400, 4600) * env(m, 0.01, 0.03) * 0.07
        start = int(SR * at)
        out[start:start + m] += seg
    return loopify(out, 0.6)


# --- interfejs i kampania ---

def ui_click(rng):
    n = int(SR * 0.09)
    x = band(white(n, rng), 1200, 6000) * env(n, 0.0005, 0.012) * 0.6
    x += sweep(n, 900, 700) * env(n, 0.0005, 0.01) * 0.2
    return fade(x, 0.001, 0.015)


def ui_select(rng):
    n = int(SR * 0.16)
    x = sweep(n, 520, 780) * env(n, 0.003, 0.05) * 0.35
    return fade(x, 0.002, 0.03)


def ui_error(rng):
    n = int(SR * 0.28)
    x = sweep(n, 260, 180) * env(n, 0.005, 0.10) * 0.6
    x += band(white(n, rng), 300, 1400) * env(n, 0.002, 0.03) * 0.25
    return fade(x, 0.003, 0.04)


def march(rng):
    """Marsz na mapie: rytm kroków kompanii + szelest oporządzenia."""
    n = int(SR * 1.6)
    out = np.zeros(n)
    for i in range(8):
        at = i * 0.20
        m = int(SR * 0.10)
        seg = band(white(m, rng), 150, 1600) * env(m, 0.001, 0.02) * (0.5 if i % 2 == 0 else 0.38)
        seg += sweep(m, 105, 75) * env(m, 0.001, 0.02) * 0.25
        start = int(SR * at)
        take = min(m, n - start)
        if take > 0:
            out[start:start + take] += seg[:take]
    return fade(out, 0.01, 0.08)


def battle_start(rng):
    """Wejście w bitwę: narastający szum i pojedynczy werbel."""
    n = int(SR * 1.8)
    t = np.arange(n) / SR
    # narastanie od razu słyszalne — inaczej plik zaczyna się ciszą
    riser = lowpass(white(n, rng), 1200) * (0.18 + 0.82 * (t / t[-1]) ** 1.6) * 0.35
    hits = np.zeros(n)
    for at in (0.9, 1.15, 1.35):
        m = int(SR * 0.25)
        seg = band(white(m, rng), 120, 2200) * env(m, 0.001, 0.05) * 0.7
        seg += sweep(m, 90, 55) * env(m, 0.001, 0.06) * 0.5
        start = int(SR * at)
        take = min(m, n - start)
        hits[start:start + take] += seg[:take]
    return fade(riser + hits, 0.02, 0.15)


def victory(rng):
    """Zwycięstwo: krótka fanfara (trąbki z pięciu tonów)."""
    n = int(SR * 2.4)
    out = np.zeros(n)
    notes = ((392, 0.00, 0.32), (523, 0.34, 0.32), (659, 0.68, 0.34),
             (784, 1.04, 0.55), (659, 1.62, 0.55))
    for hz, at, dur in notes:
        m = int(SR * dur)
        t = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * hz * t) * 0.5
                + np.sin(4 * np.pi * hz * t) * 0.18
                + np.sin(6 * np.pi * hz * t) * 0.08)
        tone *= env(m, 0.03, 0.18)
        start = int(SR * at)
        take = min(m, n - start)
        out[start:start + take] += tone[:take]
    return fade(out, 0.02, 0.2)


def defeat(rng):
    """Porażka: opadające, ciemne tony."""
    n = int(SR * 2.6)
    out = np.zeros(n)
    notes = ((330, 0.00, 0.6), (262, 0.55, 0.7), (196, 1.15, 1.1))
    for hz, at, dur in notes:
        m = int(SR * dur)
        t = np.arange(m) / SR
        tone = np.sin(2 * np.pi * hz * t) * 0.45 + np.sin(4 * np.pi * hz * t) * 0.12
        tone *= env(m, 0.05, 0.35)
        start = int(SR * at)
        take = min(m, n - start)
        out[start:start + take] += tone[:take]
    return fade(out, 0.03, 0.25)


def build():
    rng = np.random.default_rng(1975)
    made = []
    amb = {
        "forest": forest, "field": field, "urban": urban,
        "rain": rain, "night": night,
    }
    for key, fn in amb.items():
        made.append(save_wav(f"ambient/{key}.wav", fn(rng), peak_db=-6.0))
    ui = {
        "click": ui_click, "select": ui_select, "error": ui_error,
        "march": march, "battle_start": battle_start,
        "victory": victory, "defeat": defeat,
    }
    for key, fn in ui.items():
        made.append(save_wav(f"ui/{key}.wav", fn(rng), peak_db=-2.0))
    return made


if __name__ == "__main__":
    files = build()
    print(f"otoczenie i UI: {len(files)} plików, {sum(p.stat().st_size for p in files) / 1024:.0f} kB")
    for p in files:
        print(f"  {p.parent.name}/{p.name:18s} {p.stat().st_size // 1024:4d} kB")
