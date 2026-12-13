"""Render source waves and two local listening perspectives from the mission timings."""
import json
import blackpine
import score
import palette
from sound import (OUT, ROOT, bank, buf, fade, frames, noise, np, peak,
                   put, rng, signal, time, write)


# Match the 78 m warning line at 5 m/s and the replicated phase clock.
WATCH = 15.6
TURN = json.loads((ROOT / 'Docs/Blackpine/encounters.json').read_text(encoding='utf-8-sig'))['turn']
CRACK, RATTLE = TURN['changeAt'], TURN['rattleAt']
BREATH = 3.38
RESTORE, LAUNCH = TURN['restoreAt'], TURN['attackAt']


def opening(route):
    watch = WATCH
    t = time(25)
    side = -1 if route == 'Ridge' else 1
    forest = bank['Canopy_Loop'][:len(t)].copy()
    flow = np.resize(bank['Creek_Loop'], len(t))
    water = np.interp(t, [0,5,12], [.12,.21,.74 if side > 0 else .035])
    put(forest, 0, flow * water, pan=.52)
    put(forest, .12, bank['Birds_01'], .32, -.68)
    put(forest, 6.6, bank['Birds_02'], .24, .72)
    put(forest, 10.1, bank['PineCreak'], .22 if side < 0 else .085, -.51)
    put(forest, 12.9, bank['Birds_03'], .17, -.75)
    put(forest, 21, bank['Birds_01'], .12, .56)
    duck = np.interp(t-watch, [0,.24,RESTORE,RESTORE+1.35], [1,.18,.18,1])
    scene = forest*duck[:,None]
    close = buf(25, True)
    for i, at in enumerate([.43,1.04,1.62,2.19,3.31,3.86,4.38,4.93,5.48,6.01,6.54,7.08,
                            7.62,8.16,8.72,9.26,9.8,10.36,10.91,11.44,11.98,12.55,13.14,
                            13.76,14.33,15.02,15.38,16.07,16.73,17.56,18.24,20.71,21.02,21.38,21.74,22.2]):
        put(scene, at, bank[f'ForestStep_0{(i*3+i//5)%4+1}'], rng.uniform(.11,.18)*max(.4, duck[frames(at)]), (-1)**i*.16)
        if i%3 == 1:
            put(scene, at+.06, bank['Harness'], .045*duck[frames(at)], .25)

    for at, name, gain, pan in [
        (.6,'Forage_01',.27,-.38),(1.79,'Chitter_01',.23,-.33),(2.48,'Flee',.44,-.75),
        (3.42,'Forage_02',.18,.31),(4.21,'Chitter_02',.14,.48),(4.84,'Flee',.3,.78),
        (8.51,'Chitter_03',.066,side*.65),(9.35,'Flee',.16,side*.74),
        (13.43,'Forage_03',.21,.16),(14.85,'Chitter_01',.21,.13),
        (watch+CRACK,'TurnCracks',.85,.13),
        (watch+RATTLE,'TurnRattle',.45,.13),
        (watch+BREATH,'TurnBreath',.36,.13),
        (watch+LAUNCH,'Pounce_01',.73,.092),
        (20.89,'Flee',.6,-side*.6),(21.75,'Rattle_02',.3,-side*.68)]:
        put(close, at, bank[name], gain, pan)

    scene += close
    for i in range(2):
        ir = noise(1.16, 230, 4400)*np.exp(-time(1.16)/.212)
        ir[:frames(.041)] = 0
        put(scene[:,i], 0, signal.fftconvolve(close.mean(axis=1), ir/np.linalg.norm(ir)), .32)
    write(OUT / f'Blackpine_{route}.wav', .84*peak(fade(scene,.38,1.55)))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    blackpine.forest()
    blackpine.movement()
    blackpine.nibblers()
    palette.turn_breath()
    opening('Creek')
    opening('Ridge')
    palette.machinery()
    palette.brood()
    palette.orbit()
    palette.reel()
    score.score()
    palette.effects()
    print(f'{len(bank)} waves. Auditions in {OUT}')

