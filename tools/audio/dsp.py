"""Warsztat dźwiękowy projektu: 22 050 Hz, mono, 16 bit WAV.

Wszystkie generatory w `tools/audio/` korzystają z tych funkcji, żeby dźwięki
trzymały wspólny charakter: ten sam szum, ten sam pogłos, ta sama normalizacja.
Bez tego każdy generator brzmi jak z innej gry.
"""

import pathlib

import numpy as np
import soundfile as sf
from scipy import signal

SR = 22050
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "audio"


def tt(duration):
    """Oś czasu w sekundach."""
    return np.arange(int(SR * duration)) / SR


def silence(duration):
    return np.zeros(int(SR * duration))


def white(n, rng):
    return rng.uniform(-1.0, 1.0, n)


def brown(n, rng):
    """Szum brunatny — niski, „ziemisty”, dobry na wybuchy i silniki."""
    steps = rng.normal(0.0, 1.0, n)
    out = np.cumsum(steps)
    out -= np.linspace(out[0], out[-1], n)  # bez dryfu
    return out / (np.max(np.abs(out)) + 1e-9)


def pink(n, rng):
    """Szum różowy — naturalniejszy na wiatr i deszcz."""
    white_n = rng.normal(0.0, 1.0, n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1.0, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, white_n)


def band(x, lo, hi, order=2):
    """Przepuszcza pasmo lo..hi Hz."""
    nyq = SR * 0.5
    lo_n = max(20.0, lo) / nyq
    hi_n = min(nyq * 0.98, hi) / nyq
    b, a = signal.butter(order, [lo_n, hi_n], btype="band")
    return signal.lfilter(b, a, x)


def lowpass(x, hi, order=2):
    b, a = signal.butter(order, min(0.98, hi / (SR * 0.5)), btype="low")
    return signal.lfilter(b, a, x)


def highpass(x, lo, order=2):
    b, a = signal.butter(order, max(20.0, lo) / (SR * 0.5), btype="high")
    return signal.lfilter(b, a, x)


def env(n, attack=0.002, decay=0.25, hold=0.0):
    """Obwiednia: szybki atak, plateau, wykładnicze wybrzmienie."""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    d = np.exp(-np.maximum(0.0, t - attack - hold) / max(decay, 1e-4))
    return a * d


def fade(x, in_s=0.004, out_s=0.02):
    """Miękkie wejście i wyjście — bez kliknięć na brzegach pliku."""
    n_in = min(len(x), int(SR * in_s))
    n_out = min(len(x), int(SR * out_s))
    if n_in > 0:
        x[:n_in] *= np.linspace(0.0, 1.0, n_in)
    if n_out > 0:
        x[-n_out:] *= np.linspace(1.0, 0.0, n_out)
    return x


def saturate(x, drive=2.0):
    """Miękkie przesterowanie — daje „mięso” strzałom, nie tnąc góry."""
    return np.tanh(x * drive) / np.tanh(drive)


def sweep(n, f0, f1, rng=None, power=1.0):
    """Sinus z opadającym (lub rosnącym) tonem — „tąpnięcie” po strzale."""
    t = np.arange(n) / SR
    span = t[-1] if len(t) > 1 else 1.0
    freq = f0 * (f1 / f0) ** ((t / span) ** power)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase)


def reverb(x, decay=0.35, mix=0.28, rng=None, spread=0.35, predelay=0.012):
    """Pogłos splotowy z syntetycznym impulsem: klik + ogon z szumu.

    Daje wrażenie przestrzeni (las, miasto), a przy `predelay` także wyraźne
    echo od zabudowy — bez tego strzały brzmią jak w studiu, nie na polu.
    """
    rng = rng or np.random.default_rng(7)
    n_ir = int(SR * decay)
    t = np.arange(n_ir) / SR
    ir = rng.normal(0.0, 1.0, n_ir) * np.exp(-t / (decay * 0.32))
    ir = lowpass(ir, 4200)
    ir[: int(SR * 0.001)] *= 0.25
    ir /= np.max(np.abs(ir)) + 1e-9

    wet = signal.fftconvolve(x, ir)[: len(x)]
    wet /= np.max(np.abs(wet)) + 1e-9
    pre = int(SR * predelay)
    if pre > 0:
        wet = np.concatenate([np.zeros(pre), wet[:-pre]])
    return x * (1.0 - mix) + wet * mix * (1.0 + spread)


def distance_gain(x, near=0.35):
    """Tłumi górę i poziom tak, jak dźwięk z oddali. Używane do warstwy „ogonu”."""
    y = lowpass(x, 2600)
    return y * near


def normalize(x, peak_db=-1.5):
    peak = np.max(np.abs(x)) + 1e-9
    target = 10.0 ** (peak_db / 20.0)
    return x * (target / peak)


def save_wav(rel_path, x, peak_db=-1.5):
    x = normalize(np.asarray(x, dtype=np.float64), peak_db)
    path = OUT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, x.astype(np.float32), SR, format="WAV", subtype="PCM_16")
    return path


def save_ogg(rel_path, x, quality=-1.0, peak_db=-3.0):
    """Muzyka w OGG Vorbis — Godot czyta ten format natywnie."""
    x = normalize(np.asarray(x, dtype=np.float64), peak_db)
    path = OUT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, x.astype(np.float32), SR, format="OGG", subtype="VORBIS")
    return path


def loopify(x, crossfade=0.25):
    """Zamienia ogon pliku na początek, żeby pętla nie klikała."""
    n = int(SR * crossfade)
    if len(x) <= 2 * n:
        return x
    head = x[:n].copy()
    tail = x[-n:].copy()
    ramp = np.linspace(0.0, 1.0, n)
    x = x[:-n]
    x[:n] = head * ramp + tail * (1.0 - ramp)
    return x


def layer(*parts):
    """Składa warstwy o różnej długości, dopełniając ciszą."""
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def pan_mono(x):
    return np.asarray(x, dtype=np.float64)
