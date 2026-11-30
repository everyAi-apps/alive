#!/usr/bin/env python3
"""Judge sound effects without listening: levels, timing, brightness, harshness, plus a spectrogram sheet.

An agent can't hear, so it picks and trims sounds by numbers and pictures. This reports, per file:
  dur        length in seconds (after trimming leading/trailing silence below --floor dB)
  lead       silence before the first sound (ms): UI sounds should start within ~10 ms
  attack     ms from first sound to the loudest point: < 15 ms reads as a click/hit, > 120 ms as a swell
  peak       peak level dBFS (clipping if >= -0.1)
  rms        loudness dBFS over the sounding part (match sounds in a set to within ~3 dB)
  centroid   spectral centroid in Hz: < 1.5 k warm/dark, 1.5-4 k neutral, > 4 k bright/airy
  harsh      share of energy above 6 kHz: > 0.35 tends to sound shrill on phone speakers
  low        share of energy below 150 Hz: phone speakers can't play it, so it is wasted loudness
  tail       ms from the peak until the sound falls 40 dB (ring-out)
and flags problems. --sheet writes one PNG with a spectrogram + waveform per file to look at.

  python3 tools/sound_qc.py sounds/*.ogg --sheet qc.png --json qc.json
  python3 tools/sound_qc.py a.wav --norm -16 --trim --out fixed/     # loudness-match and trim copies
Needs ffmpeg (to read any format), numpy; matplotlib for --sheet.
"""
import argparse, json, os, subprocess, sys
import numpy as np

SR = 48000


def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def db(x):
    return 20 * np.log10(max(float(x), 1e-9))


def envelope(x, sr=SR, win_ms=5):
    n = max(1, int(sr * win_ms / 1000))
    k = len(x) // n
    return np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12), n


def measure(x, sr=SR, floor=-50.0):
    env, hop = envelope(x, sr)
    if not len(env):
        return {'empty': True}
    env_db = 20 * np.log10(env)
    pk_db = env_db.max()
    on = np.where(env_db > pk_db + floor)[0]  # floor is relative to the loudest window
    first, last = int(on[0]), int(on[-1])
    ipk = int(env_db.argmax())
    seg = x[first * hop:(last + 1) * hop]
    after = np.where(env_db[ipk:] < pk_db - 40)[0]
    tail_ms = (after[0] if len(after) else len(env_db) - ipk) * hop / sr * 1000
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2 if len(seg) > 32 else np.zeros(2)
    f = np.fft.rfftfreq(len(seg), 1 / sr) if len(seg) > 32 else np.zeros(2)
    tot = spec.sum() or 1e-12
    m = {
        'dur': round(len(seg) / sr, 3),
        'lead_ms': round(first * hop / sr * 1000, 1),
        'attack_ms': round((ipk - first) * hop / sr * 1000, 1),
        'peak_db': round(db(np.abs(x).max()), 1),
        'rms_db': round(db(np.sqrt((seg ** 2).mean())), 1),
        'centroid_hz': int((f * spec).sum() / tot),
        'harsh': round(float(spec[f > 6000].sum() / tot), 3),
        'low': round(float(spec[f < 150].sum() / tot), 3),
        'tail_ms': round(tail_ms, 1),
        'dc': round(float(x.mean()), 4),
    }
    flags = []
    if m['peak_db'] >= -0.1: flags.append('clips')
    if m['lead_ms'] > 15: flags.append(f"starts late ({m['lead_ms']} ms): trim")
    if m['harsh'] > 0.35: flags.append('shrill on phone speakers')
    if m['low'] > 0.3: flags.append('mostly sub-bass: phones lose it')
    if abs(m['dc']) > 0.01: flags.append('DC offset')
    if m['rms_db'] < -30: flags.append('quiet: normalise')
    m['flags'] = flags
    return m


def write_fixed(x, path, out, norm=None, trim=False, sr=SR, fade_ms=8):
    if trim:
        env, hop = envelope(x, sr)
        env_db = 20 * np.log10(env)
        on = np.where(env_db > env_db.max() - 50)[0]
        x = x[max(0, on[0] * hop - int(0.002 * sr)):(on[-1] + 1) * hop]
        n = min(len(x), int(sr * fade_ms / 1000))
        x[-n:] *= np.linspace(1, 0, n)
    x = x - x.mean()
    if norm is not None:
        rms = np.sqrt((x ** 2).mean()) or 1e-9
        x = x * (10 ** (norm / 20) / rms)
        pk = np.abs(x).max()
        if pk > 0.89:  # keep 1 dB headroom
            x *= 0.89 / pk
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + '.wav')
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', '-', dst], input=pcm, check=True)
    return dst


def sheet(items, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    n = len(items)
    fig, axs = plt.subplots(n, 2, figsize=(12, 1.6 * n), gridspec_kw={'width_ratios': [3, 2]}, squeeze=False)
    for i, (name, x, m) in enumerate(items):
        a, b = axs[i]
        a.specgram(x + 1e-9, NFFT=1024, Fs=SR, noverlap=768, cmap='magma', vmin=-120)
        a.set_ylim(0, 12000)
        a.set_yticks([0, 3000, 6000, 12000])
        a.set_ylabel(name[:28], fontsize=7, rotation=0, ha='right', va='center')
        a.tick_params(labelsize=6)
        t = np.arange(len(x)) / SR
        b.plot(t, x, lw=0.4, color='#333')
        b.set_ylim(-1, 1)
        b.tick_params(labelsize=6)
        b.set_title(f"{m.get('dur')}s pk {m.get('peak_db')} rms {m.get('rms_db')} c {m.get('centroid_hz')}Hz {'; '.join(m.get('flags', []))}", fontsize=6, loc='left')
    fig.tight_layout()
    fig.savefig(out, dpi=90)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('files', nargs='+')
    a.add_argument('--sheet')
    a.add_argument('--json')
    a.add_argument('--norm', type=float, help='write copies with this RMS dBFS (e.g. -18)')
    a.add_argument('--trim', action='store_true', help='write copies with leading/trailing silence trimmed')
    a.add_argument('--out', default='qc-out')
    o = a.parse_args()
    items, rep = [], {}
    for p in o.files:
        x = load(p)
        m = measure(x)
        name = os.path.splitext(os.path.basename(p))[0]
        rep[name] = m
        items.append((name, x, m))
        print(f"{name:42s} {m.get('dur', 0):5.2f}s lead {m.get('lead_ms')}ms atk {m.get('attack_ms')}ms pk {m.get('peak_db')} rms {m.get('rms_db')} "
              f"c {m.get('centroid_hz')}Hz harsh {m.get('harsh')} low {m.get('low')} tail {m.get('tail_ms')}ms {'; '.join(m.get('flags', []))}")
        if o.norm is not None or o.trim:
            write_fixed(x, p, o.out, o.norm, o.trim)
    if o.json:
        json.dump(rep, open(o.json, 'w'), indent=1)
    if o.sheet:
        sheet(items, o.sheet)


if __name__ == '__main__':
    main()
