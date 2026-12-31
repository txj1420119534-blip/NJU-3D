"""Original cue for the Scope cut. Dry keys, bowed pedal and moving campus sound.

No recordings. Events follow the shot names; the instrumental parts follow
a sixteen-bar phrase with a two-beat release. Rerender after changing a cut.
"""

import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.io import wavfile
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from score import HZ, TAU, bow, chirp, env, felt, hz, noise, panmix, seconds, space, train


# D major. A rising open fifth returns at the lake, now in inversion.
PARTS = [
    ((38, 57, 64), [(1.5, 69), (3, 76)]),
    ((35, 57, 62), [(1, 74), (2.5, 69)]),
    ((31, 54, 62), [(0, 71), (1, 69), (2.5, 66)]),
    ((38, 57, 64), [(1, 64), (1.72, 66), (3, 62)]),
    ((40, 55, 62), [(1.5, 69), (2, 71), (3, 76)]),
    ((33, 52, 59), [(1, 74), (2.5, 73), (3.5, 69)]),
    ((35, 54, 62), [(0, 66), (2, 64)]),
    ((31, 57, 62), [(2, 62)]),
    ((38, 57, 66), [(0, 69), (1, 74), (2.5, 76)]),
    ((42, 57, 64), [(0, 78), (2, 76), (3.5, 74)]),
    ((43, 54, 62), [(0, 71), (1, 74), (2.5, 78)]),
    ((40, 55, 62), [(1, 79), (2.5, 76), (3, 74)]),
    ((35, 54, 62), [(0, 76), (2, 74), (2.5, 69), (3.5, 66)]),
    ((31, 57, 62), [(0, 64), (2.5, 69), (3.5, 71)]),
    ((33, 52, 62), [(0, 69), (2, 64), (3, 66)]),
    ((38, 57, 64), [(0, 62), (1.5, 74)]),
]


def pin(rng, note):
    # The upper partials damp faster than the wooden resonator.
    t = seconds(4.2)
    x = np.zeros_like(t)
    pitch = hz(note)
    pos = rng.uniform(0.13, 0.26)
    for n in range(1, 14):
        w = TAU * pitch * n * np.sqrt(1 + n * n * 0.00019)
        a = np.sin(np.pi * n * pos) / (n**1.34)
        ph = t * (w + w * 0.0013 * np.exp(-12 * t))
        x += a * np.exp(-(0.83 + 0.29 * n) * t) * np.sin(ph)
    return env(t, 0.0042, 0.67) * x


def music(rng, mix, *, after_class=False):
    # Four-bar statement for the short public extract. Keep the cadence
    # and the final two-beat release, even for a significantly shorter cut.
    duration = len(mix) / HZ
    bars = tuple(range(16))
    if duration < 22:
        bars = (0, 9, 14, 15)
    elif after_class:
        # Answer the first film's open fifth from B minor. Leave a rest at
        # the window before the cadence resolves over the last train.
        bars = (6, 2, 5, 8, 10, 7, 14, 15)
    elif duration < 40:
        bars = (0, 1, 2, 3, 11, 12, 14, 15)
    pulse = duration / (4 * len(bars) + 2)

    def key(at, note, strength):
        pan = float(np.clip((note - 58) * 0.014 + rng.normal(0, 0.044), -0.48, 0.42))
        panmix(mix, at + rng.normal(0, 0.018), felt(rng, note, strength), pan)

    for index, bar in enumerate(bars):
        chord, notes = PARTS[bar]
        t = pulse * 4 * index + 0.58
        lift = [
            0.65,
            0.71,
            0.82,
            0.87,
            0.91,
            0.71,
            0.45,
            0.34,
            0.78,
            0.88,
            0.95,
            1.0,
            0.96,
            0.78,
            0.68,
            0.46,
        ][bar]
        low, anchor, colour = chord
        key(t, low, 0.037 * lift)
        key(t + 0.478 * pulse, anchor, 0.027 * lift)
        if bar not in (0, 6, 7):
            key(t + 1.032 * pulse, colour, 0.026 * lift)
        if bar in (2, 4, 5, 8, 9, 10, 11, 12, 13):
            panmix(mix, t + 2.06 * pulse, pin(rng, anchor + 12), -0.31, 0.019 * lift)
            panmix(mix, t + 2.51 * pulse, pin(rng, colour), 0.37, 0.014 * lift)
            if bar in (9, 10, 11, 12):
                panmix(mix, t + 3.13 * pulse, pin(rng, anchor + 7), 0.07, 0.017 * lift)
        for beat, note in notes:
            when = t + beat * pulse
            if after_class and bar in (6, 2, 8, 10, 15):
                panmix(mix, when, pin(rng, note), 0.197, lift * 0.038)
                key(when + 0.027, note - 12, lift * 0.024)
            else:
                key(when, note, lift * rng.uniform(0.040, 0.057))
        if bar not in (0, 6, 7):
            for j, note in enumerate((low + 12, anchor, colour)):
                if j == 2 and lift < 0.87:
                    continue
                panmix(
                    mix,
                    t - 0.94 + 0.07 * j,
                    bow(rng, note, pulse * 4),
                    (-0.14, 0.5, -0.49)[j],
                    lift * (0.024, 0.013, 0.0088)[j],
                )
    space(rng, mix)


def leaf(rng):
    t = seconds(0.82)
    a = noise(rng, len(t), 640, 3400)
    b = noise(rng, len(t), 2000, 8600)
    return a * np.exp(-(((t - 0.33) / 0.166) ** 2)) + 0.41 * b * np.exp(-(((t - 0.206) / 0.135) ** 2))


def bells(rng):
    t = seconds(2.2)
    return env(t, 0.0025, 0.94) * sum(
        a * np.sin(TAU * f * t) * np.exp(-z * t)
        for a, f, z in [(1, 1670, 3.1), (0.64, 1681, 3.6), (0.47, 3510, 4.2), (0.19, 5321, 7.0)]
    )


def environment(rng, mix, cuts, fps):
    length = len(mix)
    labels = [(c['name'], (c['start'] - 1) / fps, (c['end'] - c['start'] + 1) / fps) for c in cuts]
    for k in range(2):
        room = np.zeros(length, dtype='f')
        for name, t, d in labels:
            inside = name in {'Letter', 'Shelves', 'Stacks', 'Main', 'Ink', 'Blackboard'}
            room[int(t * HZ) : round((t + d) * HZ)] = 0.12 if inside else 0.94
        kernel = signal.windows.hann(HZ, sym=False).astype('f')
        level = signal.oaconvolve(room, kernel / kernel.sum(), mode='same')
        # Keep a small layer of room air inside after the outdoor sound fades.
        mix[:, k] += 0.0011 * noise(rng, length, 130, 410)
        mix[:, k] += level * (
            0.0027 * noise(rng, length, 42, 164) + 0.00132 * noise(rng, length, 1050, 4330)
        )
    for name, t, d in labels:
        if name in {'FirstLight', 'Sunrise'}:
            train(rng, mix, t - 3.38, 15.33, 55.0, 0.00265)
        if name == 'Await':
            train(rng, mix, t + 0.19, -16.9, 9.2, 0.0078)
        if name in {'Passage', 'Bag', 'Wheels', 'Morning', 'Practice'}:
            panmix(mix, t + 0.17 * d, bells(rng), -0.558, 0.0044)
            for i in range(int(d / 0.565)):
                q = seconds(0.26)
                shoe = 0.5 * noise(rng, len(q), 99, 283) + 0.18 * noise(rng, len(q), 880, 2980)
                panmix(mix, t + 0.29 + 0.565 * i, shoe * env(q, 0.023, 0.2), -0.1 + 0.28 * (i % 2), 0.005)
        if name in {'Gate', 'Song', 'Chambers', 'Canal', 'Morning', 'Autumn', 'Magic', 'Atrium', 'Grove'}:
            pan = rng.uniform(-0.78, 0.78)
            base = rng.uniform(1753, 2598)
            for j in range(rng.integers(2, 5)):
                panmix(
                    mix,
                    t + 0.24 * d + 0.237 * j,
                    chirp(rng, base * (1 + 0.141 * (j % 2)), 0.146, (0.383, -0.39)),
                    pan,
                    0.0029 * (1.0 - 0.14 * j),
                )
        if name in {'Shelves', 'Read', 'Stacks', 'Blackboard'}:
            panmix(mix, t + d * 0.4, leaf(rng), -0.28, 0.003)
            panmix(mix, t + d * 0.4 + 0.414, leaf(rng), 0.21, 0.00158)
        if name in {
            'Fountain',
            'Water',
            'Shallows',
            'Reflection',
            'Petals',
            'Canal',
            'FarSide',
            'Shore',
            'Spring',
            'Crane',
            'Window',
        }:
            splash = name in {'Fountain', 'Water'}
            q = seconds(d + 1.32)
            for sign in (-1, 1):
                flowing = noise(rng, len(q), 257, 2850) + 0.437 * noise(rng, len(q), 4210, 8200)
                wave = 1.0 + 0.28 * np.sin(q * 2.242 + sign) + 0.132 * np.cos(q * 7.17)
                panmix(
                    mix,
                    t - 0.67,
                    env(q, 0.94, 0.93) * flowing * wave,
                    sign * 0.68,
                    0.0057 if splash else 0.0022,
                )


def glint(doc, mix, solo):
    """Four short movements on gold, then a slow answer across the lake."""
    from overture import flute
    from shower import patter, porcelain

    sections = [('Sign', 60), ('Shelves', 60), ('Crane', 60), ('Canal', 60), ('Magic', 192)]
    if [(s['name'], s['end'] - s['start'] + 1) for s in doc['cuts']] != sections:
        raise ValueError('Use glint.json for this cue')
    if solo != 'keys':
        rng = np.random.default_rng(4067)
        environment(rng, mix, doc['cuts'], 24)
        # Leave a breath of quiet at the lens pull to the flower.
        t = seconds(len(mix) / HZ)
        mix *= (0.59 - 0.19 * np.exp(-(((t - 8.43) / 1.06) ** 2)))[:, None]
        if doc['frames'][0].get('rain'):
            wet = np.zeros((round(3.1 * HZ), 2), dtype='f')
            patter(rng, wet, {**doc, 'cuts': doc['cuts'][:1]})
            mix[: len(wet)] += wet * env(seconds(3.1), 0.02, 0.66)[:, None] * 0.56
    if solo == 'air':
        return

    rng = np.random.default_rng(95128)
    notes = np.zeros_like(mix)
    # Each 2.5 second shot gets three pulses. Hold the last cadence over the zoom.
    for i, (low, middle, high) in enumerate(
        ((38, 57, 64), (35, 54, 62), (31, 59, 66), (33, 52, 59), (38, 54, 64), (31, 59, 66), (38, 57, 62))
    ):
        t = i * 2.5 + 0.18
        lift = (0.69, 0.57, 0.77, 0.70, 1.0, 0.76, 0.52)[i]
        panmix(notes, t, felt(rng, low, 0.050 * lift), -0.17)
        panmix(notes, t + 0.12, felt(rng, middle, 0.031 * lift), 0.21)
        for k, note in enumerate([low + 12, middle, high]):
            if i == 1 and k == 0:
                continue
            panmix(
                notes,
                t - 0.89 + 0.26 * k,
                bow(rng, note, 3.02),
                (-0.46, 0.39, 0.11)[k],
                (0.021, 0.016, 0.011)[k] * lift,
            )

    # Harmonics on the title stones and lacquered spines. The fifth
    # returns on the crane, now with a brighter attack and longer ring.
    for at, note, level, pan in (
        (0.54, 69, 0.028, -0.29),
        (1.26, 74, 0.029, 0.18),
        (1.84, 76, 0.012, 0.37),
        (2.73, 71, 0.026, -0.21),
        (3.54, 66, 0.021, 0.24),
        (4.4, 62, 0.016, -0.12),
        (5.16, 71, 0.021, -0.32),
        (5.99, 74, 0.021, 0.18),
        (7.64, 69, 0.022, -0.28),
        (8.51, 64, 0.019, 0.31),
        (11.0, 69, 0.025, -0.11),
        (13.56, 66, 0.023, 0.25),
        (15.12, 62, 0.027, -0.05),
    ):
        attack = porcelain(rng, note) if 5 < at < 9 else pin(rng, note)
        panmix(notes, at, attack, pan, level)
    for at, note, length, level in (
        (5.54, 62, 1.58, 0.0067),
        (7.1, 64, 1.55, 0.0063),
        (9.92, 66, 2.05, 0.0092),
        (12.01, 69, 1.61, 0.0081),
        (13.67, 71, 0.97, 0.0077),
        (14.78, 62, 1.96, 0.0064),
    ):
        panmix(notes, at, flute(rng, note, length), 0.14, level)
    # A quiet upper answer, delayed just past the bright strike.
    for t, note, level in (
        (1.34, 66, 0.0088),
        (3.93, 59, 0.012),
        (6.31, 59, 0.013),
        (10.31, 74, 0.014),
        (13.56, 71, 0.012),
    ):
        panmix(notes, t, felt(rng, note, level), -0.28)
    space(rng, notes)
    mix += notes


def render(doc, path, solo):
    if path.exists():
        raise FileExistsError(path)
    rate = int(doc['fps'])
    if rate != 24 or doc['cuts'][-1]['end'] != len(doc['frames']):
        raise ValueError('Expected a 24 fps Scope montage')
    mix = np.zeros((len(doc['frames']) * (HZ // rate), 2), dtype='f')
    if doc.get('series') == '光落仙林':
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        glint(doc, mix, solo)
    elif all(frame.get('rain') for frame in doc['frames']):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import shower

        if solo != 'air':
            shower.melody(np.random.default_rng(576120), mix)
        if solo != 'keys':
            shower.patter(np.random.default_rng(21661), mix, doc)
    else:
        if solo != 'air':
            after = doc['cuts'][0]['name'] == 'Blackboard'
            music(np.random.default_rng(78620), mix, after_class=after)
        if solo != 'keys':
            environment(np.random.default_rng(63208), mix, doc['cuts'], rate)
    if not np.all(np.isfinite(mix)):
        raise ValueError('Non-finite samples')
    mix *= env(seconds(len(mix) / HZ), 0.49, 2.24)[:, None]
    print(solo, 'samples', len(mix), 'peak', float(abs(mix).max()), 'rate', HZ)
    wavfile.write(path, HZ, mix)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sheet', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--solo', choices=['air', 'keys', 'mix'], default='mix')
    args = p.parse_args()
    render(json.loads(args.sheet.read_bytes()), args.output, args.solo)
