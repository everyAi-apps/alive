#!/usr/bin/env python3
"""springs.py - convert spring settings between Apple (duration, bounce),
physics (stiffness, damping, mass) and second-order dynamics (f, z).

  python3 tools/springs.py apple 0.45 0.3
  python3 tools/springs.py physics 200 18 [mass]
  python3 tools/springs.py fz 2.2 0.7

Also prints overshoot % and settle time (to 2%) from a quick simulation.
MIT License. Part of the "alive" animation skill.
"""
import math, sys


def from_apple(d, b):
    k = (2 * math.pi / d) ** 2
    c = 4 * math.pi * (1 - b) / d if b >= 0 else 4 * math.pi / (d * (1 + b))
    return k, c, 1.0


def to_fz(k, c, m):
    return math.sqrt(k / m) / (2 * math.pi), c / (2 * math.sqrt(k * m))


def from_fz(f, z, m=1.0):
    w = 2 * math.pi * f
    return w * w * m, 2 * z * w * m, m


def to_apple(k, c, m):
    f, z = to_fz(k, c, m)
    d = 1 / f
    b = 1 - z if z <= 1 else 1 - 1 / z
    return d, b


def simulate(k, c, m, T=1 / 600, secs=4):
    x, v, peak, settle = 0.0, 0.0, 0.0, None
    for i in range(int(secs / T)):
        a = (k * (1 - x) - c * v) / m
        v += a * T
        x += v * T
        peak = max(peak, x)
        if abs(1 - x) > 0.02:
            settle = None
        elif settle is None:
            settle = i * T
    return (peak - 1) * 100, settle


def main(a):
    if len(a) < 3:
        sys.exit(__doc__)
    kind, vals = a[0], [float(x) for x in a[1:]]
    if kind == 'apple':
        k, c, m = from_apple(*vals[:2])
    elif kind == 'physics':
        k, c = vals[:2]; m = vals[2] if len(vals) > 2 else 1.0
    elif kind == 'fz':
        k, c, m = from_fz(*vals[:2])
    else:
        sys.exit(__doc__)
    f, z = to_fz(k, c, m)
    d, b = to_apple(k, c, m)
    over, settle = simulate(k, c, m)
    print(f'physics : stiffness={k:.1f} damping={c:.2f} mass={m:g}')
    print(f'f, z    : f={f:.3f} Hz  z={z:.3f}   (alive.js: new Second({f:.2f}, {z:.2f}, r))')
    print(f'apple   : duration={d:.3f} s  bounce={b:.3f}')
    print(f'result  : overshoot={over:.1f}%  settles (2%) in {settle if settle is None else round(settle, 3)} s')


if __name__ == '__main__':
    main(sys.argv[1:])
