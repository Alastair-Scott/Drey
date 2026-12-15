"""Render the crew's mechanical foley and distant Freight Pad call from local CC0 takes."""

from combat import cut, growl, roar, weight
from sound import OUT, band, bank, buf, cue, fade, frames, noise, np, put, ring, rng, signal, time, write


def clack(x, at, rate, gain):
    # Short, dry contacts with a hollow body and a little spring chatter.
    put(x, at, cut('Steel.wav', .327, .079, rate, 580, 13200, .0004, .067), gain * .47)
    put(x, at, fade(noise(.022, 520, 13500) * np.exp(-time(.022) / .0021), .0001, .01), gain * .98)
    put(x, at, cut('wood02', .022, .104, rate, 115, 4500, .0006, .066), gain * .73)
    put(x, at + .004, weight(.095, 186 * rate, .022), gain * .46)
    for hz, delay in [(793, .0), (1562, .0005), (2766, .001), (3657, .015)]:
        put(x, at + delay, ring(.127, hz * rate, .018 if hz < 900 else .033, .01), gain * .162)


def scrape(x, at, d, rate):
    # Uneven teeth moving over a textured surface, surrounded by soft cloth noise.
    grit = cut('gravel', .064, d, rate, 620, 11300, .011, .034)
    put(x, at, grit, .25)
    put(x, at, fade(noise(d, 340, 4800), d * .32, d * .42), .039)
    for i in range(9):
        t = at + d * (.15 + .72 * (i / 8)**.79)
        put(x, t, ring(.048, (2900 - i * 164) * rate, .0058), .22)
        put(x, t, cut('Steel.wav', .589, .034, rate * rng.uniform(1.1, 1.6),
                      1080, 11000, .0007, .027), rng.uniform(.12, .37))


def reloads():
    # Distinct opening rhythms. Only a confirmed finish plays the matching closure.
    for role, rate, length in [('Lead', 1., .67), ('Heavy', .67, 1.06), ('Medic', 1.31, .49)]:
        x = buf(length)
        clack(x, .005, rate * 1.21, .76)
        scrape(x, .043, .132 / rate, rate)
        clack(x, .185 / rate, rate, .99)
        clack(x, .213 / rate, rate * .84, .51)
        put(x, .218 / rate, cut('leaves02', .02, .26 / rate, rate, 450, 6200, .052, .106), .36)
        if role == 'Heavy':
            for i in range(5):
                clack(x, .39 + i * .081, .74 + i * .09, .56 - i * .066)
        elif role == 'Medic':
            put(x, .181, fade(noise(.295, 750, 5500) * np.exp(-time(.295) / .11), .013, .12), .17)
        else:
            clack(x, .41, 1.17, .49)
        cue('Crew', 'Reload' + role, np.tanh(1.8 * x))

        x = buf(.38 / rate)
        clack(x, .002, rate * .81, 1.21)
        scrape(x, .066 / rate, .098 / rate, rate * 1.14)
        clack(x, .173 / rate, rate * .98, 1.14)
        clack(x, .207 / rate, rate * 1.23, .55)
        cue('Crew', 'Lock' + role, np.tanh(1.96 * x))

    x = buf(.239)
    clack(x, .003, 1.49, .83)
    scrape(x, .016, .069, 1.28)
    clack(x, .09, .96, 1.24)
    cue('Crew', 'LockScout', np.tanh(1.73 * x))


def approach():
    x = buf(3.18)
    put(x, 0, growl(.53, 'Grumble')[::-1], .57)
    put(x, .24, roar(.057, 1.92, .41), .95)
    put(x, .33, roar(2.84, 2.32, .43, True), 1.29)
    put(x, .37, cut('Shriek.wav', .015, 2.37, .32, 210, 3400, .24, .93), .87)
    put(x, .42, weight(.92, 49, .37), .57)
    put(x, 1.49, roar(4.88, 1.62, .48, True), .83)
    x = np.tanh(2.3 * (x + .78 * band(x, 640, 3100)))

    # One return off the steel canopy, two later returns from the valley and a diffuse tail.
    ir = fade(noise(1.91, 100, 2850) * np.exp(-time(1.91) / .49), .084, .5)
    ir *= .88 / np.sqrt(np.sum(ir**2))
    for delay, gain in [(0, 1), (.082, .42), (.347, .28), (.598, .17)]:
        ir[frames(delay)] += gain
    call = signal.fftconvolve(fade(x, .05, .38), ir)
    cue('Matriarch', 'QueenApproach', band(call, 51, 4270))


if __name__ == '__main__':
    reloads()
    approach()
    preview = buf(16.2)
    for offset, role, interval in [(.15, 'Lead', 1.8), (4.2, 'Heavy', 4.2), (9.2, 'Medic', 1.3)]:
        put(preview, offset, bank['Reload' + role], .45)
        put(preview, offset + interval, bank['Lock' + role], .56)
    for i in range(3):
        put(preview, 2.65 + .5 * i, bank['LockScout'], .46)
    put(preview, 11., bank['QueenApproach'], .83)
    write(OUT / 'Field.wav', preview)
