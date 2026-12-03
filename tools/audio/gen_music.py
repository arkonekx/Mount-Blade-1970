"""Muzyka kampanii: wojskowy marsz w dwóch warstwach.

Odpowiedzi użytkownika: muzyka tylko na mapie kampanii, nastrój „wojskowy
marsz, bębny”, reakcja na sytuację (wybrano wariant z reakcją na zdrowie —
w kampanii zdrowia nie ma, więc warstwa napięcia wchodzi, gdy na mapie jest
blisko wróg albo kończy się czas; w bitwie muzyki nie ma, zostaje czysty huk).

Dwie warstwy, ta sama długość i ten sam podział taktów, więc gra może
przełączać je bez rozjazdu:
  `march_base.ogg`    — werbel, bas bębna, niska miedź (zawsze gra)
  `march_tension.ogg` — dodatkowa perkusja i wyższa miedź (dochodzi przy zagrożeniu)

Tonacja: d-moll, 96 BPM, takt 4/4 — tempo marszu piechoty (~120 kroków/min).
"""

import numpy as np

from dsp import SR, env, fade, highpass, layer, loopify, lowpass, save_wav, sweep, white

BPM = 96.0
BEAT = 60.0 / BPM
BARS = 12
BEATS = BARS * 4
LENGTH = BEATS * BEAT


def _note(hz, dur, rng=None, kind="brass"):
    """Pojedynczy ton instrumentu dętego (kilka harmonicznych + atak szumem)."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    if kind == "brass":
        tone = (np.sin(2 * np.pi * hz * t) * 0.55
                + np.sin(4 * np.pi * hz * t) * 0.22
                + np.sin(6 * np.pi * hz * t) * 0.10
                + np.sin(8 * np.pi * hz * t) * 0.05)
        e = env(n, 0.04, 0.30)
    elif kind == "horn":
        tone = np.sin(2 * np.pi * hz * t) * 0.6 + np.sin(4 * np.pi * hz * t) * 0.15
        e = env(n, 0.10, 0.55)
    else:  # niska miedź / tuba
        tone = np.sin(2 * np.pi * hz * t) * 0.7 + np.sin(2 * np.pi * hz * 2 * t) * 0.18
        e = env(n, 0.03, 0.40)
    if rng is not None:
        tone += lowpass(white(n, rng), 2200) * env(n, 0.002, 0.03) * 0.05
    return tone * e


def _snare(rng, amp=0.8):
    n = int(SR * 0.22)
    x = highpass(white(n, rng), 900) * env(n, 0.001, 0.055) * amp
    x += sweep(n, 220, 160) * env(n, 0.001, 0.05) * amp * 0.35
    return x


def _bass_drum(rng, amp=0.9):
    n = int(SR * 0.35)
    x = sweep(n, 85, 42) * env(n, 0.002, 0.10) * amp
    x += lowpass(white(n, rng), 400) * env(n, 0.001, 0.02) * amp * 0.25
    return x


def _place(buf, seg, at):
    start = int(SR * at)
    take = min(len(seg), len(buf) - start)
    if take > 0:
        buf[start:start + take] += seg[:take]


def build_layers():
    rng = np.random.default_rng(1975)
    n = int(SR * LENGTH)
    base = np.zeros(n)
    tension = np.zeros(n)

    # --- marsz: werbel w ósemkach, bas bębna na 1 i 3 ---
    for beat in range(BEATS):
        at = beat * BEAT
        strong = beat % 4 == 0
        medium = beat % 4 == 2
        _place(base, _bass_drum(rng, 0.95 if strong else 0.45), at)
        if not (strong and beat % 8 == 0):
            _place(base, _snare(rng, 0.55 if medium else 0.30), at)
        # ósemki werbla — „ruf”
        _place(base, _snare(rng, 0.18), at + BEAT * 0.5)

    # --- linia basu (d-moll): D D F G | D A C D ---
    bass_hz = [73.42, 73.42, 87.31, 98.00, 73.42, 55.00, 65.41, 73.42]
    for i, hz in enumerate(bass_hz * (BARS // len(bass_hz) + 1)):
        if i >= BARS:
            break
        _place(base, _note(hz, BEAT * 3.4, kind="tuba") * 0.5, i * 4 * BEAT)
        _place(base, _note(hz, BEAT * 1.5, kind="tuba") * 0.30, i * 4 * BEAT + 2.5 * BEAT)

    # --- motyw miedzi: prosta, marszowa fraza powtarzana co 4 takty ---
    melody = [
        (146.83, 0.0, 1.0), (174.61, 1.0, 0.5), (196.00, 1.5, 0.5),
        (220.00, 2.0, 1.0), (196.00, 3.0, 1.0),
        (174.61, 4.0, 1.0), (146.83, 5.0, 1.0), (130.81, 6.0, 2.0),
    ]
    for bar in range(0, BARS, 4):
        for hz, off, dur in melody:
            at = (bar * 4 + off) * BEAT
            if at >= LENGTH:
                break
            _place(base, _note(hz, dur * BEAT * 0.95, rng, "brass") * 0.22, at)

    # --- warstwa napięcia: dodatkowa perkusja + wyższa miedź dysonansowa ---
    for beat in range(BEATS):
        if beat % 2 == 1:
            _place(tension, _snare(rng, 0.22), beat * BEAT + BEAT * 0.25)
    for bar in range(0, BARS, 2):
        at = bar * 4 * BEAT
        _place(tension, _note(146.83 * 2, BEAT * 2.0, rng, "horn") * 0.13, at)
        _place(tension, _note(155.56 * 2, BEAT * 2.0, rng, "horn") * 0.10, at + BEAT * 2)
    # narastający szum — napięcie w tle
    t = np.arange(n) / SR
    tension += lowpass(white(n, rng), 1400) * (0.5 + 0.5 * np.sin(2 * np.pi * t / LENGTH)) * 0.05

    base = loopify(fade(base, 0.05, 0.05), 0.4)
    tension = loopify(fade(tension, 0.05, 0.05), 0.4)
    # wspólna normalizacja, żeby miks warstw był przewidywalny
    scale = 1.0 / max(np.max(np.abs(base)), np.max(np.abs(tension)) * 1.6 + 1e-9)
    return base * scale, tension * scale


def build():
    """Muzyka w WAV, nie OGG: bez zaimportowanych zasobów Godot nie potrafi
    wczytać Vorbisa w locie, a WAV czytamy własnym parserem. 22 kHz mono
    16 bit to ~44 kB na sekundę — 29 s marszu waży 1,3 MB, akceptowalne."""
    base, tension = build_layers()
    return [
        save_wav("music/march_base.wav", base, peak_db=-3.0),
        save_wav("music/march_tension.wav", tension, peak_db=-6.0),
    ]


if __name__ == "__main__":
    files = build()
    print(f"muzyka: {len(files)} plików, {sum(p.stat().st_size for p in files) / 1024:.0f} kB")
    for p in files:
        print(f"  {p.name:22s} {p.stat().st_size // 1024:4d} kB")
