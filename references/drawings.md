# Drawings

`library/characters.jpg` shows everyone by name. `cast.py list` gives names and views, `cast.py cut NAME --view V` gives the file. `library/theme.webp` is the look and the quality to match. Places are painted new for each film and stay in the project folder, not here.

## Right the first time, at the highest quality
The limit is small and quality is never traded for it. Before the first picture:
1. Write the full list for the whole episode: every scene, person, pose, head, hand, mouth and eye drawing, with the shot that uses it. Join what fits on one sheet; drop what no shot uses.
2. Write every prompt out in full before opening ChatGPT: who (with their library picture attached), exact pose and hands, what they hold, which way they look, camera distance, light, backdrop, and `library/theme.webp` attached for the look. Add: "five fingers on each hand, whole figure in frame, thin clean lines, crisp, no text".
3. Main people and close shots get a picture of their own, at the largest size offered. Only small or background figures share a sheet.
4. Make one picture first and compare it with the theme at full size. Correct the prompt wording there, then make the rest in the same chat.
5. View each picture at full size as it arrives: hands, eyes, face like the library, line, colour, sharpness, room around the figure for the cut. A weak one is made again at once and never repaired in code or used "for now".

## New character
1. Tell the user who is new. Ask for a look, or offer one from the story. Get a yes for the number of pictures.
2. `cast.py prompt NAME "look" [--woman]` prints the text. In ChatGPT (the user's browser, their account) attach **one** library picture as the style guide, paste, make the picture, download it.
3. View it at full size: five fingers, clean outline, whole figure, flat backdrop, face like nobody else in the library.
4. Show the user. After their yes: `cast.py add NAME FILE --aliases a,b --look "..."`. An existing name needs `--replace`.

Backdrop: pure light green or pure cyan, whichever nobody on the sheet wears. Up to four figures fit one 3:2 sheet (each about 1000 px tall); one figure alone comes out sharper.

## What an action needs
Attach the character's own library picture each time. One sheet gives many drawings and saves the limit.

| Need | `--view` | Then |
|---|---|---|
| Gestures (arms rest, palm raised, folded, pointing, giving, seated) | `poses` | `drawings.py split`, `drawings.py pose` |
| Walk | `walk` | the same |
| Mouths: closed, slightly open, open "aa", wide "ee", round "oo" | `mouth`, one picture each | `drawings.py patch --box` round the mouth |
| Eyes: half, shut | `eyes`, one picture each | `drawings.py patch --box` round both eyes |
| Flame, smoke, cloth | ask for one sheet of 4 to 8 drawings of the same thing, same size and base | `drawings.py split` |
| Talking close | a waist-up picture, same rules as a character | mouths and eyes from it |

Minimum for a speaking part: one body, a separate head, 3 mouths besides closed (slightly open, half open, open), 2 eyes, and arms or one pose drawing for each gesture. A listener needs only the eyes.

```
PY drawings.py split sheet.png tmp rest raised folded
PY drawings.py pose BASE.png tmp/raised.png rig/raised.png      # same canvas, same feet; --height if the pose is lower than the base (kneeling)
PY drawings.py patch BASE.png open.png rig/mouth_open.png --box X Y W H
PY drawings.py soften IN.png OUT.png                            # only when lines came out heavy; same step on ALL drawings of one rig
```
`patch` prints POOR when the new picture is a different face. Ask again; do not force it.

## Limbs that turn
Use a turning arm only when the arm was drawn clear of the body, or the body behind it exists as a drawing.
`drawings.py limb BASE.png arm.png body.png --poly X Y ... --behind ARMLESS.png`. Ask ChatGPT for the armless body ("the same picture without the right arm, clothing complete behind it"), and bring it to the same canvas with `pose`. Cut across the joint in a round shape, so the ends overlap. Split again at the elbow. The wrist change is a hand or forearm drawing.
Limits: about 20 degrees at a painted shoulder, more at an elbow hidden under a sleeve or bracelet. Beyond that, a pose drawing.

**Head:** ask for "the same picture without the head, neck, collar and hair at the back complete" and cut the head with `limb --behind`. Pivot at the base of the neck, 6 degrees or less each way. The mouth and eyes are children of the head, so they turn with it. Never cut straight across: a veil or long hair that runs down to the shoulders then shows a step. Cut along the jaw and the inner edge of the veil, leave the veil on the body, and stay within 3 degrees; for more, use a new head drawing.

## Places
Ask for the place with nobody in it, and for front things (cradle, pillar, fence) as separate pictures. A person lifted out of a painted scene leaves a hole: get the same scene without that person first. Never smear or blur the hole shut.
Paintings from ChatGPT are about 1670 px wide: keep the camera zoom at 1.3 or less on them.

## Living paintings (for quiet shots; people who act need the separate PNGs above)
Paint each scene as one finished picture with its people in it. Hands stay whole and light, line and colour agree, because nothing is cut out.
1. One wide painting and one closer painting per scene, all in the film's one look. 16:9.
2. For each painting ask ChatGPT for one edit of the attached picture: *"Same picture, size and framing, every line where it is. Only the eyelids gently closed. Nothing else changes."* For a speaker, one more edit for each mouth: *"only the mouth slightly open / half open / open, as in quiet speech (small dark opening, no teeth, jaw stays in place)"*. One open mouth alone was rejected: it flips. With a fire add: *"and the flames a moment later: same size and base, different curves."* Attach the picture each time.
3. Lift only what changed: `PY scripts/repaint.py BASE EDIT eyes.png --box ...` (one box round each eye with its brow), again for each mouth, and with `--fire` for flames. View every `_check.jpg`: a second brow line, or a lid cut in half, means the box is wrong.
4. In `film.py`: `cel.plate` the painting, then the piece at the same place while the person blinks or speaks.
5. New angles come from the camera. Do not crop through a neck or a face: show the head, or frame hands or cradles alone.
A walking person is the exception: a walk sheet of separate drawings over an empty painting.
