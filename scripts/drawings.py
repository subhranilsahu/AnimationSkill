"""Turn finished pictures into registered cel layers. Nothing here changes the shape of a drawing.
drawings.py cut IN.png OUT.png                       remove the flat backdrop
drawings.py split SHEET.png DIR NAME NAME ...        one sheet on a flat backdrop -> one picture per figure, left to right, top to bottom
drawings.py pose BASE.png NEW.png OUT.png --height N  put a new pose on BASE's canvas: same feet point, NEW's figure N px tall
drawings.py patch BASE.png NEW.png OUT.png --box X Y W H   mouth or eyes: line NEW up with BASE, keep only the box, soft edge
drawings.py limb BASE.png LIMB.png REST.png --poly X Y X Y ... [--behind CLEAN.png]   lift an arm out along its outline
drawings.py soften IN.png OUT.png                    pull heavy black lines to thin soft charcoal, colours a little softer
"""
import argparse, sys
from pathlib import Path

import cv2
import numpy as np


def read(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None:
        sys.exit("cannot read " + p)
    return a if a.ndim == 3 and a.shape[2] == 4 else np.dstack([a if a.ndim == 3 else cv2.cvtColor(a, cv2.COLOR_GRAY2BGR), np.full(a.shape[:2], 255, np.uint8)])


def save(p, a):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(p, a)
    print(p, a.shape[1], "x", a.shape[0])


def unmix(a, q, bg, d):
    """Strong backdrop colour (green, cyan): take its share out of every edge pixel, so outlines stay whole. Inside the figure nothing changes."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((d < 60).astype(np.uint8))
    big = np.zeros(n, np.uint8)
    big[1:] = st[1:, 4] > 5
    near = cv2.dilate(big[lab], np.ones((9, 9))) > 0
    ax = bg - bg.mean()
    share = np.clip(((q - q.mean(2, keepdims=True)) @ ax) / (ax @ ax), 0, 1)
    share = np.where(near, np.clip((share - 0.04) / 0.88, 0, 1), 0)[..., None]
    k = 1 - share[..., 0]
    n, lab, st, _ = cv2.connectedComponentsWithStats((k > 0.5).astype(np.uint8))
    keep = np.zeros(n, np.uint8)
    keep[1:] = st[1:, 4] > 400
    k = k * cv2.dilate(keep[lab], np.ones((5, 5)))
    c = np.clip((q - share * bg) / np.maximum(1 - share, 0.15), 0, 255)
    return np.dstack([c, k * 255]).round().astype(np.uint8)


def key(a):
    if a[..., 3].min() < 250:
        return a
    q = a[..., :3].astype(np.float32)
    rim = np.concatenate([q[:8].reshape(-1, 3), q[-8:].reshape(-1, 3), q[:, :8].reshape(-1, 3), q[:, -8:].reshape(-1, 3)])
    bg = np.median(rim, 0)
    if np.median(np.abs(rim - bg).sum(1)) > 16:
        sys.exit("The backdrop is not one flat colour. Ask for the drawing again on a flat backdrop.")
    d = np.sqrt(((q - bg) ** 2).sum(2))
    if np.ptp(bg) > 90:
        return unmix(a, q, bg, d)
    n, lab, st, _ = cv2.connectedComponentsWithStats((d < 42).astype(np.uint8))
    big = np.zeros(n, np.uint8)
    big[1:] = st[1:, 4] > 220
    hole = big[lab]
    edge = cv2.dilate(hole, np.ones((7, 7))) > 0
    k = np.where(edge, np.clip((cv2.GaussianBlur(d, (0, 0), 0.6) - 28) / 105, 0, 1), 1).astype(np.float32)
    n, lab, st, _ = cv2.connectedComponentsWithStats((k > 0.5).astype(np.uint8))
    keep = np.zeros(n, np.uint8)
    keep[1:] = st[1:, 4] > 400
    k *= cv2.dilate(keep[lab], np.ones((5, 5)))
    core = (k > 0.97).astype(np.uint8)  # edge colour comes from inside the figure, so no backdrop rim
    _, lab = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    tab = np.zeros((lab.max() + 1, 3), np.uint8)
    tab[lab[ys, xs]] = a[ys, xs, :3]
    return np.dstack([np.where(core[..., None] > 0, a[..., :3], tab[lab]), (k * 255).astype(np.uint8)])


def box(a):
    ys, xs = np.nonzero(a[..., 3] > 40)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def feet(a):
    x0, y0, x1, y1 = box(a)
    xs = np.nonzero(a[y1 - max(4, (y1 - y0) // 25):y1, :, 3] > 40)[1]
    return (xs.min() + xs.max()) / 2, y1


def place(a, m, wh):
    """Even size and move only."""
    q = a.astype(np.float32) / 255
    q[..., :3] *= q[..., 3:]
    if m[0, 0] < 0.7:
        q = cv2.GaussianBlur(q, (0, 0), 0.35 / m[0, 0])
    o = np.clip(cv2.warpAffine(q, m, wh, flags=cv2.INTER_CUBIC), 0, 1)
    o[..., :3] = np.where(o[..., 3:] > 0.002, np.clip(o[..., :3] / np.maximum(o[..., 3:], 0.002), 0, 1), 0)
    return (o * 255 + 0.5).astype(np.uint8)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["cut", "split", "pose", "patch", "limb", "soften"])
    p.add_argument("a", nargs="+")
    p.add_argument("--box", type=int, nargs=4)
    p.add_argument("--poly", type=float, nargs="+")
    p.add_argument("--height", type=float)
    p.add_argument("--behind")
    o = p.parse_args()
    a = read(o.a[0])
    if o.cmd == "cut":
        save(o.a[1], key(a))
    elif o.cmd == "split":
        a, names = key(a), o.a[2:]
        m = (a[..., 3] > 40).astype(np.uint8)
        r = max(3, min(a.shape[:2]) // 90)
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((r, r))))
        big = sorted(range(1, n), key=lambda i: -st[i, 4])[:len(names)]
        if len(big) < len(names) or st[big[-1], 4] < 0.08 * st[big[0], 4]:
            sys.exit(f"Found fewer than {len(names)} separate figures. Look at the sheet.")
        tall = np.median([st[i, 3] for i in big])
        big.sort(key=lambda i: (round((st[i, 1] + st[i, 3] / 2) / (tall * 0.9)), st[i, 0]))
        for i, nm in zip(big, names):
            x, y, w, h = st[i, :4]
            c = a[y:y + h, x:x + w].copy()
            c[..., 3][lab[y:y + h, x:x + w] != i] = 0
            save(str(Path(o.a[1]) / (nm + ".png")), cv2.copyMakeBorder(c, 20, 20, 20, 20, cv2.BORDER_CONSTANT))
    elif o.cmd == "pose":
        b, c = key(a), key(read(o.a[1]))
        x0, y0, x1, y1 = box(c)
        k = (o.height or box(b)[3] - box(b)[1]) / (y1 - y0)
        if k > 1.15:
            print(f"WARNING: enlarged {k:.2f} times, it will look soft. Ask for a larger drawing.")
        (bx, by), (cx, cy) = feet(b), feet(c)
        save(o.a[2], place(c, np.float32([[k, 0, bx - k * cx], [0, k, by - k * cy]]), (b.shape[1], b.shape[0])))
    elif o.cmd == "patch":
        if not o.box:
            sys.exit("--box X Y W H")
        x, y, w, h = o.box
        b, c = a, read(o.a[1])
        g = [cv2.cvtColor(q[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32) for q in (b, c)]
        pad = int(max(w, h) * 1.2)
        X0, Y0, X1, Y1 = max(0, x - pad), max(0, y - pad), min(b.shape[1], x + w + pad), min(b.shape[0], y + h + pad)
        T, M = g[0][Y0:Y1, X0:X1], np.full((Y1 - Y0, X1 - X0), 255, np.uint8)
        M[y - Y0:y - Y0 + h, x - X0:x - X0 + w] = 0  # the box itself is what changed: do not match on it
        best = (-2,)
        base = b.shape[1] / c.shape[1]
        for s in np.linspace(0.96, 1.04, 17) * base:
            q = cv2.resize(g[1], None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
            if q.shape[0] >= T.shape[0] and q.shape[1] >= T.shape[1]:
                r = cv2.matchTemplate(q, T, cv2.TM_CCORR_NORMED, mask=M)
                r[~np.isfinite(r)] = -1
                _, v, _, l = cv2.minMaxLoc(r)
                best = max(best, (v, float(s), l))
        v, s, l = best
        new = place(c, np.float32([[s, 0, X0 - l[0]], [0, s, Y0 - l[1]]]), (b.shape[1], b.shape[0]))
        m = np.zeros(b.shape[:2], np.float32)
        cv2.ellipse(m, (x + w // 2, y + h // 2), (w // 2, h // 2), 0, 0, 360, 1, -1, cv2.LINE_AA)
        f = max(1.0, min(w, h) * 0.05)
        m = np.clip((cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3)), iterations=int(2 * f)), (0, 0), f)), 0, 1)
        ring = (m > 0.02) & (m < 0.6) & (b[..., 3] > 250)
        gap = new[..., :3].astype(np.float32) - b[..., :3]
        near = ring & (np.abs(gap).max(2) < 40)  # skin beside the patch in both pictures
        if near.any():  # even out a small difference in skin colour, never repaint
            d = np.clip(np.median(gap[near], 0), -12, 12)
            new[..., :3] = np.clip(new[..., :3] - d, 0, 255)
        off = float((np.abs(new[..., :3].astype(np.float32) - b[..., :3]).max(2)[ring] > 45).mean()) if ring.any() else 0
        new[..., 3] = (m * b[..., 3]).astype(np.uint8)
        print("match", round(float(v), 4), "size", round(s / base, 3), f"edge that does not fit {off:.0%}", "" if off < 0.2 and v > 0.96 else "POOR: the box cuts through the mouth or eye (enlarge it), or the face is a different drawing. View it.")
        save(o.a[2], new)
    elif o.cmd == "limb":
        P = np.float32(o.poly).reshape(-1, 2)
        m = np.zeros(a.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.int32(P * 16)], 255, cv2.LINE_AA, 4)
        k = m.astype(np.float32) / 255
        L, r = a.copy(), a.copy()
        L[..., 3] = (a[..., 3] * k).astype(np.uint8)
        if o.behind:
            c = read(o.behind)
            if c.shape[:2] != a.shape[:2]:
                sys.exit("--behind must be on the same canvas (use pose first)")
            r[..., :3] = (a[..., :3] * (1 - k[..., None]) + c[..., :3] * k[..., None]).astype(np.uint8)
            r[..., 3] = (a[..., 3] * (1 - k) + c[..., 3] * k).astype(np.uint8)
        else:
            r[..., 3] = (a[..., 3] * (1 - k)).astype(np.uint8)
            print("The body now has a hole where the limb was. Give --behind, or keep the limb covering it at every angle.")
        save(o.a[1], L)
        save(o.a[2], r)
    else:
        q = a[..., :3].astype(np.float32) / 255
        lum = q.max(2, keepdims=True)
        ink = np.clip((0.42 - lum) / 0.30, 0, 1)
        g = q.mean(2, keepdims=True)
        q = g + (q - g) * 0.92
        q = q * (1 - 0.55 * ink) + np.float32([0.27, 0.24, 0.27]) * 0.55 * ink
        a[..., :3] = (np.clip(q * 0.97 + 0.03, 0, 1) * 255).astype(np.uint8)
        save(o.a[1], a)


if __name__ == "__main__":
    main()
