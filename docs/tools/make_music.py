import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "presentation", "music.wav")
RATE = 44100
BPM = 72
BAR = 60.0 / BPM * 4
CHORDS = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 55, 60, 64), (55, 59, 62, 67)]


def frequency(note):
    return 440.0 * 2 ** ((note - 69) / 12.0)


def envelope(length, attack, release):
    t = np.arange(length) / RATE
    env = np.minimum(1.0, t / attack) * np.minimum(1.0, (length / RATE - t) / release)
    return np.clip(env, 0.0, 1.0)


def pad(note, seconds):
    length = int(seconds * RATE)
    t = np.arange(length) / RATE
    tone = np.zeros(length)
    for detune in (-0.08, 0.0, 0.08):
        tone += np.sin(2 * math.pi * frequency(note) * (1 + detune / 100) * t)
        tone += 0.35 * np.sin(2 * math.pi * frequency(note + 12) * (1 + detune / 100) * t)
    return tone * envelope(length, 1.2, 1.6) / 6.0


def pluck(note, seconds=1.6):
    length = int(seconds * RATE)
    t = np.arange(length) / RATE
    tone = np.sin(2 * math.pi * frequency(note) * t) + 0.3 * np.sin(2 * math.pi * frequency(note) * 2 * t)
    return tone * np.exp(-t * 3.2) * np.minimum(1.0, t / 0.01)


def build(total_seconds):
    length = int(total_seconds * RATE)
    track = np.zeros(length + RATE * 4)
    bar = 0
    while bar * BAR < total_seconds:
        chord = CHORDS[bar % len(CHORDS)]
        start = int(bar * BAR * RATE)
        for note in chord[:3]:
            part = pad(note - 12 if note > 60 else note, BAR + 1.0)
            track[start:start + len(part)] += part
        beat = 60.0 / BPM / 2
        pattern = [chord[3], chord[1] + 12, chord[2] + 12, chord[1] + 12, chord[3], chord[2] + 12, chord[1] + 12, chord[2] + 12]
        for index, note in enumerate(pattern):
            if (bar + index) % 4 == 3:
                continue
            offset = int((bar * BAR + index * beat) * RATE)
            hit = pluck(note + 12) * 0.16
            track[offset:offset + len(hit)] += hit[:len(track) - offset]
        bar += 1
    rng = np.random.default_rng(3)
    impulse = rng.standard_normal(int(1.8 * RATE)) * np.exp(-np.arange(int(1.8 * RATE)) / RATE * 2.6)
    impulse /= np.sum(np.abs(impulse))
    wet = np.convolve(track, impulse)[:len(track)]
    track = 0.55 * track + 0.9 * wet
    track = track[:length]
    track *= envelope(length, 3.0, 5.0)
    track /= max(1e-6, np.max(np.abs(track)))
    return (track * 0.6 * 32767).astype(np.int16)


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 420.0
    data = build(seconds)
    with wave.open(OUT, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(data.tobytes())
    print(OUT, "%.0f с" % seconds)


if __name__ == "__main__":
    main()
