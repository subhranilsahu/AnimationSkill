"""Pattern for a film file. Every number below is a key pose or a camera position; the engine does the rest."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import cel
from voice import mouth

ART = HERE / "art"
hero = cel.Rig(ART)
line = HERE / "voice" / "hello.wav"
say = mouth(line, start=1.4) if line.exists() else (lambda t: "closed")


def flame(fr, cam, t, x, y):
    f = ART / cel.cycle(t, ["fire_0.png", "fire_1.png", "fire_2.png", "fire_3.png"], fps=8)
    cel.put(fr, f, cam.m(t) @ cel.shift(x - 105, y - 266) @ cel.size(0.7))
    cel.glow(fr, cam, t, x, y - 110, 230, a=0.22)


def wide(fr, cam, t):
    cel.plate(fr, cam, t, ART / "place.png", depth=1.6)
    # The arm rises from the shoulder, then the elbow, then the hand changes to an open palm: small, late, held.
    up = cel.keys(t, (0, 0), (2.0, -14, 0.5), (4.4, 0, 0.6))
    fore = cel.keys(t, (0, 0), (2.2, -88, 0.6), (4.3, 0, 0.6))
    palm = cel.keys(t, (0, "rest"), (1.9, "palm"), (4.1, "rest"))
    hero.draw(fr, cam, t, 800, 1000, 760, turn={"upperR": up, "foreR": fore}, parts={"foreR": palm}, mouth=say(t), eyes=cel.blink(t, [0.9, 3.6]))
    flame(fr, cam, t, 1290, 1000)
    cel.air(fr, t, "petal", 6)


def near(fr, cam, t):
    cel.plate(fr, cam, t, ART / "place.png", depth=1.6)
    hero.draw(fr, cam, t, 900, 1500, 1500, mouth="closed", eyes=cel.blink(t, [6.1]))
    cel.air(fr, t, "petal", 6, keep=[(900, 420, 330)])


film = cel.Film(
    [cel.Shot("wide", 0, 5, wide, (960, 540, 1.0), (930, 550, 1.05)),
     cel.Shot("near", 5, 8, near, (960, 540, 1.04), (940, 530, 1.08), enter="veil")],
    captions=[(1.4, 4.0, "Every picture here is a whole drawing.|Nothing bends.")],
    sound=HERE / "film.wav")
