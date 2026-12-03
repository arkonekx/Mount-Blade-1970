"""Broń: karabin, km, wyrzutnia ppanc, armata — osobno USA i ZSRR.

Odpowiedzi użytkownika: warstwowo (huk + ogon + łuski), strony mają brzmieć
inaczej, 22 kHz mono, pliki na stałe w repo.

Charakter stron:
  USA  — ostrzejszy atak, jaśniejsza góra, bardziej „pstryknięcia” mechaniki
  ZSRR — niżej, głębiej, huk z dłuższym ogonem, mniej metaliczny klik

Nazwy plików odpowiadają identyfikatorom broni w `battle_sim.gd`, żeby loader
mógł składać ścieżkę bez tabeli tłumaczeń: `<weapon>_us_shot.wav`.
"""

import numpy as np

from dsp import (SR, band, brown, distance_gain, env, fade, highpass, layer,
                 lowpass, normalize, reverb, saturate, save_wav, sweep, tt,
                 white)

HALL = 1.0   # pogłos terenu: 1.0 = na wolnym polu


def _shot(dur, rng, *, body_hz, body_decay, noise_lo, noise_hi,
          click=0.5, tail=0.25, drive=2.0, bright=1.0):
    """Rdzeń strzału: tąpnięcie + szum prochu + metaliczny klik + ogon."""
    t = tt(dur)
    n = len(t)
    # 1. tąpnięcie — bardzo szybki, opadający ton
    thump = sweep(n, body_hz, body_hz * 0.45) * env(n, 0.001, body_decay)
    # 2. szum prochu — szerokie pasmo, krótkie
    blast = band(white(n, rng), noise_lo, noise_hi) * env(n, 0.0008, 0.055)
    # 3. klik mechaniki — suchy, wysoki, tuż po strzale
    mech = highpass(white(n, rng), 2800) * env(n, 0.0002, 0.012) * click
    # 4. ogon — odbicie od terenu, cichnie i ciemnieje
    core = thump * 1.0 + blast * (0.9 * bright) + mech
    echo = distance_gain(core, 0.30) * env(n, 0.004, tail * 1.6)
    echo = np.concatenate([np.zeros(int(SR * 0.045)), echo])[:n]
    return saturate(core + echo, drive)


def rifle_us(rng):
    x = _shot(0.55, rng, body_hz=150, body_decay=0.075, noise_lo=350,
              noise_hi=7200, click=0.75, tail=0.16, drive=2.6, bright=1.15)
    return fade(reverb(x, decay=0.55, mix=0.22 * HALL, rng=rng), 0.001, 0.05)


def rifle_su(rng):
    x = _shot(0.62, rng, body_hz=118, body_decay=0.095, noise_lo=220,
              noise_hi=5200, click=0.35, tail=0.26, drive=3.0, bright=0.85)
    return fade(reverb(x, decay=0.75, mix=0.30 * HALL, rng=rng), 0.001, 0.06)


def hmg_us(rng):
    """Seria z KM: trzy strzały, coraz ciemniejsze (lufa się nagrzewa)."""
    n = int(SR * 1.05)
    out = np.zeros(n)
    for i, at in enumerate((0.0, 0.115, 0.245)):
        burst = _shot(0.42, rng, body_hz=132 - i * 6, body_decay=0.06,
                      noise_lo=300, noise_hi=6400, click=0.55, tail=0.14,
                      drive=2.8, bright=1.05 - i * 0.05)
        start = int(SR * at)
        out[start:start + len(burst)] += burst * (1.0 - i * 0.08)
    return fade(reverb(out, decay=0.6, mix=0.24 * HALL, rng=rng), 0.001, 0.06)


def hmg_su(rng):
    n = int(SR * 1.15)
    out = np.zeros(n)
    for i, at in enumerate((0.0, 0.100, 0.205, 0.315)):
        burst = _shot(0.46, rng, body_hz=104 - i * 4, body_decay=0.075,
                      noise_lo=200, noise_hi=4800, click=0.30, tail=0.22,
                      drive=3.2, bright=0.9 - i * 0.04)
        start = int(SR * at)
        out[start:start + len(burst)] += burst * (1.0 - i * 0.07)
    return fade(reverb(out, decay=0.8, mix=0.30 * HALL, rng=rng), 0.001, 0.07)


def at_us(rng):
    """Wyrzutnia ppanc: syk zapłonu, potem tępy huk i długi ogon."""
    n = int(SR * 1.6)
    t = tt(1.6)
    ign = band(white(n, rng), 900, 6500) * env(n, 0.02, 0.12) * 0.55
    boom = _shot(1.2, rng, body_hz=78, body_decay=0.20, noise_lo=120,
                 noise_hi=3800, click=0.15, tail=0.55, drive=3.4, bright=0.7)
    x = layer(ign, boom)
    return fade(reverb(x, decay=1.2, mix=0.34 * HALL, rng=rng), 0.002, 0.10)


def at_su(rng):
    n = int(SR * 1.75)
    t = tt(1.75)
    ign = band(white(n, rng), 700, 5200) * env(n, 0.03, 0.16) * 0.60
    boom = _shot(1.35, rng, body_hz=66, body_decay=0.24, noise_lo=100,
                 noise_hi=3200, click=0.10, tail=0.65, drive=3.6, bright=0.62)
    x = layer(ign, boom)
    return fade(reverb(x, decay=1.45, mix=0.40 * HALL, rng=rng), 0.002, 0.12)


def gun_us(rng):
    """Armata 105 mm: krótki, brutalny trzask z metalicznym pogłosem."""
    n = int(SR * 1.9)
    boom = _shot(1.7, rng, body_hz=58, body_decay=0.30, noise_lo=90,
                 noise_hi=4200, click=0.25, tail=0.75, drive=3.8, bright=0.85)
    crack = band(white(n, rng), 1800, 9000) * env(n, 0.0004, 0.02) * 0.8
    x = layer(boom, crack)
    return fade(reverb(x, decay=1.6, mix=0.36 * HALL, rng=rng), 0.002, 0.14)


def gun_su(rng):
    """D-10T 100 mm: niższy, bardziej „dudniący”, dłuższy ogon."""
    n = int(SR * 2.1)
    boom = _shot(1.9, rng, body_hz=48, body_decay=0.36, noise_lo=70,
                 noise_hi=3400, click=0.18, tail=0.85, drive=4.0, bright=0.72)
    crack = band(white(n, rng), 1400, 7400) * env(n, 0.0004, 0.018) * 0.6
    x = layer(boom, crack)
    return fade(reverb(x, decay=1.9, mix=0.42 * HALL, rng=rng), 0.002, 0.16)


def dry_fire(rng):
    """Pusty magazynek: suchy klik iglicy."""
    n = int(SR * 0.18)
    x = highpass(white(n, rng), 2200) * env(n, 0.0003, 0.018) * 0.7
    x += sweep(n, 520, 380) * env(n, 0.0005, 0.012) * 0.25
    return fade(saturate(x, 1.6), 0.001, 0.02)


def reload_rifle(rng):
    """Przeładowanie: magazynek wypada, nowy wchodzi, zamek domyka."""
    n = int(SR * 0.95)
    out = np.zeros(n)

    def click(at, lo, hi, amp, dec):
        m = int(SR * (at + 0.12))
        seg = highpass(white(m, rng), lo) * env(m, 0.0004, dec) * amp
        seg = band(seg, lo, hi)
        out[: len(seg)] += seg[: len(out)]

    click(0.02, 900, 5200, 0.5, 0.03)    # wypięcie
    click(0.44, 500, 3800, 0.55, 0.045)  # wsunięcie magazynka
    click(0.72, 1400, 7000, 0.45, 0.025)  # zamek
    return fade(out, 0.002, 0.05)


def reload_heavy(rng):
    """Przeładowanie armaty: ciężki metal, dłuższe przerwy."""
    n = int(SR * 1.4)
    out = np.zeros(n)

    def thud(at, lo, hi, amp, dec):
        m = int(SR * (at + 0.3))
        seg = band(white(m, rng), lo, hi) * env(m, 0.001, dec) * amp
        out[: len(seg)] += seg[: len(out)]

    thud(0.03, 250, 2600, 0.55, 0.05)
    thud(0.55, 180, 1800, 0.65, 0.08)
    thud(1.00, 900, 6000, 0.35, 0.03)
    return fade(out, 0.003, 0.06)


def hit_flesh(rng):
    """Trafienie piechoty: tępy cios, bez dzwonienia."""
    n = int(SR * 0.35)
    x = band(white(n, rng), 180, 2200) * env(n, 0.001, 0.05) * 0.8
    x += sweep(n, 160, 90) * env(n, 0.001, 0.06) * 0.5
    return fade(saturate(x, 1.6), 0.001, 0.03)


def hit_metal(rng):
    """Trafienie pancerza: ping z rezonansem blachy."""
    n = int(SR * 0.55)
    t = np.arange(n) / SR
    x = band(white(n, rng), 1200, 7000) * env(n, 0.0004, 0.06) * 0.8
    ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in
               ((1870, 0.10), (2910, 0.07), (4380, 0.05))) * 0.22
    return fade(saturate(x + ring, 1.5), 0.001, 0.04)


def explosion(rng, big=True):
    """Zniszczenie pojazdu: huk, trzask blachy, ogon dymu."""
    dur = 2.6 if big else 1.7
    n = int(SR * dur)
    x = sweep(n, 70 if big else 90, 30) * env(n, 0.002, 0.28 if big else 0.18)
    x += brown(n, rng) * env(n, 0.004, 0.42 if big else 0.26) * 2.2
    x += band(white(n, rng), 120, 9000) * env(n, 0.001, 0.10) * 0.9
    # trzask blachy tuż po wybuchu
    for at, amp in ((0.10, 0.35), (0.22, 0.25), (0.37, 0.18)):
        m = int(SR * 0.25)
        seg = band(white(m, rng), 800, 6000) * env(m, 0.0005, 0.04) * amp
        start = int(SR * at)
        take = min(m, n - start)
        x[start:start + take] += seg[:take]
    x = saturate(x, 2.2)
    return fade(reverb(x, decay=1.6, mix=0.34, rng=rng), 0.003, 0.2)


def steps(rng, surface="ground"):
    """Kroki gracza: cztery uderzenia buta, zależne od podłoża."""
    n = int(SR * 1.1)
    out = np.zeros(n)
    for i in range(4):
        at = i * 0.26 + rng.uniform(-0.02, 0.02)
        lo, hi = (120, 1400) if surface == "ground" else (400, 5200)
        m = int(SR * 0.12)
        seg = band(white(m, rng), lo, hi) * env(m, 0.001, 0.022) * 0.7
        seg += sweep(m, 110, 70) * env(m, 0.001, 0.02) * 0.35
        start = max(0, int(SR * at))
        take = min(m, n - start)
        if take > 0:
            out[start:start + take] += seg[:take]
    return fade(out, 0.003, 0.05)


def build():
    """Generuje komplet 4 broni × 2 strony + efektów broni."""
    rng = np.random.default_rng(1975)
    made = []
    # strony: broń USA i ZSRR
    jobs = {
        "rifle_us": rifle_us, "rifle_su": rifle_su,
        "hmg_us": hmg_us, "hmg_su": hmg_su,
        "at_us": at_us, "at_su": at_su,
        "gun_us": gun_us, "gun_su": gun_su,
    }
    for key, fn in jobs.items():
        made.append(save_wav(f"weapons/{key}.wav", fn(rng), peak_db=-1.0))
    extras = {
        "dry_fire": dry_fire,
        "hit_flesh": hit_flesh,
        "hit_metal": hit_metal,
        "explosion_big": lambda r: explosion(r, True),
        "explosion_small": lambda r: explosion(r, False),
        "steps_ground": lambda r: steps(r, "ground"),
        "steps_urban": lambda r: steps(r, "urban"),
    }
    for key, fn in extras.items():
        made.append(save_wav(f"weapons/{key}.wav", fn(rng), peak_db=-1.0))
    for key in ("reload_rifle", "reload_heavy"):
        made.append(save_wav(f"weapons/{key}.wav", globals()[key](rng), peak_db=-1.0))
    return made


if __name__ == "__main__":
    files = build()
    total = sum(p.stat().st_size for p in files)
    print(f"broń: {len(files)} plików, {total / 1024:.0f} kB")
    for p in files:
        print(f"  {p.relative_to(p.parents[2])}  {p.stat().st_size // 1024:4d} kB")
