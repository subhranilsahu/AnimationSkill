---
name: AnimationSkill
description: Use when the user types /AnimationSkill, gives a video (often a Ramayan or other story episode) and wants it remade as an original hand-drawn 2D animated film, asks for the next episode, a new scene or a new character for such a film, or complains that an animation bends, stretches, wobbles, floats or only shakes a still picture.
argument-hint: "[video path]"
---

# AnimationSkill

A story video goes in. A new five-minute hand-drawn 2D film comes out: 1920x1080, 30 fps, Hindi voices, English captions, soft peach pastel 1990s cel look.

**The one law: a drawing may be moved, turned at a joint, or replaced by another drawing. It is never bent.** A beautiful still picture beats a distorted moving one.

`SK` = this folder. `PY` = `~/.animation-skill/venv/bin/python` (made by `bash SK/scripts/setup.sh`).

## Start
Reply in the user's language, short and simple. Ask one thing at a time.

1. **Video.** No path given: ask for the video file and stop. Nothing else in that message.
2. **Images.** Ask if they have pictures to use (new characters, places, a style). "No" is fine: `library/` already holds 72 characters and 27 places and scenes.
3. **Study.** `PY SK/scripts/intake.py VIDEO PROJECT/study`. View every sheet, read the transcript. Research the story, so no event that later episodes need is lost.
4. **Summary.** Send the user, then wait for their yes:
   - the five-minute story, scene by scene, with times
   - the cast: already saved / **new** (`PY SK/scripts/cast.py check NAME ...`; exit code 3 means someone is new)
   - how many new drawings it needs from ChatGPT

## Make
5. **New characters first.** Ask the user how each new one should look, make them in ChatGPT, show them, save them with `cast.py add`. No scene starts before `cast.py check` passes. → `references/drawings.md`
6. **Action drawings.** List every action in the film. Each needs its own drawing: arms, hands, walk, mouths, eyes, flames. Make the missing ones, then the rigs. Quiet shots: whole paintings with lifted eyelids, mouths and flames (`repaint.py`). → `references/drawings.md`
7. **Voices and times.** Write `script.json`, run `voice.py make`, then `voice.py time`. → `references/story-sound.md`
8. **Film.** Copy the pattern in `examples/demo/film.py`. → `references/animation.md`
   Look at stills (`cel.py still`) of every shot at its start, middle and end before rendering.
9. **Render.** `PY SK/scripts/cel.py render film.py OUT.mp4` in the background, about 10 minutes for five minutes of film. It continues where it stopped; after a change add `--fresh`.
10. **Check, fix, deliver one video.** All three must print PASSED, then look at the sheets and at 12 frames in a row of every action:
    `check.py rig RIGDIR OUT.jpg` · `check.py film film.py OUT.jpg` · `check.py video OUT.mp4 film.py`

Keep `PROJECT/plan.md` current (summary, cast, drawings made, next step), so a new session can go on. Never overwrite an earlier render: v1, v2, v3.

## Animation law
| Wanted | Do | Never |
|---|---|---|
| Arm or hand gesture | Turn upper arm and forearm at their joints, swap the hand drawing. Big change: new pose drawing | Bend, shear or warp the picture |
| Talking | Swap small registered mouth drawings by sound: closed, slightly open, half open, open, and back through the same steps | Stretch the lips or jaw; jump between one open and one closed picture |
| Head turn, nod, look down | Head as its own PNG, turned a few degrees at the neck over a finished neck and hair behind it. Bigger turn: new head drawings with in-betweens | Bend the neck, tilt the whole body, shear the face |
| Blink | Swap eye drawings: half, shut, shut, half | Squash the eye |
| Walking | A walk sheet; the body advances with each drawing | Slide or rock a standing figure |
| Fire, cloth, water, smoke | A cycle of 4 to 8 drawings at 8 per second | Ripple one drawing |
| Quiet moment | Hold still. Blink, camera drift, petals behind | Breathing by scaling, floating, swaying |
| Someone touches a thing | Paint contact into one drawing | Two cut-outs that nearly touch |
| Drawing is missing | Make it, or keep the pose still | Fake it |

| Thought | Truth |
|---|---|
| "A tiny warp will not be seen" | It was seen, and the film was rejected as rubber |
| "The ChatGPT limit is small, so I will bend this one" | Hold the pose still and tell the user which drawing is missing |
| "It looks frozen" | Add a camera move, a blink, a reaction shot |
| "`check.py` fails only a little" | Fix the film, not the check |

## Movement every speaking or acting shot needs
Plan it before asking for drawings, because the separate PNGs come from ChatGPT: head, upper arm, forearm, hands in the needed poses, eyes and four mouths, plus the body painted complete behind them. A whole painting with only blinking eyes and lips is for quiet listening shots. Hands that touch an object stay in one drawing with it.

## Look and feel
- Characters look exactly like their drawings, truly sharp. Thin clean lines, the same in every scene. No bold black outlines, grain or 3D shading.
- **One theme in the whole film: `library/world/scene_queens_close.webp`.** Soft peach and dusty rose light, clear warm skin, thin brown lines, flat clean colour with one gentle shadow tone, a pale and slightly soft background behind crisp people. Fit the light and colours to each scene's place and time (green hermitage, golden field, evening), but every scene keeps this softness, line and quality. Attach that picture as the style guide for every new scene, in one ChatGPT chat.
- Picture quality comes first: view every painting at full size and paint a weak one again. Never sharpen hard or darken; it makes the lines thick and black.
- Mouths open and close gradually through several small steps with the voice. One open and one closed picture looks jerky.
- Paint a scene whole, with its people, hands and props in it. Never paste flat cut-outs on a painted place, never cut a painted hand apart, never use a colour filter to fake the theme.
- Before the film is built, put one still of every scene on one sheet beside the theme picture. One that looks like another film is painted again.
- One calm face. Expressions change very little and slowly.
- Calm, soft backgrounds. A few petals, leaves or birds, never over a face.
- A new angle about every 5 seconds with a slow drift. Few close-ups, only for a real feeling, from a close drawing and not from zooming.
- Speaker's face on screen while they talk; reaction shots of listeners; everyone keeps their side.
- Clean cuts inside a scene. `enter="veil"` when place or time changes. Two pictures never lie over each other.
- Each arrival is shown once. A card tells how many days have passed. The narrator introduces every new person.
- Captions: English, white Helvetica Bold, dark outline, same place, clear of faces (`cel.caption`).
- No silence over 1 to 2 seconds.

## Boundaries
- The video is a source of story only. Its pictures, sound, voices and exact dialogue never enter the film. Never upload its frames or photos of actors anywhere; faces are original designs.
- Religious figures stay dignified.
- ChatGPT runs in the user's own account and has a small limit: say the number of drawings and get a yes first. The user signs in. No paid service without a yes.
- You can see frames but not hear sound. Say that sound was measured, not heard.
- Something is missing (ChatGPT, voice server, ffmpeg): say so before using a weaker way.
