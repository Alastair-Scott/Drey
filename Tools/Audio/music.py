"""Prepare Alastair's Suno mixes for the personal Windows build."""
from subprocess import check_output
from zipfile import ZipFile

from sound import ASSETS, SR, fade, frames, imageio_ffmpeg, loop, np, rms, write


def prepare(data, start):
    raw = check_output([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', 'pipe:0',
                        '-ar', str(SR), '-ac', '2', '-f', 'f32le', 'pipe:1'], input=data)
    song = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)[frames(start):].copy()
    # The long builds gain up to 10 dB. Ride the level slowly so the last
    # chorus still leaves space for warnings. Keep both channels linked.
    blocks = np.array_split(song, round(len(song) / SR / 5))
    levels = np.array([rms(b) for b in blocks])
    gains = np.clip((np.median(levels) / levels)**.65, .55, 1.5)
    for i, block in enumerate(blocks):
        curve = np.interp(np.linspace(i-.5, i+.5, len(block), endpoint=False),
                          np.arange(len(gains)), gains)
        block *= curve[:, None]
    song *= min(.1 / rms(song), .79 / np.max(abs(song)))
    # Preserve the composed endings and avoid a click on the return.
    return fade(song, .02, .35)


def exploration():
    with ZipFile(ASSETS / 'Exploration.zip') as archive:
        song = prepare(archive.read('Drey - Exploration.m4a'), 0)
    # Align the final hit at 236.34 s with the pickup at 0.10 s and
    # overlap their tails for one bar, dropping the trailing silence.
    song = loop(song[:frames(239.04)], 2.8)
    # Start near zero on both channels so the first strong beat lands
    # just after the game's fade-in. The quiet intro plays on repeat.
    write(ASSETS / 'Waves/Music/Exploration_Loop.wav', np.roll(song, -frames(7.841), axis=0))


if __name__ == '__main__':
    exploration()
    with ZipFile(ASSETS / 'Suno.zip') as archive:
        for title, name, starts in [
            ('Orbital lobby', 'Orbital', (0, 0)),
            ('Blackpine combat', 'Blackpine', (29.8, 24.5)),
            ('Extraction and Matriarch', 'Matriarch', (0, 0)),
        ]:
            for take, suffix, start in zip('AB', ['', ' (1)'], starts):
                x = prepare(archive.read(f'Drey - {title}{suffix}.m4a'), start)
                path = ASSETS / 'Waves/Music' / f'{name}{take}_Loop.wav'
                write(path, x)
                print(path.name, f'{len(x)/SR:.3f}s {20*np.log10(rms(x)):.1f} dBFS')
