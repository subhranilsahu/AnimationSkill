# Animation with cel.py

Read `examples/demo/film.py` first; `PY examples/demo/art.py` draws its layers. Scene units are 1920x1080. `x, y` is where the feet stand.

## Rig (`rig.json` beside its PNGs, all on one canvas size)
```json
{"canvas":[1024,1536], "feet":[512,1500], "height":1440, "mouth":"mouth", "eyes":"eyes",
 "parts":{
  "body":{"z":10,"drawings":{"rest":"body.png","raised":"raised.png","w1":"w1.png","w2":"w2.png"}},
  "upper":{"z":30,"parent":"body","pivot":[640,420],"limit":[-20,20],"drawings":{"rest":"upper.png"}},
  "fore":{"z":29,"parent":"upper","pivot":[655,640],"limit":[-90,10],"drawings":{"rest":"fore.png","palm":"fore_palm.png"}},
  "mouth":{"z":12,"parent":"body","drawings":{"rest":null,"closed":null,"mid":"m1.png","open":"m2.png","wide":"m3.png","round":"m4.png"}},
  "eyes":{"z":12,"parent":"body","drawings":{"rest":null,"half":"e1.png","shut":"e2.png"}}},
 "poses":{"raise":{"draw":{"body":"raised"},"hide":["upper","fore"]}},
 "cycles":{"walk":{"part":"body","draw":["w1","w2"],"fps":8,"advance":[40,38],"hide":["upper","fore"]}}}
```
`null` draws nothing, so the painted closed mouth shows. A pose whose head sits elsewhere needs its own mouth and eye patches, or a shot in which that person does not speak. `advance` is how far the planted foot moves back between a drawing and the one before it, in drawing pixels: measure it on the sheet.

## Tools
| Call | Use |
|---|---|
| `keys(t, (0,0), (2.0,-14,.5))` | key poses: holds, then eases for the last .5 s. Names swap at their key |
| `cycle(t, names, 8)` · `blink(t, [3.1, 7.4])` | loops · eyelids |
| `rig.draw(fr, cam, t, x, y, height, turn=, parts=, pose=, mouth=, eyes=, flip=)` | one figure |
| `pose, px = rig.walk(t, start)` | give `pose=pose` and `x = x0 + px * height / rig.d["height"]` |
| `voice.mouth(wav, start)(t)` | mouth drawing name for that moment |
| `plate(fr, cam, t, file, depth=1.6)` · `put(...)` | painting · one loose drawing |
| `glow` · `air(..., keep=[(x,y,r)])` | light of a fire · petals, leaf, dust, snow, ember; `keep` clears faces |
| `Shot(name, start, end, draw, cam_a, cam_b, enter)` | camera is (centre x, centre y, zoom) |

A head that turns is a part too: `"head":{"z":11,"parent":"body","pivot":[...],"limit":[-6,6],...}`, and `mouth` and `eyes` then have `"parent":"head"`.

Draw back to front. All character timing goes through `keys`, `cycle`, `blink` and `mouth`, which change at most 12 times a second; the camera moves on every frame. The engine stops with an error on any stretch or on a joint past its limit.

## Timing
- One action at a time: small lean or look first, then shoulder, then elbow about 0.1 to 0.2 s later, then the hand. Hold the end pose at least 1 s.
- Seconds to use: hand raise .5 to .7, bow 1.0 to 1.4, turn of the head (two drawings) .2, sit down 1.5 (three drawings), step .55 to .6, blink .33 every 3 to 6 s and never all together.
- Pose swaps look best on a cut, on a blink, or with an in-between drawing.
- One person acts, the others hold still and blink. Listeners look at the speaker.
- Two figures keep clear space or are painted in one drawing. Nobody's height changes inside a scene.
- Camera: 3 to 6 % drift in a shot; next shot changes both size and angle. Wide to show the place, medium to talk, close for a feeling, high for grief, low for power.
- Depth: far painting 1.5 to 3, people 1, things in front .8.

## Passing the checks
`check.py film` compares your frames with the source drawings. It fails on every pixel you changed yourself (`remap`, `resize`, own blending). Prepare such things as finished drawings in `drawings.py` before the film. Look for what it cannot see: extra fingers, a wrong side of the body in front, a hand that misses its object, doubled outlines at a patch.
