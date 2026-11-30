#!/usr/bin/env python3
"""Auto-rig: turn a picture of a character into animation-ready vector parts with pivots.

Bring your own character as a PNG (transparent or plain background) and get:
  rig.svg      layered vector art, one <g id="..."> per part, with data-pivot="x,y"
  rig.json     parts, pivots, parents, bounding boxes and colours (for exporters and the engine)
  rig-preview.png  the parts tinted and pivots marked, to check by eye

How it works (no AI model needed; works best on flat, cartoon or vector-style art):
  1. Separate the character from the background (alpha, or the border colour).
  2. Split the silhouette into lobes at its narrow joints (watershed on the distance
     transform); two lobes whose union is as convex as the pieces (an
     over-split blob) are merged back, while real joints (notches) keep parts apart.
  3. The two thickest touching lobes are head (upper) and body (lower); every other
     lobe is an appendage (ears, horns, arms, wings, legs, tail).
  4. Name appendages by where they attach (top = ears, upper sides = arms/wings,
     bottom = legs, lower side/back = tail). Rename with --names if needed.
  5. Symmetry: a left part whose right twin has no visible joint (e.g. an ear drawn
     flush with the head) is mirrored and carved out (--no-mirror to turn off).
  6. Pivot = middle of the line where a part touches its parent; the body pivots at the feet.
  7. Each colour region is traced to vector shapes (vtracer if installed for smooth curves,
     otherwise straight-edged polygons, ideal for flat or faceted art) and placed in its part.

Usage:
  python3 tools/auto_rig.py character.png --out rigdir/ [--sprites] [--carve head:umbrella:ellipse:258,205,118,112:outside] [--merge tail,tail-2]
  python3 tools/auto_rig.py character.png --out rigdir/ [--colors 10] [--peak 0.05] [--neck 0.985]
      [--names '{"app1":"earL","app2":"earR"}'] [--simplify 1.5]
"""
import argparse, json, os, sys
import numpy as np
import cv2
from PIL import Image


# ---------- 1. foreground ----------
def foreground(img):
    if img.shape[2] == 4 and img[..., 3].min() < 250:
        return img[..., 3] > 128
    rgb = img[..., :3].astype(int)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, 0)
    if np.sqrt(((border - bg) ** 2).sum(-1)).mean() > 25:
        print('warning: the background is not plain (scene, gradient or props). Cut the character out first '
              '(a transparent PNG; the open-source rembg tool does this) or the rig will include the scene.', file=sys.stderr)
    diff = np.sqrt(((rgb - bg) ** 2).sum(-1))
    m = diff > 30
    # keep the largest blob plus anything big attached; fill holes (eyes on a white face etc.)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if n > 1:
        keep = 1 + np.argsort(-st[1:, cv2.CC_STAT_AREA])
        big = [k for k in keep if st[k, cv2.CC_STAT_AREA] > 0.02 * st[keep[0], cv2.CC_STAT_AREA]]
        m = np.isin(lab, big)
    return fill_holes(m)


def fill_holes(m):
    h, w = m.shape
    ff = (~m).astype(np.uint8)
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 2)
    return m | (ff == 1)


# ---------- 2-3. split the silhouette into lobes at its necks ----------
def lobes(fg, peak_frac, neck_ratio):
    """Watershed on the distance transform: each lobe is a roughly convex blob
    (head, body, ear, tail, leg...). Lobes joined by a wide boundary are merged."""
    dt = cv2.distanceTransform(fg.astype(np.uint8), cv2.DIST_L2, 5)
    ys, xs = np.nonzero(fg)
    size = max(np.ptp(ys), np.ptp(xs))
    sm = cv2.GaussianBlur(dt, (0, 0), max(1.0, size * 0.01))
    k = max(3, int(size * peak_frac)) | 1
    peaks = (sm >= cv2.dilate(sm, np.ones((k, k), np.uint8)) - 1e-6) & (sm > 0.06 * sm.max()) & fg
    n, mk = cv2.connectedComponents(peaks.astype(np.uint8), connectivity=8)
    try:
        from skimage.segmentation import watershed
        lab = watershed(-sm, mk, mask=fg).astype(int)
    except ImportError:  # fallback: grow markers by nearest peak (geodesic-ish)
        lab = mk.astype(int).copy()
        frontier = lab.copy()
        for _ in range(int(size)):
            grown = cv2.dilate(frontier.astype(np.uint16), np.ones((3, 3), np.uint8)).astype(int)
            new = fg & (lab == 0) & (grown > 0)
            if not new.any():
                break
            lab[new] = grown[new]; frontier = lab
    # merge lobes whose shared boundary is wide compared with the smaller lobe's thickness
    changed = True
    while changed:
        changed = False
        ids = [i for i in np.unique(lab) if i > 0]
        best = None
        for i in ids:
            mi = lab == i
            di = cv2.dilate(mi.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            for j in np.unique(lab[di & ~mi]):
                if j <= 0 or j < i:
                    continue
                mj = lab == j
                border = (di & mj).sum()
                tiny = min(mi.sum(), mj.sum()) < 0.004 * fg.sum()
                # same blob split twice? then the union is as convex as its pieces.
                # a real joint (ear on head, leg under body) leaves notches: the union is less convex.
                su, sa, sb = solidity(mi | mj), solidity(mi), solidity(mj)
                r = su / max(1e-6, max(sa, sb))
                if r > neck_ratio or tiny:
                    if best is None or r > best[0]:
                        best = (r, i, j)
        if best:
            lab[lab == best[2]] = best[1]
            changed = True
    out = [(lab == i) for i in np.unique(lab) if i > 0]
    # protrusions with no joint of their own (an ear drawn into the head): open each lobe with a
    # disc about as thick as the lobe; what the disc cannot reach and is big enough is a part
    extra = []
    for m in out:
        D = dt[m].max()
        r = int(0.42 * D)
        if r < 4:
            extra.append(m); continue
        core = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)
        n, cl, st, _ = cv2.connectedComponentsWithStats((m & ~core).astype(np.uint8), 8)
        keep = core.copy()
        for k in range(1, n):
            piece = cl == k
            pdt = cv2.distanceTransform(piece.astype(np.uint8), cv2.DIST_L2, 5).max()
            if piece.sum() > 0.04 * m.sum() and pdt > 0.12 * D and np.ptp(np.nonzero(piece)[0]) + 1 > 0.5 * D:
                piece = chord_cut(m, piece, D)
                keep &= ~piece
                extra.append(piece)
            else:
                keep |= piece
        extra.append(keep)
    return [m for m in extra if m.sum() > 0], dt


def chord_cut(lobe, piece, D):
    """Straighten the cut between a protrusion and its lobe: cut along the line joining the two
    concave corners (convexity defects) nearest the protrusion, like a real joint."""
    cs, _ = cv2.findContours(lobe.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    try:
        hull = cv2.convexHull(c, returnPoints=False)
        dfx = cv2.convexityDefects(c, hull)
    except cv2.error:
        return piece
    if dfx is None:
        return piece
    dfx = dfx.reshape(-1, 4)
    pts = [tuple(c[int(f)][0]) for s_, e_, f, d in dfx if d / 256 > 0.04 * D]
    ys, xs = np.nonzero(piece)
    pc = np.array([xs.mean(), ys.mean()])
    # contact zone: piece pixels next to the rest of the lobe
    rest = lobe & ~piece
    touch = piece & cv2.dilate(rest.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    ty, tx = np.nonzero(touch)
    if len(tx) == 0 or len(pts) < 2:
        return piece
    tc = np.array([tx.mean(), ty.mean()])
    near = sorted(pts, key=lambda p: np.hypot(p[0] - tc[0], p[1] - tc[1]))[:4]
    best = None
    for i in range(len(near)):
        for j in range(i + 1, len(near)):
            a, b = np.array(near[i], float), np.array(near[j], float)
            L = np.hypot(*(b - a))
            if L < 0.3 * D or L > 2.5 * D:
                continue
            score = np.hypot(*((a + b) / 2 - tc))
            if best is None or score < best[0]:
                best = (score, a, b)
    if best is None:
        return piece
    _, a, b = best
    H, W = lobe.shape
    yy, xx = np.mgrid[0:H, 0:W]
    side = (b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])
    s0 = (b[0] - a[0]) * (pc[1] - a[1]) - (b[1] - a[1]) * (pc[0] - a[0])
    half = lobe & ((side > 0) if s0 > 0 else (side < 0))
    n, cl = cv2.connectedComponents(half.astype(np.uint8), connectivity=8)
    lab = cl[int(pc[1]), int(pc[0])] if half[int(pc[1]), int(pc[0])] else np.bincount(cl[piece & half].ravel()).argmax() if (piece & half).any() else 0
    if lab == 0:
        return piece
    cut = cl == lab
    # sanity: the cut must stay a protrusion (not swallow the lobe)
    return cut if cut.sum() < 0.45 * lobe.sum() and (cut & piece).sum() > 0.5 * piece.sum() else piece


def solidity(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return 0.0
    hull = cv2.convexHull(np.vstack(cs))
    return float(m.sum() / max(1.0, cv2.contourArea(hull)))


def core_and_appendages(fg, peak_frac, neck_ratio=0.985):
    L, dt = lobes(fg, peak_frac, neck_ratio)
    L.sort(key=lambda m: -(dt[m].max() ** 2 * 0 + m.sum()))
    # head and body are the two thickest lobes that touch each other
    thick = sorted(L, key=lambda m: -dt[m].max())
    a = thick[0]
    b = None
    da = cv2.dilate(a.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    for m in thick[1:]:
        if (da & m).any() and m.sum() > 0.08 * fg.sum() and dt[m].max() > 0.45 * dt[a].max():
            b = m; break
    if b is None:
        return None, a, [m for m in L if m is not a]
    ya, yb = np.nonzero(a)[0].mean(), np.nonzero(b)[0].mean()
    head, body = (a, b) if ya < yb else (b, a)
    apps = [m for m in L if m is not a and m is not b]
    return head, body, apps


def mirror_missing(parts):
    """Symmetric characters: if earL exists but earR was swallowed by the head (no visible
    joint), mirror earL across the parent's axis and carve the matching region out."""
    by = {p['name']: p for p in parts}
    for p in list(parts):
        nm = p['name']
        if not nm or nm[-1] not in 'LR' or p['parent'] not in by:
            continue
        twin = nm[:-1] + ('R' if nm[-1] == 'L' else 'L')
        if twin in by:
            continue
        par = by[p['parent']]
        ys, xs = np.nonzero(par['mask'])
        m = p['mask']
        yy, xx = np.nonzero(m)

        def mirrored(ax):
            mm = np.zeros_like(m)
            xm = np.round(2 * ax - xx).astype(int)
            ok = (xm >= 0) & (xm < m.shape[1])
            mm[yy[ok], xm[ok]] = True
            return mm
        # the symmetry axis is where the mirrored part best lands on the parent
        span = np.ptp(xs)
        best = max(np.arange(xs.mean() - 0.2 * span, xs.mean() + 0.2 * span, 2),
                   key=lambda ax: (mirrored(ax) & par['mask']).sum())
        axis = best
        mm = mirrored(axis)
        mm = cv2.morphologyEx(mm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
        carve = mm & par['mask']
        allfg = np.any([q['mask'] for q in parts], 0)
        ring = cv2.dilate(carve.astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool) & ~carve
        on_edge = (ring & ~allfg).sum() / max(1, ring.sum())  # a real twin sticks out of the silhouette
        if carve.sum() > 0.6 * mm.sum() and carve.sum() < 0.45 * par['mask'].sum() and on_edge > 0.2:
            par['mask'] = par['mask'] & ~carve
            pv = [2 * axis - p['pivot'][0], p['pivot'][1]]
            parts.append({'name': twin, 'mask': carve, 'parent': p['parent'], 'pivot': pv, 'mirrored': True})
            by[twin] = parts[-1]


def contact_pivot(part, parent):
    d = cv2.dilate(parent.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    touch = part & d
    if touch.sum() < 3:
        # nearest point of the part to the parent
        dist = cv2.distanceTransform((~parent).astype(np.uint8), cv2.DIST_L2, 3)
        ys, xs = np.nonzero(part)
        i = np.argmin(dist[ys, xs])
        return [float(xs[i]), float(ys[i])]
    ys, xs = np.nonzero(touch)
    return [float(xs.mean()), float(ys.mean())]


def name_appendage(app, pivot, head, body):
    ys, xs = np.nonzero(app)
    cx, cy = xs.mean(), ys.mean()
    hy = np.nonzero(head)[0] if head is not None else None
    by, bx = np.nonzero(body)
    bcx = bx.mean()
    side = 'L' if cx < bcx else 'R'
    attached_to_head = head is not None and pivot[1] < (hy.max() if hy is not None else 0) + 2
    if head is None:  # a head-only character (blob, chibi): things on top are ears
        by_, bx_ = np.nonzero(body)
        if pivot[1] < by_.min() + 0.35 * np.ptp(by_) and cy < pivot[1]:
            return 'ear' + ('L' if cx < bx_.mean() else 'R'), 'body'
    if attached_to_head:
        if cy < hy.min() + 0.5 * (hy.max() - hy.min()):
            return 'ear' + side, 'head'
        return 'cheek' + side, 'head'
    btop, bbot = by.min(), by.max()
    rel = (pivot[1] - btop) / max(1, bbot - btop)
    span_x = np.ptp(xs) / max(1, np.ptp(bx))
    if rel > 0.78 and cy > bbot - 0.15 * (bbot - btop):
        return 'leg' + side, 'body'
    if rel > 0.45 and (abs(cx - bcx) > 0.45 * np.ptp(bx) or span_x > 0.6):
        return 'tail', 'body'
    if span_x > 0.7 and rel < 0.6:
        return 'wing' + side, 'body'
    return 'arm' + side, 'body'


# ---------- 6. colours and vector shapes ----------
def quantize(img, fg, k):
    px = img[..., :3][fg].reshape(-1, 3).astype(np.float32)
    k = min(k, max(2, len(np.unique(px[::7], axis=0))))
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, lab, cen = cv2.kmeans(px, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    q = np.full(fg.shape, -1, int)
    q[fg] = lab.ravel()
    return q, cen.astype(int)


def polys_from_mask(m, simplify):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < 12:
            continue
        a = cv2.approxPolyDP(c, simplify, True).reshape(-1, 2)
        if len(a) >= 3:
            out.append(a.tolist())
    return out


def hexc(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in c[:3])


def build(img, o):
    fg = foreground(img)
    head, body, apps = core_and_appendages(fg, o.peak, o.neck)
    parts = [{'name': 'body', 'mask': body, 'parent': None}]
    by, bx = np.nonzero(body)
    parts[0]['pivot'] = [float(bx.mean()), float(by.max())]  # feet / contact point
    if head is not None:
        parts.append({'name': 'head', 'mask': head, 'parent': 'body', 'pivot': contact_pivot(head, body)})
    # appendages form chains: a lobe touching head/body is a root segment, a lobe touching
    # only other appendages is the next segment (tails and limbs get spring-ready chains)
    def touch(m1, m2):
        return int((cv2.dilate(m1.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & m2).sum())
    placed = {'body': body}
    if head is not None:
        placed['head'] = head
    todo = list(range(len(apps)))
    names = {}
    used = {}
    for _ in range(len(apps) + 1):
        progress = False
        for idx in list(todo):
            m = apps[idx]
            cand = [(touch(m, pm), pn) for pn, pm in placed.items()]
            cand = [c for c in cand if c[0] > 0]
            if not cand:
                continue
            core_c = [c for c in cand if c[1] in ('head', 'body')]
            pt, pn = max(core_c) if core_c else max(cand)
            pv = contact_pivot(m, placed[pn])
            if pn in ('head', 'body'):
                nm, _ = name_appendage(m, pv, head, body)
                if pn == 'head' and not nm.startswith(('ear', 'cheek')):
                    nm = 'horn' + nm[-1] if nm[-1] in 'LR' else 'horn'
                used[nm] = used.get(nm, 0) + 1
                if used[nm] > 1:
                    nm = f'{nm}_{used[nm]}'
            else:
                root = pn.split('-')[0]
                used[root + '-seg'] = used.get(root + '-seg', 1) + 1
                nm = f'{root}-{used[root + "-seg"]}'
            parts.append({'name': nm, 'mask': m, 'parent': pn, 'pivot': pv})
            placed[nm] = m
            todo.remove(idx)
            progress = True
        if not progress:
            break
    for idx in todo:  # floating bits: attach to the body
        parts.append({'name': f'part{idx}', 'mask': apps[idx], 'parent': 'body', 'pivot': contact_pivot(apps[idx], body)})
    if not o.no_mirror:
        mirror_missing(parts)
    for spec in (o.carve or []):
        carve(parts, spec)
    for spec in (o.merge or []):
        merge(parts, spec)
    by = {p['name']: p for p in parts}
    for spec in (o.pivot or []):  # name:x,y
        n, xy = spec.split(':')
        if n in by:
            by[n]['pivot'] = [float(v) for v in xy.split(',')]
    for spec in (o.parent or []):  # name:parent
        n, par = spec.split(':')
        if n in by and (par in by or par == ''):
            by[n]['parent'] = par or None
    if o.names:
        ren = json.loads(o.names)
        for p in parts:
            p['name'] = ren.get(p['name'], p['name'])
    # colour regions -> part shapes
    q, cen = quantize(img, fg, o.colors)
    owner = np.full(fg.shape, -1, int)
    for i, p in enumerate(parts):
        owner[p['mask']] = i
    # pixels of fg not claimed (thin borders) -> nearest part
    if (fg & (owner < 0)).any():
        dist_idx = np.zeros(fg.shape, int)
        best = np.full(fg.shape, 1e9)
        for i, p in enumerate(parts):
            d = cv2.distanceTransform((~p['mask']).astype(np.uint8), cv2.DIST_L2, 3)
            sel = d < best
            best[sel] = d[sel]; dist_idx[sel] = i
        owner[fg & (owner < 0)] = dist_idx[fg & (owner < 0)]
    for i, p in enumerate(parts):
        shapes = []
        for c in range(len(cen)):
            m = (owner == i) & (q == c)
            if m.sum() < 15:
                continue
            for poly in polys_from_mask(m, o.simplify):
                shapes.append({'fill': hexc(cen[c]), 'points': poly, 'area': int(m.sum())})
        shapes.sort(key=lambda s: -s['area'])
        p['shapes'] = shapes
        ys, xs = np.nonzero(p['mask'])
        p['bbox'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return fg, parts


def shape_mask(kind, params, shape):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    v = [float(x) for x in params.split(',')]
    if kind == 'ellipse':
        cx, cy, rx, ry = v
        return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
    if kind == 'rect':
        x0, y0, x1, y1 = v
        return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    if kind == 'below':
        return yy >= v[0]
    if kind == 'above':
        return yy < v[0]
    raise SystemExit(f'unknown carve shape {kind}')


def carve(parts, spec):
    """--carve FROM:NEW:SHAPE:PARAMS[:inside|outside] moves pixels of part FROM that fall inside (or outside)
    a shape into a new part NEW. For props that overlap with no joint (an umbrella over the head)."""
    bits = spec.split(':')
    src, new, kind, params = bits[:4]
    side = bits[4] if len(bits) > 4 else 'inside'
    by = {p['name']: p for p in parts}
    if src not in by:
        raise SystemExit(f'--carve: no part named {src} (have {", ".join(by)})')
    m = shape_mask(kind, params, by[src]['mask'].shape)
    sel = by[src]['mask'] & (m if side == 'inside' else ~m)
    if not sel.any():
        return
    by[src]['mask'] = by[src]['mask'] & ~sel
    ys, xs = np.nonzero(sel)
    pv = contact_pivot(sel, by[src]['mask']) if by[src]['mask'].any() else [float(xs.mean()), float(ys.mean())]
    parts.append({'name': new, 'mask': sel, 'parent': src if new != src else by[src].get('parent'), 'pivot': pv})


def merge(parts, spec):
    """--merge A,B[,C]: join parts into the first one (e.g. a tail split into segments you want rigid)."""
    names = spec.split(',')
    by = {p['name']: p for p in parts}
    keep = by[names[0]]
    for n in names[1:]:
        if n in by:
            keep['mask'] = keep['mask'] | by[n]['mask']
            for q in parts:
                if q.get('parent') == n:
                    q['parent'] = names[0]
            parts.remove(by[n])


def write_sprites(img, parts, out):
    """Cut-out PNG per part (keeps painted texture, grain and soft edges that polygons lose)."""
    d = os.path.join(out, 'sprites')
    os.makedirs(d, exist_ok=True)
    rgba = img if img.shape[2] == 4 else np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    info = {}
    for p in parts:
        m = p['mask']
        if not m.any():
            continue
        m2 = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)  # 1 px overlap hides seams
        ys, xs = np.nonzero(m2)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        spr = rgba[y0:y1, x0:x1].copy()
        spr[..., 3] = np.where(m2[y0:y1, x0:x1], spr[..., 3], 0)
        Image.fromarray(spr, 'RGBA').save(os.path.join(d, f"{p['name']}.png"), optimize=True)
        info[p['name']] = {'x': int(x0), 'y': int(y0), 'w': int(x1 - x0), 'h': int(y1 - y0)}
    return info


def write(img, fg, parts, out):
    os.makedirs(out, exist_ok=True)
    h, w = fg.shape
    order = sorted(range(len(parts)), key=lambda i: (0 if parts[i]['name'].startswith(('tail', 'wing')) else 2 if parts[i]['name'] == 'head' else 1))
    order = [i for i in order if not parts[i]['name'].startswith(('ear', 'arm'))] + [i for i in order if parts[i]['name'].startswith('arm')]
    # ears sit behind the head in most designs; put them right before the head
    hi = next((k for k, i in enumerate(order) if parts[i]['name'] == 'head'), len(order))
    ears = [i for i in range(len(parts)) if parts[i]['name'].startswith('ear')]
    order = order[:hi] + ears + order[hi:]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">']
    for i in order:
        p = parts[i]
        svg.append(f'  <g id="{p["name"]}" data-pivot="{p["pivot"][0]:.1f},{p["pivot"][1]:.1f}" data-parent="{p["parent"] or ""}">')
        for s in p['shapes']:
            svg.append('    <polygon points="' + ' '.join(f'{x},{y}' for x, y in s['points']) + f'" fill="{s["fill"]}"/>')
        svg.append('  </g>')
    svg.append('</svg>')
    open(os.path.join(out, 'rig.svg'), 'w').write('\n'.join(svg))
    meta = {'artboard': [w, h], 'order': [parts[i]['name'] for i in order],
            'parts': [{k: v for k, v in p.items() if k != 'mask'} for p in parts]}
    for p in meta['parts']:
        p['shape_count'] = len(p['shapes'])
    open(os.path.join(out, 'rig.json'), 'w').write(json.dumps(meta, indent=1))
    # preview
    base = img[..., :3].copy().astype(float) * 0.35 + 165
    rng = np.random.default_rng(3)
    for p in parts:
        col = rng.integers(40, 230, 3)
        base[p['mask']] = base[p['mask']] * 0.3 + col * 0.7
    prev = base.clip(0, 255).astype(np.uint8)
    for p in parts:
        x, y = map(int, p['pivot'])
        cv2.circle(prev, (x, y), max(4, w // 120), (20, 20, 20), -1)
        cv2.circle(prev, (x, y), max(2, w // 240), (255, 255, 255), -1)
        cv2.putText(prev, p['name'], (p['bbox'][0], max(12, p['bbox'][1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, max(0.4, w / 1400), (10, 10, 10), 1, cv2.LINE_AA)
    Image.fromarray(prev).save(os.path.join(out, 'rig-preview.png'))
    return meta


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('image')
    a.add_argument('--out', default='rig')
    a.add_argument('--colors', type=int, default=10, help='max colours to keep (flat art: 6-14)')
    a.add_argument('--peak', type=float, default=0.05, help='lobe detection size as a share of the character size (lower = more, smaller parts)')
    a.add_argument('--neck', type=float, default=0.985, help='merge two touching lobes when their union is at least this convex relative to the more convex piece (higher = more parts)')
    a.add_argument('--simplify', type=float, default=1.5, help='polygon simplification in pixels')
    a.add_argument('--names', help='JSON map to rename detected parts')
    a.add_argument('--no-mirror', action='store_true', help='do not complete missing left/right twins by symmetry')
    a.add_argument('--sprites', action='store_true', help='also write a PNG cut-out per part (best for painted or textured art)')
    a.add_argument('--carve', action='append', help='FROM:NEW:ellipse|rect|below|above:PARAMS[:inside|outside], e.g. head:umbrella:ellipse:258,205,118,112:outside')
    a.add_argument('--pivot', action='append', help='NAME:x,y to set a pivot by hand (art direction)')
    a.add_argument('--parent', action='append', help='NAME:PARENT to re-parent a part (e.g. umbrella:armR)')
    a.add_argument('--merge', action='append', help='A,B,... join parts into A')
    a.add_argument('--max-size', type=int, default=1200)
    o = a.parse_args()
    im = Image.open(o.image).convert('RGBA')
    if max(im.size) > o.max_size:
        s = o.max_size / max(im.size)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    img = np.asarray(im)
    fg, parts = build(img, o)
    meta = write(img, fg, parts, o.out)
    if o.sprites:
        meta['sprites'] = write_sprites(img, parts, o.out)
        json.dump(meta, open(os.path.join(o.out, 'rig.json'), 'w'), indent=1)
        print('wrote', len(meta['sprites']), 'sprite cut-outs to', os.path.join(o.out, 'sprites'))
    for p in meta['parts']:
        print(f"{p['name']:<8} parent={p['parent'] or '-':<5} pivot=({p['pivot'][0]:.0f},{p['pivot'][1]:.0f}) shapes={p['shape_count']}")
    print('wrote', os.path.join(o.out, 'rig.svg'), 'rig.json', 'rig-preview.png')


if __name__ == '__main__':
    main()
