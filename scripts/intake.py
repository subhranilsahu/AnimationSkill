"""Study the input video. intake.py VIDEO OUTDIR
Writes shots.json (cut times), sheet_XX.jpg (three frames of every shot, labelled), audio.wav and transcript.json.
The video is only studied: none of its pictures or sound goes into the film."""
import json, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

from voice import hear


def main(video, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    c = cv2.VideoCapture(video)
    if not c.isOpened():
        sys.exit("cannot open " + video)
    fps = c.get(cv2.CAP_PROP_FPS) or 25
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, round(fps / 5))
    prev, cuts, i = None, [0.0], 0
    while c.grab():
        if i % step == 0:
            f = cv2.resize(c.retrieve()[1], (64, 36), interpolation=cv2.INTER_AREA)
            h = cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 4, 6], [0, 180, 0, 256, 0, 256]).ravel()
            h /= h.sum()
            if prev is not None and np.minimum(h, prev).sum() < 0.55 and i / fps - cuts[-1] > 0.7:
                cuts.append(round(i / fps, 2))
            prev = h
        i += 1
    dur = i / fps
    shots = [dict(n=k + 1, start=a, end=round(b, 2)) for k, (a, b) in enumerate(zip(cuts, cuts[1:] + [dur]))]
    (out / "shots.json").write_text(json.dumps(dict(seconds=round(dur, 2), fps=fps, frames=n, shots=shots), indent=1))
    row, page = [], 1
    for s in shots:
        tiles = []
        for q in (0.1, 0.5, 0.9):
            t = s["start"] + (s["end"] - s["start"]) * q
            c.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, f = c.read()
            tile = np.zeros((216, 384, 3), np.uint8)
            if ok:
                k = min(384 / f.shape[1], 216 / f.shape[0])
                f = cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
                tile[:f.shape[0], :f.shape[1]] = f[:216, :384]
            cv2.putText(tile, f"{s['n']}  {t:.1f}s", (6, 208), 0, 0.55, (0, 0, 0), 4, cv2.LINE_AA)
            cv2.putText(tile, f"{s['n']}  {t:.1f}s", (6, 208), 0, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(tile)
        row.append(np.hstack(tiles))
        if len(row) == 7 or s is shots[-1]:
            cv2.imwrite(str(out / f"sheet_{page:02d}.jpg"), np.vstack(row))
            row, page = [], page + 1
    print(len(shots), "shots,", round(dur, 1), "s,", page - 1, "sheets")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", str(out / "audio.wav")], capture_output=True, text=True)
    if r.returncode:
        return print("no sound track read")
    lines = []
    for k in range(0, int(dur) + 1, 120):
        part = out / "part.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(k), "-t", "120", "-i", str(out / "audio.wav"), str(part)], check=True)
        d = hear(part, None)
        if d is None:
            return print("NO TRANSCRIPT: the local voice server is not answering. See references/story-sound.md.")
        lines += [dict(start=round(s["start"] + k, 2), end=round(s["end"] + k, 2), text=s["text"]) for s in d.get("segments") or [dict(start=0, end=120, text=d.get("text", ""))]]
        part.unlink()
    (out / "transcript.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1))
    print("transcript:", len(lines), "pieces")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
