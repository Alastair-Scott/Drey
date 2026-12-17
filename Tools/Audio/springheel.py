"""Offline audition of the runtime cue table, first isolated then over a prior UE pad mix."""
from combat_mix import landing, samples, stages, takeoff
from sound import OUT, ROOT, SR, buf, fade, frames, np, put, rms, signal, wavfile, write


def render():
    action = buf(2.14, True)
    for name, pan in [('SpringCry', -.45), ('SpringFlight', -.12), ('SpringLand', .36)]:
        # The warning's two yelps are in one file, so the interval stays sample-accurate.
        start, gain = stages[name]
        put(action, start, samples[name], .5*gain, pan)

    # 119.0 to 121.7 s lies between old Springheel calls in the Night/Optional recording.
    folder = ROOT / "Archive/Local/Integration/Night/Optional/solo/Saved/Audio"
    path = folder / "Mixer-18364-00D337064F96A1A561EBFCB1CE16D7E8.wav"
    sr, old = wavfile.read(path, mmap=True)
    assert sr == SR
    pad = fade(old[frames(119):frames(121.7)].astype(float) / 32768, .12, .18)
    reel = buf(5.6, True)
    put(reel, .25, action)
    put(reel, 2.8, pad)
    put(reel, 3.1, action)
    write(OUT / "SpringheelCombat.wav", reel)
    print("Action starts at 0.25 s dry and 3.10 s over previous extraction audio")
    for name, lo, hi in [("Warning", 0, takeoff), ("Takeoff", takeoff, takeoff + .4),
                         ("Landing", landing, landing + .22)]:
        call = action[frames(lo):frames(hi)]
        background = pad[frames(.3 + lo):frames(.3 + hi)]
        # Presence band used for comparing warning readability under the other voices.
        def presence(x):
            return rms(signal.sosfilt(signal.butter(3, [750, 3600], fs=SR, btype="band", output="sos"), x, axis=0))
        print(f"{name:8} relative to pad, full band {20*np.log10(rms(call)/rms(background)):+.1f} dB, "
              f"750-3600 Hz {20*np.log10(presence(call)/presence(background)):+.1f} dB")
    assert rms(action[frames(landing - .05):frames(landing)]) < .01 * rms(action[:frames(takeoff)])


if __name__ == "__main__":
    render()
