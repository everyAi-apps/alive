#!/usr/bin/env python3
"""Make the sound effects and haptics for an animation, matched to its impact frames.

All sounds are synthesised here (no samples), so they are yours to ship (CC0).
Haptics are written for Expo (expo-haptics), iOS Core Haptics (.ahap) and Android (waveform).

  python3 tools/sfx.py list
  python3 tools/sfx.py make pop chime whoosh --out sfx/ [--pitch 1.0] [--seed 1] [--mp3]
  python3 tools/sfx.py cues cues.json --out sfx/      # one mixed track + haptics from a cue sheet
     cues.json: {"duration": 3.2, "cues": [{"t": 0.84, "sound": "charge"}, {"t": 1.34, "sound": "boom", "haptic": "heavy"}]}

Sounds: pop, tap, chime, sparkle, whoosh, swoosh-up, thud, boom, charge, riser, paper-flutter,
        fold, crinkle, coin, level-up, fail, flame
Haptics: light, medium, heavy, success, warning, error, rigid, soft (+ any sound name: its default)
Rule of thumb: haptics only on the 1-3 frames that matter (contact, burst, reward), never on idles;
keep total sound under ~0.35 s for UI taps and let celebrations breathe. Respect the system's
sound and haptics settings and mute when the app is backgrounded.
"""
import argparse, json, math, os, subprocess, sys, wave
import numpy as np

SR = 44100


def env(n, a=0.005, d=0.2, curve=4.0):
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-curve * np.clip(t - a, 0, None) / max(d, 1e-4))
    return att * dec


def sine(f, dur, phase=0):
    t = np.arange(int(dur * SR)) / SR
    if callable(f):
        ph = 2 * np.pi * np.cumsum(f(t)) / SR
        return np.sin(ph + phase)
    return np.sin(2 * np.pi * f * t + phase)


def noise(dur, rng):
    return rng.standard_normal(int(dur * SR))


def lowpass(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


def bandpass_sweep(x, f0, f1):
    """cheap resonant sweep: two one-pole filters with a moving cutoff"""
    n = len(x); y = np.empty_like(x); lp = 0.0; hp_in = 0.0; hp = 0.0
    for i, v in enumerate(x):
        fc = f0 * (f1 / f0) ** (i / n)
        a = math.exp(-2 * math.pi * fc / SR)
        lp = (1 - a) * v + a * lp
        b = math.exp(-2 * math.pi * fc * 0.5 / SR)
        hp = b * (hp + lp - hp_in); hp_in = lp
        y[i] = hp
    return y


def make(name, pitch=1.0, rng=None):
    rng = rng or np.random.default_rng(1)
    p = pitch
    if name == 'pop':
        d = .12; f = lambda t: 900 * p * np.exp(-t * 30) + 260 * p
        return sine(f, d) * env(int(d * SR), .002, .07, 5)
    if name == 'tap':
        d = .05; return (sine(1800 * p, d) * .5 + lowpass(noise(d, rng), 4000) * .3) * env(int(d * SR), .001, .02, 6)
    if name == 'chime':
        d = 1.2; x = sum(sine(880 * p * m, d) * w for m, w in ((1, 1), (2.76, .4), (5.4, .2), (8.93, .08)))
        return x * env(int(d * SR), .003, .9, 4) * .5
    if name == 'sparkle':
        d = .9; x = np.zeros(int(d * SR))
        for k in range(9):
            st = int(rng.uniform(0, .5) * SR); f = rng.uniform(2400, 5200) * p; L = int(.18 * SR)
            seg = sine(f, .18) * env(L, .001, .12, 5) * rng.uniform(.2, .5)
            x[st:st + L] += seg[:len(x[st:st + L])]
        return x
    if name in ('whoosh', 'swoosh-up'):
        d = .45; x = noise(d, rng)
        f0, f1 = (300, 2400) if name == 'swoosh-up' else (1800, 350)
        y = bandpass_sweep(x, f0 * p, f1 * p); n = len(y)
        e = np.sin(np.pi * np.arange(n) / n) ** 1.5
        return y * e * 2.2
    if name == 'thud':
        d = .25; f = lambda t: 120 * p * np.exp(-t * 12) + 45 * p
        return (sine(f, d) + lowpass(noise(d, rng), 300) * .4) * env(int(d * SR), .002, .15, 5)
    if name == 'boom':
        d = 1.0; f = lambda t: 90 * p * np.exp(-t * 6) + 38 * p
        x = sine(f, d) + lowpass(noise(d, rng), 500) * .6
        return x * env(int(d * SR), .003, .7, 4) * .9
    if name == 'charge':
        d = .55; f = lambda t: 220 * p + 900 * p * (t / d) ** 2
        x = sine(f, d) * .35 + sine(lambda t: 2 * (220 * p + 900 * p * (t / d) ** 2), d) * .15
        n = len(x); return x * (np.arange(n) / n) ** 1.5
    if name == 'riser':
        d = 1.2; x = bandpass_sweep(noise(d, rng), 200 * p, 5000 * p); n = len(x)
        return x * (np.arange(n) / n) ** 2 * 2
    if name in ('paper-flutter', 'flame'):
        d = .8; x = lowpass(noise(d, rng), 2500 if name == 'paper-flutter' else 900)
        t = np.arange(len(x)) / SR
        am = (0.5 + 0.5 * np.sin(2 * np.pi * (14 if name == 'paper-flutter' else 7) * p * t)) ** 2
        return x * am * np.sin(np.pi * t / d) * (2.5 if name == 'flame' else 1.8)
    if name in ('fold', 'crinkle'):
        d = .3 if name == 'fold' else .5; x = np.zeros(int(d * SR))
        for k in range(5 if name == 'fold' else 14):
            st = int(rng.uniform(0, d * .8) * SR); L = int(rng.uniform(.01, .04) * SR)
            seg = rng.standard_normal(L) * env(L, .001, .015, 5) * rng.uniform(.3, 1)
            x[st:st + L] += seg[:len(x[st:st + L])]
        return np.diff(np.concatenate([[0], x])) * 3  # brighter, papery
    if name == 'coin':
        a = sine(988 * p, .08) * env(int(.08 * SR), .001, .06, 2); b = sine(1319 * p, .45) * env(int(.45 * SR), .001, .35, 4)
        return np.concatenate([a, b]) * .5
    if name == 'level-up':
        notes = [523.25, 659.25, 783.99, 1046.5]; out = []
        for i, f in enumerate(notes):
            d = .1 if i < 3 else .6
            out.append((sine(f * p, d) + .3 * sine(2 * f * p, d)) * env(int(d * SR), .002, d * .8, 3) * .45)
        return np.concatenate(out)
    if name == 'fail':
        d = .5; f = lambda t: 330 * p * np.exp(-t * 1.6)
        return sine(f, d) * env(int(d * SR), .005, .4, 3) * .5
    raise SystemExit(f'unknown sound {name}')


SOUNDS = ['pop', 'tap', 'chime', 'sparkle', 'whoosh', 'swoosh-up', 'thud', 'boom', 'charge', 'riser', 'paper-flutter',
          'fold', 'crinkle', 'coin', 'level-up', 'fail', 'flame']

# default haptic per sound (None = no haptic: idles, swooshes and long tails stay silent on the hand)
SOUND_HAPTIC = {'pop': 'light', 'tap': 'light', 'chime': 'success', 'thud': 'medium', 'boom': 'heavy', 'coin': 'light',
                'level-up': 'success', 'fail': 'error', 'fold': 'rigid'}
HAPTICS = {  # expo-haptics call, iOS AHAP (intensity, sharpness, duration), Android (timings ms, amplitudes 0-255)
    'light': ('Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)', [(.45, .6, 0)], ([0, 12], [0, 90])),
    'medium': ('Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium)', [(.7, .5, 0)], ([0, 20], [0, 160])),
    'heavy': ('Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy)', [(1, .35, 0), (.6, .2, .12)], ([0, 30, 40, 60], [0, 255, 0, 120])),
    'rigid': ('Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Rigid)', [(.8, .9, 0)], ([0, 10], [0, 200])),
    'soft': ('Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Soft)', [(.5, .1, 0)], ([0, 25], [0, 80])),
    'success': ('Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success)', [(.6, .5, 0), (1, .6, .1)], ([0, 15, 80, 25], [0, 140, 0, 230])),
    'warning': ('Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning)', [(.8, .6, 0), (.5, .3, .15)], ([0, 25, 100, 25], [0, 200, 0, 120])),
    'error': ('Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error)', [(1, .7, 0), (1, .7, .1), (1, .7, .2)], ([0, 20, 60, 20, 60, 20], [0, 230, 0, 230, 0, 230])),
}


def norm(x, peak=0.85):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def write_wav(path, x):
    x = np.clip(norm(x), -1, 1)
    fade = min(len(x), int(.004 * SR)); x[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())


def to_mp3(path):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-codec:a', 'libmp3lame', '-q:a', '4', path[:-4] + '.mp3'], check=True)


def haptics_files(events, out):
    """events: [(t, kind)] -> haptics.json (expo calls with delays), .ahap, android waveform"""
    expo = [{'t': round(t, 3), 'call': HAPTICS[k][0]} for t, k in events]
    ahap = {'Version': 1.0, 'Pattern': []}
    timings, amps, cur = [], [], 0
    for t, k in events:
        for inten, sharp, dt in HAPTICS[k][1]:
            ahap['Pattern'].append({'Event': {'Time': round(t + dt, 3), 'EventType': 'HapticTransient', 'EventParameters': [
                {'ParameterID': 'HapticIntensity', 'ParameterValue': inten}, {'ParameterID': 'HapticSharpness', 'ParameterValue': sharp}]}})
        tm, am = HAPTICS[k][2]
        gap = int(t * 1000) - cur
        if gap > 0:
            timings.append(gap); amps.append(0); cur += gap
        for a_, b_ in zip(tm[1:], am[1:]):
            timings.append(a_); amps.append(b_); cur += a_
    json.dump({'expo': expo, 'android': {'timings': timings, 'amplitudes': amps}}, open(os.path.join(out, 'haptics.json'), 'w'), indent=1)
    json.dump(ahap, open(os.path.join(out, 'haptics.ahap'), 'w'), indent=1)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('cmd', choices=['list', 'make', 'cues'])
    a.add_argument('items', nargs='*')
    a.add_argument('--out', default='sfx')
    a.add_argument('--pitch', type=float, default=1.0)
    a.add_argument('--seed', type=int, default=1)
    a.add_argument('--mp3', action='store_true')
    o = a.parse_args()
    if o.cmd == 'list':
        print('sounds:', ', '.join(SOUNDS)); print('haptics:', ', '.join(HAPTICS)); return
    os.makedirs(o.out, exist_ok=True)
    rng = np.random.default_rng(o.seed)
    if o.cmd == 'make':
        for n in o.items or SOUNDS:
            f = os.path.join(o.out, f'{n}.wav'); write_wav(f, make(n, o.pitch, rng))
            if o.mp3: to_mp3(f)
        print('wrote', len(o.items or SOUNDS), 'sounds to', o.out); return
    spec = json.load(open(o.items[0]))
    dur = spec.get('duration') or max(c['t'] for c in spec['cues']) + 1.5
    mix = np.zeros(int(dur * SR) + SR)
    events = []
    for c in spec['cues']:
        x = norm(make(c['sound'], c.get('pitch', o.pitch), rng), c.get('gain', .8))
        st = int(c['t'] * SR); mix[st:st + len(x)] += x[:len(mix) - st]
        hk = c.get('haptic', SOUND_HAPTIC.get(c['sound']))
        if hk:
            events.append((c['t'], hk))
    mix = mix[:int(dur * SR)]
    f = os.path.join(o.out, 'track.wav'); write_wav(f, mix)
    if o.mp3: to_mp3(f)
    # two hits closer than 150 ms blur into mush on the hand: keep the stronger one
    rank = ['soft', 'light', 'rigid', 'medium', 'success', 'warning', 'error', 'heavy']
    merged = []
    for t, k in sorted(events):
        if merged and t - merged[-1][0] < .15:
            if rank.index(k) > rank.index(merged[-1][1]):
                merged[-1] = (merged[-1][0], k)
            continue
        merged.append((t, k))
    events = merged
    haptics_files(events, o.out)
    print(f'wrote {f} ({dur:.2f} s, {len(spec["cues"])} cues) and haptics.json / haptics.ahap ({len(events)} haptic hits)')


if __name__ == '__main__':
    main()
