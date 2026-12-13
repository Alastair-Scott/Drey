"""Validate rendered PCM and the licensed inputs, independently of Unreal."""
from hashlib import sha256

from render import WATCH, CRACK, RATTLE, LAUNCH, RESTORE, BREATH
from sound import ASSETS, OUT, SR, frames, np, rms, signal, wavfile

for line in (ASSETS / "CC0/SHA256.txt").read_text().splitlines():
    digest, name = line.split("  ", 1)
    if sha256((ASSETS / "CC0" / name).read_bytes()).hexdigest() != digest:
        raise ValueError(f"Source changed: {name}")

if not (CRACK == 1.4 and RATTLE == 2.4 and RATTLE < BREATH < RESTORE == 4.4 and LAUNCH == 4.8):
    raise ValueError("Preview timings disagree with Phase 1")

report = []
files = sorted((ASSETS / "Waves").glob("*/*.wav"))
demos = ["Blackpine_Creek", "Blackpine_Ridge", "Orbital", "Mill_to_Pad", "Score", "Effects"]
for path in files + [OUT / (name + ".wav") for name in demos]:
    sr, pcm = wavfile.read(path)
    if sr != SR or pcm.dtype != np.int16 or not pcm.any():
        raise ValueError(f"Missing audio or wrong encoding: {path}")
    x = pcm.astype(float) / 32768
    peak = max(np.max(abs(signal.resample_poly(block, 4, 1, axis=0)))
               for block in np.array_split(x, max(1, len(x)//SR)))
    if peak >= 1:
        raise ValueError(f"Oversampled peak >= 0 dBFS: {path}")
    report.append(f"{path.stem:24} {len(x)/SR:7.3f}s   4x peak {20*np.log10(peak):6.2f} dBFS")
    if path.stem.endswith("_Loop"):
        jump = np.max(abs(x[0]-x[-1]))
        threshold = np.quantile(abs(np.diff(x, axis=0)), .99)
        if jump > threshold:
            raise ValueError(f"Loop step exceeds 99th percentile: {path}")
    if path.parent.name == "Score" and x.shape != (frames(20), 2):
        raise ValueError(f"Stem off grid: {path}")
    if path.stem.startswith("Blackpine_"):
        # Locate the actual dry cues in the reference mix, including the overlapping cracks and rattle.
        mono = x.mean(axis=1)
        for name, offset in [('TurnCracks', CRACK), ('TurnRattle', RATTLE),
                             ('TurnBreath', BREATH), ('Pounce_01', LAUNCH)]:
            folder = OUT / 'Preview' if name == 'Pounce_01' else ASSETS / 'Waves'
            _, cue = wavfile.read(folder / 'Nibbler' / (name + '.wav'))
            start = np.argmax(signal.correlate(mono, cue.astype(float), mode='valid'))
            if start != frames(WATCH + offset):
                raise ValueError(f"{name} out of sync in {path} at {start/SR:.4f}s")
        pause = rms(x[frames(WATCH+.32):frames(WATCH+CRACK-.01)])
        approach = rms(x[frames(WATCH-2):frames(WATCH)])
        snap = rms(x[frames(WATCH+CRACK):frames(WATCH+CRACK+.4)])
        report.append(f"  Pause {20*np.log10(pause/approach):.1f} dB vs approach, "
                      f"cracks {20*np.log10(snap/pause):.1f} dB above pause")
        if pause > approach*.5 or snap < 4*pause:
            raise ValueError(f"Reversal masked: {path}")

print(f"Checked {len(files)} assets and {len(demos)} auditions")
print(*report[-8:], sep="\n")
(OUT / "Levels.txt").write_text("\n".join(report) + "\n")

