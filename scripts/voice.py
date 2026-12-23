"""Voices, line times and mouth drawings, through a local VoiceStudio server (VOICE_URL, default http://localhost:3900).
voice.py make SCRIPT.json DIR [ID ...]   speak the lines that have no wav yet, check each by listening back, save word times
voice.py time SCRIPT.json DIR            start and end of every line, written to DIR/timeline.json; lists long pauses
voice.py pitch WAV ...                   median pitch, to keep roles apart

SCRIPT.json: {"language":"Hindi","code":"hi",
 "voices":{"Narrator":{"instruct":"male, middle-aged, low pitch","seed":7,"speed":0.95}, "King":{"ref":"king.wav","ref_text":"words in king.wav"}},
 "lines":[{"id":"s1_a","who":"Narrator","pause":0.8,"text":"...","en":"First line|second line"}]}
"""
import difflib, json, os, re, subprocess, sys, unicodedata, wave
from pathlib import Path

import numpy as np

URL = os.environ.get("VOICE_URL", "http://localhost:3900")


def load(p):
    w = wave.open(str(p))
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1).astype(np.float32) / 32768, w.getframerate()


def hear(p, code="hi"):
    c = ["curl", "-s", "-m", "280", "-F", f"file=@{p}", "-F", "response_format=verbose_json", "-F", "timestamp_granularities[]=word", "-F", "timestamp_granularities[]=segment"]
    if code:
        c += ["-F", "language=" + code]
    try:
        return json.loads(subprocess.run(c + [URL + "/v1/audio/transcriptions"], capture_output=True, text=True).stdout)
    except json.JSONDecodeError:
        return None


def speak(out, text, v, lang, seed):
    c = ["curl", "-s", "-m", "290", URL + "/generate", "--form-string", "text=" + text, "-F", "language=" + lang, "-F", f"seed={seed}", "-F", "num_step=40",
         "-F", f"speed={v.get('speed', 0.95)}", "-F", "effect_preset=broadcast", "-F", "guidance_scale=2.0", "-o", str(out)]
    if v.get("ref"):
        c += ["-F", f"ref_audio=@{v['ref']}", "--form-string", "ref_text=" + v.get("ref_text", "")]
    elif v.get("instruct"):
        c += ["--form-string", "instruct=" + v["instruct"]]
    subprocess.run(c)
    try:
        return len(load(out)[0]) > 4000
    except (wave.Error, FileNotFoundError, EOFError):
        return False


def plain(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("\u093c", "").replace("\u0901", "\u0902")
    return "".join(ch for ch in s if unicodedata.category(ch)[0] in "LMN")


def pitch(p):
    x, r = load(p)
    n, h, f = int(0.045 * r), int(0.02 * r), []
    loud = np.percentile(np.abs(x), 95)
    for i in range(0, len(x) - n, h):
        s = x[i:i + n] * np.hanning(n)
        if np.sqrt((s ** 2).mean()) < loud * 0.09:
            continue
        a = np.fft.irfft(np.abs(np.fft.rfft(s, 2 * n)) ** 2)[:n]
        lo, hi = int(r / 420), int(r / 65)
        k = lo + int(np.argmax(a[lo:hi]))
        if a[k] > 0.45 * a[0]:
            f.append(r / k)
    return round(float(np.median(f))) if f else 0


def make(script, d, only):
    S = json.loads(Path(script).read_text())
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    bad = []
    for who, v in S["voices"].items():  # one reference recording keeps a role's voice the same in every line
        first = max((l["text"] for l in S["lines"] if l["who"] == who), key=len, default=None)
        ref = d / f"ref_{who.replace(' ', '_')}.wav"
        if first and not v.get("ref"):
            if not ref.exists() and not speak(ref, first, v, S.get("language", "Hindi"), v.get("seed", 7)):
                ref.unlink(missing_ok=True)
                sys.exit("The voice server at " + URL + " gave no sound. Start VoiceStudio, or tell the user.")
            S["voices"][who] = {**v, "ref": str(ref), "ref_text": first}
            print(who, "voice", pitch(ref), "Hz")
    for l in S["lines"]:
        o = d / (l["id"] + ".wav")
        if (only and l["id"] not in only) or (o.exists() and o.with_suffix(".words.json").exists() and not only):
            continue
        v, best = S["voices"][l["who"]], (-1, None, None)
        for k in range(4):
            t = d / "try.wav"
            if not speak(t, l["text"], v, S.get("language", "Hindi"), v.get("seed", 7) + k):
                continue
            h = hear(t, S.get("code", "hi")) or {}
            q = difflib.SequenceMatcher(None, plain(l["text"]), plain(h.get("text", "")), autojunk=False).ratio()
            if q > best[0]:
                best = (q, t.read_bytes(), h.get("words", []))
            if q > 0.94:
                break
        if best[1] is None:
            sys.exit("The voice server at " + URL + " gave no sound. Start VoiceStudio, or tell the user.")
        o.write_bytes(best[1])
        o.with_suffix(".words.json").write_text(json.dumps(best[2], ensure_ascii=False))
        print(l["id"], l["who"], pitch(o), "Hz", "heard", round(best[0], 2), "" if best[0] > 0.85 else "LISTEN: unclear")
        bad += [l["id"]] if best[0] <= 0.85 else []
    (d / "try.wav").unlink(missing_ok=True)
    print("unclear lines:", bad or "none")


def times(script, d):
    S, t, T = json.loads(Path(script).read_text()), 0.0, []
    for l in S["lines"]:
        x, r = load(Path(d) / (l["id"] + ".wav"))
        a = t + l.get("pause", 0.8)
        t = a + len(x) / r
        T.append(dict(id=l["id"], who=l["who"], start=round(a, 3), end=round(t, 3), en=l.get("en", ""), wav=l["id"] + ".wav"))
        if l.get("pause", 0.8) > 2:
            print("pause over 2 s before", l["id"])
    (Path(d) / "timeline.json").write_text(json.dumps(T, ensure_ascii=False, indent=1))
    print("film length about", round(t + 2.5, 1), "s")


# ---------------------------------------------------------------- mouth drawings
SHUT = set("पफबभमpbmPBM")
VOWEL = {**dict.fromkeys("ाआॉaA", "open"), **dict.fromkeys("ेएैऐअeE", "mid"), **dict.fromkeys("िइीईiIyY", "wide"), **dict.fromkeys("ुउूऊोओौऔoOuUwW", "round")}
MARK = set("ंँः़्")


def mouth(wav, start=0.0, fps=12):
    """f(film time) -> "closed", "mid", "open", "wide" or "round": one mouth drawing for each heard sound, new drawing at most 12 times a second."""
    W = json.loads(Path(wav).with_suffix(".words.json").read_text())
    x, r = load(wav)
    n = int(len(x) / r * fps) + 1
    e = np.array([np.sqrt((x[int(i * r / fps):int((i + 1) * r / fps) + 1] ** 2).mean()) if int(i * r / fps) < len(x) else 0 for i in range(n)])
    e = e / (np.percentile(e, 90) + 1e-9)
    out = ["closed"] * n
    if W:
        for w in W:
            L = [c for c in w["word"] if unicodedata.category(c)[0] in "LM" and c not in MARK]
            s = []
            for i, c in enumerate(L):
                nx = L[i + 1] if i + 1 < len(L) else ""
                if c in VOWEL:
                    s.append((VOWEL[c], 1.4))
                else:
                    s.append(("closed", 0.8) if c in SHUT else ("mid", 0.5))
                    if "\u0915" <= c <= "\u0939" and nx not in VOWEL and (nx or len(L) == 1):
                        s.append(("mid", 0.7))
            tot, a = sum(q[1] for q in s) or 1, w["start"]
            for m, k in s:
                b = a + k / tot * (w["end"] - w["start"])
                for i in range(int(round(a * fps)), max(int(round(a * fps)) + 1, int(round(b * fps)))):
                    if i < n:
                        out[i] = m
                a = b
    else:
        out = ["open" if v > 0.75 else "mid" if v > 0.25 else "closed" for v in e]
    for i in range(n):
        if e[i] < 0.08:
            out[i] = "closed"
        elif e[i] < 0.35 and out[i] == "open":
            out[i] = "mid"
    for i in range(1, n - 1):  # a mouth that opens and shuts within one drawing reads as a flutter
        if out[i - 1] == out[i + 1] != out[i] and out[i] != "closed":
            out[i] = out[i - 1]
    run = 0
    for i in range(1, n):  # a long run of the same small shape gets a light change, so it does not look stuck
        run = run + 1 if out[i] == out[i - 1] == "mid" else 0
        if run >= 5 and i + 2 < n and out[i + 1] == out[i + 2] == "mid":
            out[i] = out[i + 1] = "wide"
            run = 0
    return lambda t: out[int((t - start) * fps + 1e-6)] if 0 <= (t - start) * fps < n else "closed"


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "make":
        make(a[1], a[2], set(a[3:]))
    elif len(a) == 3 and a[0] == "time":
        times(a[1], a[2])
    elif len(a) >= 2 and a[0] == "pitch":
        for p in a[1:]:
            print(Path(p).name, pitch(p), "Hz")
    else:
        sys.exit(__doc__)
