"""Film sound around the voices. sound.py TIMELINE.json OUT.wav SECONDS [PLACES.json]
PLACES.json: {"places":[{"kind":"river|forest|hall|fire|ocean|crowd|night","start":0,"end":20,"level":1}], "bells":[3.2], "flute":[[5.0,[[0,0.8],[4,1.2],[2,1.5]]]], "steps":[[12,16]]}
Flute notes are [semitones above A4, seconds]. Everything is made in code. Air stays low and drops under speech."""
import json, sys, wave
from pathlib import Path

import numpy as np

from voice import load

R = 48000
MAKE = {"river": [(350, 1700, 0.0075)], "forest": [(1800, 5200, 0.0035), (180, 520, 0.0024)], "hall": [(180, 520, 0.0010)], "fire": [(70, 420, 0.016)],
        "ocean": [(90, 700, 0.0095), (180, 1400, 0.007)], "crowd": [(260, 980, 0.010)], "night": [(180, 520, 0.0015)]}
BIRDS = {"river", "forest", "hall"}


def main(tl, out, secs, places=None):
    T, d = json.loads(Path(tl).read_text()), Path(tl).parent
    P = json.loads(Path(places).read_text()) if places else {}
    N = int(float(secs) * R)
    t, g = np.arange(N, dtype=np.float32) / R, np.random.default_rng(4)
    mix = np.zeros((N, 2), np.float32)

    def band(n, lo, hi):
        X, f = np.fft.rfft(g.normal(0, 1, n)), np.fft.rfftfreq(n, 1 / R)
        y = np.fft.irfft(X / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), n)
        return (y / y.std()).astype(np.float32)

    def add(at, x, p=0.0, k=1.0):
        i = max(0, int(at * R))
        m = min(len(x), N - i)
        if m > 0:
            mix[i:i + m] += (np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * k)[:m]

    for q in P.get("places", [dict(kind="hall", start=0, end=float(secs))]):
        a, b, k = q["start"], q["end"], q.get("level", 1)
        e = np.clip((t - a) / 1.6 + 0.5, 0, 1) * np.clip((b - t) / 1.6 + 0.5, 0, 1) * k
        for i, (lo, hi, v) in enumerate(MAKE[q["kind"]]):
            add(0, band(N, lo, hi) * (0.5 + 0.5 * np.clip(np.sin(2 * np.pi * t / (4.3 + 3 * i) + i), 0, 1)) * e * v, (-0.3, 0.3)[i % 2])
        u = a + 0.8
        while q["kind"] in BIRDS and u < b - 1:
            f0, p = g.uniform(2300, 3600), g.uniform(-0.8, 0.8)
            for j in range(int(g.integers(2, 6))):
                s = np.arange(int(0.1 * R)) / R
                add(u + j * 0.16, np.sin(2 * np.pi * np.cumsum(f0 * (1 + g.uniform(-0.1, 0.2) * s / 0.1)) / R) * np.sin(np.pi * s / 0.1) ** 2, p, 0.008)
            u += g.uniform(1.8, 4.0)
        if q["kind"] == "fire":
            for u in np.arange(a, b, 0.11):
                s = np.arange(int(0.03 * R)) / R
                add(u + g.uniform(-0.05, 0.05), g.normal(0, 1, len(s)) * np.exp(-s * g.uniform(160, 420)), g.uniform(-0.5, 0.5), g.uniform(0.004, 0.022))
    s = np.arange(6 * R) / R  # a soft plucked drone holds the film together
    for k, (m, off) in enumerate([(1.5, 0), (2, 1.05), (2, 2.1), (1, 3.15)]):
        v = sum(np.sin(2 * np.pi * 110 * m * h * (1 + 0.0004 * h) * s) * np.exp(-s * (0.55 + 0.16 * h)) / h ** 0.9 for h in range(1, 12)) * np.minimum(s / 0.02, 1)
        for u in np.arange(off, float(secs) - 3, 4.2):
            add(u, v, (-0.3, 0.3, 0.15, -0.1)[k], 0.0105)
    for u in P.get("bells", []):
        s = np.arange(5 * R) / R
        add(u, sum(np.sin(2 * np.pi * 660 * m * s) * np.exp(-s * q) * k for m, q, k in ((1, 0.8, 1), (2.01, 1.3, 0.5), (2.98, 1.9, 0.35))) * np.minimum(s / 0.004, 1), 0, 0.04)
    for at, notes in P.get("flute", []):
        f = np.concatenate([np.full(int(q * R), 440 * 2 ** (n / 12)) for n, q in notes])
        k = np.hanning(int(0.11 * R))
        f = np.exp(np.convolve(np.pad(np.log(f), len(k) // 2, "edge"), k / k.sum(), "valid")[:len(f)])
        s = np.arange(len(f)) / R
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.0045 * np.sin(2 * np.pi * 4.9 * s) * np.clip(s / 1.2, 0, 1))) / R
        x = (np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph) + 0.035 * band(len(f), 900, 4200)) * np.minimum(s / 0.25, 1) * np.minimum((s[-1] - s) / 0.5, 1)
        add(at, x, 0.15, 0.014)
        add(at + 0.31, x, -0.35, 0.004)
    for a, b in P.get("steps", []):
        for u in np.arange(a, b, 0.6):
            s = np.arange(int(0.14 * R)) / R
            add(u, band(len(s), 110, 900) * np.exp(-s * 38) * np.minimum(s / 0.006, 1), 0, 0.01)
    vo, duck = np.zeros((N, 2), np.float32), np.zeros(N, np.float32)
    for l in T:
        x, r = load(d / l["wav"])
        x = np.interp(np.arange(int(len(x) * R / r)) / R, np.arange(len(x)) / r, x)
        loud = x[np.abs(x) > 0.02]
        x = x * 0.105 / np.sqrt(np.mean(loud ** 2)) if len(loud) else x
        i = int(l["start"] * R)
        if i + len(x) > N:
            raise SystemExit(f"{l['id']} runs past the end of the film")
        wet = np.zeros(len(x) + R // 2)
        for q, k in ((0.031, 0.05), (0.067, 0.035), (0.113, 0.025), (0.19, 0.016)):
            wet[int(q * R):int(q * R) + len(x)] += x * k
        wet[:len(x)] += x
        m = min(len(wet), N - i)
        vo[i:i + m] += wet[:m, None] * 0.707
        duck[i:i + len(x)] = 1
    k = int(0.6 * R)
    c = np.cumsum(np.pad(duck, (k // 2 + 1, k - k // 2 - 1 + 1)), dtype=np.float64)
    X = ((c[k:k + N] - c[:N]) / k).astype(np.float32)
    mix = mix * 2.1 * (1 - 0.7 * X)[:, None] + vo
    mix *= (np.minimum(t / 1.2, 1) * np.clip((float(secs) - t) / 2, 0, 1))[:, None]
    # plain gain to about -16 LUFS and a soft ceiling: automatic levelling would lift the air in every pause
    v = mix[duck > 0] if duck.any() else mix
    mix = np.tanh(mix * 0.16 / (np.sqrt((v ** 2).mean()) + 1e-9) / 0.8) * 0.8
    w = wave.open(out, "wb")
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(R)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
    w.close()
    print(out, "peak", round(float(np.abs(mix).max()), 2))


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
