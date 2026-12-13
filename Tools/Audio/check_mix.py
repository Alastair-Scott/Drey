"""Check a 16-bit master submix exported by Drey.AudioStop."""
import argparse
from array import array
from math import log10, sqrt
import sys
import wave


def check(path):
    with wave.open(path, "rb") as wav:
        rate, channels, frames = wav.getframerate(), wav.getnchannels(), wav.getnframes()
        if wav.getsampwidth() != 2 or not frames:
            raise ValueError("Expected non-empty PCM16 recording")
        count = clipped = peak = energy = 0
        while block := wav.readframes(rate):
            samples = array("h", block)
            if sys.byteorder == "big":
                samples.byteswap()
            count += len(samples)
            clipped += samples.count(32767) + samples.count(-32767) + samples.count(-32768)
            peak = max(peak, max(samples), -min(samples))
            energy += sum(x * x for x in samples)
    if count != channels * frames:
        raise ValueError("Truncated recording")
    if not peak:
        raise ValueError("Silent master submix")
    rms = sqrt(energy / count)
    print(f"{path}  {frames/rate:.3f} s  {rate} Hz  {channels} ch  "
          f"peak {20*log10(peak/32768):.2f} dBFS  RMS {20*log10(rms/32768):.2f} dBFS  "
          f"{clipped} full-scale samples")
    if clipped:
        raise ValueError("Check the pre-conversion peak in LogDreyAudio for clipping")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("wav", nargs="+")
    for file in args.parse_args().wav:
        check(file)
