"""Silniki pojazdów: bieg jałowy i jazda, gąsienice vs koła.

Odpowiedź użytkownika: „pełne” — czyli oprócz dwóch stanów także różnica
między gąsienicami a kołami. Silnik jest zbudowany ze składowych, które da się
płynnie miksować w grze:
  `*_idle.wav`  — postój (pętla)
  `*_move.wav`  — jazda (pętla)
  `*_track.wav` — gąsienice (pętla, tylko wozy gąsienicowe)

Gra miksuje idle→move przez zmianę głośności, bez restartu pętli, więc
przejście jest ciągłe. Wszystkie trzy mają tę samą długość (2 s), żeby
pozycja odtwarzania nie rozjeżdżała się po zmianie stanu.
"""

import numpy as np

from dsp import (SR, band, brown, env, fade, highpass, layer, lowpass,
                 loopify, normalize, save_wav, sweep, tt, white)

LOOP_S = 2.0


def _engine_base(rng, *, base_hz, rough, breadth, hum=0.0):
    """Silnik jako suma harmonicznych + szum: diesel, nie syntezator."""
    n = int(SR * LOOP_S)
    t = np.arange(n) / SR
    # kilka harmonicznych o nierównych amplitudach — charakter diesel/benzyna
    parts = [0.0] * n
    for k, amp in ((1, 1.0), (2, 0.55 + hum * 0.2), (3, 0.32), (4, 0.18),
                   (5, 0.11), (6, 0.07), (8, 0.045)):
        parts = parts + np.sin(2 * np.pi * base_hz * k * t + rng.uniform(0, 6.28)) * amp
    ton = parts / 2.2
    # „chropowatość” — modulacja amplitudy w rytmie obrotów
    wobble = 1.0 + rough * np.sin(2 * np.pi * base_hz * 0.5 * t)
    rumble = brown(n, rng) * breadth
    return ton * wobble * 0.55 + rumble


def idle_tracked(rng):
    x = _engine_base(rng, base_hz=52, rough=0.22, breadth=0.55, hum=1.0)
    x = lowpass(x, 1400) * 0.8
    return loopify(fade(x, 0.01, 0.01), 0.15)


def move_tracked(rng):
    x = _engine_base(rng, base_hz=78, rough=0.30, breadth=0.70, hum=1.0)
    x = lowpass(x, 2200) * 0.9
    return loopify(fade(x, 0.01, 0.01), 0.15)


def track_clatter(rng):
    """Gąsienice: rytm ogniw — metaliczne stuki co ~0,16 s."""
    n = int(SR * LOOP_S)
    out = np.zeros(n)
    period = 0.16
    at = 0.0
    i = 0
    while at < LOOP_S:
        m = int(SR * 0.09)
        seg = band(white(m, rng), 300, 3600) * env(m, 0.001, 0.02) * (0.5 if i % 2 == 0 else 0.35)
        seg += sweep(m, 90, 60) * env(m, 0.001, 0.03) * 0.3
        start = int(SR * at)
        take = min(m, n - start)
        out[start:start + take] += seg[:take]
        at += period
        i += 1
    out = band(out, 90, 4200)
    return loopify(fade(out, 0.005, 0.01), 0.12)


def idle_wheeled(rng):
    x = _engine_base(rng, base_hz=64, rough=0.16, breadth=0.42, hum=0.6)
    x = lowpass(x, 1800) * 0.8
    return loopify(fade(x, 0.01, 0.01), 0.15)


def move_wheeled(rng):
    x = _engine_base(rng, base_hz=96, rough=0.22, breadth=0.52, hum=0.6)
    x = lowpass(x, 2600) * 0.9
    # opony: szum pasma średniego, żeby kołowy nie brzmiał jak gąsienicowy
    tire = band(white(n := int(SR * LOOP_S), rng), 500, 2800) * 0.18
    x[: len(tire)] += tire
    return loopify(fade(x, 0.01, 0.01), 0.15)


def gear_shift(rng):
    """Zmiana biegu: krótki spadek obrotów i stuk."""
    n = int(SR * 0.45)
    down = sweep(n, 120, 70) * env(n, 0.01, 0.12) * 0.5
    clunk = band(white(n, rng), 200, 2600) * env(n, 0.001, 0.03) * 0.7
    return fade(down + clunk, 0.002, 0.05)


def brake(rng):
    """Hamowanie: syk i pisk okładzin."""
    n = int(SR * 0.6)
    hiss = band(white(n, rng), 1200, 7000) * env(n, 0.02, 0.18) * 0.35
    squeal = band(white(n, rng), 2400, 4200) * np.sin(np.pi * np.arange(n) / n) * 0.22
    return fade(hiss + squeal, 0.01, 0.06)


def build():
    rng = np.random.default_rng(1975)
    made = []
    jobs = {
        "idle_tracked": idle_tracked, "move_tracked": move_tracked,
        "track_clatter": track_clatter,
        "idle_wheeled": idle_wheeled, "move_wheeled": move_wheeled,
        "gear_shift": gear_shift, "brake": brake,
    }
    for key, fn in jobs.items():
        made.append(save_wav(f"engines/{key}.wav", fn(rng), peak_db=-3.0))
    return made


if __name__ == "__main__":
    files = build()
    print(f"silniki: {len(files)} plików, {sum(p.stat().st_size for p in files) / 1024:.0f} kB")
    for p in files:
        print(f"  {p.name:22s} {p.stat().st_size // 1024:4d} kB")
