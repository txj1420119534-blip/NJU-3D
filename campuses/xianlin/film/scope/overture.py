"""Rain clears over Xianlin · a through-composed 90-second cue.

Concert D. The opening three notes return in augmentation after the rain.
All instruments and ambiences use synthetic excitation. No sample library.
"""

import numpy as np
from scipy.io import wavfile

from music import environment, pin
from score import HZ, TAU, bow, env, felt, hz, noise, panmix, seconds, smooth, space
from shower import patter, porcelain

# Durations follow picture beats, in frames. Tones are MIDI pitches.
# The empty bars leave the lake microphones and the passing train exposed.
BARS = (
    ('Sunrise', (38, 57, 64), ((0.35, 66), (0.71, 69))),
    ('Stroke', (35, 54, 62), ((0.03, 74), (0.66, 76))),
    ('Gate', (31, 54, 62), ((0.08, 71), (0.49, 69), (0.76, 66))),
    ('Morning', (38, 57, 64), ((0.06, 62), (0.59, 64))),
    ('Axis', (40, 55, 62), ((0.07, 67), (0.44, 71), (0.61, 76), (0.88, 74))),
    ('Steel', (42, 57, 64), ((0.19, 69), (0.55, 66))),
    ('Letter', (31, 59, 66), ((0.02, 62), (0.32, 69), (0.7, 71))),
    ('Shelves', (33, 52, 62), ((0.26, 64), (0.56, 61))),
    ('Blackboard', (38, 54, 61), ((0.03, 62),)),
    ('Sishan', (35, 54, 62), ((0.11, 66), (0.52, 69), (0.79, 74))),
    ('Terra', (31, 59, 62), ((0.11, 71), (0.54, 69))),
    ('Planet', (38, 57, 64), ((0.1, 78), (0.58, 76), (0.78, 74))),
    ('Crane', (40, 55, 62), ((0.16, 71),)),
    ('Song', (35, 54, 62), ((0.08, 66), (0.36, 69), (0.68, 62))),
    ('Reed', (31, 57, 62), ((0.12, 59),)),
    ('Window', (33, 52, 62), ()),
    ('Sign', None, ()),
    ('Curb', (35, 54, 62), ((0.32, 74),)),
    ('Pavilion', (31, 54, 59), ((0.26, 71), (0.75, 69))),
    ('Rainwater', None, ()),
    ('Amber', (40, 55, 62), ((0.43, 64), (0.73, 71))),
    ('Canal', (33, 52, 59), ((0.28, 76), (0.69, 73))),
    ('Magic', (38, 57, 64), ((0.02, 66), (0.42, 69), (0.81, 74))),
    ('Water', (31, 59, 62), ((0.04, 76), (0.54, 74), (0.81, 71))),
    ('Canteen', (35, 54, 62), ((0.1, 69), (0.44, 66), (0.73, 64))),
    ('Await', (33, 57, 62), ((0.34, 61),)),
    ('Quiet', (38, 57, 66), ((0.01, 62),)),
)


def flute(rng, note, length):
    """Air across a tube. Breath, slow vibrato and a small scoop on the attack."""
    t = seconds(length)
    onset = rng.uniform(0.05, 0.15)
    level = env(t, onset, 0.29)
    root = hz(note + rng.normal(0, 0.018))
    jet = noise(rng, len(t), 1368, 6130)
    grain = noise(rng, len(t), 137, 353)
    pressure = 1 - 0.075 * np.exp(-19 * t) - 0.058 * smooth((t - length + 0.23) / 0.25)
    pressure += 0.0044 * np.sin(t * TAU * 4.89) * smooth(t / 0.37) * level
    pressure += 0.0025 * grain
    phase = TAU * root / HZ * np.cumsum(pressure, dtype='d')
    sound = (
        np.sin(phase)
        + (0.21 + 0.11 * level) * np.sin(2 * phase + 0.378)
        + 0.11 * np.sin(3 * phase + 1.92)
        + 0.028 * np.sin(4 * phase)
    )
    return level * (sound + 0.065 * jet + 0.085 * grain) * (1 + 0.045 * np.sin(t * TAU * 4.86))


def instruments(dest, at):
    rng = np.random.default_rng(312804)
    for i, (shot, chord, notes) in enumerate(BARS):
        if not chord:
            continue
        start = at[shot]
        hold = (at[BARS[i + 1][0]] if i + 1 < len(BARS) else 90.0) - start
        low, pedal, colour = chord
        wet = shot in ('Curb', 'Pavilion', 'Amber')
        weight = (
            0.6,
            0.7,
            0.7,
            0.68,
            0.85,
            0.83,
            0.66,
            0.53,
            0.38,
            0.73,
            0.82,
            0.93,
            0.56,
            0.6,
            0.43,
            0.28,
            0,
            0.33,
            0.51,
            0,
            0.52,
            0.7,
            0.96,
            0.89,
            0.64,
            0.43,
            0.48,
        )[i]
        for beat, note, velocity, pan in (
            (0.018, low, 0.047, -0.31),
            (0.158, pedal, 0.027, 0.07),
            (0.268, colour, 0.023, 0.3),
        ):
            if shot in ('Window', 'Blackboard', 'Await', 'Quiet') and beat > 0.18:
                continue
            panmix(
                dest, start + hold * beat + rng.normal(0, 0.018), felt(rng, note, velocity * weight), pan
            )
        if shot in (
            'Axis',
            'Steel',
            'Sishan',
            'Terra',
            'Planet',
            'Song',
            'Canal',
            'Magic',
            'Water',
            'Canteen',
        ):
            for delay, key, pan in (
                (0.39, pedal + 12, -0.439),
                (0.565, colour, 0.306),
                (0.724, pedal, 0.052),
            ):
                panmix(dest, start + delay * hold, pin(rng, key), pan, 0.015 * weight)
        for pos, note in notes:
            when = start + pos * hold + rng.normal(0, 0.017)
            if wet or shot == 'Canal':
                panmix(dest, when, porcelain(rng, note), rng.uniform(-0.39, 0.42), 0.023 * weight)
            else:
                panmix(dest, when, felt(rng, note, 0.052 * weight), rng.uniform(-0.18, 0.24))
        if shot not in ('Window', 'Curb', 'Pavilion', 'Await'):
            for delta, note, pan, vol in ((-1.042, low + 12, -0.42, 0.021), (-0.77, pedal, 0.44, 0.017)):
                panmix(dest, start + delta, bow(rng, note, hold + 0.086), pan, vol * weight)
        if shot in ('Planet', 'Magic', 'Water'):
            panmix(dest, start - 0.38, bow(rng, colour, hold - 0.56), 0.12, 0.017 * weight)
    # Two answering lines. Let the rain enter on the gap after the first.
    for shot, notes in (
        ('Planet', ((0.34, 66, 1.01), (1.49, 69, 1.88), (3.57, 71, 1.18))),
        ('Song', ((0.39, 69, 1.5), (2.1, 66, 1.22), (3.42, 62, 1.81))),
        ('Magic', ((0.34, 62, 2.82), (3.32, 66, 2.71), (6.07, 69, 1.57))),
        ('Water', ((0.24, 71, 1.63), (2.19, 69, 1.28), (3.62, 66, 1.74))),
    ):
        for t, note, hold in notes:
            panmix(
                dest,
                at[shot] + t,
                flute(rng, note, hold),
                0.164,
                0.00745 if shot in ('Planet', 'Song') else 0.009,
            )
    space(rng, dest)


def close_sounds(air, at):
    """A paper edge, a hinged seat and the rhythm of train wheels."""
    rng = np.random.default_rng(30622)
    t = seconds(0.046)
    for off, pan, vol in ((1.413, -0.26, 0.0023), (1.902, 0.17, 0.00137)):
        for offset in np.sort(rng.uniform(0, 0.17, 17)):
            rustle = noise(rng, len(t), 1713, 5766) * np.exp(-t * rng.uniform(80, 180))
            panmix(
                air,
                at['Shelves'] + off + offset,
                rustle * env(t, 0.001, 0.013),
                pan,
                vol * rng.uniform(0.4, 1.36),
            )
    for hit, gain, pan in ((0.69, 0.0064, 0.4), (0.795, 0.0019, -0.25), (1.04, 0.00144, 0.22)):
        t = seconds(0.38)
        board = sum(
            v * np.cos(TAU * f * t) * np.exp(-t * d)
            for f, v, d in ((136, 0.69, 22), (305, 0.49, 36), (534, 0.32, 39), (1258, 0.082, 64))
        )
        transient = noise(rng, len(t), 137, 2814) * 0.39 * np.exp(-t * 137)
        panmix(air, at['Blackboard'] + hit, (board + transient) * env(t, 0.0012, 0.132), pan, gain)
    # You hear the rail before the cut to the platform. The wheelsets
    # pass a joint in pairs. Let the final pair ring over the wide shot.
    for t0, vel in ((at['Await'] - 0.75, 0.0029), (at['Cab'] - 0.21, 0.0033)):
        for j in range(5):
            for delta in (0, 0.147):
                t = seconds(0.27)
                when = t0 + j * 0.617 + delta + rng.normal(0, 0.017)
                y = 1.24 * noise(rng, len(t), 128, 953) * np.exp(-t * 37)
                y += 0.32 * noise(rng, len(t), 973, 3677) * np.exp(-t * 59)
                y += 0.62 * np.sin(183 * t * TAU) * np.exp(-t * 22)
                panmix(air, when, y * env(t, 0.004, 0.07), 0.43 - 0.22 * j, vel * (1 - 0.191 * abs(j - 2)))


def landscape(dest, doc, at):
    air = np.zeros_like(dest)
    environment(np.random.default_rng(693231), air, doc['cuts'], 24)
    for head, tail, gain in (
        ('Shelves', 'Blackboard', 0.357),
        ('Blackboard', 'Atrium', 0.132),
        ('Crane', 'Song', 0.568),
    ):
        a, b = round(at[head] * HZ), round(at[tail] * HZ)
        air[a:b] *= (1 - (1 - gain) * env(seconds((b - a) / HZ), 0.38, 0.39))[:, None]
    close_sounds(air, at)
    dest += air
    # Bring up the rain a second before it becomes visible through the edit.
    # Its exact drop clock is evaluated only on the frames of the five wet shots.
    a, b = round(at['Sign'] * 24), round(at['Canal'] * 24)
    cuts = [dict(c, start=c['start'] - a, end=c['end'] - a) for c in doc['cuts'] if a < c['start'] <= b]
    frames = doc['frames'][a:b]
    if len(cuts) != 5 or not all(f.get('rain') for f in frames):
        raise ValueError('Rain picture and sound out of sync')
    weather = np.zeros(((b - a) * 2000, 2), dtype='f')
    rng = np.random.default_rng(9145)
    patter(rng, weather, dict(cuts=cuts, frames=frames, fps=24))
    weather *= env(seconds(len(weather) / HZ), 0.16, 0.464)[:, None]
    dest[a * 2000 : b * 2000] += weather * 0.69
    for off, pan in ((-0.43, -0.74), (-0.64, 0.74)):
        t = seconds(1.42)
        hush = noise(rng, len(t), 795, 4183)
        panmix(dest, at['Sign'] + off - 0.512, hush * env(t, 0.91, 0.59), pan, 0.00218)
        panmix(dest, at['Canal'] + off, hush[::-1] * env(t, 0.47, 1.04), pan, 0.00233)


def record(doc, path, stem='mix'):
    if path.exists():
        raise FileExistsError(path)
    if doc['fps'] != 24 or len(doc['frames']) != 2160:
        raise ValueError('This score follows the 90-second picture')
    at = {row['name']: (row['start'] - 1) / 24 for row in doc['cuts']}
    mix = np.zeros((90 * HZ, 2), dtype='f')
    if stem in ('mix', 'music'):
        instruments(mix, at)
    if stem in ('mix', 'air'):
        landscape(mix, doc, at)
    mix *= env(seconds(90), 0.69, 3.75)[:, None]
    if not np.all(np.isfinite(mix)) or abs(mix).max() >= 1.0:
        raise ValueError('Invalid signal or clipping')
    print('Cue', stem, 'samples', len(mix), 'peak', float(abs(mix).max()), flush=True)
    wavfile.write(path, HZ, mix)
