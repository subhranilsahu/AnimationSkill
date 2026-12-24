---
name: PastelAnime
description: Use when the user types /PastelAnime, gives a video (often a Ramayan or other story episode) and wants it remade as an original hand-drawn 2D animated film, asks for the next episode, a new scene or a new character for such a film, or complains that an animation bends, stretches, wobbles, floats or only shakes a still picture.
argument-hint: "[video path]"
---

# PastelAnime

A story video goes in. A new hand-drawn 2D film comes out, about 8 minutes, longer when the story needs it: 1920x1080, 30 fps, Hindi voices, English captions, soft peach pastel 1990s cel look.

**The one law: a drawing may be moved, turned at a joint, or replaced by another drawing. It is never bent.** A beautiful still picture beats a distorted moving one.

`SK` = this folder. `PY` = `~/.animation-skill/venv/bin/python` (made by `bash SK/scripts/setup.sh`).

## Start
All replies are in English, short and simple. Ask one thing at a time.

1. **First reply**, when no video came with the command, is exactly this and nothing else: `Yoo Nga! Send me the raw file.`
2. **When the video arrives** (or came with the command), reply exactly `Got the file Nga` and start the study in the same turn.
3. **Study.** `PY SK/scripts/intake.py VIDEO PROJECT/study`. View every sheet, read the transcript. Research the story, so no event that later episodes need is lost. List everyone who appears and run `PY SK/scripts/cast.py check NAME ...`.
4. **Characters.** Use the saved characters as they are; never redraw or redesign one. Exit code 3 means someone is new. Then ask by yourself, before drawing: "I found a new character: NAME, who does ... in the story. Should I make the character image?" Name all new ones in one message, with a suggested look for each.
5. **Summary.** Send it, then wait for a yes: the story scene by scene with times, the total length and why, the cast, and how many new pictures it needs from ChatGPT.

## Make
6. **New characters first**, only those the user said yes to. Make them in ChatGPT, show them, save them with `cast.py add`. No scene starts before `cast.py check` passes. → `references/drawings.md`
7. **Drawings.** Go through the shots and list what moves in each, before asking ChatGPT for anything. All pictures are planned together and made right the first time, at the highest quality. → `references/drawings.md`
   - *Someone speaks or acts:* separate PNGs. Head, upper arm, forearm, hand poses, eyes, four mouths, and the body painted complete behind them.
   - *Quiet shot, or hands on an object:* one whole painting; lift only eyelids and flames from an edited copy (`repaint.py`). Someone talks in it: lift three mouths too (slightly open, half open, open).
8. **Voices and times.** Write `script.json`, run `voice.py make`, then `voice.py time`. → `references/story-sound.md`
9. **Film.** Copy the pattern in `examples/demo/film.py`. → `references/animation.md`
   Look at stills (`cel.py still`) of every shot at its start, middle and end before rendering.
10. **Render.** `PY SK/scripts/cel.py render film.py OUT.mp4` in the background. It continues where it stopped. After a fix inside a shot add `--redo SHOT,SHOT`: only those are drawn again. When times or pictures of the whole film changed, `--fresh`.
11. **Check, fix, deliver one video.** All three must print PASSED, then look at the sheets and at 12 frames in a row of every action:
    `check.py rig RIGDIR OUT.jpg` · `check.py film film.py OUT.jpg` · `check.py video OUT.mp4 film.py`

Keep `PROJECT/plan.md` current (summary, cast, drawings made, next step). A chat that continues a film reads it first, and reads this file again if the skill was updated. Never overwrite an earlier render: v1, v2, v3.

## Movement
| Wanted | Do | Never |
|---|---|---|
| Hand or arm | Turn upper arm and forearm at their joints, swap the hand drawing. Big gesture: new pose drawing | Bend, shear or warp |
| Head turn, nod, look down | Head PNG turns a few degrees at the neck, over a finished neck and hair. More than that: new head drawings with in-betweens | Tilt the whole body, shear the face |
| Talking | Registered mouth drawings that follow the voice in small steps: closed, slightly open, half open, open, and back the same way | Stretch lips or jaw; flip between one open and one closed picture |
| Blink | Eye drawings: half, shut, shut, half | Squash the eye |
| Walk | A walk sheet; the body advances with each drawing | Slide or rock a standing figure |
| Fire, cloth, water, smoke | 4 to 8 drawings, about 8 per second. With only two, change each part at its own time | Ripple one drawing; flash the whole shape |
| Touching an object | Hands and object in one drawing | Cut a painted hand apart; two cut-outs that nearly touch |
| Quiet moment | Hold still: blink, camera drift, petals behind | Breathing by scaling, floating, swaying |
| Drawing is missing | Make it, or hold the pose and tell the user | Fake it |

| Thought | Truth |
|---|---|
| "A tiny warp will not be seen" | It was seen, and the film was rejected as rubber |
| "The ChatGPT limit is small, so I will bend this one" | Hold the pose and name the missing drawing |
| "Nothing bends, so eyes and lips are enough" | Rejected too: hands and heads have to act |
| "`check.py` fails only a little" | Fix the film, not the check |

## Look
- **Theme and quality: `library/theme.webp`, in every film.** Soft peach and dusty rose light, clear warm skin, thin brown lines, flat clean colour with one gentle shadow tone, pale soft background behind crisp people. Attach it to every new scene, in one ChatGPT chat.
- Fit light and colours to the place and time yourself (green hermitage, golden field, gentle evening), with the same softness, line and quality. Dark violet evenings through the whole film were rejected.
- View every painting at full size; paint a weak one again. No hard sharpening, darkening, colour filters, thick black lines, grain or 3D shading.
- Separate PNGs are drawn for their scene: same light, line and scale as the painting behind them, with a ground shadow, so nobody looks pasted on.
- Before building the film, put one still of every scene on one sheet beside the theme. Paint again what looks like another film.

## Direction
- One calm face; expressions change little and slowly. Speaker on screen, reaction shots of listeners, everyone keeps their side.
- A new angle about every 5 seconds with a slow drift. Few close-ups, from a close drawing and not from zooming. Heads stay whole in the frame.
- Calm backgrounds; petals, leaves or birds never cross a face.
- Clean cuts inside a scene, `enter="veil"` when place or time changes. Two pictures never lie over each other.
- Each arrival is shown once. A card tells how much time has passed. The narrator introduces every new person.
- Captions: English, white Helvetica Bold, dark outline, clear of faces (`cel.caption`).
- No silence over 1 to 2 seconds, low wind, a distinct voice for each role.

## Boundaries
- The video is a source of story only. Its pictures, sound, voices and exact dialogue never enter the film. Never upload its frames or photos of actors anywhere; faces are original designs.
- Religious figures stay dignified.
- ChatGPT runs in the user's own account and has a small limit: say the number of drawings and get a yes first. The user signs in. No paid service without a yes.
- You can see frames but not hear sound. Say that sound was measured, not heard.
- Something is missing (ChatGPT, voice server, ffmpeg): say so before using a weaker way.
