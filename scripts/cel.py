"""Cel engine. Drawings are moved, turned at a joint, or replaced by another drawing. They are never bent.

Rig folder: rig.json plus transparent PNGs that all share one canvas size (so every drawing is registered).
  {"canvas":[w,h], "feet":[x,y], "height":px,
   "parts":{"body":{"z":10,"drawings":{"rest":"body.png"}},
            "arm":{"z":20,"parent":"body","pivot":[x,y],"limit":[-30,45],"drawings":{"rest":"arm.png","open":"arm_open.png"}}},
   "poses":{"give":{"draw":{"body":"give"},"hide":["arm"]}},
   "cycles":{"walk":{"part":"body","draw":["w1",...],"fps":8,"advance":[px moved when each drawing appears, ...],"hide":["arm"]}},
   "mouth":"mouth", "eyes":"eyes"}
A part without a "rest" file may use null: nothing is drawn. See references/animation.md.
"""
import argparse, collections, functools, hashlib, importlib.util, json, math, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 30        # the film and the camera
DRAW = 12       # new character drawings per second ("on twos" at 24 fps)
W, H = 1920, 1080
EPS = 1e-6


# ---------------------------------------------------------------- timing
def on(t, fps=DRAW):
    """The moment of the drawing that is on screen at t. Between drawings nothing moves."""
    return math.floor(t * fps + 1e-6) / fps


def ease(u):
    """Slow out, slow in, the way a limb starts and stops."""
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (10 - 15 * u + 6 * u * u)


def keys(t, *K, fps=DRAW):
    """Key poses. K: (time, value, travel) with value a number, a tuple or a drawing name.
    The value holds until `travel` seconds before the next key, then eases into it. Names switch at their key."""
    t, prev = on(t, fps), K[0]
    for k in K[1:]:
        if t < k[0] - (k[2] if len(k) > 2 else 0.4):
            break
        if t < k[0]:
            if isinstance(k[1], str):
                break
            u = ease(1 - (k[0] - t) / (k[2] if len(k) > 2 else 0.4))
            a, b = np.asarray(prev[1], float), np.asarray(k[1], float)
            q = a + (b - a) * u
            return tuple(q) if q.ndim else float(q)
        prev = k
    return prev[1]


def cycle(t, names, fps=8, start=0.0):
    """Next drawing of a loop: flame, smoke, cloth, crowd."""
    return names[int(math.floor(max(0.0, t - start) * fps + 1e-6)) % len(names)]


def blink(t, times):
    """0 open, 1 half, 2 shut. One drawing half, two shut, one half."""
    for a in times:
        n = int(math.floor((on(t) - on(a)) * DRAW + 1e-6))
        if 0 <= n < 4:
            return (1, 2, 2, 1)[n]
    return 0


# ---------------------------------------------------------------- drawings
def rigid(m):
    """Only move, turn and even size are allowed. Stretch, shear and squash stop the render."""
    a, b, c, d = m[0, 0], m[0, 1], m[1, 0], m[1, 1]
    if abs(a - d) > EPS or abs(b + c) > EPS or a * d - b * c <= 0:
        raise ValueError("This transform bends the drawing. Turn it at a joint or make a new drawing.")
    return m


def shift(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def spin(deg, x, y):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return shift(x, y) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ shift(-x, -y)


def size(k):
    return np.diag([k, k, 1.0])


_kept, _room = collections.OrderedDict(), [1.5e9]


def drawing(path, level=0):
    """_drawing, remembered. Bounded by memory and not by number, so a long film with many paintings still fits."""
    k = (path, level)
    if k in _kept:
        _kept.move_to_end(k)
        return _kept[k]
    v = _drawing(path, level)
    _kept[k] = v
    while len(_kept) > 1 and sum(a.nbytes for a, _, _ in _kept.values()) > _room[0]:
        _kept.popitem(last=False)
    return v


@functools.lru_cache(2000)
def solid(path, level):
    """True when the picture has no transparent pixel, like a painting."""
    return bool(drawing(path, level)[0][..., 3].min() >= 1)


def _drawing(path, level):
    """(picture, x, y): cropped, colour multiplied by alpha, halved `level` times for clean reduction."""
    if level:
        a, x, y = drawing(path, level - 1)
        h, w = a.shape[:2]
        a = cv2.copyMakeBorder(a, y % 2, 0, x % 2, 0, cv2.BORDER_CONSTANT) if (x % 2 or y % 2) else a
        x, y = x - x % 2, y - y % 2
        h, w = a.shape[:2]
        a = cv2.copyMakeBorder(a, 0, h % 2, 0, w % 2, cv2.BORDER_CONSTANT)
        return cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA), x // 2, y // 2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    if im.ndim == 2 or im.shape[2] == 3:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA if im.ndim == 2 else cv2.COLOR_BGR2BGRA)
    ys, xs = np.nonzero(im[..., 3])
    if not len(xs):
        return np.zeros((2, 2, 4), np.float32), 0, 0
    x, y = max(0, xs.min() - 1), max(0, ys.min() - 1)
    a = im[y:ys.max() + 2, x:xs.max() + 2].astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a, int(x), int(y)


def put(fr, path, m, alpha=1.0):
    """Lay one drawing on the frame. m: 3x3, drawing pixels to frame pixels."""
    m = rigid(np.asarray(m, float))
    k = math.hypot(m[0, 0], m[1, 0])
    level = 0
    while k * 2 ** (level + 1) <= 1.0 and level < 5:
        level += 1
    a, x, y = drawing(str(path), level)
    # pixel centres: a halved drawing sits half a pixel off
    s = 2 ** level
    q = m @ np.array([[s, 0, (s - 1) / 2], [0, s, (s - 1) / 2], [0, 0, 1]]) @ shift(x, y)
    h, w = a.shape[:2]
    c = (q @ np.array([[-1, w, w, -1], [-1, -1, h, h], [1, 1, 1, 1]]))[:2]
    x0, y0 = max(0, int(np.floor(c[0].min()))), max(0, int(np.floor(c[1].min())))
    x1, y1 = min(fr.shape[1], int(np.ceil(c[0].max())) + 1), min(fr.shape[0], int(np.ceil(c[1].max())) + 1)
    if x0 >= x1 or y0 >= y1 or alpha <= 0:
        return
    q = shift(-x0, -y0) @ q
    whole = np.allclose(q[:2, :2], np.eye(2), atol=EPS) and np.allclose(q[:2, 2], np.round(q[:2, 2]), atol=1e-4)
    o = cv2.warpAffine(a, q[:2], (x1 - x0, y1 - y0), flags=cv2.INTER_NEAREST if whole else cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    o = np.clip(o, 0, 1) * alpha
    o[..., :3] = np.minimum(o[..., :3], o[..., 3:])
    r = fr[y0:y1, x0:x1]
    if alpha >= 1 and r.shape == fr.shape and fr.shape[2] == 3 and solid(str(path), level) and o[..., 3].min() >= 1:
        fr[:] = o[..., :3]  # a painting that fills the frame hides everything behind it
        return
    r *= 1 - o[..., 3:]
    r += o if fr.shape[2] == 4 else o[..., :3]


class Camera:
    """Moves over the painting: (centre x, centre y, zoom) in the scene's 1920x1080 picture units, from a to b.
    Things at depth > 1 are further away and slide less. The camera runs on every film frame."""
    def __init__(s, a, b=None, t0=0.0, t1=1.0):
        s.a, s.b, s.t0, s.t1 = a, b or a, t0, t1

    def at(s, t):
        u = min(max((t - s.t0) / max(s.t1 - s.t0, EPS), 0.0), 1.0)
        u = 0.5 * u + 0.5 * ease(u)
        return [p + (q - p) * u for p, q in zip(s.a, s.b)]

    def m(s, t, depth=1.0):
        x, y, z = s.at(t)
        z = 1 + (z - 1) / depth
        return shift(W / 2, H / 2) @ size(z) @ shift(-(960 + (x - 960) / depth), -(540 + (y - 540) / depth))


class Rig:
    def __init__(s, folder):
        s.dir = Path(folder)
        s.d = json.loads((s.dir / "rig.json").read_text())
        s.parts = s.d["parts"]
        for n, p in s.parts.items():
            if p.get("parent") and p["parent"] not in s.parts:
                raise ValueError(f"{n}: unknown parent {p['parent']}")

    def matrix(s, n, turn, slide):
        p = s.parts[n]
        m = np.eye(3)
        if n in turn:
            lo, hi = p.get("limit", (-25, 25))
            if not lo <= turn[n] <= hi:
                raise ValueError(f"{s.dir.name}.{n}: {turn[n]:.0f} deg is outside {lo}..{hi}. Use another drawing.")
            m = spin(turn[n], *p["pivot"])
        if n in slide:
            m = shift(*slide[n]) @ m
        return (s.matrix(p["parent"], turn, slide) if p.get("parent") else np.eye(3)) @ m

    def draw(s, fr, cam, t, x, y, height, turn=None, slide=None, pose=None, parts=None, mouth=None, eyes=0, flip=False, depth=1.0, alpha=1.0, shadow=0.28):
        """Feet at (x, y) in scene units, standing `height` units tall. turn: {part: degrees}. parts: {part: drawing}.
        pose: a name from "poses". mouth: a drawing name of the mouth part. eyes: 0, 1, 2 from blink()."""
        turn, slide, parts = turn or {}, slide or {}, dict(parts or {})
        P = s.d.get("poses", {}).get(pose, {}) if isinstance(pose, str) else pose or {}
        parts = {**P.get("draw", {}), **parts}
        hide = set(P.get("hide", ()))
        if mouth and s.d.get("mouth"):
            parts[s.d["mouth"]] = mouth
        if eyes and s.d.get("eyes"):
            parts[s.d["eyes"]] = ("rest", "half", "shut")[eyes]
        k = height / s.d["height"]
        fx, fy = s.d["feet"]
        base = cam.m(t, depth) @ shift(x, y) @ size(k) @ shift(-fx, -fy)
        if shadow:
            contact(fr, base @ np.array([fx, fy, 1.0]), height * 0.17 * cam.m(t, depth)[0, 0], shadow * alpha)
        layer = fr if alpha >= 1 and not flip else np.zeros((*fr.shape[:2], 4), np.float32)
        todo = [(p.get("z", 0), n, parts.get(n, "rest")) for n, p in s.parts.items() if n not in hide]
        for _, n, d in sorted(todo):
            if d not in s.parts[n]["drawings"]:
                raise KeyError(f"{s.dir.name}.{n} has no drawing '{d}'. Make it first (references/drawings.md).")
            f = s.parts[n]["drawings"][d]
            if f:
                put(layer, s.dir / f, base @ s.matrix(n, turn, slide))
        if layer is not fr:
            if flip:  # mirror about the feet, whole pixels, so no line is softened
                c = int(round(2 * (base @ np.array([fx, fy, 1.0]))[0]))
                src = c - np.arange(fr.shape[1])
                ok = (src >= 0) & (src < fr.shape[1])
                q = np.zeros_like(layer)
                q[:, ok] = layer[:, src[ok]]
                layer = q
            fr *= 1 - layer[..., 3:] * alpha
            fr += layer[..., :3] * alpha
        return base

    def walk(s, t, start, name="walk"):
        """(pose, pixels walked). The body advances only when the drawing changes, by that drawing's own step, so planted feet do not slide."""
        c = s.d["cycles"][name]
        n = int(math.floor(max(0.0, t - start) * c.get("fps", 8) + 1e-6))
        L, A = len(c["draw"]), c["advance"]
        far = (n // L) * sum(A) + sum(A[1:n % L + 1])
        return {"draw": {c["part"]: c["draw"][n % L]}, "hide": c.get("hide", [])}, far


# ---------------------------------------------------------------- place, light, air
def plate(fr, cam, t, path, depth=1.0, alpha=1.0):
    """A painted layer that covers 1920x1080 scene units (any even pixel size, 3840x2160 is best)."""
    put(fr, path, cam.m(t, depth) @ size(1920 / canvas(str(path))), alpha)


@functools.lru_cache(200)
def canvas(path):
    return Image.open(path).size[0]


def contact(fr, p, r, a):
    """Soft shadow where a figure touches the ground."""
    x0, x1, y0, y1 = int(max(0, p[0] - 2 * r)), int(min(W, p[0] + 2 * r)), int(max(0, p[1] - r * 0.5)), int(min(H, p[1] + r * 0.5))
    if x0 < x1 and y0 < y1:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        m = np.exp(-(((xx - p[0]) / r) ** 2 + ((yy - p[1]) / (r * 0.18)) ** 2)) * a
        fr[y0:y1, x0:x1] *= 1 - m[..., None] * np.float32([0.55, 0.75, 0.85])


def glow(fr, cam, t, x, y, r, colour=(0.45, 0.80, 1.0), a=0.3, depth=1.0):
    """Light added over a fire or lamp (BGR). It changes brightness, never the drawing."""
    m = cam.m(t, depth)
    q = m @ np.array([x, y, 1.0])
    r *= m[0, 0]
    x0, x1, y0, y1 = [int(v) for v in (max(0, q[0] - 2.4 * r), min(W, q[0] + 2.4 * r), max(0, q[1] - 2.4 * r), min(H, q[1] + 2.4 * r))]
    if x0 < x1 and y0 < y1:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-((xx - q[0]) ** 2 + (yy - q[1]) ** 2) / (r * r))[..., None] * a
        R = fr[y0:y1, x0:x1]
        R += (1 - R) * g * np.float32(colour)


AIR = {"petal": ((0.72, 0.62, 0.95), 55, 7), "leaf": ((0.35, 0.62, 0.50), 70, 9), "dust": ((0.80, 0.93, 1.0), 6, 2), "snow": ((1.0, 1.0, 1.0), 60, 3), "ember": ((0.35, 0.65, 1.0), -80, 2)}


def air(fr, t, kind="petal", n=8, seed=1, keep=()):
    """A few falling petals, leaves or motes. keep: (x, y, r) circles in frame pixels, such as faces, that stay clear."""
    col, fall, r = AIR[kind]
    g = np.random.default_rng(seed)
    for _ in range(n):
        x0, y0, p, s = g.uniform(0, W), g.uniform(0, H + 200), g.uniform(0, 6.3), g.uniform(0.7, 1.3)
        x = (x0 + 18 * t * s + 26 * math.sin(t * 1.1 * s + p)) % (W + 80) - 40
        y = (y0 + fall * t * s) % (H + 200) - 100
        if any((x - a) ** 2 + (y - b) ** 2 < c * c for a, b, c in keep):
            continue
        q = int(r * 3)
        a, b = int(x) - q, int(y) - q
        if a < 0 or b < 0 or a + 2 * q >= W or b + 2 * q >= H:
            continue
        m = np.zeros((2 * q, 2 * q), np.uint8)
        ax = (r, max(1, int(r * (0.35 + 0.4 * abs(math.sin(t * 1.7 + p)))))) if kind in ("petal", "leaf") else (r, r)
        cv2.ellipse(m, (int((x - a) * 16), int((y - b) * 16)), (ax[0] * 16, ax[1] * 16), math.degrees(p + 0.8 * math.sin(t * s + p)), 0, 360, 255, -1, cv2.LINE_AA, 4)
        m = (m.astype(np.float32) / 255 * (0.9 if kind in ("petal", "leaf") else 0.45))[..., None]
        R = fr[b:b + 2 * q, a:a + 2 * q]
        R *= 1 - m
        R += np.float32(col) * m


# ---------------------------------------------------------------- captions and scene changes
def _font(px, name=None):
    for f, i in ((name, 0), ("/System/Library/Fonts/Helvetica.ttc", 1), ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 0), ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0), ("C:/Windows/Fonts/arialbd.ttf", 0)):
        if f and os.path.exists(f):
            return ImageFont.truetype(f, px, index=i)
    return ImageFont.load_default(px)


@functools.lru_cache(16)
def _caption(text):
    f, L = _font(52), text.split("|")
    if len(L) > 2:
        raise ValueError("Two caption lines at most: " + text)
    m, o = Image.new("L", (W, 170), 0), Image.new("L", (W, 170), 0)
    d, e = ImageDraw.Draw(m), ImageDraw.Draw(o)
    for i, l in enumerate(L):
        w = d.textlength(l, font=f)
        if w > W * 0.92:
            raise ValueError("Caption too wide, split it with | : " + l)
        q = ((W - w) / 2, 12 + (i + 2 - len(L)) * 62)
        d.text(q, l, font=f, fill=255)
        e.text(q, l, font=f, fill=255, stroke_width=4, stroke_fill=255)
    a, b = np.asarray(m, np.float32) / 255, np.asarray(o, np.float32) / 255
    b = np.clip(b + 0.55 * cv2.GaussianBlur(np.roll(b, (3, 2), (0, 1)), (0, 0), 5), 0, 1) * 0.9
    return a[..., None], b[..., None]


def caption(fr, text, k=1.0):
    """White bold Helvetica, dark outline, 52 px, same base line in the whole film."""
    if text and k > 0:
        a, b = _caption(text)
        R = fr[H - 205:H - 35]
        R += (np.float32([0.13, 0.09, 0.11]) - R) * b * k
        R += (np.float32([0.98, 0.99, 1.0]) - R) * a * k


def veil(a, b, u):
    """Change of place or time: a melts into its own colours, they become the colours of b, b clears. Never one picture over the other."""
    q = [cv2.resize(cv2.GaussianBlur(cv2.resize(x, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 11), (W, H), interpolation=cv2.INTER_CUBIC) for x in (a, b)]
    k = ease(u)
    g = q[0] * (1 - k) + q[1] * k
    g += (np.float32([0.90, 0.96, 1.0]) - g) * 0.16
    w = ease(min(1.0, 2.1 * min(u, 1 - u)))
    return (a if u < 0.5 else b) * (1 - w) + g * w


# ---------------------------------------------------------------- film
class Shot:
    """draw(fr, cam, t): paints one frame; t is film time. enter: "cut", or "veil" when place or time changes."""
    def __init__(s, name, start, end, draw, cam_a=(960, 540, 1.0), cam_b=None, enter="cut"):
        s.name, s.start, s.end, s.draw, s.enter = name, start, end, draw, enter
        s.cam = Camera(cam_a, cam_b, start, end)
        for c in (s.cam.a, s.cam.b):
            x, y, z = c
            if not (960 / z - 1 <= x <= 1920 - 960 / z + 1 and 540 / z - 1 <= y <= 1080 - 540 / z + 1):
                raise ValueError(f"{name}: camera {c} looks past the edge of the painting")
            if z > 2.2:
                raise ValueError(f"{name}: zoom {z} is soft. Use a closer drawing.")

    def frame(s, t):
        fr = np.zeros((H, W, 3), np.float32)
        s.draw(fr, s.cam, t)
        return fr


class Film:
    """shots in order. captions: [(start, end, text)]. sound: a wav for the whole film."""
    def __init__(s, shots, captions=(), sound=None, veil_s=1.2):
        s.shots, s.captions, s.sound, s.v = shots, list(captions), sound, veil_s
        for a, b in zip(shots, shots[1:]):
            if abs(a.end - b.start) > 1e-3:
                raise ValueError(f"gap between {a.name} and {b.name}")
        s.dur = shots[-1].end

    def frame(s, t):
        i = next((i for i, q in enumerate(s.shots) if t < q.end), len(s.shots) - 1)
        fr, h = None, s.v / 2
        for j in (i, i + 1):
            if 0 < j < len(s.shots) and s.shots[j].enter == "veil" and abs(t - s.shots[j].start) < h:
                fr = veil(s.shots[j - 1].frame(t), s.shots[j].frame(t), (t - s.shots[j].start) / s.v + 0.5)
        fr = s.shots[i].frame(t) if fr is None else fr
        for a, b, x in s.captions:
            if a <= t < b:
                caption(fr, x, min(1.0, (t - a) / 0.15, (b - t) / 0.15))
        fr *= min(1.0, t / 0.8 + 0.02, (s.dur - t) / 1.2)
        return (np.clip(fr, 0, 1) * 255 + _dither()).astype(np.uint8)


@functools.lru_cache(1)
def _dither():
    return np.random.default_rng(0).random((H, W, 1), np.float32) * 0.999  # the same in every frame: still parts stay still


def load(path):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    s = importlib.util.spec_from_file_location("film", path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m.film


_film = None
PART = 120  # frames in one finished piece of film
CODEC = ["-c:v", "libx264", "-crf", "14", "-preset", "medium", "-tune", "animation", "-threads", "1", "-vf", "scale=in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def _init(path, room):
    global _film
    cv2.setNumThreads(1)
    _room[0] = room
    _film = load(path)


def _part(a):
    """Draw frames n0 to n1 straight into a small finished video. Nothing else is written to disk."""
    n0, n1, out = a
    tmp = out + ".tmp.mp4"
    c = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *CODEC, "-video_track_timescale", "15360", tmp], stdin=subprocess.PIPE)
    try:
        for i in range(n0, n1):
            c.stdin.write(_film.frame(i / FPS).tobytes())
    finally:
        c.stdin.close()
        bad = c.wait()
    if bad:
        raise RuntimeError(f"ffmpeg failed on frames {n0} to {n1}")
    os.replace(tmp, out)
    return n1 - n0


def render(o, f):
    d = Path(o.out).with_suffix(".parts")
    d.mkdir(parents=True, exist_ok=True)
    note = d / "made_from.json"
    now = dict(code=hashlib.sha256(Path(o.film).read_bytes()).hexdigest(), shots=[[s.name, round(s.start, 4), round(s.end, 4)] for s in f.shots])
    old = json.loads(note.read_text()) if note.exists() else None
    if o.fresh:
        [x.unlink() for x in d.glob("*.mp4")]
    elif old and old["shots"] != now["shots"]:
        sys.exit("The shots or their times changed. Render with --fresh.")
    elif old and old["code"] != now["code"] and not o.redo:
        sys.exit("The film changed. Add --redo SHOT[,SHOT] to draw only those shots again, or --fresh for everything.")
    b = min(o.b or f.dur, f.dur)
    n0, n1 = round(o.a * FPS), round(b * FPS)
    q = [(max(n0, k), min(n1, k + PART)) for k in range(n0 // PART * PART, n1, PART)]
    for name in filter(None, (o.redo or "").split(",")):
        hit = [s for s in f.shots if s.name == name]
        if not hit:
            sys.exit(f"no shot named {name}: " + ", ".join(s.name for s in f.shots))
        for s in hit:  # a veil shows this shot a little before and after its own time
            for x in d.glob("*.mp4"):
                x0, x1 = map(int, x.name.split(".")[0].split("-"))
                if x0 / FPS < s.end + f.v and x1 / FPS > s.start - f.v:
                    x.unlink()
    note.write_text(json.dumps(now))
    q = [(x, y, str(d / f"{x:06d}-{y:06d}.mp4")) for x, y in q]
    todo, done = [x for x in q if not Path(x[2]).exists()], 0
    total = sum(y - x for x, y, _ in todo)
    try:
        ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        ram = 8e9
    with Pool(o.jobs, _init, (o.film, 0.4 * ram / o.jobs)) as P:
        for k in P.imap_unordered(_part, todo):
            done += k
            print(done, "/", total, flush=True)
    (d / "list.txt").write_text("".join(f"file '{Path(x[2]).name}'\n" for x in q))
    c = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(d / "list.txt")]
    if f.sound and Path(f.sound).exists():
        c += ["-ss", str(o.a), "-i", str(f.sound), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"]
    subprocess.run(c + ["-c:v", "copy", "-t", str((n1 - n0) / FPS), "-movflags", "+faststart", o.out], check=True)
    print(o.out)


def main():
    p = argparse.ArgumentParser(description="cel.py still FILM.py OUT.png T... | cel.py render FILM.py OUT.mp4 [--from A --to B] [--fresh | --redo SHOT,SHOT]")
    p.add_argument("cmd", choices=["still", "render"])
    p.add_argument("film")
    p.add_argument("out")
    p.add_argument("times", nargs="*", type=float)
    p.add_argument("--from", dest="a", type=float, default=0)
    p.add_argument("--to", dest="b", type=float)
    p.add_argument("--fresh", action="store_true", help="draw everything again")
    p.add_argument("--redo", metavar="SHOT[,SHOT]", help="after a fix inside some shots: draw only those again")
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) - 3))
    o = p.parse_args()
    f = load(o.film)
    if o.cmd == "still":
        L = [cv2.resize(f.frame(t), (960, 540), interpolation=cv2.INTER_AREA) for t in o.times]
        for i, t in zip(L, o.times):
            cv2.putText(i, f"{t:.2f}", (10, 30), 0, 0.8, (0, 0, 255), 2)
        while len(L) % 3 and len(L) > 3:
            L.append(L[0] * 0)
        n = min(3, len(L))
        cv2.imwrite(o.out, np.vstack([np.hstack(L[i:i + n]) for i in range(0, len(L), n)]))
        return print(o.out)
    render(o, f)


if __name__ == "__main__":
    main()
