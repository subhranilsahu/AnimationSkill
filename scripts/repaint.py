"""Living paintings: lift only the eyelids, the mouth or the flames from an edited copy of a painting.
repaint.py BASE.png EDIT.png OUT.png --box X0 Y0 X1 Y1 [--box ...] [--fire]
The edit is laid over the base by moving, turning and even sizing only; each box then slides a few pixels until its rim fits.
OUT is a transparent layer of the painting's size: draw it with cel.plate() straight after the painting. OUT_check.jpg shows before and after."""
import argparse
from pathlib import Path
import cv2
import numpy as np


def aligned(base, edit):
    a, b = cv2.imread(str(base)), cv2.imread(str(edit))
    if a is None or b is None:
        raise SystemExit("cannot read the pictures")
    h, w = a.shape[:2]
    b = cv2.resize(b, (w, h), interpolation=cv2.INTER_CUBIC)
    o = cv2.ORB_create(6000)
    (ka, da), (kb, db) = [o.detectAndCompute(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), None) for x in (a, b)]
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, True).match(db, da), key=lambda q: q.distance)[:1800]
    M, ok = cv2.estimateAffinePartial2D(np.float32([kb[q.queryIdx].pt for q in m]), np.float32([ka[q.trainIdx].pt for q in m]), ransacReprojThreshold=1.5)
    if M is None or ok.mean() < 0.25:
        raise SystemExit("POOR: the edit is a different picture. Ask for it again with 'every line where it is'.")
    return a, cv2.warpAffine(b, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def piece(a, c, box, feather=3, reach=7):
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = max(0, x0 - 26), max(0, y0 - 26), min(a.shape[1], x1 + 26), min(a.shape[0], y1 + 26)
    A, C = [cv2.cvtColor(q[Y0:Y1, X0:X1], cv2.COLOR_BGR2GRAY).astype(np.float32) for q in (a, c)]
    rim = np.ones(A.shape, bool)
    rim[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = False
    slide = lambda q, dx, dy: cv2.warpAffine(q, np.float32([[1, 0, dx], [0, 1, dy]]), (q.shape[1], q.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    S = np.arange(-reach, reach + .1, .5)
    e, dx, dy = min((float(np.minimum(np.abs(slide(C, x, y) - A), 60)[rim].mean()), x, y) for x in S for y in S)
    w, r = slide(c[Y0:Y1, X0:X1], dx, dy).astype(np.float32), a[Y0:Y1, X0:X1].astype(np.float32)
    same = rim & (np.abs(w - r).max(2) < 28)
    if same.any():
        w += np.median((r - w)[same], 0)
    k = np.zeros(A.shape, np.float32)
    k[y0 - Y0 + feather:y1 - Y0 - feather, x0 - X0 + feather:x1 - X0 - feather] = 1
    k = cv2.GaussianBlur(k, (0, 0), feather * .55)
    o = np.zeros((*a.shape[:2], 4), np.uint8)
    o[Y0:Y1, X0:X1] = np.dstack([np.clip(w, 0, 255), k * 255]).round().astype(np.uint8)
    print(f"box {box}: rim difference {e:.1f}, moved {dx:+.1f} {dy:+.1f}" + ("  LOOK CLOSELY" if e > 16 else ""))
    return o


def fire(a, c, box):
    hot = 0
    for q in (a, c):
        h = cv2.cvtColor(q, cv2.COLOR_BGR2HSV)
        hot = np.maximum(hot, ((h[..., 0] < 34) & (h[..., 1] > 120) & (h[..., 2] > 205)).astype(np.uint8))
    hot = cv2.dilate(cv2.morphologyEx(hot, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    x0, y0, x1, y1 = box
    k = np.zeros(a.shape[:2], np.float32)
    k[y0:y1, x0:x1] = hot[y0:y1, x0:x1]
    return np.dstack([c, (cv2.GaussianBlur(k, (0, 0), 1.6) * 255).round().astype(np.uint8)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base"), p.add_argument("edit"), p.add_argument("out")
    p.add_argument("--box", nargs=4, type=int, action="append", required=True)
    p.add_argument("--fire", action="store_true")
    g = p.parse_args()
    a, c = aligned(g.base, g.edit)
    o = None
    for b in g.box:
        q = fire(a, c, b) if g.fire else piece(a, c, b)
        o = q if o is None else np.where(q[..., 3:] > o[..., 3:], q, o)
    cv2.imwrite(g.out, o)
    k = o[..., 3:] / 255.0
    n = (a * (1 - k) + o[..., :3] * k).astype(np.uint8)
    B = np.array(g.box)
    x0, y0, x1, y1 = max(0, B[:, 0].min() - 60), max(0, B[:, 1].min() - 60), B[:, 2].max() + 60, B[:, 3].max() + 60
    cv2.imwrite(str(Path(g.out).with_suffix("")) + "_check.jpg", cv2.resize(np.hstack([a[y0:y1, x0:x1], n[y0:y1, x0:x1]]), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
