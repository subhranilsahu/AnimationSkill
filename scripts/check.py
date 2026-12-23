"""Proof that nothing bends, floats or breaks.
check.py rig RIGDIR [OUT.jpg]     every drawing on one canvas, joints covered, sizes equal; OUT shows each part at its limits
check.py film FILM.py OUT.jpg     redraws sampled frames twice, once with the film's code and once with only rigid placements of
                                  the source drawings, and compares them; finds breathing, floating, late jumps; OUT is a sheet to look at
check.py video FILM.mp4 [FILM.py] size, frame rate, unplanned jumps, black frames, loudness, silences
Exit code 1 when something fails."""
import json, re, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

import cel

FAIL = []


def bad(*a):
    FAIL.append(" ".join(map(str, a)))
    print("FAIL", *a)


def rgba(p):
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim < 3 or a.shape[2] != 4:
        bad(p.name, "is missing or has no transparency")
        return None
    return a


def rig(folder, out=None):
    r = cel.Rig(folder)
    d, P, A = r.d, r.parts, {}
    for n, p in P.items():
        for k, f in p["drawings"].items():
            a = rgba(r.dir / f) if f else None
            if a is not None:
                A[n, k] = a
                if [a.shape[1], a.shape[0]] != d["canvas"]:
                    bad(f, "is", a.shape[1::-1], "not the rig canvas", d["canvas"], "- it cannot be registered")
    small = {d.get("mouth"), d.get("eyes")}
    for (n, k), a in A.items():
        b = A.get((n, "rest"))
        if b is None or k == "rest" or n in small or b.shape != a.shape or "pivot" in P[n]:
            continue
        ya, yb = np.nonzero(a[..., 3].max(1) > 40)[0], np.nonzero(b[..., 3].max(1) > 40)[0]
        if len(ya) and len(yb) and abs(ya[-1] - yb[-1]) > 0.02 * d["height"]:
            bad(n, k, "feet are", int(ya[-1] - yb[-1]), "px off the rest drawing")
        ca, cb = (np.array([q[..., i][q[..., 3] > 200].mean() for i in range(3)]) for q in (a, b))
        if np.abs(ca - cb).max() > 28:
            bad(n, k, "colours differ from the rest drawing")
    for n, p in P.items():
        if "pivot" not in p:
            continue
        x, y = map(int, p["pivot"])
        up = p.get("parent")
        for k in p["drawings"]:
            a, b = A.get((n, k)), A.get((up, "rest"))
            if a is not None and not a[max(0, y - 2):y + 3, x - 2:x + 3, 3].min(initial=255) > 200:
                bad(n, k, "is not painted at its joint", p["pivot"])
            if a is not None and b is not None and b[y, x, 3] < 200:
                bad(up, "is not painted behind the joint of", n)
            if a is not None and b is not None:  # holes that open when the limb turns
                lo, hi = p.get("limit", (-25, 25))
                for t in (lo, hi):
                    m = cel.spin(t, *p["pivot"])[:2]
                    turned = cv2.warpAffine(a[..., 3], m, tuple(d["canvas"]))
                    here = cv2.circle(np.zeros(b.shape[:2], np.uint8), (x, y), int(0.03 * d["height"]), 1, -1) > 0
                    gap = here & (a[..., 3] > 200) & (np.maximum(turned, b[..., 3]) < 60)
                    if gap.sum() > 0.03 * here.sum():
                        bad(n, k, f"opens a gap at the joint at {t} degrees")
    if out:
        T = []
        for turn in [{}] + [{n: v} for n, p in P.items() if "pivot" in p for v in p.get("limit", (-25, 25))]:
            f = np.full((cel.H, cel.W, 3), 0.8, np.float32)
            r.draw(f, cel.Camera((960, 540, 1)), 0, 960, 1040, 980, turn=turn)
            f = (f[:, 480:1440] * 255).astype(np.uint8).copy()
            cv2.putText(f, str(turn), (10, 40), 0, 1.1, (0, 0, 200), 2)
            T.append(cv2.resize(f, (480, 540), interpolation=cv2.INTER_AREA))
        T += [T[0] * 0] * (-len(T) % 4)
        cv2.imwrite(out, np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]))


BEND = r"\b(remap|warpAffine|warpPerspective|resize|getAffineTransform|getPerspectiveTransform|PiecewiseAffine\w*|ThinPlate\w*|MESH|QUAD|transform|liquify|grid_sample|roll)\s*\("


def film(path, out):
    for i, l in enumerate(Path(path).read_text().splitlines(), 1):
        if re.search(BEND, l.split("#")[0]):
            bad(f"{Path(path).name}:{i} changes picture shape: {l.strip()[:90]}")
    state = dict(shadow=None, inside=0, log=[])
    real = {n: getattr(cel, n) for n in ("put", "plate", "contact", "glow", "air")}
    rdraw = cel.Rig.draw

    def both(fn):
        def f(fr, *a, **k):
            if state["inside"] or state["shadow"] is None or fr is state["shadow"]:
                return fn(fr, *a, **k)
            state["inside"] = 1
            try:
                r = fn(fr, *a, **k)
                state["inside"] = 2
                fn(state["shadow"], *a, **k)
            finally:
                state["inside"] = 0
            return r
        return f

    for n, fn in real.items():
        setattr(cel, n, both(fn))

    def draw(s, fr, cam, t, x, y, height, *a, **k):
        if state["inside"] == 0:
            state["log"].append((id(s), s.dir.name, t, x, y, height))
        return both(lambda f, *q, **w: rdraw(s, f, *q, **w))(fr, cam, t, x, y, height, *a, **k)

    cel.Rig.draw = draw
    F = cel.load(path)
    tiles, worst = [], 0
    for s in F.shots:
        n = max(3, min(9, int(s.end - s.start) + 1))
        for j in range(n):
            t = s.start + (s.end - s.start) * (j + 0.5) / n
            state["shadow"] = np.zeros((cel.H, cel.W, 3), np.float32)
            fr = np.zeros_like(state["shadow"])
            s.draw(fr, s.cam, t)
            e = np.abs(np.clip(fr, 0, 1) - np.clip(state["shadow"], 0, 1)).max(2)
            m = cv2.morphologyEx((e > 0.05).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
            worst = max(worst, float(e.max()))
            if m.sum() > 150:
                y, x = np.nonzero(m)
                bad(f"{s.name} at {t:.2f}s: {int(m.sum())} pixels are not the source drawings, x {x.min()}-{x.max()}, y {y.min()}-{y.max()}")
            if j in (0, n // 2, n - 1):
                q = cv2.resize((np.clip(fr, 0, 1) * 255).astype(np.uint8), (640, 360), interpolation=cv2.INTER_AREA)
                cv2.putText(q, f"{s.name} {t:.2f}", (8, 24), 0, 0.7, (0, 0, 255), 2)
                tiles.append(q)
        state["shadow"], state["log"] = None, []
        z = np.zeros((cel.H, cel.W, 3), np.float32)
        put0, cel.put = cel.put, lambda *a, **k: None  # positions only
        for t in np.arange(s.start, s.end, 1 / cel.DRAW):
            s.draw(z, s.cam, float(t))
        cel.put = put0
        by = {}
        for k, name, t, x, y, h in state["log"]:
            by.setdefault((k, name), []).append((x, y, h))
        for (k, name), L in by.items():
            if len(L) > 1.5 * (s.end - s.start) * cel.DRAW + 4:
                continue  # the same rig used for several people in one shot
            L = np.array(L, float)
            dh = np.diff(L[:, 2])
            if np.sum(np.diff(np.sign(dh[np.abs(dh) > 1e-6])) != 0) >= 2:
                bad(s.name, name, "size goes up and down: breathing by scaling")
            for q, ax in ((L[:, 0], "sideways"), (L[:, 1], "up and down")):
                v = np.diff(q)
                if np.sum(np.diff(np.sign(v[np.abs(v) > 1e-6])) != 0) >= 4:
                    bad(s.name, name, "whole figure moves", ax, "again and again: floating or shaking")
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]))
    print(len(tiles) // 3, "shots compared, largest pixel difference", round(worst, 4), "- now look at", out)


def video(p, film_py=None):
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", p], capture_output=True, text=True).stdout)
    v = next(s for s in q["streams"] if s["codec_type"] == "video")
    print(v["width"], "x", v["height"], v["r_frame_rate"], q["format"]["duration"], "s")
    if (v["width"], v["height"], v["r_frame_rate"]) != (1920, 1080, "30/1"):
        bad("not 1920x1080 at 30 fps")
    F = cel.load(film_py) if film_py else None
    cuts = [s.start for s in F.shots] if F else []
    c, prev, i, last, d, B = cv2.VideoCapture(p), None, 0, None, [], []
    while True:
        ok, f = c.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (192, 108), interpolation=cv2.INTER_AREA).astype(np.float32)
        d.append(0 if prev is None else float(np.abs(g - prev).mean()))
        B.append(float(g.mean()))
        prev, i = g, i + 1
    d = np.array(d)
    n = np.pad(d, 2)
    around = np.maximum(n[:-4], n[4:])  # a jump is one sudden frame, a fade or a camera move is not
    for i in np.nonzero((d > 5) & (d > 3 * around))[0]:
        if F and min(abs(i / 30 - k) for k in cuts) > 0.08:
            bad(f"unplanned jump at {i / 30:.2f}s")
    dark = [i / 30 for i, b in enumerate(B) if b < 4 and 1 < i / 30 < len(B) / 30 - 1.5]
    if dark:
        bad(f"black frames from {dark[0]:.2f}s")
    if any(s["codec_type"] == "audio" for s in q["streams"]):
        e = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "silencedetect=noise=-45dB:d=2,ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])
        print("loudness", I, "LUFS, peak", re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", e)[-1], "dB")
        if not -18.5 < I < -13.5:
            bad("loudness should be near -16 LUFS")
        for a in re.findall(r"silence_start: ([\d.]+)", e):
            if float(a) < float(q["format"]["duration"]) - 3:
                bad("silence of 2 s or more at", a)
    else:
        bad("no sound")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("rig", "film", "video") or (a[0] == "film" and len(a) < 3):
        sys.exit(__doc__)
    {"rig": rig, "film": film, "video": video}[a[0]](*a[1:])
    print("PASSED" if not FAIL else f"{len(FAIL)} FAILED")
    sys.exit(bool(FAIL))
