"""Render the Blackpine combat palette from the CC0 field recordings."""
from sound import (SR, band, bank, buf, cue, fade, frames, noise, np, peak,
                   put, ring, rng, smooth, source, speed, time)


def cut(name, start, duration, rate=1, lo=50, hi=14500, attack=.001, release=.036):
    """All edit points are in source seconds. Duration is in playback seconds."""
    x = source(name)[frames(start):frames(start+duration*rate)]
    return peak(fade(band(speed(x, rate), lo, hi), attack, release))


def finish(name, x, drive=1.65):
    cue('Combat', name, np.tanh(drive*x))


def weight(d, hz, decay):
    # A short low-frequency layer gives small speakers a second harmonic.
    return fade((ring(d, hz, decay, 1.1) + .48*ring(d, 1.91*hz, decay*.61, .6))
                * np.exp(-time(d)/.23), .002, .04)


def metal(d, rate=1):
    return cut('Steel.wav', .302, d, rate, 105, 9500)


def wet(d, rate=1, start=6.60):
    return cut('Wet.wav', start, d, rate, 160, 12500)


def breakage(index, rate, d):
    name = f'Deep Break {index}'
    start = max(0, np.argmax(abs(source(name)) > .12) - 85)
    return cut(name, start/SR, d, rate, 95, 13000)


def shot(role, i):
    # Isolate one close transient. The distant reflection is from the final event
    # in each outdoor take, so a single button press never plays a second report.
    boom = [.265, 2.312, 3.689][i]
    crack = [.235, .937, 1.659][i]
    thump = [.146, .839, 1.554][i]
    rate = [1, .965, 1.035][i]
    if role == 'Scout':
        x = buf(.84)
        put(x, 0, cut('Timber.wav', .96*i, .81, .85*rate), 1.28)
        put(x, .008, cut('Valley.wav', .95*(i%2), .76, .86*rate), .76)
        put(x, .002, weight(.52, 58*rate, .125), .56)
        put(x, .021, metal(.47, .74*rate), .20)
        put(x, .267, cut('Steel.wav', .647, .13, 1.7*rate, 950), .14)
        put(x, .386, metal(.17, 2.3*rate), .14)
        tail, gain = .76, .36
    elif role == 'Lead':
        x = buf(.43)
        put(x, 0, cut('Outdoor.wav', [.268, .367, .458][i], .085, .94), 1.22)
        put(x, .003, cut('Crack.wav', crack, .25, rate), .69)
        put(x, .004, weight(.24, 94*rate, .055), .40)
        put(x, .031, metal(.15, 1.6*rate), .18)
        tail, gain = .40, .24
    elif role == 'Heavy':
        x = buf(.38)
        put(x, 0, cut('Thump.wav', thump, .35, .74*rate), 1.14)
        put(x, .004, cut('Boom.wav', boom, .21, .87*rate), .56)
        put(x, 0, cut('Valley.wav', .95*(i%2), .35, 1.05*rate), .88)
        put(x, .005, weight(.28, 66*rate, .066), .52)
        put(x, .018, metal(.24, 1.08*rate), .31)
        tail, gain = .35, .19
    else:
        x = buf(.38)
        put(x, 0, cut('Crack.wav', crack, .30, 1.07*rate, 65, 5100), .68)
        put(x, .002, weight(.23, 111*rate, .043), .33)
        put(x, 0, cut('Snap.wav', .09*i, .078, .98*rate, 70, 6600), 1.23)
        put(x, .024, cut('Steel.wav', .653, .12, 2.14*rate, 830), .17)
        tail, gain = .35, .19
    put(x, .031, cut('Outdoor.wav', [1.134, 6.69, 1.14][i], tail,
                     rate*.90, 175, 4900, .009, .115), gain)
    finish(f'{role}_0{i+1}', x, 2.15)


def feedback():
    for critical in [False, True]:
        x = buf(.32 if critical else .17)
        put(x, .026, wet(.21, 1.14 if critical else 1.43), 1.16)
        put(x, .027, breakage(5, 1.35, .14), .64)
        if critical:
            put(x, .069, breakage(7, .79, .24), 1.05)
            put(x, .09, wet(.20, .79, 1.46), .74)
        finish('Critical' if critical else 'Hit', x)
    x = buf(.88)
    put(x, 0, metal(.15, 2.2), .78)
    put(x, .053, fade(noise(.58, 1800, 8600)*np.exp(-time(.58)/.23), .028, .17), .25)
    put(x, .36, cut('Steel.wav', .65, .25, 1.65, 470), .48)
    put(x, .405, fade(ring(.46, 640, .095), .012), .11)
    finish('Medkit', x)


def growl(rate=1, name='Snarl'):
    return cut(name+'.wav', .012, .69/rate, rate, 65, 9500, .007)


def roar(start, d, rate, low=False):
    name = 'monster-snarls-2_0.ogg' if low else 'monster-snarl-attack.ogg'
    return cut(name, start, d, rate, 55, 8500, .013, .072)


def voices():
    for i, name in enumerate(['Snarl', 'Growl', 'Grumble']):
        x = buf(.48)
        put(x, 0, growl(1.64+i*.12, name), .94)
        put(x, .017, roar(3.31, .40, 1.44+.09*i), .64)
        put(x, .149, wet(.21, 1.36, [6.60, 1.46, 12.46][i]), .53)
        put(x, .143, breakage([5, 9, 2][i], 1.52, .24), .68)
        finish(f'Bite_0{i+1}', x)

    x = buf(.72)
    for at, duration, pitch in [(0, .185, 1.03), (.215, .505, .81)]:
        put(x, at, cut('Shriek.wav', .045, duration, pitch, 530, 7600, .006, .052), .86)
        put(x, at, roar(3.36, duration, pitch*1.62), 1.04)
        put(x, at, fade(growl(1.31, 'Growl')[:frames(duration)], .01, .05), .45)
    finish('SpringCry', x, 1.82)
    x = buf(.69)
    put(x, 0, growl(1.14), .9)
    put(x, .018, fade(noise(.61, 145, 3200), .12, .46), .19)
    put(x, 0, cut('leaves01', 0, .39, .77), .55)
    finish('SpringFlight', x)
    x = buf(.52)
    put(x, 0, weight(.38, 71, .085), .74)
    put(x, .004, breakage(2, .67, .46), .96)
    put(x, .018, cut('gravel', 0, .47, .61), .95)
    put(x, .03, growl(1.14, 'Grumble'), .7)
    finish('SpringLand', x)

    x = buf(1.59)
    for i, at in enumerate([0, .31, .54]):
        put(x, at, metal(.42, .83+.12*i), .78)
        put(x, at, weight(.26, 65+i*9, .08), .41)
    put(x, .04, growl(.54, 'Growl'), .96)
    put(x, .52, roar(.066, 1.07, .72), 1.13)
    put(x, .63, growl(.69), .98)
    finish('BulwarkCall', x + .62*band(x, 650, 3900), 2.38)
    x = buf(1.5)
    put(x, 0, roar(4.16, 1.5, .91, True), .8)
    for i in range(9):
        at = i*.171
        put(x, at, weight(.22, 61+i%2*17, .064), .61)
        put(x, at, cut('gravel', 0, .25, rng.uniform(.54, .85)), .73)
        put(x, at+.014, metal(.29, rng.uniform(.97, 1.43)), .46)
    finish('BulwarkRush', x)
    x = buf(.94)
    put(x, 0, metal(.92, .69), 1.28)
    put(x, 0, weight(.72, 52, .145), .77)
    put(x, .027, breakage(7, .58, .81), .72)
    put(x, .092, growl(.47, 'Grumble'), .59)
    finish('BulwarkStop', x)

    x = buf(1.11)
    put(x, 0, roar(.28, 1.08, 1.38, True), .93)
    put(x, .015, wet(1.04, .68, 12.23), .92)
    put(x, .38, growl(1.06, 'Grumble'), .76)
    put(x, .42, cut('slime_04', 0, .64, .59), .81)
    put(x, .45, fade(noise(.64, 980, 6300), .54, .06), .14)
    finish('GallnutCall', x + .44*band(x, 700, 3400), 2.10)
    x = buf(.58)
    put(x, 0, cut('splash_03', .025, .57, .88), 1.02)
    put(x, 0, wet(.52, .93), .82)
    put(x, .01, growl(1.22), .74)
    finish('GallnutCast', x)
    x = buf(6)
    put(x, 0, cut('splash_03', .022, 1.22, .56), 1.05)
    put(x, .026, wet(.94, .84), .77)
    put(x, .074, cut('slime_04', 0, .79, .54), .74)
    fizz = noise(6, 1700, 7250)*(.091+.048*smooth(6, .068))
    x += fade(fizz*(.43+.69*np.exp(-time(6)/.55)), .026, .42)
    for at in rng.uniform(.33, 5.56, 26):
        put(x, at, wet(.25, rng.uniform(.78, 1.77), rng.uniform(12.25, 13.38)), rng.uniform(.06, .19))
    finish('AcidPool', fade(x, .001, .35))

    x = buf(2.26)
    put(x, 0, growl(.42, 'Grumble'), .85)
    put(x, .04, roar(.34, .79, .71, True), .84)
    put(x, .63, roar(.074, 1.60, .53), 1.06)
    put(x, .63, roar(3.31, 1.55, .51), .86)
    put(x, .71, cut('Shriek.wav', .01, 1.43, .36, 155, 3700, .18, .43), .38)
    put(x, 1.51, weight(.73, 48, .18), .74)
    put(x, 1.54, metal(.70, .52), .51)
    finish('QueenRoar', fade(x, .003, .23), 2.05)


if __name__ == '__main__':
    for role in ('Lead', 'Scout', 'Heavy', 'Medic'):
        for take in range(3):
            shot(role, take)
    feedback()
    voices()
    print(f'Rendered {len(bank)} combat cues')
