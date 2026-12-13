"""Render the Matriarch from existing CC0 takes. Run separately to keep the fixed seed."""
import re

from combat import breakage, cut, growl, metal, roar, weight, wet
from sound import ROOT, band, buf, cue, fade, frames, noise, np, put, rng, smooth, time


def timings():
    header = (ROOT / 'Source/Drey/DreyHeavy.h').read_text()
    values = header.split('namespace DreyQueen')[1].split('}')[0]
    return {name: float(sec) for name, sec in re.findall(r'constexpr float (\w+) = ([\d.]+)f;', values)}


clock = timings()


def finish(name, x, drive):
    # Preserve the deep chest sound but give the air and surface layers room over guitars.
    cue('Matriarch', name, np.tanh(drive * (x + .49*band(x, 740, 3700))))


def swipe():
    hit = clock['SwipeHit']
    x = buf(clock['SwipeEnd'])
    put(x, 0, breakage(5, .72, .38), .78)
    put(x, .011, cut('Growl.wav', .008, .71, .51), .74)
    # Three uneven tines dragged across grit. Leave a beat of air before the arc.
    for at, rate in [(0, .78), (.082, 1.01), (.201, 1.28)]:
        put(x, at, cut('gravel', 0, .48, rate*.56, 680, 10800), .91)
        put(x, at+.018, cut('Steel.wav', .335, .49, rate, 900, 7400, .045, .21)[::-1], .41)
    put(x, .21, fade(noise(.49, 1370, 6420)*(.13+.09*smooth(.49, .016)), .12, .06))
    put(x, hit-.253, fade(noise(.36, 120, 2410), .238, .11), .34)
    put(x, hit-.137, roar(.10, .82, .57), 1.07)
    put(x, hit, breakage(7, .56, .72), 1.25)
    put(x, hit, weight(.68, 56, .168), 1.06)
    put(x, hit+.012, cut('leaves01', 0, .46, .59), .75)
    put(x, hit+.056, metal(.58, .55), .35)
    finish('QueenSwipe', x, 2.06)


def brood():
    first = clock['BroodStart']
    x = buf(clock['BroodEnd'])
    put(x, 0, wet(.48, .68, 1.46), .86)
    put(x, .006, growl(.43, 'Grumble')[::-1], .99)
    put(x, .042, roar(.081, 1.43, .64)[::-1], .89)
    d = first-.09
    suction = noise(d, 390, 2900)*(.092 + .12*time(d)/d + .03*smooth(d, .028))
    put(x, 0, fade(suction, .08, .084))
    put(x, .51, cut('Shriek.wav', .031, .95, .53, 370, 3600, .068, .34)[::-1], .49)
    put(x, .98, wet(.50, .57, 12.44)[::-1], .93)
    # Keep the mouth opening on the same sample as the first launch marker.
    put(x, first, roar(.105, 1.46, .46), 1.02)
    put(x, first, roar(3.36, 1.43, .58), 1.16)
    put(x, first, weight(.58, 63, .113), .87)
    put(x, first+.036, cut('Shriek.wav', .05, 1.31, .37, 210, 3800, .041, .29), .73)
    put(x, first+.174, growl(.42, 'Snarl'), .68)
    finish('QueenBrood', fade(x, .001, .23), 1.94)

    # Separate one-shot, attached only to a confirmed airborne Nibbler.
    x = buf(.305)
    put(x, 0, wet(.24, 1.32), 1.12)
    put(x, .003, cut('slime_04', 0, .28, 1.36, 370), .94)
    put(x, .015, cut('Snarl.wav', .016, .277, 1.68, 820), .75)
    put(x, .037, fade(noise(.25, 860, 5100), .022, .21), .23)
    finish('BroodLaunch', x, 1.83)


def stamp(x, at, rate, gain):
    put(x, at, weight(.41, 61*rate, .115), gain)
    put(x, at, breakage(2, rate*.51, .29), gain*.73)
    put(x, at+.013, cut('gravel', 0, .32, rate*.62), gain*.85)
    put(x, at+.049, cut('wood02', 0, .28, rate*.57), gain*.68)


def charge():
    start = clock['ChargeStart']
    x = buf(clock['ChargeEnd'])
    put(x, 0, growl(.51, 'Growl'), .83)
    for at, rate in [(0, .81), (.46, .94), (.86, .86), (1.19, 1.07)]:
        stamp(x, at, rate, .94)
        put(x, at+.028, fade(noise(.192, 380, 2770), .007, .165), .21)
    put(x, .53, roar(4.18, .89, .67, True), .88)
    # Bring up the scrape between the bass-heavy footfalls, then let the rush take over.
    windup = x[:frames(start)]
    windup += .48*fade(band(windup, 680, 3400), .001, .022)
    put(x, start, growl(.46, 'Snarl'), 1.09)
    put(x, start, roar(.09, 1.48, .66), .96)
    put(x, start, fade(noise(1.48, 112, 1620), .06, .23), .16)
    for i, dt in enumerate([0, .233, .442, .632, .829, 1.019, 1.217, 1.402]):
        stamp(x, start+dt, rng.uniform(.77, 1.12), 1.15 if i == 0 else .64)
    finish('QueenCharge', x, 2.13)

    x = buf(.79)
    stamp(x, 0, .72, 1.13)
    put(x, .009, breakage(9, .54, .56), .92)
    put(x, .061, cut('Grumble.wav', .101, .68, .51), .98)
    put(x, .115, cut('gravel', 0, .58, .54), .72)
    finish('QueenHalt', x, 1.92)


if __name__ == '__main__':
    swipe()
    brood()
    charge()
