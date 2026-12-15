"""Build the Blackpine SFX from private ElevenLabs takes and CC0 Foley. No API calls."""
import json
from functools import lru_cache
from subprocess import check_output

import queen
from combat import cut, growl, metal, weight, wet
from sound import (ASSETS, SR, band, bank, buf, cue, fade, frames, imageio_ffmpeg,
                   loop, np, peak, put, speed, wavfile)

folder = ASSETS / 'ElevenLabs'
takes = json.loads((folder / 'takes.json').read_text())


@lru_cache(None)
def recording(number):
    path = folder / (takes[number-1]['name'] + '.mp3')
    assert path.name.startswith(f'{number:02}-')
    data = check_output([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(path),
                         '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
    return np.frombuffer(data, '<f4').astype(float)


def clip(number, start=0, end=None, rate=1, tail=.03, low=44, high=15600):
    """Edit points are seconds in the original, before pitch changes."""
    x = recording(number)[frames(start):frames(end) if end else None]
    return peak(fade(band(speed(x, rate), low, high), .001, tail))


def mix(d, *events):
    x = buf(d)
    for at, part, gain in events:
        put(x, at, part, gain)
    return fade(x, .0005, .022)


def emit(group, name, x, drive=1.5):
    cue(group, name, np.tanh(x*drive))


def brood():
    emit('Nibbler', 'TurnCracks', mix(1.44,
         (0, clip(1, .06, .94), 1), (.52, clip(1, .19, .67, .77), .44),
         (.80, clip(1, .073, .62, .87), .71)))
    emit('Nibbler', 'TurnRattle', clip(2, .035, 1.33, 1.04))
    emit('Nibbler', 'TurnBreath', mix(1.33,
         (0, clip(3, .05, .94, .71), .52), (.13, clip(3, .35, 1.24, .82)[::-1], .27),
         (.17, growl(.68, 'Grumble')[::-1], .47)))
    for i, (start, end, rate) in enumerate([(.073, .59, .96), (1.65, 2.29, 1.06), (.084, .58, .86)], 1):
        emit('Combat', f'Bite_0{i}', mix(.57,
             (0, clip(4, start, end, rate), 1), (.14, wet(.17, 1.45), .27)))
        emit('Nibbler', f'Rattle_0{i}', clip(9, .17+(i-1)*.79, .99+(i-1)*.79, rate))
    emit('Combat', 'PawPain', clip(10, .076, .48, .94))
    emit('Combat', 'PawDeath', clip(11, 0, 1.08, .96))
    emit('Combat', 'HeavyPain', clip(14, .24, .82, .92))
    emit('Combat', 'HeavyDeath', clip(15, .04, 2.12, .92))
    emit('Combat', 'SpringCry', mix(.70,
         (0, clip(12, .14, .37, 1.32), .92), (.215, clip(12, .174, .70, 1.11), 1)))
    emit('Combat', 'SpringFlight', mix(.68, (0, clip(12, .31, .74, .69, .24), .61),
         (.02, clip(19, .14, .42, .49), .45)))
    emit('Combat', 'SpringLand', mix(.52, (0, clip(20, .096, .58), 1),
         (.01, cut('gravel', 0, .39, .67), .56), (0, weight(.38, 71, .085), .45)))
    emit('Combat', 'BulwarkCall', mix(1.59, (0, clip(5, .11, 1.54, .96), 1),
         (.045, clip(5, .19, 1.48, .89), .31), (.022, metal(.28, .76), .22)), 1.8)
    # Preserve the 1.12 second tell and reserve the sharpest hiss for release.
    emit('Combat', 'GallnutCall', mix(1.11, (0, clip(13, .103, 1.03, .85), .69),
         (0, wet(1.05, .71, 12.23), .76), (.11, growl(.77, 'Grumble'), .76),
         (.35, cut('slime_04', 0, .74, .6), .88)), 2)
    emit('Combat', 'GallnutCast', mix(.63, (0, clip(13, .63, 1.42, 1.31), 1),
         (0, cut('splash_03', .025, .57, .88), .85), (.025, wet(.45, .93), .66)))
    # Same individual in the distance and at the pad. Keep the debris out of her call.
    voice = clip(6, .048, 2.04, .79, .34)
    emit('Matriarch', 'QueenApproach', mix(4.35, (.05, voice, 1),
         (.17, clip(6, .09, 1.98, .61, .45), .57),
         (.41, band(voice, 87, 2350), .34), (.98, band(voice, 110, 1590), .17)))
    emit('Matriarch', 'QueenDeath', mix(5.25, (0, clip(16, .03, 4.65, .90, .25), .83),
         (.05, clip(15, .04, 2.14, .52, .47), .56), (.09, clip(6, .80, 1.84, .55, .64), .5)))


def matriarch():
    # Rebuild the timed action beds from source each pass, then add her new voice.
    queen.swipe()
    queen.brood()
    queen.charge()
    for name, at, start, end, rate in [
            ('QueenSwipe', queen.clock['SwipeHit']-.12, .5, 1.17, .79),
            ('QueenBrood', queen.clock['BroodStart'], .31, 1.56, .84),
            ('QueenCharge', queen.clock['ChargeStart'], .07, 1.25, .80)]:
        action = bank[name].copy()
        put(action, at, clip(6, start, end, rate, .17), .45)
        emit('Matriarch', name, action, 1.9)


def movement():
    for i, (soil, grate) in enumerate(zip([.25, .97, 1.62, 3.00], [.825, 1.53, 2.17, 4.21]), 1):
        emit('Crew', f'ForestStep_0{i}', mix(.55, (0, clip(17, soil, soil+.50, .97, .09), 1),
             (0, weight(.16, 94, .059), .32)))
        emit('Crew', f'SteelStep_0{i}', mix(.45, (0, clip(7, grate, grate+.41, 1, .11), .87),
             (.025, metal(.25, .69+i*.035), .24), (.073, cut('Steel.wav', .59, .078, 1.2), .08)))
    emit('Crew', 'Harness', clip(18, .66, 1.15, 1.06))
    for i, (tap, stamp) in enumerate(zip([.143, .56, .937], [.084, .996, 1.83]), 1):
        emit('Combat', f'Paw_0{i}', mix(.22, (0, clip(19, tap, tap+.205, 1.12), .68),
             (0, cut('leaves01', .021*i, .16, 1.63), .61)))
        emit('Combat', f'Stomp_0{i}', mix(.48, (0, clip(20, stamp, stamp+.46, .99, .12), .93),
             (0, weight(.31, 66+i*3, .087), .59), (.01, cut('gravel', .015*i, .24, .75), .41)))


def equipment():
    # Single events only. Playback cadence belongs to the game, including the Heavy ramp.
    for i, rate in enumerate([1, .957, 1.044], 1):
        lead = 1.332 if i == 2 else 0
        emit('Combat', f'Lead_0{i}', mix(.34,
             (0, clip(21, lead, lead+.148, rate, .058), 1),
             (.006, cut('Crack.wav', [.235, .937, 1.659][i-1], .26, rate), .48)))
        emit('Combat', f'Scout_0{i}', clip(22, .013, .91, rate, .24))
        start = [.014, .132, .203][i-1]
        emit('Combat', f'Heavy_0{i}', mix(.26,
             (0, clip(23, start, start+.072, rate, .012), 1),
             (0, weight(.17, 76*rate, .047), .63),
             (0, cut('Thump.wav', [.146, .839, 1.554][i-1], .23, .78*rate), .78),
             (.034, clip(23, .48, .67, rate, .10), .105)), 1.76)
        start = [0, .224, .421][i-1]
        emit('Combat', f'Medic_0{i}', clip(24, start, start+.19, rate, .045))
    # Only successful completions play the locks. Scout chains one sound per confirmed shell.
    for name, take, start, end, rate in [
            ('ReloadLead', 25, 0, .83, 1), ('LockLead', 25, 1.91, 2.68, 1),
            ('LockScout', 25, 1.429, 1.73, 1.16), ('ReloadMedic', 25, .52, 1.13, 1.23),
            ('LockMedic', 25, 1.69, 2.08, 1.3), ('ReloadHeavy', 26, .09, .98, .85)]:
        emit('Crew', name, clip(take, start, end, rate))
    emit('Crew', 'LockHeavy', mix(.63, (0, clip(26, 2.30, 2.69, .84), .92),
         (.31, clip(26, 3.12, 3.46, .88), 1)))
    emit('Combat', 'Medkit', mix(1.2, (0, clip(27, 0, 1.19), .94),
         (.12, clip(27, .11, .925, 1.05, .08), .26)))
    for i, t in enumerate([0, .74, 1.44], 1):
        emit('Crew', f'Hurt_0{i}', clip(28, t, t+.38, .91, .06, 140, 2680))
    # One heartbeat per half breath, phase locked over the loop seam.
    breathing = loop(clip(29, rate=.87, high=3800), .055)
    for at in np.arange(12) * len(breathing) / (12 * SR):
        put(breathing, at, weight(.17, 64, .051), .32)
        put(breathing, at+.16, weight(.13, 79, .039), .19)
    cue('Crew', 'Breathing_Loop', breathing, -23)
    emit('Crew', 'Switch', clip(27, .939, 1.16, 1.29))
    emit('Mill', 'Relay', mix(1.73, (0, clip(30, 0, 1.53), .72),
         (1.26, clip(26, 3.11, 3.52, .88), .95), (1.31, weight(.38, 69, .12), .61)))
    cue('Mill', 'Turbine_Loop', loop(clip(31, low=40, high=5100), .4), -26)
    cue('Station', 'CoreAlarm_Loop', mix(4, *[(i, clip(8, i, i+.80, .92 if i%2 else 1), .83)
                                               for i in range(4)]), -26)
    emit('Orbital', 'PodLatch', clip(32, .298, 1.54, 1.04, .34))
    emit('Mill', 'StackWarning', mix(1.5, (0, clip(18, .21, 1.3, .8), .58),
         (.13, clip(9, .27, 1.3), .72), (.79, clip(4, 1.67, 2.26), .83)))
    flight = buf(4, True)
    put(flight, 0, clip(32, 0, 1.14), .75)
    put(flight, .29, fade(clip(31, .42, 3.50, .9, .32), .33, .24), .73)
    put(flight, 1.12, clip(18, .39, 1.4, .84), .41, -.36)
    put(flight, 2.04, clip(26, 1.75, 2.85), .36, .47)
    put(flight, 3.29, clip(32, 0, .71, 1, .10), .93)
    put(flight, 3.74, weight(.25, 53, .14), .95)
    emit('Orbital', 'Descent', flight)
    for name, times in [('Select', [0]), ('Ready', [0, .143]), ('Unready', [0, .28])]:
        events = [(t, clip(25, 1.44, 1.63, 1.18 if (i == 1) == (name == 'Ready') else .83), .88)
                  for i, t in enumerate(times)]
        emit('Orbital', name, mix(times[-1]+.26, *events))


if __name__ == '__main__':
    brood()
    matriarch()
    movement()
    equipment()
    assert recording.cache_info().currsize == len(takes)
    # Feed the current assets to the route auditions without re-rendering music or ambience.
    from render import opening
    for path in (ASSETS / 'Waves').glob('*/*.wav'):
        if path.parent.name in ['Wilds', 'Crew', 'Nibbler']:
            bank[path.stem] = wavfile.read(path)[1].astype(float) / 32768
    bank['Pounce_01'] = bank['Bite_01']
    opening('Creek')
    opening('Ridge')
    print(f'Used all {len(takes)} takes')
