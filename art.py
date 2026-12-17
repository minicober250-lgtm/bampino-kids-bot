import math, random
from PIL import Image, ImageDraw

W_, H_ = 1280, 720
FPS = 25
SPECIES = ["bear", "cat", "puppy"]
SETTINGS = ["garden", "forest", "room", "beach"]
EMOTIONS = ["happy", "sad", "surprised", "worried"]
ACTIONS = ["none", "wave", "jump"]


def clamp(v, a, b):
    return max(a, min(b, v))


def ease(p):
    p = clamp(p, 0.0, 1.0)
    return 1 - (1 - p) ** 3


# ---------------------------------------------------------------- drawing helpers
def _sc(box, s):
    return [int(v * s) for v in box]


def E(d, s, box, fill=None, outline=None, width=0):
    d.ellipse(_sc(box, s), fill=fill, outline=outline, width=int(width * s))


def P(d, s, pts, fill=None, outline=None):
    d.polygon([(int(x * s), int(y * s)) for x, y in pts], fill=fill, outline=outline)


def R(d, s, box, fill=None, outline=None, width=0, radius=0):
    d.rounded_rectangle(_sc(box, s), radius=int(radius * s), fill=fill,
                        outline=outline, width=int(width * s))


def L(d, s, pts, fill, width):
    d.line([(int(x * s), int(y * s)) for x, y in pts], fill=fill,
           width=max(1, int(width * s)), joint="curve")


def A(d, s, box, start, end, fill, width):
    d.arc(_sc(box, s), start, end, fill=fill, width=max(1, int(width * s)))


def gradient(w, h, top, bottom):
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return col.resize((w, h))


def make_sprite(w, h, fn, s=3):
    im = Image.new("RGBA", (int(w * s), int(h * s)), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), s)
    return im.resize((int(w), int(h)), Image.LANCZOS)


# ---------------------------------------------------------------- characters
CW, CH = 360, 490
AC = 110  # arm sprite is a square with the shoulder in the middle
PAL = {
    "rabbit": dict(body=(252, 250, 248), belly=(255, 238, 244), line=(140, 125, 140), inner=(255, 176, 196)),
    "bear": dict(body=(178, 120, 74), belly=(225, 182, 132), line=(92, 58, 34), inner=(225, 182, 132)),
    "cat": dict(body=(246, 166, 78), belly=(255, 228, 184), line=(150, 84, 28), inner=(255, 172, 172)),
    "puppy": dict(body=(232, 192, 134), belly=(255, 236, 202), line=(128, 88, 48), inner=(120, 80, 50)),
}
_BODY, _ARM = {}, {}


def draw_body(species, emotion, mouth, blink, k):
    key = (species, emotion, mouth, blink, k)
    if key in _BODY:
        return _BODY[key]
    s = 4
    c = PAL[species]
    ol = c["line"]
    im = Image.new("RGBA", (CW * s, CH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ow = 4

    if species == "rabbit":
        E(d, s, (86, 10, 150, 195), c["body"], ol, ow)
        E(d, s, (210, 10, 274, 195), c["body"], ol, ow)
        E(d, s, (102, 40, 136, 170), c["inner"])
        E(d, s, (224, 40, 258, 170), c["inner"])
    elif species == "bear":
        E(d, s, (52, 128, 140, 216), c["body"], ol, ow)
        E(d, s, (220, 128, 308, 216), c["body"], ol, ow)
        E(d, s, (74, 150, 118, 194), c["inner"])
        E(d, s, (242, 150, 286, 194), c["inner"])
    elif species == "cat":
        P(d, s, [(66, 215), (84, 92), (168, 140)], c["body"], ol)
        P(d, s, [(294, 215), (276, 92), (192, 140)], c["body"], ol)
        P(d, s, [(88, 190), (96, 120), (146, 148)], c["inner"])
        P(d, s, [(272, 190), (264, 120), (214, 148)], c["inner"])
    elif species == "puppy":
        E(d, s, (40, 160, 120, 345), c["inner"], ol, ow)
        E(d, s, (240, 160, 320, 345), c["inner"], ol, ow)

    E(d, s, (88, 296, 272, 458), c["body"], ol, ow)
    E(d, s, (122, 330, 238, 450), c["belly"])
    E(d, s, (96, 440, 172, 484), c["body"], ol, ow)
    E(d, s, (188, 440, 264, 484), c["body"], ol, ow)

    if species == "rabbit":
        P(d, s, [(104, 318), (152, 314), (180, 360), (208, 314), (256, 318), (262, 440), (98, 440)],
          (70, 130, 220), (30, 70, 150))
        E(d, s, (172, 386, 188, 402), (255, 213, 74))
        E(d, s, (172, 414, 188, 430), (255, 213, 74))
    elif species == "bear":
        P(d, s, [(180, 322), (130, 296), (130, 348)], (230, 60, 70), (140, 20, 30))
        P(d, s, [(180, 322), (230, 296), (230, 348)], (230, 60, 70), (140, 20, 30))
        E(d, s, (168, 310, 192, 334), (200, 40, 50), (140, 20, 30), 3)
    elif species == "cat":
        R(d, s, (120, 308, 240, 330), (220, 60, 80), (140, 20, 40), 3, 10)
        E(d, s, (168, 322, 192, 346), (255, 210, 60), (170, 120, 0), 3)
    elif species == "puppy":
        R(d, s, (120, 308, 240, 330), (60, 170, 200), (20, 90, 120), 3, 10)
        E(d, s, (166, 322, 194, 350), (255, 210, 60), (170, 120, 0), 3)

    E(d, s, (62, 128, 298, 334), c["body"], ol, ow)
    if species == "bear":
        E(d, s, (126, 232, 234, 316), c["belly"])
    if species == "puppy":
        E(d, s, (196, 176, 280, 262), c["inner"])
        E(d, s, (126, 240, 234, 318), c["belly"])
    if species == "cat":
        for x0, x1, y0, y1 in [(180, 180, 140, 170), (152, 158, 146, 172), (208, 202, 146, 172)]:
            L(d, s, [(x0, y0), (x1, y1)], ol, 5)

    # eyes and eyebrows
    big = emotion == "surprised"
    for side, ex in ((-1, 140), (1, 220)):
        if blink:
            A(d, s, (ex - 17, 214, ex + 17, 248), 20, 160, (40, 30, 30), 5)
        else:
            rx, ry = (20, 30) if big else (16, 27)
            E(d, s, (ex - rx, 227 - ry, ex + rx, 227 + ry), (35, 28, 40))
            E(d, s, (ex - 9, 205, ex + 3, 219), (255, 255, 255))
            E(d, s, (ex + 3, 232, ex + 10, 239), (255, 255, 255))
        if emotion in ("sad", "worried"):
            inner = ex - side * 18
            outer = ex + side * 20
            L(d, s, [(outer, 196), (inner, 178)], ol, 5)
        elif emotion == "surprised":
            A(d, s, (ex - 20, 168, ex + 20, 196), 200, 340, ol, 5)
    if emotion == "sad":
        E(d, s, (128, 258, 142, 284), (130, 200, 245), (80, 150, 210), 2)

    chk = (255, 170, 176) if species != "puppy" else (255, 190, 170)
    E(d, s, (84, 262, 124, 292), chk)
    E(d, s, (236, 262, 276, 292), chk)

    if species in ("rabbit", "cat"):
        E(d, s, (167, 254, 193, 272), (255, 120, 150), (190, 70, 100), 2)
    else:
        E(d, s, (160, 248, 200, 276), (45, 35, 40))
        E(d, s, (170, 252, 182, 260), (255, 255, 255))

    if species in ("rabbit", "cat"):
        wc = (110, 100, 110)
        L(d, s, [(118, 268), (64, 256)], wc, 3)
        L(d, s, [(118, 280), (62, 284)], wc, 3)
        L(d, s, [(242, 268), (296, 256)], wc, 3)
        L(d, s, [(242, 280), (298, 284)], wc, 3)

    # mouth
    if mouth == 0:
        if emotion == "sad":
            A(d, s, (154, 292, 206, 322), 195, 345, (70, 40, 50), 5)
        elif emotion == "surprised":
            E(d, s, (168, 284, 192, 312), (150, 40, 60), (70, 20, 30), 3)
        elif emotion == "worried":
            L(d, s, [(160, 298), (180, 292), (200, 298)], (70, 40, 50), 5)
        else:
            A(d, s, (154, 270, 206, 304), 15, 165, (70, 40, 50), 5)
    elif mouth == 1:
        E(d, s, (160, 280, 200, 306), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (170, 293, 190, 306), (255, 130, 150))
    else:
        E(d, s, (150, 276, 210, 322), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (162, 303, 198, 322), (255, 130, 150))

    out = im.resize((int(CW * k), int(CH * k)), Image.LANCZOS)
    _BODY[key] = out
    return out


def draw_arm(species, k):
    key = (species, k)
    if key in _ARM:
        return _ARM[key]
    s = 4
    c = PAL[species]
    im = Image.new("RGBA", (2 * AC * s, 2 * AC * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    E(d, s, (AC - 24, AC - 16, AC + 24, AC + 98), c["body"], c["line"], 4)
    out = im.resize((int(2 * AC * k), int(2 * AC * k)), Image.LANCZOS)
    _ARM[key] = out
    return out


_TILT, _ARMROT, _SHAD, _ROTC = {}, {}, {}, {}


def tilted_body(species, emotion, mouth, blink, k, tq):
    key = (species, emotion, mouth, blink, k, tq)
    if key not in _TILT:
        body = draw_body(species, emotion, mouth, blink, k)
        if tq:
            body = body.rotate(tq, resample=Image.BICUBIC, center=(body.size[0] / 2, body.size[1] - 4))
        _TILT[key] = body
    return _TILT[key]


def rotated_arm(species, k, aq):
    key = (species, k, aq)
    if key not in _ARMROT:
        _ARMROT[key] = draw_arm(species, k).rotate(aq, resample=Image.BICUBIC)
    return _ARMROT[key]


def build_character(species, emotion, mouth, blink, k, arm_l, arm_r, tilt, squash):
    tq = int(round(tilt))
    body = tilted_body(species, emotion, mouth, blink, k, tq)
    layer = Image.new("RGBA", body.size, (0, 0, 0, 0))
    layer.paste(body, (0, 0), body)
    cx, cy = body.size[0] / 2, body.size[1] - 4
    th = math.radians(tq)
    for ang, (sx, sy) in ((arm_l, (95, 350)), (arm_r, (265, 350))):
        dx, dy = sx * k - cx, sy * k - cy
        x2 = cx + dx * math.cos(th) + dy * math.sin(th)
        y2 = cy - dx * math.sin(th) + dy * math.cos(th)
        a = rotated_arm(species, k, int(round((ang + tq) / 2.0)) * 2)
        layer.paste(a, (int(x2 - AC * k), int(y2 - AC * k)), a)
    sq = round(squash * 100) / 100.0
    if sq != 1.0:
        layer = layer.resize((layer.size[0], int(layer.size[1] * sq)), Image.BILINEAR)
    return layer


def shadow(w, lift):
    key = (w, int(lift * 8))
    if key not in _SHAD:
        sh = SHADOW.resize((max(10, int(w * 0.7 * (1 - 0.35 * lift))), max(6, int(w * 0.09))))
        _SHAD[key] = sh
    return _SHAD[key]


# ---------------------------------------------------------------- small effect sprites
def heart_sprite(size=64):
    def f(d, s):
        r = size * 0.27
        E(d, s, (size * 0.5 - 2 * r, size * 0.2, size * 0.5, size * 0.2 + 2 * r), (255, 80, 110), (200, 30, 70), 2)
        E(d, s, (size * 0.5, size * 0.2, size * 0.5 + 2 * r, size * 0.2 + 2 * r), (255, 80, 110), (200, 30, 70), 2)
        P(d, s, [(size * 0.5 - 2 * r + 1, size * 0.2 + r * 1.3), (size * 0.5, size * 0.92),
                 (size * 0.5 + 2 * r - 1, size * 0.2 + r * 1.3)], (255, 80, 110))
    return make_sprite(size, size, f)


def exclaim_sprite(size=64):
    def f(d, s):
        R(d, s, (size * 0.38, size * 0.06, size * 0.62, size * 0.62), (255, 90, 60), (180, 40, 20), 2, 8)
        E(d, s, (size * 0.37, size * 0.72, size * 0.63, size * 0.98), (255, 90, 60), (180, 40, 20), 2)
    return make_sprite(size, size, f)


def question_sprite(size=64):
    def f(d, s):
        A(d, s, (size * 0.22, size * 0.04, size * 0.78, size * 0.58), 180, 440, (70, 130, 230), 9)
        L(d, s, [(size * 0.5, size * 0.56), (size * 0.5, size * 0.68)], (70, 130, 230), 9)
        E(d, s, (size * 0.4, size * 0.78, size * 0.6, size * 0.98), (70, 130, 230))
    return make_sprite(size, size, f)


def star_sprite(size):
    def f(d, s):
        c = size / 2
        pts = []
        for i in range(8):
            a = i * math.pi / 4 - math.pi / 2
            r = c if i % 2 == 0 else c * 0.35
            pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
        P(d, s, pts, (255, 224, 70, 255), (255, 170, 30, 255))
    return make_sprite(size, size, f)


SHADOW = Image.new("RGBA", (300, 50), (0, 0, 0, 0))
ImageDraw.Draw(SHADOW).ellipse([0, 0, 299, 49], fill=(0, 0, 0, 60))


# ---------------------------------------------------------------- scenery pieces
def cloud_sprite(w=380, h=150):
    def f(d, s):
        for box in [(20, 60, 170, 140), (90, 20, 250, 130), (170, 50, 340, 140), (60, 80, 330, 145)]:
            E(d, s, box, (255, 255, 255, 255))
    return make_sprite(w, h, f, 2)


def sun_sprite(r):
    size = int(r * 4.2)

    def f(d, s):
        cx = cy = size / 2
        for i in range(14):
            a0 = i * (2 * math.pi / 14)
            a1 = a0 + 0.2
            P(d, s, [(cx, cy), (cx + math.cos(a0) * r * 1.95, cy + math.sin(a0) * r * 1.95),
                     (cx + math.cos(a1) * r * 1.95, cy + math.sin(a1) * r * 1.95)], (255, 236, 130))
        E(d, s, (cx - r, cy - r, cx + r, cy + r), (255, 214, 64), (255, 190, 30), 4)
    return make_sprite(size, size, f)


def tree_sprite(h, trunk=(120, 80, 48), leaf=(70, 160, 76), leaf2=(96, 184, 98)):
    w = int(h * 1.0)

    def f(d, s):
        x, base = w / 2, h - 3
        R(d, s, (x - h * 0.06, base - h * 0.55, x + h * 0.06, base), trunk, None, 0, 6)
        for dx, dy, r in [(0, -0.62, 0.32), (-0.22, -0.48, 0.24), (0.22, -0.48, 0.24)]:
            E(d, s, (x + dx * h - r * h, base + dy * h - r * h, x + dx * h + r * h, base + dy * h + r * h), leaf)
        E(d, s, (x - 0.1 * h, base - 0.82 * h, x + 0.12 * h, base - 0.62 * h), leaf2)
    return make_sprite(w, h, f, 2)


def bird_sprites(color=(60, 70, 90)):
    out = []
    for up in (True, False):
        def f(d, s, up=up):
            y = 10 if up else 30
            L(d, s, [(4, y + 10), (24, 24), (44, y + 10)], color, 4)
            L(d, s, [(44, y + 10), (64, 24), (84, y + 10)], color, 4)
        out.append(make_sprite(88, 50, f, 3))
    return out


def butterfly_sprites(color):
    out = []
    for open_ in (True, False):
        def f(d, s, open_=open_):
            wdt = 22 if open_ else 8
            E(d, s, (30 - wdt, 8, 30, 30), color, (120, 60, 90), 2)
            E(d, s, (30, 8, 30 + wdt, 30), color, (120, 60, 90), 2)
            E(d, s, (30 - wdt * 0.7, 26, 30, 42), color, (120, 60, 90), 2)
            E(d, s, (30, 26, 30 + wdt * 0.7, 42), color, (120, 60, 90), 2)
            R(d, s, (28, 10, 32, 40), (60, 40, 50), None, 0, 2)
        out.append(make_sprite(60, 50, f, 3))
    return out


def balloon_sprite():
    def f(d, s):
        E(d, s, (10, 4, 90, 100), (240, 70, 90), (170, 30, 50), 3)
        E(d, s, (26, 20, 40, 40), (255, 190, 200))
        P(d, s, [(50, 100), (42, 112), (58, 112)], (200, 40, 70))
        L(d, s, [(50, 112), (46, 170), (54, 230), (50, 290)], (110, 110, 110), 2)
    return make_sprite(100, 300, f, 2)


def bubble_sprite(size):
    def f(d, s):
        E(d, s, (2, 2, size - 2, size - 2), (255, 255, 255, 60), (255, 255, 255, 200), 2)
        E(d, s, (size * 0.2, size * 0.2, size * 0.4, size * 0.38), (255, 255, 255, 220))
    return make_sprite(size, size, f, 3)


def crab_sprite():
    def f(d, s):
        red, dk = (235, 80, 70), (160, 40, 40)
        for x in (28, 40, 70, 82):
            L(d, s, [(x, 40), (x - 8 if x < 55 else x + 8, 56)], dk, 4)
        E(d, s, (22, 18, 88, 56), red, dk, 3)
        E(d, s, (4, 8, 26, 30), red, dk, 3)
        E(d, s, (84, 8, 106, 30), red, dk, 3)
        L(d, s, [(36, 20), (34, 8)], dk, 3)
        L(d, s, [(74, 20), (76, 8)], dk, 3)
        E(d, s, (29, 2, 41, 14), (255, 255, 255), dk, 2)
        E(d, s, (69, 2, 81, 14), (255, 255, 255), dk, 2)
        E(d, s, (33, 6, 38, 12), (30, 30, 30))
        E(d, s, (73, 6, 78, 12), (30, 30, 30))
    return make_sprite(110, 64, f, 3)


def light_ray_sprite(alpha):
    def f(d, s):
        for x0 in (60, 200, 340):
            P(d, s, [(x0, 0), (x0 + 60, 0), (x0 + 200, 520), (x0 + 60, 520)], (255, 250, 190, alpha))
    return make_sprite(700, 520, f, 1)


def wave_strip():
    def f(d, s):
        for y in (20, 80, 140):
            for x in range(-60, 2640, 160):
                A(d, s, (x, y, x + 100, y + 30), 200, 340, (200, 238, 252), 4)
    return make_sprite(2560, 190, f, 1)


def flower(d, s, x, y, size, color):
    L(d, s, [(x, y), (x, y + size * 2.2)], (60, 140, 60), 3)
    for i in range(5):
        a = i * 2 * math.pi / 5
        px, py = x + math.cos(a) * size * 0.8, y + math.sin(a) * size * 0.8
        E(d, s, (px - size * 0.55, py - size * 0.55, px + size * 0.55, py + size * 0.55), color)
    E(d, s, (x - size * 0.45, y - size * 0.45, x + size * 0.45, y + size * 0.45), (255, 220, 70))


# ---------------------------------------------------------------- scenes
def qrot(spr, ang, center, step=0.5):
    q = round(ang / step) * step
    key = (id(spr), q, center is None)
    if key not in _ROTC:
        if center is None:
            _ROTC[key] = spr.rotate(q, resample=Image.BICUBIC)
        else:
            _ROTC[key] = spr.rotate(q, resample=Image.BICUBIC,
                                    center=(spr.size[0] / 2, spr.size[1] - 2))
    return _ROTC[key]


def paste_center(im, spr, x, y, ang=0.0):
    if ang:
        spr = qrot(spr, ang % (360 / 14), None)
    im.paste(spr, (int(x - spr.size[0] / 2), int(y - spr.size[1] / 2)), spr)


def paste_base(im, spr, x, base_y, ang):
    if ang:
        spr = qrot(spr, ang, "base")
    im.paste(spr, (int(x - spr.size[0] / 2), int(base_y - spr.size[1])), spr)


class Scene:
    """Holds a still background plus things that move (back layers and front layers)."""

    def __init__(self, setting, rnd):
        s = 2
        w, h = W_ * s, H_ * s
        self.back, self.front = [], []
        cloud = cloud_sprite()
        birds = bird_sprites()
        ph = rnd.random() * 6

        def clouds(im, t):
            for i, cx in enumerate([(t * 22) % 1900 - 400, (t * 15 + 900) % 1900 - 400]):
                im.paste(cloud, (int(cx), 60 + i * 70), cloud)

        def fly(y0, speed, off, sprs):
            def fn(im, t):
                x = (t * speed + off) % 1700 - 200
                y = y0 + 28 * math.sin(t * 1.7 + off)
                sp = sprs[int(t * 6 + off) % 2]
                im.paste(sp, (int(x), int(y)), sp)
            return fn

        if setting == "garden":
            img = gradient(w, h, (120, 200, 250), (225, 245, 255))
            d = ImageDraw.Draw(img)
            E(d, s, (-200, 400, 760, 900), (150, 210, 125))
            E(d, s, (480, 430, 1500, 960), (126, 194, 108))
            E(d, s, (-300, 500, 1600, 1000), (108, 184, 84))
            cols = [(255, 120, 140), (255, 170, 60), (190, 120, 240), (255, 255, 255), (255, 100, 100)]
            for _ in range(30):
                flower(d, s, rnd.randint(20, 1260), rnd.randint(575, 690), rnd.randint(9, 16), rnd.choice(cols))
            sun = sun_sprite(62)
            t1, t2 = tree_sprite(420), tree_sprite(300)
            bf = butterfly_sprites((255, 150, 190))
            bf2 = butterfly_sprites((255, 200, 80))
            self.back = [
                lambda im, t: paste_center(im, sun, 200, 150, -t * 8),
                clouds,
                lambda im, t: paste_base(im, t1, 1120, 560, 1.6 * math.sin(t * 1.3 + ph)),
                lambda im, t: paste_base(im, t2, 120, 540, 1.8 * math.sin(t * 1.5 + ph + 1)),
                fly(150, 55, 100, birds), fly(230, 40, 700, birds),
            ]
            self.front = [
                lambda im, t: paste_center(im, bf[int(t * 8) % 2], 560 + 220 * math.sin(t * 0.7 + ph),
                                           520 + 50 * math.sin(t * 1.9 + ph)),
                lambda im, t: paste_center(im, bf2[int(t * 9) % 2], 900 + 200 * math.sin(t * 0.55 + 2),
                                           470 + 60 * math.sin(t * 1.6)),
            ]
        elif setting == "forest":
            img = gradient(w, h, (180, 232, 190), (236, 250, 226))
            d = ImageDraw.Draw(img)
            for x in range(-40, 1300, 130):
                P(d, s, [(x, 470), (x + 65, 220 + (x % 3) * 20), (x + 130, 470)], (150, 205, 160))
            for x in range(-20, 1300, 170):
                P(d, s, [(x, 520), (x + 85, 250 + (x % 4) * 18), (x + 170, 520)], (100, 170, 115))
            E(d, s, (-300, 500, 1600, 1000), (96, 164, 80))
            for _ in range(7):
                x, y = rnd.randint(300, 1000), rnd.randint(610, 690)
                R(d, s, (x - 5, y, x + 5, y + 22), (250, 235, 215), None, 0, 4)
                E(d, s, (x - 22, y - 14, x + 22, y + 10), (225, 60, 60))
                E(d, s, (x - 10, y - 8, x - 4, y - 2), (255, 255, 255))
                E(d, s, (x + 6, y - 10, x + 12, y - 4), (255, 255, 255))
            ta = tree_sprite(520, (110, 74, 44), (58, 140, 70), (84, 168, 90))
            tb = tree_sprite(560, (110, 74, 44), (58, 140, 70), (84, 168, 90))
            rays = [light_ray_sprite(a) for a in (18, 34, 50)]
            dots = [(rnd.randint(150, 1130), rnd.randint(250, 600), rnd.random() * 6) for _ in range(14)]

            def fireflies(im, t):
                for x, y, p in dots:
                    if int(t * 3 + p) % 3 == 0:
                        continue
                    xx, yy = x + 30 * math.sin(t * 0.8 + p), y + 20 * math.sin(t * 1.1 + p * 2)
                    ImageDraw.Draw(im).ellipse([xx - 4, yy - 4, xx + 4, yy + 4], fill=(255, 245, 140))

            def shine(im, t):
                r = rays[int((math.sin(t * 0.8) + 1) * 1.49)]
                im.paste(r, (420, 0), r)

            self.back = [
                lambda im, t: paste_base(im, ta, 130, 640, 1.4 * math.sin(t * 1.2 + ph)),
                lambda im, t: paste_base(im, tb, 1160, 650, 1.4 * math.sin(t * 1.0 + ph + 2)),
                shine,
                fly(160, 50, 300, birds),
            ]
            self.front = [fireflies]
        elif setting == "room":
            img = Image.new("RGB", (w, h), (255, 226, 190))
            d = ImageDraw.Draw(img)
            for x in range(0, 1280, 80):
                R(d, s, (x, 0, x + 40, 520), (255, 216, 172))
            R(d, s, (0, 500, 1280, 720), (200, 152, 100))
            for y in range(530, 720, 38):
                L(d, s, [(0, y), (1280, y)], (176, 128, 80), 3)
            R(d, s, (0, 490, 1280, 512), (255, 255, 255))
            R(d, s, (80, 70, 400, 340), (255, 255, 255), None, 0, 12)
            R(d, s, (98, 88, 382, 322), (150, 215, 250))
            L(d, s, [(240, 88), (240, 322)], (255, 255, 255), 8)
            L(d, s, [(98, 205), (382, 205)], (255, 255, 255), 8)
            R(d, s, (70, 60, 130, 350), (255, 150, 170), None, 0, 14)
            R(d, s, (350, 60, 410, 350), (255, 150, 170), None, 0, 14)
            E(d, s, (200, 590, 1080, 700), (232, 110, 134))
            E(d, s, (280, 604, 1000, 690), (250, 170, 184))
            R(d, s, (800, 90, 1000, 260), (255, 255, 255), (120, 90, 60), 8, 8)
            E(d, s, (850, 130, 950, 230), (255, 214, 64))
            for i, col in enumerate([(240, 80, 80), (80, 170, 240), (250, 200, 60)]):
                R(d, s, (1090 + i * 4, 560 - i * 70, 1190 + i * 4, 630 - i * 70), col, (60, 60, 60), 3, 8)
            sun = sun_sprite(26)
            balloon = balloon_sprite()
            bub = [bubble_sprite(z) for z in (22, 34, 46)]
            bpos = [(rnd.randint(100, 1180), rnd.random() * 800, rnd.randint(30, 60)) for _ in range(8)]

            def bubbles(im, t):
                for i, (x, off, sp) in enumerate(bpos):
                    y = 760 - ((t * sp + off) % 840)
                    b = bub[i % 3]
                    im.paste(b, (int(x + 25 * math.sin(t + i)), int(y)), b)

            self.back = [
                lambda im, t: paste_center(im, sun, 160, 150, -t * 10),
                lambda im, t: paste_base(im, balloon, 1150, 400 + 10 * math.sin(t * 1.4), 4 * math.sin(t * 1.1 + ph)),
            ]
            self.front = [bubbles]
        else:  # beach
            img = gradient(w, h, (120, 205, 255), (225, 245, 255))
            d = ImageDraw.Draw(img)
            R(d, s, (0, 330, 1280, 540), (70, 178, 226))
            E(d, s, (-300, 480, 1600, 1000), (244, 222, 160))
            L(d, s, [(1000, 330), (1000, 600)], (150, 110, 70), 10)
            P(d, s, [(900, 400), (1000, 300), (1100, 400)], (240, 80, 90))
            P(d, s, [(1000, 300), (1100, 400), (1050, 400)], (255, 230, 230))
            P(d, s, [(900, 400), (950, 400), (1000, 300)], (255, 230, 230))
            R(d, s, (150, 590, 330, 660), (236, 200, 130), (200, 160, 90), 3, 6)
            R(d, s, (170, 560, 210, 590), (236, 200, 130), (200, 160, 90), 3, 4)
            R(d, s, (270, 560, 310, 590), (236, 200, 130), (200, 160, 90), 3, 4)
            P(d, s, [(240, 520), (225, 560), (255, 560)], (240, 80, 90))
            for _ in range(10):
                x, y = rnd.randint(40, 1240), rnd.randint(640, 700)
                E(d, s, (x, y, x + 24, y + 14), (255, 200, 210), (220, 140, 160), 2)
            sun = sun_sprite(60)
            ws = wave_strip()
            crab = crab_sprite()
            gulls = bird_sprites((250, 250, 250))
            self.back = [
                lambda im, t: paste_center(im, sun, 1080, 140, -t * 8),
                clouds,
            ]
            self.back.append(lambda im, t: im.paste(ws, (-int((t * 40) % 1280), 345), ws))
            self.back.append(fly(190, 60, 200, gulls))
            self.front = [
                lambda im, t: paste_center(im, crab, 640 + 380 * math.sin(t * 0.45 + ph), 700 + 2 * math.sin(t * 12)),
            ]
        self.base = img.resize((W_, H_), Image.LANCZOS)


# ---------------------------------------------------------------- stage
class Stage:
    def __init__(self, cast, rnd):
        self.cast = cast
        self.rnd = rnd
        self.scenes = {}
        self.stars = [star_sprite(z) for z in (26, 38, 50)]
        self.emote = dict(happy=heart_sprite(), surprised=exclaim_sprite(),
                          worried=question_sprite(), sad=question_sprite())
        n = len(cast)
        xs = {1: [640], 2: [400, 880], 3: [250, 640, 1030]}[n]
        self.k = 0.9 if n < 3 else 0.82
        for i, ch in enumerate(cast):
            ch["x"] = xs[i]
            ch["phase"] = rnd.random() * 6
            ch["off"] = 0.0
            ch["blinks"] = []
            t = rnd.random() * 2 + 1
            for _ in range(300):
                ch["blinks"].append(t)
                t += rnd.random() * 3 + 2.0

    def scene(self, setting):
        if setting not in self.scenes:
            self.scenes[setting] = Scene(setting, random.Random(11))
        return self.scenes[setting]

    def reset_offsets(self):
        for ch in self.cast:
            ch["off"] = 0.0

    def frame(self, sc_idx, setting, t, t_scene, scene_len, st, party):
        scn = self.scene(setting)
        im = scn.base.copy()
        for fn in scn.back:
            fn(im, t)
        speaker = st["speaker"] if st else None
        emo = st["emotion"] if st else "happy"
        action = st["action"] if st else "none"
        tin = st["t_in"] if st else 0.0
        mouth = st["mouth"] if st else 0
        spk_x = None
        for ch in self.cast:
            if ch["id"] == speaker:
                spk_x = ch["x"]
        order = sorted(range(len(self.cast)), key=lambda i: self.cast[i]["x"])
        for i in order:
            ch = self.cast[i]
            is_spk = ch["id"] == speaker
            my_emo = emo if is_spk else ("worried" if emo in ("sad", "worried") and speaker else
                                         ("surprised" if emo == "surprised" and speaker else "happy"))
            if party:
                my_emo = "happy"
            dirn = 1 if ch["x"] < 640 else -1
            # walking in
            p = clamp((t_scene - i * 0.18) / 1.0, 0, 1)
            side = -260 if ch["x"] < 640 else 1540
            if len(self.cast) == 3 and ch["x"] == 640:
                side = -260 if sc_idx % 2 == 0 else 1540
            target = 30 * dirn if (is_spk and not party) else 0
            ch["off"] += (target - ch["off"]) * 0.12
            x = side + (ch["x"] - side) * ease(p) + ch["off"]
            walking = p < 1.0
            bob = 0.0
            if walking:
                bob = -18 * abs(math.sin(p * 16))
            arm_l = -6 + 4 * math.sin(t * 2 + ch["phase"])
            arm_r = 6 - 4 * math.sin(t * 2 + ch["phase"] + 1)
            tilt = 0.0
            squash = 1 + 0.015 * math.sin(t * 2.2 + ch["phase"])
            if walking:
                arm_l = -30 * math.sin(p * 16)
                arm_r = 30 * math.sin(p * 16)
                tilt = 3 * math.sin(p * 16)
            elif party:
                bob = -34 * abs(math.sin(t * 5 + ch["phase"]))
                arm_l = -150 + 14 * math.sin(t * 10 + ch["phase"])
                arm_r = 150 - 14 * math.sin(t * 10 + ch["phase"])
                tilt = 4 * math.sin(t * 5 + ch["phase"])
            elif is_spk:
                bob = -8 * abs(math.sin(t * 7))
                g = 18 + 22 * abs(math.sin(t * 5.5))
                arm_l = -g
                arm_r = g if action != "wave" else 150 + 22 * math.sin(t * 11)
                tilt = 3 * math.sin(t * 4)
                squash = 1 + 0.035 * math.sin(t * 9)
                if action == "jump":
                    q = clamp(tin / 0.9, 0, 1)
                    bob = -90 * math.sin(math.pi * q)
                    arm_l, arm_r = -120 + 20 * math.sin(t * 12), 120 - 20 * math.sin(t * 12)
            elif spk_x is not None:
                tilt = -3.5 * (1 if spk_x > ch["x"] else -1)
                bob = -2 * (1 + math.sin(t * 2.2 + ch["phase"]))
                if my_emo == "surprised":
                    arm_l, arm_r = -35, 35
                if my_emo in ("worried", "sad"):
                    arm_l, arm_r = 20, -20
            blink = any(b <= t < b + 0.14 for b in ch["blinks"])
            layer = build_character(ch["species"], my_emo, mouth if is_spk else 0, blink, self.k,
                                    arm_l, arm_r, tilt, squash)
            w, h = layer.size
            base = 668
            lift = clamp(-bob / 120.0, 0, 1)
            sh = shadow(w, lift)
            im.paste(sh, (int(x - sh.size[0] / 2), int(base - sh.size[1] / 2)), sh)
            im.paste(layer, (int(x - w / 2), int(base - h + bob)), layer)
            if is_spk and not party and tin < 1.3 and (emo != "happy" or action == "wave"):
                em = self.emote["happy" if emo == "happy" else emo]
                sc = clamp(tin * 5, 0, 1) * (1 + 0.1 * math.sin(t * 9))
                if sc > 0.05:
                    em2 = em.resize((max(4, int(em.size[0] * sc)), max(4, int(em.size[1] * sc))))
                    im.paste(em2, (int(x + 150 * self.k - em2.size[0] / 2), int(base - h + bob + 100 * self.k)), em2)
        for fn in scn.front:
            fn(im, t)
        if party:
            for j, (sx, sy) in enumerate([(120, 120), (300, 300), (980, 90), (1150, 280), (640, 60), (520, 200)]):
                s_ = self.stars[int(t * 5 + j) % 3]
                im.paste(s_, (sx, sy + int(8 * math.sin(t * 3 + j))), s_)
        # slow camera move for the whole picture
        prog = clamp(t_scene / max(1.0, scene_len), 0, 1)
        z = 1.0 + 0.07 * prog if sc_idx % 2 == 0 else 1.07 - 0.07 * prog
        pan = (prog - 0.5) * 40 * (1 if sc_idx % 3 == 0 else -1)
        cw, chh = W_ / z, H_ / z
        left = clamp(W_ / 2 - cw / 2 + pan, 0, W_ - cw)
        top = clamp(H_ / 2 - chh / 2, 0, H_ - chh)
        im = im.resize((W_, H_), Image.BILINEAR, box=(left, top, left + cw, top + chh))
        if t_scene < 0.4:
            im = Image.blend(im, Image.new("RGB", (W_, H_), (255, 255, 255)), 1 - t_scene / 0.4)
        return im
