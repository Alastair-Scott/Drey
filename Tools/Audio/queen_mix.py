"""Preview and check the Matriarch attacks dry and against both finale arrangements."""
from combat_mix import db, fire, samples, stages
from queen import clock
from sound import ASSETS, OUT, SR, band, buf, fade, frames, np, put, rms, signal, time, wavfile, write

actions = [('QueenSwipe', .3, 'SwipeHit', -.43), ('QueenBrood', 2.63, 'BroodStart', .23),
           ('QueenCharge', 6.15, 'ChargeStart', -.17)]
clips = {}
for file in (ASSETS / 'Waves/Matriarch').glob('*.wav'):
    sr, y = wavfile.read(file)
    assert sr == SR and y.ndim == 1 and y.dtype == np.int16
    clips[file.stem] = y.astype(float)/32768
for name, start, marker, _ in actions:
    assert stages[name][0] == 0
    assert len(clips[name]) == frames(clock[name[5:]+'End'])
    strike = frames(clock[marker])
    assert rms(clips[name][strike:strike+frames(.08)]) > .075


def scene(count, stop):
    x = buf(10, True)
    for name, start, marker, pan in actions:
        sound = clips[name]
        if name == 'QueenCharge':
            sound = fade(sound[:frames(stop)], .001, .045)
            put(x, start+stop, clips['QueenHalt'], .70, pan)
        put(x, start, sound, stages[name][1], pan)
        if name == 'QueenBrood':
            for i in range(count):
                put(x, start+clock[marker]+i*clock['BroodInterval'], clips['BroodLaunch'], .43, .38-i*.17)
    return x


def background(take, stop):
    sr, track = wavfile.read(ASSETS / f'Waves/Music/Matriarch{take}_Loop.wav', mmap=True)
    assert sr == SR
    x = track[frames(77):frames(87)].astype(float)/32768
    t = time(10)
    volume = np.ones(len(x))
    windows = []
    for name, start, marker, _ in actions:
        duration = stop if name == 'QueenCharge' else clock[marker]
        if name == 'QueenBrood':
            duration += 4*clock['BroodInterval']
        end = start+duration+.15
        windows.append((start, end))
        volume *= np.interp(t, [start, start+.08, end, end+.625], [1, .54, .54, 1])
    x *= .48*volume[:, None]
    for role, offset, count, pan in [('Heavy', 0., 114, 0.), ('Lead', .025, 65, .74),
                                     ('Scout', .12, 13, -.61), ('Medic', .039, 50, .33)]:
        fire(x, offset, role, count, pan, .55 if pan else 1., windows)
    for i in range(23):
        at = .1+i*.42
        gain = .105 if any(start <= at < end for start, end in windows) else .24
        put(x, at, samples[f'Bite_0{i%3+1}'], gain, (-1)**i*.51)
    return fade(x, .18, .27)


if __name__ == '__main__':
    reel = buf(30, True)
    put(reel, 0, scene(5, 3))
    for at, take, count, stop in [(10, 'A', 5, 3), (20, 'B', 2, 2.12)]:
        calls = scene(count, stop)
        music = background(take, stop)
        put(reel, at, calls+music)
        for name, start, marker, _ in actions:
            for phase, rel, d in [('tell', 0, clock[marker]), ('impact', clock[marker], .25)]:
                win = slice(frames(start+rel), frames(start+rel+d))
                def presence(x):
                    return rms(band(x[win], 750, 3600))
                delta = db(presence(calls)/presence(music))
                print(f'Finale {take} {name} {phase} over four roles, bites and rock: {delta:+.2f} dB (750-3600 Hz)')
                assert delta > 0
    highest = max(np.max(abs(signal.resample_poly(x, 4, 1, axis=0))) for x in [reel, *clips.values()])
    print(f'4x peak across five mono cues and stereo reel {db(highest):.2f} dBFS')
    assert highest < 1
    write(OUT / 'Matriarch.wav', reel)
