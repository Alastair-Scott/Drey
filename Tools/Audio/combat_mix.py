"""Audition the recorded combat pass and measure warning headroom."""
import re

from sound import (ASSETS, OUT, ROOT, SR, band, buf, fade, frames, np, peak, put,
                   rms, signal, wavfile, write)

cpp = (ROOT / 'Source/Drey/Audio/DreyAudio.cpp').read_text(encoding='utf-8-sig')
spring = (ROOT / 'Source/Drey/DreyHeavy.h').read_text().split('namespace DreySpring')[1].split('}')[0]
takeoff = float(re.search(r'Takeoff = ([\d.]+)f;', spring)[1])
landing = round(takeoff + float(re.search(r'Flight = ([\d.]+)f;', spring)[1]), 5)
cpp = cpp.replace('DreySpring::Takeoff', f'{takeoff}f').replace('DreySpring::Landing', f'{landing}f')
samples = {}
for file in (ASSETS / 'Waves/Combat').glob('*.wav'):
    sr, y = wavfile.read(file)
    assert sr == SR and y.dtype == np.int16 and y.ndim == 1 and y.any(), file
    samples[file.stem] = y.astype(float)/32768

roles = {name: float(g) for name, g in re.findall(r'Prefix = TEXT\("(\w+)"\);\s+Gain = ([\d.]+)f;', cpp)}
stages = {name: (float(start), float(gain)) for start, name, gain in
          re.findall(r'At\(([\d.]+)f, TEXT\("(\w+)"\), ([\d.]+)f, (?:Reveal|Nearby|Yard)', cpp)}
assert set(roles) == {'Lead', 'Scout', 'Heavy', 'Medic'}
assert len(samples['AcidPool']) == frames(6)
assert {'PawPain', 'HeavyPain', 'PawDeath', 'HeavyDeath', 'Medkit'} <= samples.keys()
for role in [*roles, 'Bite', 'Paw', 'Stomp']:
    assert len({samples[f'{role}_0{i}'].tobytes() for i in (1, 2, 3)}) == 3
assert {name: at for name, (at, _) in stages.items() if not name.startswith('Queen')} == {
    'SpringCry': 0, 'SpringFlight': takeoff, 'SpringLand': landing, 'BulwarkCall': 0,
    'BulwarkRush': 1.61, 'GallnutCall': 0, 'GallnutCast': 1.12}


def db(x):
    return 20*np.log10(x)


# In game the takeoff cue fades the second cry over 35 ms.
samples['SpringCry'] = fade(samples['SpringCry'][:frames(takeoff + .035)], 0, .035)


def sequence(dst, at, names, pan):
    for name in names:
        delay, gain = stages[name]
        put(dst, at+delay, samples[name], gain, pan)


def fire(dst, t, role, count, pan=0., gain=1., warnings=()):
    elapsed = 0.
    for i in range(count):
        duck = .42 if any(start <= t+elapsed < end for start, end in warnings) else 1.
        put(dst, t+elapsed, samples[f'{role}_0{i%3+1}'], roles[role]*gain*duck, pan)
        if role == 'Heavy':
            elapsed += .145 - .06*min(elapsed/.65, 1.)
        elif role == 'Lead':
            elapsed += .28 if i%3 == 2 else .09
        else:
            elapsed += .78 if role == 'Scout' else .2


def audition():
    reel = buf(26, True)
    fire(reel, .25, 'Lead', 9)
    fire(reel, 1.93, 'Scout', 3)
    fire(reel, 4.31, 'Heavy', 15)
    fire(reel, 6.11, 'Medic', 6)
    put(reel, 7.58, samples['Hit'], .32)
    put(reel, 7.92, samples['Critical'], .43)
    put(reel, 8.39, samples['Medkit'], .53)
    for i in range(3):
        put(reel, 9.64+.35*i, samples[f'Bite_0{i+1}'], .37, i*.52-.52)
    sequence(reel, 11., ['SpringCry', 'SpringFlight', 'SpringLand'], -.36)
    sequence(reel, 13.51, ['BulwarkCall', 'BulwarkRush'], .43)
    put(reel, 16.62, samples['BulwarkStop'], .66, .43)
    sequence(reel, 17.57, ['GallnutCall', 'GallnutCast'], -.45)
    put(reel, 19.36, samples['AcidPool'], .59, .24)
    write(OUT / 'Combat.wav', .81*peak(reel))
    # All four roles, tightly clustered, other players beyond the near-field boundary.
    squad = buf(10.5, True)
    for role, offset, count, pan in [('Heavy', .0, 121, 0.), ('Lead', .025, 65, .74),
                                     ('Scout', .12, 13, -.61), ('Medic', .039, 50, .33)]:
        fire(squad, offset, role, count, pan, .42*(.55 if pan else 1.))
    for i in range(23):
        put(squad, .1+i*.42, samples[f'Bite_0{i%3+1}'], .105, (-1)**i*.51)
    for i in range(54):
        put(squad, .09+i*.18, samples['Hit'], .32*.42)
    threats = buf(10.5, True)
    sequence(threats, .40, ['SpringCry', 'SpringFlight', 'SpringLand'], -.55)
    sequence(threats, 2.72, ['BulwarkCall', 'BulwarkRush'], .57)
    put(threats, 5.83, samples['BulwarkStop'], .66, .57)
    sequence(threats, 6.64, ['GallnutCall', 'GallnutCast'], -.22)
    put(threats, 8.43, samples['AcidPool'], .59, .55)
    for name, t, duration in [('Springheel', .4, takeoff), ('Bulwark', 2.72, 1.59), ('Gallnut', 6.64, 1.11)]:
        window = slice(frames(t), frames(t+duration))
        def presence(x):
            return rms(band(x[window], 750, 3600))
        ratio = db(presence(threats)/presence(squad))
        print(f'{name} warning vs four roles and bites, 750-3600 Hz: {ratio:+.2f} dB')
        assert ratio > 0
    write(OUT / 'CombatSquad.wav', fade(threats+squad, .01, .27))
    print(f'Four-role RMS {db(rms(squad)):.1f} dBFS, unscaled peak {db(np.max(abs(threats+squad))):.2f} dBFS')


if __name__ == '__main__':
    audition()
    files = {**samples}
    for name in ['Combat', 'CombatSquad']:
        files[name] = wavfile.read(OUT / f'{name}.wav')[1].astype(float)/32768
    maximum = max(np.max(abs(signal.resample_poly(x, 4, 1, axis=0))) for x in files.values())
    print(f'{len(files)} PCM files passed, highest 4x peak {db(maximum):.2f} dBFS')
    assert maximum < 1
