"""Mill, heavier enemies, and the four-second trip from orbit."""
from blackpine import cry, mouth, snarl
from score import drum, glass, note
from sound import (OUT, TAU, band, bank, buf, cue, fade, frames, loop, noise,
                   np, peak, put, ring, smooth, source, speed, time, write)


def metal(hz, decay):
    return sum(ring(1.6,hz*ratio,decay/ratio**.36, .009) / ratio**.61
               for ratio in (1,1.47,2.85,4.96,6.44))


def machinery():
    yard = buf(1.5)
    for i, at in enumerate((0,.13,.42,.56,.87,.93,1.02,1.13,1.23)):
        put(yard, at, speed(source('wood01'), .61+.057*i), .49)
        put(yard, at, mouth(i,.26,.58), .52)
    put(yard, .41, speed(bank['Flee'],1.06), .63)
    put(yard, .87, speed(bank['Chitter_03'],1.29), .54)
    cue('Mill','StackWarning', yard)

    turn = buf(1.7)
    for at in (0,.11,.365):
        put(turn, at, metal(230+90*at,.24), .51)
        put(turn, at, drum(78), .87)
    put(turn, .38, fade(noise(1.28, 380, 7300),.037,1.06), .24)
    cue('Mill','Relay', turn)
    t = time(13)
    wheel = noise(13, 53, 213)*.29 + noise(13, 650, 2600)*.079
    wheel += .22*np.sin(TAU*58*t)+.13*np.sin(TAU*117*t)+.05*np.sin(TAU*324*t)
    for at in np.arange(0,12.99,.75):
        put(wheel, at, metal(133,.18), .12)
    cue('Mill','Turbine_Loop', loop(wheel*(1+.19*np.sin(TAU*4*t)),1),-26)

    alarm = buf(4)
    for at in (0,.45,2,2.45):
        put(alarm, at, fade(np.tanh(1.6*ring(.34,690 if at%2==0 else 567,.31)),.026,.07))
    cue('Station','CoreAlarm_Loop', alarm,-26)


def brood():
    spring = buf(1.02)
    put(spring,0,source('wood03'),.65)
    put(spring,.083,cry(.64,883,[.46,.53,.92,1.24,1.46,1.62],.51),.69)
    put(spring,.19,snarl(3.46,.63,1.73))
    put(spring,.32,fade(noise(.62,350,4200),.16,.43),.19)
    cue('Brood','Springheel_Vault',spring, preview=True)
    spit = buf(1.12)
    put(spit,0,speed(source('slime_04'),.74))
    put(spit,.09,snarl(.22,.6,1.85,True),.68)
    put(spit,.46,speed(source('splash_03'),1.7),.97)
    put(spit,.49,fade(noise(.55,2100,8300),.013,.47),.27)
    cue('Brood','Gallnut_Spit',spit, preview=True)
    plates = buf(1.68)
    for at, f in [(0,138),(.22,183),(.59,116)]:
        put(plates,at,metal(f,.16),.65)
        put(plates,at,drum(50),.62)
        put(plates,at,speed(source('wood03'), .52),.8)
    put(plates,.31,snarl(1.65,1.29,.72),2)
    cue('Brood','Bulwark_Brace',plates, preview=True)
    queen = buf(3.92)
    put(queen,0,speed(bank['PineCreak'],.78),.49)
    put(queen,.12,speed(bank['TurnCracks'],.5),.58)
    put(queen,.48,snarl(.08,3.39,.56,True),1.36)
    put(queen,.61,snarl(3.39,2.13,.45),1.25)
    put(queen,.73,cry(2.92,164,[.51,1.13,1,1.57,1.42,.95,.78,.52],1.05),.62)
    put(queen,.63,drum(47),.72)
    cue('Brood','Matriarch_Breach',np.tanh(queen), preview=True)


def orbit():
    t = time(16)
    bay = buf(16,True)
    for channel in bay.T:
        air = .25*noise(16,245,1650) + .5*noise(16,63,288)
        channel[:] = air*(1+.31*smooth(16,1.12)) + .37*np.sin(TAU*t*note(38))
    for at, pitch in [(1.2,74),(2.14,81),(10,75)]:
        put(bay,at,glass(pitch,1.2),.76,.48-at/9)
    cue('Orbital','Bay_Loop',loop(bay,2),-30)
    for state, notes in [('Select',[62]),('Ready',[62,69]),('Unready',[69,62])]:
        button = buf(.57)
        for i, midi in enumerate(notes):
            put(button,i*.095,glass(midi+12,.108), .69)
            put(button,i*.095,bank['Harness'],.29)
        cue('Orbital',state,button)
    latch = buf(.86)
    put(latch,0,metal(249,.14),.74)
    put(latch,.048,drum(66))
    put(latch,.135,fade(noise(.71,530,6600),.041,.67),.36)
    cue('Orbital','PodLatch',latch)
    t = time(4)
    flight = buf(4,True)
    thrust = np.interp(t,[0,.26,.41,1.5,3.38,3.55],[0,.1,.56,.29,1,0])
    for channel in flight.T:
        channel[:] = thrust*(noise(4,40,190)*.7 + noise(4,248,1820)*.31 + noise(4,2000,7200)*.12)
        channel += .44*thrust*np.sin(TAU*(138*t-13*t**2))
    put(flight,.29,drum(52),2.1)
    for at in (.6,1.7,2.62):
        put(flight,at,bank['Harness'],.67,.36-at*.24)
    radio = fade(noise(1.24,620,3900),.12,.007)*(.67+.54*smooth(1.24,.025))
    put(flight,2.32,radio,.92,-.36)
    put(flight,3.735,drum(48),2.8)
    put(flight,3.74,metal(114,.062),1.57)
    cue('Orbital','Descent', fade(np.tanh(flight*.77),.02,.086))

    demo = buf(11,True)
    put(demo,0,fade(bank['Bay_Loop'][:frames(7)],.48,1.07))
    for at, name, gain in [(2,'Select',.29),(3.12,'Ready',.34),(4.35,'Unready',.29),
                           (5.4,'Ready',.37),(6.71,'PodLatch',.79),(7,'Descent',1)]:
        put(demo,at,bank[name],gain)
    write(OUT/'Orbital.wav',.84*peak(demo))


def reel():
    montage = buf(17,True)
    for at, key, pan in [(0,'StackWarning',-.57),(1.5,'Rattle_03',.47),(2.53,'Pounce_02',-.29),
                        (4,'Springheel_Vault',-.68),(5.7,'Gallnut_Spit',.66),
                        (7.35,'Bulwark_Brace',-.32),(9.72,'Relay',.24),(12,'Matriarch_Breach',0)]:
        put(montage,at,bank[key],1,pan)
    write(OUT/'Mill_to_Pad.wav',.82*peak(montage))



def turn_breath():
    """A slow draw of air between the last throat click and the launch."""
    t = time(1.18)
    wind = np.random.default_rng(49).normal(size=len(t))
    breath = band(wind, 345, 1380) + .26*band(wind, 1970, 5100)
    envelope = np.interp(t, [0,.2,.29,.47,.62,.96,1.09,1.18], [0,.37,.14,.65,.46,1,.29,0])
    x = breath * envelope * (.78+.22*np.sin(TAU*(7*t+4*t*t)))
    put(x, .04, snarl(.28,1.1,.85,True)[::-1], .58)
    put(x, .35, mouth(3.12,.36,.54), .31)
    put(x, .87, mouth(5.6,.23,.72), .34)
    cue('Nibbler','TurnBreath',fade(x,.06,.096))


def effects():
    # All oscillators and filtered noise. The two pitch sweeps cross over a short low click.
    t = time(.24)
    pulse = ring(.24,169,.072,4.1) + .42*ring(.24,638,.033,-.57)
    pulse += .46*noise(.24,550,7300)*np.exp(-t/.018)
    pulse += .87*ring(.24,80,.061,1.33)
    cue('Effects','Pulse',np.tanh(pulse), preview=True)

    blood = buf(.63)
    put(blood,0,drum(84),.72)
    put(blood,.015,speed(source('slime_04'),1.32),1.13)
    put(blood,.031,speed(source('splash_03'),1.86),.74)
    put(blood,.074,mouth(4.35,.24,.82),.48)
    cue('Effects','Blood',np.tanh(blood))

    burst = buf(.94)
    put(burst,0,drum(57),.94)
    put(burst,0,bank['TurnCracks'][:frames(.44)],1.23)
    put(burst,.032,speed(source('splash_03'),.86),1.29)
    put(burst,.13,speed(source('slime_04'),.69),.74)
    cue('Effects','HeadBurst',np.tanh(burst))

    goo = buf(1.35)
    put(goo,0,speed(source('slime_04'),.54),1.14)
    put(goo,.022,fade(source('loop_water_01')[:frames(1.14)],.026,.91),.48)
    for at, freq in [(.08,294),(.17,394),(.31,216),(.57,341),(.94,179)]:
        put(goo,at,ring(.21,freq,.045,-.54),.41)
        put(goo,at+.012,mouth(1.47+at,.19,.37),.47)
    cue('Effects','Goo',np.tanh(goo))

    demo = buf(8,True)
    for at, name, gain, pan in [
        (.21,'Pulse',.39,-.22),(.45,'Pulse',.39,-.22),(.69,'Pulse',.39,-.22),
        (1.48,'Blood',.52,.25),(2.86,'HeadBurst',.76,-.25),
        (4.35,'Goo',.52,.27),(6.17,'HeadBurst',.76,0),(6.17,'Goo',.52,0)]:
        put(demo,at,bank[name],gain,pan)
    write(OUT/'Effects.wav',.81*peak(demo))
