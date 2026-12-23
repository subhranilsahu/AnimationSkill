# Story, voices, sound

## Five minutes
- About 10 scenes of 20 to 40 s, about 55 to 65 lines. Hook in the first 10 s, one clear close.
- Keep every event that a later episode depends on (a promise, a curse, a birth, a gift, who knows a secret). Compare several tellings when unsure. Cut travel, repeats and side talk.
- Each scene: who wants what, what changes. New words, same events. Do not copy dialogue from the video.
- The narrator names each new person when they appear and says how much time has passed.
- Show a means of arrival as the source tells it, once.

## script.json (see `scripts/voice.py`)
`text` is Hindi in Devanagari, `en` the caption, `|` splits it into at most two lines, `pause` the silence before the line (0.5 to 1.2; over 2 is reported).

The voice server is VoiceStudio on this computer (`VOICE_URL`, default `http://localhost:3900`). Not answering: ask the user to start it. Never change the user's saved voice profiles.
Give each role `instruct`: `male|female, teenager|young adult|middle-aged|elderly, very low|low|moderate|high pitch`. The first run makes one reference per role and keeps that voice for all its lines.

| Role | instruct | speed |
|---|---|---|
| Narrator | male, middle-aged, low pitch | .95 |
| King, father | male, middle-aged, low pitch | .93 |
| Sage | male, elderly, low pitch | .90 |
| Calm god | male, young adult, low pitch | .88 |
| Young hero, Indra | male, young adult, moderate pitch | .97 |
| Queen, mother | female, middle-aged, moderate pitch | .92 |
| Young queen | female, young adult, moderate pitch | .95 |
| Old maid | female, elderly, moderate pitch | 1.0 |

`voice.py pitch *.wav`: people who talk to each other should be at least 15 Hz apart; choose another seed if not. Lines marked LISTEN were misheard: reword or run that id again.

`voice.py time` writes `timeline.json`. Take every shot length, gesture and caption from its start and end times, so a changed line moves everything:
```python
T = {l["id"]: l for l in json.load(open("voice/timeline.json"))}
captions = [(l["start"], l["end"] + .3, l["en"]) for l in T.values() if l["en"]]
```

## Sound
`PY sound.py voice/timeline.json film.wav SECONDS places.json`: air and birds for each place, soft drone, flute between lines, bells for a divine moment, bare steps. All low, and lower under speech. A strong wind was rejected; keep `level` at 1 or less.
