"""Draws the demo's own cel layers, so the example runs without any artwork. Real films use drawings made as in references/drawings.md."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

D = Path(__file__).parent
K = 2  # drawn at double size, then reduced
INK = (92, 74, 78, 255)


class Cel:
    def __init__(s, w=800, h=1300):
        s.im = Image.new("RGBA", (w * K, h * K))
        s.d = ImageDraw.Draw(s.im)

    def shape(s, P, fill, line=5):
        """A closed smooth shape through the points."""
        n, L = len(P), []
        for i in range(n):
            a, b, c, e = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
            for j in range(12):
                u = j / 12
                L.append(tuple(K * 0.5 * (2 * b[q] + (c[q] - a[q]) * u + (2 * a[q] - 5 * b[q] + 4 * c[q] - e[q]) * u * u + (3 * b[q] - a[q] - 3 * c[q] + e[q]) * u ** 3) for q in (0, 1)))
        s.d.polygon(L, fill=fill)
        if line:
            s.d.line(L + L[:2], fill=INK, width=line * K // 2, joint="curve")

    def line(s, P, w=5, c=INK):
        s.d.line([(x * K, y * K) for x, y in P], fill=c, width=w * K // 2, joint="curve")

    def oval(s, x, y, a, b, fill, line=0):
        s.d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], fill=fill, outline=INK if line else None, width=line * K // 2)

    def save(s, name):
        p = D / "art" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        s.im.resize((s.im.width // K, s.im.height // K), Image.LANCZOS).save(p)


SKIN, SKIN2, ROBE, ROBE2, HAIR = (240, 205, 178, 255), (224, 182, 156, 255), (226, 176, 150, 255), (204, 150, 130, 255), (104, 82, 84, 255)


def person():
    c = Cel()
    c.shape([(330, 1235), (300, 1262), (390, 1262), (392, 1235)], SKIN)
    c.shape([(420, 1235), (420, 1262), (510, 1262), (478, 1235)], SKIN)
    c.shape([(300, 420), (400, 392), (500, 420), (540, 800), (560, 1240), (400, 1252), (240, 1240), (262, 800)], ROBE)
    c.shape([(455, 420), (500, 430), (536, 800), (546, 1205), (490, 1212), (482, 800)], ROBE2, 0)
    for x in (330, 400, 470):
        c.line([(x, 780), (x - 8 + (x - 400) * 0.2, 1000), (x + (x - 400) * 0.35, 1225)], 3)
    c.shape([(362, 330), (438, 330), (446, 415), (400, 440), (354, 415)], SKIN2)
    c.shape([(400, 90), (500, 140), (516, 250), (505, 360), (400, 330), (295, 360), (284, 250), (300, 140)], HAIR)
    c.shape([(400, 140), (468, 172), (474, 262), (440, 338), (400, 362), (360, 338), (326, 262), (332, 172)], SKIN)
    c.shape([(400, 126), (474, 160), (478, 232), (430, 178), (400, 172), (370, 178), (322, 232), (326, 160)], HAIR)
    c.line([(400, 262), (394, 288), (404, 291)], 3)
    c.line([(345, 222), (362, 215), (380, 219)], 4)
    c.line([(420, 219), (438, 215), (455, 222)], 4)
    c.save("body.png")
    for n, k in (("rest", 1.0), ("half", 0.5), ("shut", 0.0)):
        c = Cel()
        for x in (363, 437):
            c.oval(x, 244, 21, 17, SKIN)
            if k:
                c.oval(x, 246, 15, 11 * k + 1, (252, 250, 246, 255))
                c.oval(x, 247, 8, min(9, 11 * k), (92, 70, 66, 255))
            y = 246 - 11 * k if k else 250
            c.line([(x - 17, y + 5 if k else y - 2), (x, y), (x + 17, y + 5 if k else y - 2)], 5)
        c.save(f"eyes_{n}.png")
    for n, (a, b) in dict(closed=(17, 0), mid=(13, 4), open=(13, 8), wide=(18, 4), round=(8, 6)).items():
        c = Cel()
        c.oval(400, 314, 26, 14, SKIN)
        if b:
            c.oval(400, 314, a, b, (158, 92, 92, 255), 3)
        else:
            c.line([(400 - a, 312), (400, 315), (400 + a, 312)], 4)
        c.save(f"mouth_{n}.png")
    for side, s in (("L", -1), ("R", 1)):
        x = 400 + s * 92
        c = Cel()
        c.shape([(x - 34, 440), (x, 418), (x + 34, 440), (x + 36 + s * 10, 560), (x + 26 + s * 14, 668), (x - 26 + s * 14, 668), (x - 36 + s * 6, 560)], ROBE)
        c.save(f"upper{side}.png")
        x += s * 14
        for n in ("rest", "palm"):
            c = Cel()
            c.shape([(x - 24, 632), (x, 616), (x + 24, 632), (x + 18, 780), (x - 18, 780)], SKIN)
            if n == "rest":
                c.shape([(x - 19, 772), (x + 19, 772), (x + 22, 820), (x + 8, 862), (x - 12, 862), (x - 22, 820)], SKIN)
                for q in (-8, 1, 10):
                    c.line([(x + q, 826), (x + q - 1, 858)], 2)
            else:
                for q, l in ((-27, 40), (-10, 62), (3, 66), (16, 58)):
                    c.shape([(x + q - 7, 812), (x + q + 7, 812), (x + q * 1.3 + 6, 822 + l), (x + q * 1.3 - 6, 822 + l)], SKIN, 4)
                c.shape([(x - 26, 776), (x + 22, 776), (x + 25, 822), (x, 836), (x - 32, 822)], SKIN, 0)
                c.line([(x + 18, 772), (x + 25, 800), (x + 24, 826)], 5)
                c.line([(x - 18, 772), (x - 32, 800), (x - 34, 830)], 5)
            c.save(f"fore{side}_{n}.png")
    part = lambda **k: k
    A = lambda s, x: {f"upper{s}": part(z=30, parent="body", pivot=[x, 452], limit=[-20, 20], drawings={"rest": f"upper{s}.png"}),
                      f"fore{s}": part(z=29, parent=f"upper{s}", pivot=[x + (14 if s == "R" else -14), 640], limit=[-100, 100], drawings={"rest": f"fore{s}_rest.png", "palm": f"fore{s}_palm.png"})}
    (D / "art" / "rig.json").write_text(json.dumps(dict(canvas=[800, 1300], feet=[400, 1262], height=1172, mouth="mouth", eyes="eyes", parts={
        "body": part(z=10, drawings={"rest": "body.png"}),
        "eyes": part(z=12, parent="body", drawings={n: f"eyes_{n}.png" for n in ("rest", "half", "shut")}),
        "mouth": part(z=12, parent="body", drawings={"rest": "mouth_closed.png", **{n: f"mouth_{n}.png" for n in ("closed", "mid", "open", "wide", "round")}}),
        **A("L", 308), **A("R", 492)}), indent=1))


def place():
    w, h = 1920, 1080
    im = Image.new("RGB", (w * 2, h * 2))
    d = ImageDraw.Draw(im)
    for y in range(h * 2):
        u = y / (h * 2)
        d.line([(0, y), (w * 2, y)], fill=tuple(int(a + (b - a) * u) for a, b in zip((196, 214, 222), (236, 226, 208))))
    for base, col, amp, f in ((1150, (176, 200, 200), 90, 0.0016), (1330, (158, 186, 176), 60, 0.0031)):
        d.polygon([(0, h * 2)] + [(x, base + amp * math.sin(x * f) + amp * 0.4 * math.sin(x * f * 2.7 + 1)) for x in range(0, w * 2 + 9, 8)] + [(w * 2, h * 2)], fill=col)
    im = im.filter(ImageFilter.GaussianBlur(5))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 1640), (w * 2, 1600), (w * 2, h * 2), (0, h * 2)], fill=(206, 196, 168))
    d.line([(0, 1640), (w * 2, 1600)], fill=(150, 134, 122), width=5)
    im.save(D / "art" / "place.png")
    for i in range(4):  # four real flame drawings, not one flame shaken
        c = Cel(300, 400)
        q = (-1, 0.4, 1, -0.3)[i]
        top = (30, 70, 45, 85)[i]
        c.shape([(150 + 26 * q, top), (195 + 8 * q, 170), (214, 280), (150, 350), (86, 280), (108 + 10 * q, 180)], (244, 176, 104, 255), 4)
        c.shape([(150 + 12 * q, top + 110), (178, 270), (150, 338), (120, 270)], (253, 228, 158, 255), 0)
        c.oval(150, 366, 74, 20, (170, 128, 110, 255), 5)
        c.save(f"fire_{i}.png")


if __name__ == "__main__":
    person()
    place()
    print("drawn")
