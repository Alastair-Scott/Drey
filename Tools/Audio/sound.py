"""Small offline audio workbench. Times in seconds, channels last."""
import sys
from functools import lru_cache
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Saved/Audio'
ASSETS = ROOT / 'Assets/Audio'
sys.path.insert(0, str(OUT / 'lib'))

import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
TAU = 2 * np.pi
rng = np.random.default_rng(901)
bank = {}


def frames(d):
    return round(d * SR)


def time(d):
    return np.arange(frames(d)) / SR


def buf(d, stereo=False):
    return np.zeros((frames(d), 2) if stereo else frames(d))


def peak(x):
    return x / np.max(np.abs(x))


def rms(x):
    return np.sqrt(np.mean(x ** 2))


def level(x, db):
    return x * (10 ** (db / 20) / rms(x))


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(3, [lo, hi], 'band', fs=SR, output='sos'), x, axis=0)


def noise(d, lo, hi):
    return level(band(rng.normal(size=frames(d)), lo, hi), 0)


def smooth(d, spacing):
    t = time(d)
    points = np.arange(0, d + spacing, spacing)
    return np.interp(t, points, rng.uniform(-1, 1, len(points)))


def fade(x, start=.003, end=.012):
    x = x.copy()
    for part, length in [(x, start), (x[::-1], end)]:
        n = min(len(x), frames(length))
        part[:n].T[:] *= np.sin(np.linspace(0, TAU/4, n)) ** 2
    return x


def loop(x, overlap):
    # Keep the last sample of the overlap immediately before the new start.
    n = frames(overlap)
    a = np.linspace(0, TAU/4, n)
    y = x[n:].copy()
    y[-n:].T[:] = x[-n:].T * np.cos(a) + x[:n].T * np.sin(a)
    return y


def speed(x, ratio):
    return signal.resample_poly(x, 100, round(100 * ratio), axis=0)


def put(dst, at, x, gain=1, pan=0):
    start = frames(at)
    n = min(len(x), len(dst) - start)
    if n <= 0:
        return
    y = x[:n]
    if dst.ndim == 2 and x.ndim == 1:
        y = y[:, None] * np.sqrt([(1-pan)/2, (1+pan)/2])
    dst[start:start+n] += y * gain


def ring(d, hz, decay, bend=0):
    t = time(d)
    phase = hz * (t + bend * .022 * (1 - np.exp(-t/.022)))
    return np.sin(TAU * phase) * np.exp(-t / decay)


def write(path, x):
    path.parent.mkdir(exist_ok=True, parents=True)
    assert np.isfinite(x).all() and 0 < np.max(abs(x)) < .98, path
    wavfile.write(path, SR, np.rint(x * 32767).astype('<i2'))


def cue(group, name, x, db=None, *, preview=False):
    if not name.endswith('_Loop'):
        x = band(fade(x, .0004, .018), 28, 17000)
    y = peak(x) * .63 if db is None else level(x, db)
    # Auditions retain the original timing and random sequence without adding game assets.
    folder = OUT / 'Preview' if preview else ASSETS / 'Waves'
    write(folder / group / (name + '.wav'), y)
    bank[name] = y


@lru_cache(None)
def source(name):
    folder = ASSETS / 'CC0'
    if name.startswith(('leaves', 'wood', 'gravel')):
        with ZipFile(folder / '[kdd]DifferentSteps_0.zip') as z:
            data = z.read(name + '.ogg')
    elif name.startswith(('loop_', 'slime_', 'splash_')):
        with ZipFile(folder / 'water-splash-slime-sfx.zip') as z:
            data = z.read(name + '.ogg')
    elif name.startswith('Deep Break'):
        with ZipFile(folder / 'deep_breaks.zip') as z:
            data = z.read(name + '.wav')
    else:
        data = (folder / name).read_bytes()
    decoded = check_output([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', 'pipe:0',
                            '-ar', str(SR), '-ac', '1', '-f', 'f32le', 'pipe:1'], input=data)
    return peak(np.frombuffer(decoded, dtype='<f4').astype(float))

