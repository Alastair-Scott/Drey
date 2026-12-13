"""Eight bars of 4/4 at 96 BPM. Notes ring across the end of the loop."""
from sound import (OUT, SR, TAU, band, bank, buf, cue, fade, frames, noise, np,
                   peak, put, ring, rng, signal, smooth, source, speed, time, write)

BEAT = .625
PARTS = ['Explore', 'Tension', 'Combat', 'Extraction']


def note(midi):
    return 440 * 2**((midi-69)/12)


def glass(midi, decay=1.2):
    f = note(midi)
    x = buf(4*decay)
    for ratio, weight in [(1,.79),(2.003,.33),(3.014,.16),(4.16,.07),(5.91,.12),(8.13,.06)]:
        x += weight*ring(4*decay, ratio*f, decay/ratio**.47)
    x += .19*noise(4*decay, 540, 3500)*np.exp(-time(4*decay)/.028)
    return fade(x,.007,.12)


def bow(midi, d):
    t = time(d)
    x = buf(d)
    for detune in (-.006, .002, .004):
        vibrato = .002*np.sin(TAU*rng.uniform(3.6,5.1)*t)
        phase = TAU*note(midi)*np.cumsum(1 + detune + vibrato + .005*smooth(d, .17))/SR
        x += np.sin(phase) + .48*np.sin(phase*2) + .22*np.sin(phase*3) + .08*np.sin(phase*5)
    return peak(x)*np.sin(np.pi*t/d)**1.5


def drum(low):
    t = time(1.5)
    x = ring(1.5, low, .27, .92) + .38*ring(1.5, 1.53*low, .13, .48)
    x += .32*noise(1.5, 74, 440)*np.exp(-t/.085)
    x += .15*noise(1.5, 450, 3100)*np.exp(-t/.024)
    return fade(np.tanh(x*1.7))


def score():
    explore, tension, combat, extraction = layers = [buf(30, True) for _ in PARTS]
    for beat, midi, pan in [(0,38,-.3),(6,45,.47),(12,34,-.36),(17,41,.25),(22,31,-.21),(27,33,.3)]:
        put(explore, beat*BEAT, bow(midi,7.6), .48, pan)
    # D, A, then a semitone above the root. Reappears in the bay controls.
    for beat, midi, gain, pan in [(1,62,.51,-.26),(2.5,69,.24,.38),(7,63,.18,.59),
                                  (16,58,.42,.27),(17.5,65,.21,-.31),(21,62,.28,-.51),(29,57,.24,.13)]:
        put(explore, beat*BEAT, glass(midi,1.62), gain, pan)

    wood = source('wood02')
    for bar, root in enumerate([38,38,38,34,34,31,31,33]):
        at = 4*bar
        for offset, gain in [(0,.82),(.75,.31),(2,.56),(2.5,.23)]:
            put(tension,(at+offset)*BEAT,ring(.92,note(root),.16,.085),gain)
            put(tension,(at+offset)*BEAT,band(wood,250,1750),gain*.35, .32 if offset else -.24)
        if bar%2:
            put(tension,(at+1)*BEAT, bow(root+25,2.54),.23,.4-bar*.13)
        for offset, gain in [(0,1), (1.5,.58),(2.75,.53),(3.5,.8 if bar%2 else .17)]:
            put(combat,(at+offset)*BEAT,drum(note(root-5) if offset else 49),gain)
        for offset in ([.5,1,2,2.5,3.25,3.75] if bar%2 else [.5,1.25,2,3]):
            put(combat,(at+offset)*BEAT, speed(wood,rng.uniform(.64,1.06)),.46,rng.uniform(-.61,.61))
        for pos, interval in enumerate([0,7,12,14,15,14,7,12]):
            pan = .47 if pos%2 else -.47
            put(extraction,(at+.5*pos)*BEAT,glass(root+interval+12,.34),.31 if pos%3 else .6,pan)
        put(extraction,at*BEAT,bow(root+12,3.98),.45,.16)
        if bar in (3,7):
            put(extraction,(at+2)*BEAT,fade(noise(1.23,270,4200),1.18,.05),.13)

    for title, layer in zip(PARTS, layers):
        for channel in layer.T:
            tail = noise(2.64, 105, 3520)*np.exp(-time(2.64)/.55)
            tail[:frames(.022)] = 0
            channel += .39*signal.fftconvolve(channel,tail/np.linalg.norm(tail))[:len(channel)]
        cycle = layer[:frames(20)].copy()
        put(cycle, 0, layer[frames(20):])
        cue('Score', title+'_Loop', cycle, -26, preview=title in ('Combat', 'Extraction'))

    # Each fader is independent, so a late witness can still hear the quiet turn.
    t = time(60)
    demo = buf(60,True)
    for name, gains in zip(PARTS, [[1,.74,.43,.25,.7],[0,1,.83,.66,.18],
                                   [0,0,1,1,0],[0,0,0,1,0]]):
        fader = np.interp(t,[0,9,11,19,20,39,40,54,56],np.repeat(gains,2)[:-1])
        demo += np.tile(bank[name+'_Loop'],(3,1))*fader[:,None]
    write(OUT/'Score.wav', .81*peak(fade(demo,.54,3.4)))

