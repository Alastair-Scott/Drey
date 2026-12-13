"""Original combat palette. Run as a standalone process for a fixed noise seed."""
from sound import (SR, TAU, band, bank, buf, cue, fade, frames, level, noise, np,
                   put, ring, rng, signal, smooth, time)


def sweep(d, hz, decay, modulation=0, ratio=1.3):
    """Exponential pitch fall, with inharmonic sidebands which die away first."""
    t = time(d)
    phase = TAU * np.cumsum(np.geomspace(*hz, len(t))) / SR
    fm = modulation * np.sin(ratio * phase) * np.exp(-2*t/decay)
    return fade(np.sin(phase + fm) * np.exp(-t/decay), .0005, .008)


def puff(d, lo, hi, decay, attack=.001):
    return fade(noise(d, lo, hi) * np.exp(-time(d)/decay), attack, .01)


def shock(d, root, decay):
    return (ring(d, root, decay, 3.6) + .47*ring(d, 1.93*root, .61*decay, 2.8)
            + .64*puff(d, 85, 455, decay*.76) + .55*puff(d, 1600, 9400, .008))


def emit(name, x, drive=1.1):
    # Soften isolated peaks before the shared high-pass and PCM headroom pass.
    cue("Combat", name, np.tanh(x * drive))


def shot(role, take):
    # Single event per gameplay callback. Let the report settle before the next pulse.
    f = rng.uniform(.94, 1.06)
    if role == "Lead":
        x = shock(.24, 99*f, .038)
        x += .84*sweep(.24, (1920*f, 41), .042, 3.1, 1.84)
        put(x, .012, puff(.13, 420, 2400, .023), .55)
        put(x, .045, ring(.17, 732, .028, -.5), .23)
    elif role == "Scout":
        x = shock(.61, 54*f, .12)
        x += .94*puff(.61, 140, 1600, .071) + .43*puff(.61, 2200, 8200, .043)
        # Several detuned voices spreading into a wide, tearing fan.
        for i in range(7):
            put(x, .003*i, sweep(.25, (rng.uniform(470, 1650), 48+i*10), .073, 3, 1.46), .4)
        put(x, .185, puff(.28, 290, 4300, .064, .033), .26)
        put(x, .272, sweep(.13, (185, 870), .047, 4), .36)
        put(x, .32, shock(.18, 142, .019), .24)
    elif role == "Heavy":
        x = shock(.177, 68*f, .046) * 1.32
        x += .75*puff(.177, 300, 1230, .029)
        x += .65*sweep(.177, (520*f, 39), .034, 6.1, 3.73)
        put(x, .037, ring(.12, 148, .019, 1.7) + puff(.12, 970, 4600, .009), .59)
    else:
        x = shock(.32, 127*f, .031)*.78
        x += .86*sweep(.32, (1190, 110), .084, 1.7, 2.01)
        put(x, .016, sweep(.27, (410*f, 1320), .052, .5), .45)
        put(x, .081, ring(.23, 988, .045, -.34), .19)
    # Short, diffuse forest return. Mono leaves listener positioning to the game.
    room = noise(.22, 250, 3900) * np.exp(-time(.22)/.054)
    room[:frames(.024)] = 0
    body = np.tanh(x*1.34)
    put(body, 0, signal.fftconvolve(body, room / np.linalg.norm(room)), .22)
    emit(f"{role}_0{take}", body, 1.12)


def feedback():
    for crit in (False, True):
        x = buf(.245 if crit else .129)
        # Leave the onset of the shot clear. Sharp bone-like tick, bright split harmonic.
        put(x, .025, puff(.08, 2500, 8400, .008), .64)
        put(x, .029, ring(.09, 537, .013, 1.93), .61)
        put(x, .033, ring(.08, 2340, .016, -.23), .42)
        if crit:
            for at, hz in [(.046, 1460), (.081, 2190)]:
                put(x, at, fade(ring(.155, hz, .04, -.12)), .76)
                put(x, at, puff(.08, 1800, 7200, .012), .28)
        emit("Critical" if crit else "Hit", x, 1.7)
    x = buf(.94)
    put(x, 0, shock(.16, 183, .022), .49)
    put(x, .045, puff(.42, 2200, 7600, .113, .023), .3)
    for at, hz in [(.09, 415), (.216, 622.25), (.327, 830)]:
        for mult, gain in [(1, .53), (2.004, .15), (3.01, .065)]:
            put(x, at, fade(ring(.57, hz*mult, .137, -.18), .007), gain)
    emit("Medkit", x, 1.47)


def throat(d, notes, formants, rough, attack=.02, release=.076):
    """Excite three vocal resonances with uneven glottal pulses and turbulent air."""
    t = time(d)
    f0 = np.interp(t, np.linspace(0, d, len(notes)), notes)
    f0 *= 1 + .053*smooth(d, .014) + .021*np.sin(TAU*t*31)
    phase = TAU*np.cumsum(f0)/SR
    folds = np.tanh(2.6*np.sin(phase + rough*np.sin(.517*phase)) + .7*np.sin(.49*phase))
    folds += rough*.85*noise(d, 230, 6500)
    out = .36*folds
    for hz, gain in zip(formants, (1, .77, .49)):
        out += gain*level(band(folds, hz*.81, hz*1.17), 0)
    tremolo = 1 + .27*smooth(d, .028) + .16*np.sin(TAU*(t*19+1.8*t*t))
    return fade(level(out*tremolo, -8), attack, release)


def bubbles(d, count, pitch):
    x = buf(d)
    for at in rng.uniform(0, d-.035, count):
        hz = pitch*rng.uniform(.52, 2.1)
        put(x, at, sweep(.078, (hz, hz*2.5), rng.uniform(.007, .031), .45), rng.uniform(.13, .55))
    return fade(x)


def voices():
    for i in range(1, 4):
        f = rng.uniform(.86, 1.17)
        x = throat(.47, np.array([355, 710, 281, 146, 86])*f, (720, 1730, 3600), .71, .006, .16)
        put(x, .112, puff(.23, 610, 8400, .047), .32)
        put(x, .154, shock(.18, 174, .022), .42)
        emit(f"Bite_0{i}", x, 1.55)

    x = buf(.72)
    for at, d, notes in [(0, .181, [561, 1210, 877]), (.215, .505, [447, 715, 997, 1250, 573])]:
        put(x, at, throat(d, notes, (1040, 2370, 3820), .32, .006, .068), 1.14)
        put(x, at, throat(d, np.array(notes)*.489, (640, 1670, 2860), .56), .47)
    emit("SpringCry", x, 1.48)
    x = throat(.69, [198, 322, 390, 180, 95], (531, 1140, 2200), .83, .006, .31)
    put(x, 0, shock(.25, 117, .045), .58)
    put(x, .028, puff(.59, 240, 5100, .21, .082), .47)
    emit("SpringFlight", x)
    x = shock(.51, 69, .083)
    put(x, .022, puff(.39, 230, 5600, .09), .52)
    put(x, .061, throat(.33, [310, 179, 82], (422, 925, 2010), .95), .74)
    emit("SpringLand", x, 1.31)

    x = buf(1.59)
    for i, at in enumerate([0, .31, .54]):
        put(x, at, shock(.26, 70+14*i, .058), .69)
        put(x, at, ring(.24, 734+111*i, .052, .21), .41)
    put(x, .081, throat(.56, [86, 120, 75], (235, 556, 1300), .76), .85)
    put(x, .61, throat(.97, [76, 107, 148, 133, 169, 91], (320, 730, 1220), .59, .064), 1.18)
    emit("BulwarkCall", x, 1.45)
    x = throat(1.5, [131, 84, 96, 62], (195, 511, 980), 1.2)
    for i in range(9):
        at = i*.171
        put(x, at, shock(.21, 64+i%2*21, .045), .77)
        put(x, at+.036, puff(.13, 460, 3200, .024), .39)
    emit("BulwarkRush", x, 1.14)
    x = shock(.69, 48, .148) + .85*puff(.69, 150, 1950, .076)
    for at in [.017, .044, .11, .197]:
        put(x, at, shock(.39, rng.uniform(88, 152), .045), .54)
    put(x, .1, throat(.56, [126, 89, 44], (317, 618, 1440), .9), .64)
    emit("BulwarkStop", x, 1.21)

    x = bubbles(1.11, 79, 576)
    put(x, .005, throat(.42, [148, 227, 165], (474, 1100, 1950), .32), .91)
    put(x, .43, throat(.64, [180, 263, 310, 512], (547, 1320, 3200), .41), .93)
    put(x, .53, fade(puff(.57, 1700, 7400, 1.5, .43)), .31)
    emit("GallnutCall", x, 1.46)
    x = puff(.58, 1300, 8900, .127)*.66 + bubbles(.58, 57, 368)
    put(x, 0, sweep(.28, (708, 53), .073, 2.2), .83)
    put(x, .017, throat(.38, [262, 118, 71], (310, 740, 1690), 1), .96)
    emit("GallnutCast", x, 1.35)
    t = time(6)
    x = (bubbles(6, 290, 447) + noise(6, 1800, 7600)*(.4+.16*smooth(6, .063)))
    x *= .19 + .76*np.exp(-t/.31)
    put(x, 0, shock(.47, 102, .067), .7)
    put(x, .025, bubbles(.38, 82, 1170), .78)
    emit("AcidPool", fade(x, .001, .4), 1.13)

    x = buf(2.26)
    put(x, 0, throat(.63, [51, 69, 94], (190, 497, 1040), .79, .15), .67)
    for f, gain in [(1, 1), (.502, .67), (2.25, .39)]:
        put(x, .63, throat(1.54, np.array([73, 128, 147, 102, 62, 43])*f,
                            (280, 615, 1600), .82, .031, .36), gain)
    put(x, 1.51, shock(.72, 46, .185), 1.1)
    put(x, 1.55, puff(.68, 94, 2480, .19), .65)
    emit("QueenRoar", x, 1.42)


if __name__ == "__main__":
    for role in ("Lead", "Scout", "Heavy", "Medic"):
        for take in range(1, 4):
            shot(role, take)
    feedback()
    voices()
    print(f"Rendered {len(bank)} original combat cues")
