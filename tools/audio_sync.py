#!/usr/bin/env python3
"""Sound and haptics locked to the frame: read the reference clip's audio and its motion together,
then rebuild the cue sheet with our own sounds.

Half of what makes a hero moment land is the pop on the stretch, the whoosh on the anticipation and
the thud on contact, on the exact frame. This tool:

  1. Finds every sound event (onset) in the clip's audio: spectral flux with an adaptive threshold,
     and for each one its loudness, brightness, noisiness, decay and pitch.
  2. Names it (pop, tap, thud, boom, whoosh, chime, sparkle, ...) from those measurements.
  3. Finds the motion events (with --rig/--parts: contacts, apex, speed peaks; with --graph: the
     events beats.py found) and lines the two up: overall offset, which sound sits on which frame,
     motion hits with no sound (missed chances) and sounds with no motion (off-beat).
  4. Writes cues.json (t, frame, kind, our sound, pitch, gain, haptic, the motion event it locks
     to), our own synthesised versions (sfx.py, CC0, pitch-matched) mixed into one track, and the
     haptics as Expo calls, an iOS Core Haptics .ahap and an Android waveform.

Nothing from the source audio is copied: only the timing and the character of each hit.

  python3 tools/audio_sync.py --video clip.mp4 --rig rig.json --parts parts-keys.json --out cues/
  python3 tools/audio_sync.py --audio clip.wav --graph graph/graph.json --fps 30 --out cues/
  python3 tools/audio_sync.py --rig rig.json --parts parts-keys.json --out cues/   (no audio: cues from motion only)
"""
import argparse, json, math, os, subprocess, sys, tempfile, wave

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sfx  # noqa: E402

SR = 22050


def read_audio(path):
    tmp = None
    if not path.lower().endswith('.wav'):
        tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR), tmp], check=True)
        path = tmp
    with wave.open(path) as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if tmp:
        os.unlink(tmp)
    dt = {1: np.uint8, 2: np.int16, 4: np.int32}[sw]
    x = np.frombuffer(raw, dt).astype(np.float64)
    if sw == 1:
        x = x - 128
    x /= float(2 ** (8 * sw - 1))
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        idx = np.arange(0, len(x), sr / SR)
        x = np.interp(idx, np.arange(len(x)), x)
    return x


def stft(x, n=1024, hop=256):
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    return np.abs(np.fft.rfft(frames, axis=1)), hop


def onsets(x, min_gap=0.06, k=1.4):
    S, hop = stft(x)
    # SuperFlux-style onset strength (Boeck & Widmer 2013): compare with a frequency-max-filtered frame two
    # hops back, so noise flicker and vibrato don't count as new sounds but a tonal hit under noise does
    from scipy.ndimage import maximum_filter1d
    L = np.log1p(S * 10)
    Mx = maximum_filter1d(L, size=5, axis=1)
    flux = np.r_[0, 0, np.maximum(0, L[2:] - Mx[:-2]).sum(1)]
    w = max(3, int(0.15 * SR / hop))
    med = np.array([np.median(flux[max(0, i - w):i + w]) for i in range(len(flux))])
    mad = np.array([np.median(np.abs(flux[max(0, i - w):i + w] - med[i])) for i in range(len(flux))])
    thr = np.minimum(med + k * mad, med * 1.6) + 0.012 * flux.max()
    peaks, last = [], -1e9
    for i in range(1, len(flux) - 1):
        if flux[i] > thr[i] and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]:
            t = (i * hop + 512) / SR
            if t - last >= min_gap:
                peaks.append(i)
                last = t
            elif peaks and flux[i] > flux[peaks[-1]]:
                peaks[-1] = i
                last = t
    freqs = np.fft.rfftfreq(1024, 1 / SR)
    out = []
    for i in peaks:
        t = (i * hop + 512) / SR
        a = int(t * SR)
        seg = x[a:a + int(0.08 * SR)]
        if len(seg) < 64:
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        # describe what this hit ADDED to the sound (new spectrum minus what was already ringing), so a
        # chime under a whoosh is still heard as tonal
        before = S[max(0, i - 6):max(1, i - 1)].mean(0)
        spec = np.maximum(0, S[i:min(len(S), i + 7)].mean(0) - before) + 1e-9
        cen = float((spec * freqs).sum() / (spec.sum() + 1e-9))
        band = spec[(freqs > 60) & (freqs < 8000)]
        flat = float(np.exp(np.mean(np.log(band))) / (np.mean(band) + 1e-9))
        peakiness = float(band.max() / (np.mean(band) + 1e-9))
        # decay: time until the envelope drops 20 dB below the hit
        env = np.abs(x[a:a + int(1.5 * SR)])
        if len(env) > 256:
            sm = np.convolve(env, np.ones(256) / 256, mode='same')
            pi = int(np.argmax(sm[:int(0.08 * SR)]))
            pk = sm[pi] + 1e-9
            below = np.nonzero(sm[pi:] < pk * 0.1)[0]
            dec = float((pi + below[0]) / SR) if len(below) else len(env) / SR
        else:
            dec = 0.05
        # pitch by autocorrelation (80-2000 Hz), only when the hit is tonal
        sg = seg[:int(0.05 * SR)] * np.hanning(min(len(seg), int(0.05 * SR)))
        ac = np.correlate(sg, sg, 'full')[len(sg) - 1:]
        hi = min(len(ac) - 1, int(SR / 60))
        pitch = None
        if peakiness > 25:
            b = int(np.argmax(spec[1:-1])) + 1
            a0, a1, a2 = np.log(spec[b - 1]), np.log(spec[b]), np.log(spec[b + 1])
            dlt = 0.5 * (a0 - a2) / (a0 - 2 * a1 + a2 + 1e-12)
            pitch = round(float((b + dlt) * SR / 1024), 1)
        elif ac[0] > 0:
            ac = ac / ac[0]
            z = np.nonzero(ac[:hi] < 0)[0]
            if len(z):
                j = int(z[0] + np.argmax(ac[z[0]:hi]))
                if ac[j] > 0.45 and flat < 0.3 and SR / j < 4000:
                    pitch = round(SR / j, 1)
        out.append({'t': round(t, 3), 'strength': round(float(flux[i] / (flux.max() + 1e-9)), 3), 'gain_db': round(20 * math.log10(rms), 1),
                    'centroid': round(cen), 'noisiness': round(flat, 3), 'peakiness': round(peakiness, 1), 'decay': round(dec, 3), 'pitch_hz': pitch})
    return out


def classify(o):
    c, nz, dec, p = o['centroid'], o['noisiness'], o['decay'], o['pitch_hz']
    if c < 700 or (p and p < 200):
        return 'boom' if dec > 0.35 and o['strength'] > 0.6 else 'thud'
    if p and o.get('peakiness', 0) > 25 and dec > 0.25:
        return 'chime' if p < 1500 else 'sparkle'
    if nz > 0.35 and dec > 0.18:
        return 'whoosh'
    if p and dec > 0.4:
        return 'chime' if p < 1500 else 'sparkle'
    if dec < 0.035 or (p and p >= 1500 and dec < 0.08):
        return 'tap'
    if p:
        return 'pop'
    return 'crinkle' if nz > 0.3 else 'pop'


BASE_PITCH = {'pop': 600, 'tap': 1800, 'chime': 880, 'sparkle': 3000, 'coin': 1300}


def motion_events(o, fps):
    ev = []
    if o.graph:
        g = json.load(open(o.graph))
        for k, v in g.get('events', {}).items():
            ev.append((float(v), k))
        return ev, g.get('duration')
    if not (o.rig and o.parts):
        return ev, None
    from alive_core import duration, load_json, pose_at
    from beats import energy
    rig, pk = load_json(o.rig), load_json(o.parts)
    dur = duration(pk)
    n = max(3, int(round(dur * fps)) + 1)
    frames = [pose_at(rig, pk, i / fps) for i in range(n)]
    e = energy(rig, frames, fps)
    root = next(p['name'] for p in rig['parts'] if not p.get('parent'))
    y = np.array([f[root]['y'] for f in frames])
    vy = np.gradient(y) * fps
    sy = np.array([f[root]['s'] * f[root]['sy'] for f in frames])
    # contacts: falling, then stopped at (near) the floor
    for i in range(1, n):
        if vy[i - 1] > 40 and abs(vy[i]) < 0.35 * vy[i - 1] and y[i] > y.min() + 0.7 * (y.max() - y.min() + 1e-9):
            ev.append((i / fps, 'land'))
    if y.min() < -1:
        ev.append((int(np.argmin(y)) / fps, 'apex'))
        to = [i for i in range(int(np.argmin(y))) if y[i] >= -1]
        if to:
            ev.append((to[-1] / fps, 'takeoff'))
    # squash extremes and speed peaks
    for i in range(1, n - 1):
        if sy[i] < sy[i - 1] and sy[i] <= sy[i + 1] and sy[i] < 0.95:
            ev.append((i / fps, 'squash'))
        if e[i] > e[i - 1] and e[i] >= e[i + 1] and e[i] > 0.5 * e.max():
            ev.append((i / fps, 'speed-peak'))
    ev.sort()
    dedup = []
    for t, k in ev:
        if dedup and abs(dedup[-1][0] - t) < 0.5 / fps and dedup[-1][1] == k:
            continue
        dedup.append((t, k))
    return dedup, dur


EVENT_SOUND = {'land': ('thud', 'medium'), 'takeoff': ('swoosh-up', None), 'apex': ('sparkle', 'success'), 'squash': ('pop', 'light'),
               'speed-peak': ('whoosh', None), 'finished': (None, None)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--video')
    ap.add_argument('--audio')
    ap.add_argument('--rig')
    ap.add_argument('--parts')
    ap.add_argument('--graph')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--lock', type=float, default=0.08, help='a sound within this many seconds of a motion event locks to it')
    ap.add_argument('--no-sounds', action='store_true')
    ap.add_argument('--out', required=True)
    o = ap.parse_args(argv)
    os.makedirs(o.out, exist_ok=True)

    hits = []
    src = o.audio or o.video
    if src:
        x = read_audio(src)
        hits = onsets(x)
        for h in hits:
            h['kind'] = classify(h)
    mev, mdur = motion_events(o, o.fps)

    # overall offset: shift of the sound train that best lines up with the motion events
    offset = 0.0
    if hits and mev:
        best = (1e9, 0.0)
        for s in np.arange(-0.25, 0.2501, 1 / (2 * o.fps)):
            err = sum(min(abs(h['t'] + s - t) for t, _ in mev) for h in hits) / len(hits)
            if err < best[0] - 1e-9:
                best = (err, float(s))
        if best[0] < o.lock:
            offset = round(best[1], 3)

    cues, used = [], set()
    for h in hits:
        t = h['t'] + offset
        rank = {'land': 0, 'apex': 1, 'takeoff': 2, 'squash': 3, 'speed-peak': 4}
        cands = [(rank.get(k, 5), abs(t - mt), i, k) for i, (mt, k) in enumerate(mev) if abs(t - mt) <= o.lock]
        near = min(cands)[1:] if cands else None
        lock = None
        if near and near[0] <= o.lock:
            lock = mev[near[1]][1]
            used.add(near[1])
            t = mev[near[1]][0]
        kind = h['kind']
        pitch = h['pitch_hz']
        ratio = round(float(np.clip(pitch / BASE_PITCH[kind], 0.5, 2.0)), 3) if pitch and kind in BASE_PITCH else 1.0
        hap = sfx.SOUND_HAPTIC.get(kind)
        if hap in ('light', 'medium', 'heavy') or (hap is None and kind in ('thud', 'boom')):
            hap = 'heavy' if h['strength'] > 0.75 else 'medium' if h['strength'] > 0.4 else 'light'
        cues.append({'t': round(t, 3), 'frame': int(round(t * o.fps)), 'kind': kind, 'sound': kind, 'pitch': ratio, 'gain_db': h['gain_db'],
                     'haptic': hap, 'locked_to': lock, 'source': 'audio'})
    missed = []
    for i, (mt, k) in enumerate(mev):
        if i in used:
            continue
        snd, hap = EVENT_SOUND.get(k, (None, None))
        if not snd:
            continue
        if not hits:
            cues.append({'t': round(mt, 3), 'frame': int(round(mt * o.fps)), 'kind': k, 'sound': snd, 'pitch': 1.0, 'gain_db': -18.0,
                         'haptic': hap, 'locked_to': k, 'source': 'motion'})
        elif k in ('land', 'apex'):
            missed.append({'t': round(mt, 3), 'event': k, 'suggest': snd})
    cues.sort(key=lambda c: c['t'])
    off_beat = [c for c in cues if c['source'] == 'audio' and not c['locked_to'] and mev]
    dur = max([mdur or 0] + [c['t'] + 1.2 for c in cues] + [0.5])
    sheet = {'duration': round(dur, 3), 'fps': o.fps, 'offset_applied': offset, 'cues': cues,
             'motion_events': [{'t': round(t, 3), 'event': k} for t, k in mev], 'missed': missed}
    json.dump(sheet, open(os.path.join(o.out, 'cues.json'), 'w'), indent=1)

    if cues and not o.no_sounds:
        mix = np.zeros(int(dur * sfx.SR) + sfx.SR)
        for i, c in enumerate(cues):
            if c['sound'] not in sfx.SOUNDS:
                continue
            s = sfx.make(c['sound'], pitch=c['pitch'], rng=np.random.default_rng(i + 1))
            g = 10 ** (max(-30, min(0, c['gain_db'] + 6)) / 20) if c['source'] == 'audio' else 0.5
            a = int(c['t'] * sfx.SR)
            mix[a:a + len(s)] += s[:len(mix) - a] * g
        sfx.write_wav(os.path.join(o.out, 'cues.wav'), mix)
        hev = [(c['t'], c['haptic']) for c in cues if c.get('haptic') in sfx.HAPTICS]
        if hev:
            sfx.haptics_files(hev, o.out)

    md = ['# Sound and haptic cues', '', f'Source audio: {src or "none (cues from motion)"}; motion events: {len(mev)}; offset applied: {offset * 1000:.0f} ms', '',
          '| t (s) | frame | sound | pitch | haptic | locked to |', '|---|---|---|---|---|---|']
    md += [f'| {c["t"]:.3f} | {c["frame"]} | {c["sound"]} | x{c["pitch"]} | {c["haptic"] or "-"} | {c["locked_to"] or "-"} |' for c in cues]
    if missed:
        md += ['', 'Motion hits with no sound (worth one): ' + ', '.join(f'{m["event"]} at {m["t"]:.2f} s ({m["suggest"]})' for m in missed)]
    if off_beat:
        md += ['', 'Sounds not on any motion event (check they are meant to float): ' + ', '.join(f'{c["sound"]} at {c["t"]:.2f} s' for c in off_beat)]
    md += ['', 'Files: cues.json, cues.wav (our synthesised sounds, CC0), haptics.json (Expo + Android), haptics.ahap (iOS).',
           'Haptics only on the frames that matter; respect the system sound/haptics settings.']
    open(os.path.join(o.out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return sheet


if __name__ == '__main__':
    main()
