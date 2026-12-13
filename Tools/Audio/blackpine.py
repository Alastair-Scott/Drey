"""The hollow and the first turn. Dry sources except for distant birds."""
from sound import (SR, TAU, band, buf, cue, fade, frames, level, loop, noise, np,
                   peak, put, ring, rng, signal, smooth, source, speed, time)


def forest():
    d = 34
    air = buf(d, True)
    swell = 1 + .32*smooth(d, 2) + .12*smooth(d, .44)
    common = .62*noise(d, 60, 235) + .33*noise(d, 210, 600)
    for channel in air.T:
        wind = .5*noise(d, 100, 430) + .24*noise(d, 420, 1260)
        needles = .19*noise(d, 1400, 6700) * (1 + .52*smooth(d, .24) + .18*smooth(d, .04))
        channel[:] = (common + wind + needles)*swell*(1 + .28*smooth(d, 1.7))
        for _ in range(108):
            rustle = speed(source('leaves02'), rng.uniform(.39, 1.22))
            put(channel, rng.uniform(0, d), fade(rustle, .032, .07), rng.uniform(.2, 1.1))
    cue('Wilds', 'Canopy_Loop', loop(air, 3), -29)

    # Three independently drifting ribbons of water behind the foreground splashes.
    creek = .24*noise(21, 170, 1200) + .16*noise(21, 1300, 4600)
    for i, (pitch, gain) in enumerate([(.54, .28), (1.16, .52), (.79, .32)], 1):
        flow = loop(speed(source(f'loop_water_0{i}'), pitch), .37)
        creek += np.resize(level(flow, 0), len(creek))*gain*(1+.25*smooth(21, .62))
    cue('Wilds', 'Creek_Loop', loop(band(creek, 94, 8250), 2), -25)

    birds = source('birds-isaiah658_0.ogg')
    for i, (start, pitch) in enumerate([(0, .88), (10, .74), (20, 1.02)], 1):
        song = band(speed(birds[frames(start):frames(start+5)], pitch), 550, 5400)
        impulse = noise(.86, 300, 4300) * np.exp(-time(.86)/.18)
        air = signal.fftconvolve(song, impulse/np.linalg.norm(impulse))
        put(air, 0, song, .58)
        cue('Wilds', f'Birds_0{i}', fade(air, .65, 1))

    t = time(2.6)
    flex = noise(2.6, 175, 490) * .19
    for freq in (117, 189, 385, 482, 1050):
        flex += noise(2.6, freq, freq*1.055)*.19
    flex *= (1+.64*smooth(2.6, .037)) * (1+.8*np.sin(TAU*(7*t+2*t**2)))
    cue('Wilds', 'PineCreak', flex * np.sin(np.pi*t/2.6)**3)


def mouth(start, d, ratio):
    grain = source('RabbitEating.wav')[frames(start):frames(start+d*ratio)]
    return peak(fade(speed(grain, ratio), .002, .012))


def movement():
    for i in range(4):
        step = buf(.73)
        boot = speed(source(['leaves01','gravel','leaves02','leaves01'][i]), [.88, 1.16, .92, 1.12][i])
        put(step, 0, boot, .8)
        put(step, .012, noise(.4, 58, 194)*np.exp(-time(.4)/.065), .25)
        put(step, .029, ring(.48, 64+i*3, .049, 1.34), .5)
        put(step, .08+i*.01, mouth(1.4+i*1.42, .23, .68), .18)
        cue('Crew', f'ForestStep_0{i+1}', step)

    kit = buf(.46)
    for at, p in [(0,1),(.035,1.4),(.14,.89),(.197,1.16)]:
        for f in (510, 1383, 3187, 4512):
            put(kit, at, ring(.21, f*p, .014), .34)
        put(kit, at, mouth(4+at, .115, 1.3))
    cue('Crew', 'Harness', kit)
    for i, start in enumerate([.69, 4.25, 8.2], 1):
        cue('Nibbler', f'Forage_0{i}', mouth(start, 1.18, 1.08))
    flee = buf(1.1)
    for i, at in enumerate([0,.035,.12,.183,.265,.306,.444,.487,.592,.655,.77]):
        put(flee, at, mouth(2+i*.33,.105,1.25), .9-.058*i)
        put(flee, at, ring(.14, 196+i*5, .016, 1), .3)
    put(flee, .16, source('leaves02'), .46)
    cue('Nibbler', 'Flee', flee)


def cry(d, hz, contour, rasp):
    """Unsteady voiced excitation through three narrow mouth resonances."""
    t = time(d)
    pitch = hz*np.interp(t, np.linspace(0, d, len(contour)), contour)
    pitch *= 1 + .043*smooth(d, .004) + .022*np.sin(TAU*36*t)
    phase = TAU*np.cumsum(pitch)/SR
    voice = np.sin(phase + .62*np.sin(phase) + rasp*.83*np.sin(.486*phase))
    throat = np.tanh(2*voice + rasp*.65*noise(d, 280, 5800))
    y = .31*throat
    for f, weight in [(hz*1.1,.57), (hz*2.16,.51), (hz*3.6,.24)]:
        y += weight * band(throat, f*.73, f*1.26)
    return peak(fade(y*(1+.31*smooth(d,.012)), d*.09, d*.43))


def chatter(pitch, times):
    out = buf(times[-1]+.19)
    for i, at in enumerate(times):
        d = .127 if i == 0 else rng.uniform(.058, .098)
        bark = cry(d, pitch*rng.uniform(.9,1.08), [.63,1.13,1.07,.82,.68], .76)
        put(out, at, bark, 1 if not i else rng.uniform(.44,.84))
        put(out, at+.005, mouth(3+i*.19, .072, 1.8), .29)
    return out


def fracture():
    out = buf(1.39)
    for at, index, pitch, gain in [(0,5,1.13,1), (.19,9,1.54,.48), (.31,2,.84,.83),
                                   (.62,7,.72,1.12), (.75,5,1.47,.57), (1.0,10,1.1,.52)]:
        crack = source(f'Deep Break {index}')
        start = max(0, np.argmax(abs(crack)>.12)-85)
        put(out, at, fade(speed(crack[start:], pitch), .0004, .055), gain)
        put(out, at, mouth(.61+at*5,.2,pitch*.43), .28)
        put(out, at, noise(.19, 62, 250)*np.exp(-time(.19)/.051), .17)
    put(out, .16, speed(source('slime_04'), .43), .47)
    return np.tanh(1.42*out)


def snarl(start, d, ratio, low=False):
    clip = source('monster-snarls-2_0.ogg' if low else 'monster-snarl-attack.ogg')
    return peak(fade(speed(clip[frames(start):frames(start+d*ratio)],ratio),.012,.058))


def nibblers():
    for i, (pitch, times) in enumerate([(1470,[0,.18,.267,.349,.424]), (1290,[0,.235,.421]),
                                       (1660,[0,.129,.221,.305,.386,.482,.61])],1):
        call = chatter(pitch, times)
        cue('Nibbler', f'Chitter_0{i}', call)
        # Preserve the animal's rhythm under a second, much larger throat.
        corrupt = buf(1.08)
        put(corrupt, 0, speed(call,.88), .65)
        put(corrupt, .028, speed(call,.48), .54)
        put(corrupt, .14, cry(.89, 322+i*19,[1.5,.79,1.28,1.04,.6,.48],1.06), .32)
        put(corrupt, .07, snarl(.08,.89,1.53+.1*i), 1.4)
        tremor = .77 + .23*np.sin(TAU*(29*time(1.08)+smooth(1.08,.085)))
        cue('Nibbler', f'Rattle_0{i}', np.tanh(2*corrupt)*tremor)
        if i == 1:
            twist = buf(1.05)
            put(twist, 0, call, .74)
            put(twist, .047, corrupt, 1.07)
            put(twist, .43, speed(source('slime_04'), .87), .31)
            cue('Nibbler', 'TurnRattle', np.tanh(twist*1.82))
        leap = buf(.84)
        put(leap, 0, cry(.52, 607+i*24,[.52,.77,1.38,1.39,1.16,.86,.53],.98), .46)
        put(leap, .024, cry(.63, 238+i*12,[.72,1.4,1.45,1.1,.59,.4],1.2), .43)
        put(leap, 0, snarl(3.32,.73,1.36+.17*i), 1.69)
        put(leap, .043, snarl(.08,.62,2.21-.13*i), .86)
        put(leap, .01, fade(noise(.49, 140, 1450),.17,.31), .3)
        put(leap, .17, speed(source('leaves01'), 1.05), .4)
        cue('Nibbler', f'Pounce_0{i}', np.tanh(1.6*leap), preview=True)
    cue('Nibbler', 'TurnCracks', fracture())
