import os, json, random, subprocess, asyncio, time, glob, math, wave
from array import array
import requests
from PIL import Image, ImageDraw

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
PRIVACY = os.environ.get("PRIVACY", "private")
W_, H_ = 1280, 720
FPS = 25
WORK = "work"
os.makedirs(WORK, exist_ok=True)

TOPICS = [
    "telling the truth", "sharing toys with friends", "keeping clean",
    "respecting parents and elders", "helping others", "being brave",
    "being patient", "saying thank you", "working together",
    "saying sorry", "being kind to animals", "tidying up your room",
    "eating healthy food", "going to sleep on time", "not being afraid of the dark",
    "waiting for your turn", "taking care of nature", "forgiving a friend",
]
SPECIES = ["bear", "cat", "puppy"]
SETTINGS = ["garden", "forest", "room", "beach"]

VOICES = {
    "narrator": ("ar-EG-SalmaNeural", "+0Hz", "-5%"),
    "bampino": ("ar-EG-ShakirNeural", "+55Hz", "+5%"),
    "friend1": ("ar-EG-SalmaNeural", "+45Hz", "+8%"),
    "friend2": ("ar-SA-HamedNeural", "+70Hz", "+5%"),
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        raise SystemExit("command failed: " + cmd[0])
    return r.stdout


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


# ---------------------------------------------------------------- characters
CW, CH = 360, 490
PAL = {
    "rabbit": dict(body=(252, 250, 248), belly=(255, 238, 244), line=(140, 125, 140), inner=(255, 176, 196)),
    "bear": dict(body=(178, 120, 74), belly=(225, 182, 132), line=(92, 58, 34), inner=(225, 182, 132)),
    "cat": dict(body=(246, 166, 78), belly=(255, 228, 184), line=(150, 84, 28), inner=(255, 172, 172)),
    "puppy": dict(body=(232, 192, 134), belly=(255, 236, 202), line=(128, 88, 48), inner=(120, 80, 50)),
}
_SPR = {}


def draw_char(species, mouth, blink, k):
    key = (species, mouth, blink, k)
    if key in _SPR:
        return _SPR[key]
    s = 4
    c = PAL[species]
    ol = c["line"]
    im = Image.new("RGBA", (CW * s, CH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ow = 4

    # ears behind the head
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

    # body, arms, feet
    E(d, s, (88, 296, 272, 458), c["body"], ol, ow)
    E(d, s, (122, 330, 238, 450), c["belly"])
    E(d, s, (70, 335, 120, 425), c["body"], ol, ow)
    E(d, s, (240, 335, 290, 425), c["body"], ol, ow)
    E(d, s, (96, 440, 172, 484), c["body"], ol, ow)
    E(d, s, (188, 440, 264, 484), c["body"], ol, ow)

    # accessories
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

    # head
    E(d, s, (62, 128, 298, 334), c["body"], ol, ow)
    if species == "bear":
        E(d, s, (126, 232, 234, 316), c["belly"])
    if species == "puppy":
        E(d, s, (196, 176, 280, 262), c["inner"])
        E(d, s, (126, 240, 234, 318), c["belly"])
    if species == "cat":
        for x0, x1, y0, y1 in [(180, 180, 140, 170), (152, 158, 146, 172), (208, 202, 146, 172)]:
            L(d, s, [(x0, y0), (x1, y1)], ol, 5)

    # eyes
    for ex in (140, 220):
        if blink:
            A(d, s, (ex - 17, 214, ex + 17, 248), 20, 160, (40, 30, 30), 5)
        else:
            E(d, s, (ex - 16, 200, ex + 16, 254), (35, 28, 40))
            E(d, s, (ex - 9, 207, ex + 3, 221), (255, 255, 255))
            E(d, s, (ex + 3, 232, ex + 10, 239), (255, 255, 255))

    # cheeks
    chk = (255, 170, 176) if species != "puppy" else (255, 190, 170)
    E(d, s, (84, 262, 124, 292), chk)
    E(d, s, (236, 262, 276, 292), chk)

    # nose
    if species in ("rabbit", "cat"):
        E(d, s, (167, 254, 193, 272), (255, 120, 150), (190, 70, 100), 2)
    else:
        E(d, s, (160, 248, 200, 276), (45, 35, 40))
        E(d, s, (170, 252, 182, 260), (255, 255, 255))

    # whiskers
    if species in ("rabbit", "cat"):
        wc = (110, 100, 110)
        L(d, s, [(118, 268), (64, 256)], wc, 3)
        L(d, s, [(118, 280), (62, 284)], wc, 3)
        L(d, s, [(242, 268), (296, 256)], wc, 3)
        L(d, s, [(242, 280), (298, 284)], wc, 3)

    # mouth
    if mouth == 0:
        A(d, s, (154, 270, 206, 304), 15, 165, (70, 40, 50), 5)
    elif mouth == 1:
        E(d, s, (160, 280, 200, 306), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (170, 293, 190, 306), (255, 130, 150))
    else:
        E(d, s, (150, 276, 210, 322), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (162, 303, 198, 322), (255, 130, 150))

    out = im.resize((int(CW * k), int(CH * k)), Image.LANCZOS)
    _SPR[key] = out
    return out


# ---------------------------------------------------------------- backgrounds
def _cloud(w=380, h=150):
    s = 2
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for box in [(20, 60, 170, 140), (90, 20, 250, 130), (170, 50, 340, 140), (60, 80, 330, 145)]:
        E(d, s, box, (255, 255, 255, 255))
    return im.resize((w, h), Image.LANCZOS)


def _sun(d, s, cx, cy, r):
    for i in range(14):
        a0 = i * (2 * math.pi / 14)
        a1 = a0 + 0.2
        P(d, s, [(cx, cy), (cx + math.cos(a0) * r * 1.9, cy + math.sin(a0) * r * 1.9),
                 (cx + math.cos(a1) * r * 1.9, cy + math.sin(a1) * r * 1.9)], (255, 236, 130))
    E(d, s, (cx - r, cy - r, cx + r, cy + r), (255, 214, 64), (255, 190, 30), 4)


def _flower(d, s, x, y, size, color):
    L(d, s, [(x, y), (x, y + size * 2.2)], (60, 140, 60), 3)
    for i in range(5):
        a = i * 2 * math.pi / 5
        px, py = x + math.cos(a) * size * 0.8, y + math.sin(a) * size * 0.8
        E(d, s, (px - size * 0.55, py - size * 0.55, px + size * 0.55, py + size * 0.55), color)
    E(d, s, (x - size * 0.45, y - size * 0.45, x + size * 0.45, y + size * 0.45), (255, 220, 70))


def _tree(d, s, x, base, h, trunk=(120, 80, 48), leaf=(70, 160, 76), leaf2=(96, 184, 98)):
    R(d, s, (x - h * 0.06, base - h * 0.55, x + h * 0.06, base), trunk, None, 0, 6)
    for dx, dy, r in [(0, -0.62, 0.32), (-0.22, -0.48, 0.24), (0.22, -0.48, 0.24)]:
        E(d, s, (x + dx * h - r * h, base + dy * h - r * h, x + dx * h + r * h, base + dy * h + r * h), leaf)
    E(d, s, (x - 0.1 * h, base - 0.82 * h, x + 0.12 * h, base - 0.62 * h), leaf2)


def make_bg(setting, rnd):
    s = 2
    w, h = W_ * s, H_ * s
    if setting == "garden":
        im = gradient(w, h, (120, 200, 250), (225, 245, 255))
        d = ImageDraw.Draw(im)
        _sun(d, s, 200, 150, 62)
        E(d, s, (-200, 400, 760, 900), (150, 210, 125))
        E(d, s, (480, 430, 1500, 960), (126, 194, 108))
        E(d, s, (-300, 500, 1600, 1000), (108, 184, 84))
        _tree(d, s, 1120, 560, 420)
        _tree(d, s, 120, 540, 300)
        cols = [(255, 120, 140), (255, 170, 60), (190, 120, 240), (255, 255, 255), (255, 100, 100)]
        for _ in range(30):
            _flower(d, s, rnd.randint(20, 1260), rnd.randint(575, 690), rnd.randint(9, 16), rnd.choice(cols))
    elif setting == "forest":
        im = gradient(w, h, (180, 232, 190), (236, 250, 226))
        d = ImageDraw.Draw(im)
        for x in range(-40, 1300, 130):
            P(d, s, [(x, 470), (x + 65, 220 + (x % 3) * 20), (x + 130, 470)], (150, 205, 160))
        for x in range(-20, 1300, 170):
            P(d, s, [(x, 520), (x + 85, 250 + (x % 4) * 18), (x + 170, 520)], (100, 170, 115))
        E(d, s, (-300, 500, 1600, 1000), (96, 164, 80))
        _tree(d, s, 130, 640, 520, (110, 74, 44), (58, 140, 70), (84, 168, 90))
        _tree(d, s, 1160, 650, 560, (110, 74, 44), (58, 140, 70), (84, 168, 90))
        for _ in range(7):
            x, y = rnd.randint(300, 1000), rnd.randint(610, 690)
            R(d, s, (x - 5, y, x + 5, y + 22), (250, 235, 215), None, 0, 4)
            E(d, s, (x - 22, y - 14, x + 22, y + 10), (225, 60, 60))
            E(d, s, (x - 10, y - 8, x - 4, y - 2), (255, 255, 255))
            E(d, s, (x + 6, y - 10, x + 12, y - 4), (255, 255, 255))
    elif setting == "room":
        im = Image.new("RGB", (w, h), (255, 226, 190))
        d = ImageDraw.Draw(im)
        for x in range(0, 1280, 80):
            R(d, s, (x, 0, x + 40, 520), (255, 216, 172))
        R(d, s, (0, 500, 1280, 720), (200, 152, 100))
        for y in range(530, 720, 38):
            L(d, s, [(0, y), (1280, y)], (176, 128, 80), 3)
        R(d, s, (0, 490, 1280, 512), (255, 255, 255))
        R(d, s, (80, 70, 400, 340), (255, 255, 255), None, 0, 12)
        R(d, s, (98, 88, 382, 322), (150, 215, 250))
        _sun(d, s, 160, 150, 26)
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
        E(d, s, (1100, 90, 1200, 200), (240, 70, 90), (170, 30, 50), 4)
        L(d, s, [(1150, 200), (1140, 300), (1160, 400)], (120, 120, 120), 3)
    else:  # beach
        im = gradient(w, h, (120, 205, 255), (225, 245, 255))
        d = ImageDraw.Draw(im)
        _sun(d, s, 1080, 140, 60)
        R(d, s, (0, 330, 1280, 540), (70, 178, 226))
        for y in (370, 420, 470):
            for x in range(-40, 1300, 150):
                A(d, s, (x, y, x + 100, y + 30), 200, 340, (170, 228, 250), 4)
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
    return im.resize((W_, H_), Image.LANCZOS)


def make_star(size):
    s = 4
    im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        r = c if i % 2 == 0 else c * 0.35
        pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
    P(d, s, pts, (255, 224, 70, 255), (255, 170, 30, 255))
    return im.resize((size, size), Image.LANCZOS)


_SHADOW = Image.new("RGBA", (300, 50), (0, 0, 0, 0))
ImageDraw.Draw(_SHADOW).ellipse([0, 0, 299, 49], fill=(0, 0, 0, 60))


# ---------------------------------------------------------------- frame composer
class Stage:
    def __init__(self, cast, rnd):
        self.cast = cast
        self.rnd = rnd
        self.bg = {}
        self.cloud = _cloud()
        self.stars = [make_star(z) for z in (26, 38, 50)]
        n = len(cast)
        xs = {1: [640], 2: [400, 880], 3: [250, 640, 1030]}[n]
        self.k = 0.9 if n < 3 else 0.82
        for i, ch in enumerate(cast):
            ch["x"] = xs[i]
            ch["phase"] = rnd.random() * 6
            ch["blinks"] = []
            t = rnd.random() * 2 + 1
            for _ in range(200):
                ch["blinks"].append(t)
                t += rnd.random() * 3 + 2.0

    def background(self, setting):
        if setting not in self.bg:
            self.bg[setting] = make_bg(setting, random.Random(7))
        return self.bg[setting]

    def frame(self, setting, t, t_scene, speaker, mouth, party):
        im = self.background(setting).copy()
        if setting != "room":
            for i, cx in enumerate([(t * 22) % 1900 - 400, (t * 15 + 900) % 1900 - 400]):
                y = 60 + i * 70
                im.paste(self.cloud, (int(cx), y), self.cloud)
        for i, ch in enumerate(self.cast):
            sp = draw_char(ch["species"], mouth if ch["id"] == speaker else 0,
                           any(b <= t < b + 0.14 for b in ch["blinks"]), self.k)
            w, h = sp.size
            if party:
                bob = -34 * abs(math.sin(t * 5 + ch["phase"]))
            elif ch["id"] == speaker:
                bob = -14 * abs(math.sin(t * 7))
            else:
                bob = -4 * (1 + math.sin(t * 2.2 + ch["phase"]))
            p = min(1.0, max(0.0, (t_scene - i * 0.12) / 0.45))
            enter = (1 - (1 - p) ** 3)
            yoff = (1 - enter) * 500
            x = int(ch["x"] - w / 2)
            base = 668
            sh = _SHADOW.resize((int(w * 0.7), int(40 * self.k)))
            im.paste(sh, (int(ch["x"] - sh.size[0] / 2), int(base - sh.size[1] / 2 + yoff)), sh)
            im.paste(sp, (x, int(base - h + bob + yoff)), sp)
        if party:
            for j, (sx, sy) in enumerate([(120, 120), (300, 300), (980, 90), (1150, 280), (640, 60), (520, 200)]):
                st = self.stars[int(t * 5 + j) % 3]
                im.paste(st, (sx, sy + int(8 * math.sin(t * 3 + j))), st)
        return im


# ---------------------------------------------------------------- story, voices, audio
def get_story():
    topic = random.choice(TOPICS)
    prompt = (
        "Write a cheerful children's story in simple, warm Egyptian-friendly Arabic for ages 3 to 6, "
        "told as a mix of a narrator and talking animal characters. "
        f"Moral theme: {topic}. The main character is always Bampino, a little rabbit. "
        f"He has a friend (friend1) of species one of {SPECIES} and optionally a second friend "
        "(friend2) of a different species. "
        "Rules: gentle, funny and joyful, no violence, no scary scenes, no politics, no brand names. "
        "Exactly 10 scenes. Each scene has 4 or 5 short lines. Each line is 1 or 2 short Arabic sentences. "
        "Characters speak in the first person and call each other by name or nickname. "
        "Include a small problem in the middle and a happy ending. The last scene states the moral clearly "
        "and ends with everyone celebrating. "
        f"Each scene setting is one of {SETTINGS}. "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"friend1": "bear", "friend2": "cat or none", '
        '"scenes": [{"setting": "garden", "lines": [{"who": "narrator or bampino or friend1 or friend2", '
        '"text": "Arabic text"}]}]}'
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    for _ in range(3):
        r = requests.post(url, headers=headers, json=body, timeout=180)
        if r.ok:
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                return json.loads("".join(p.get("text", "") for p in parts))
            except Exception as e:
                print("parse error:", e)
        else:
            print(r.status_code, r.text[:500])
        time.sleep(10)
    raise SystemExit("Story generation failed")


def clean_story(story):
    f1 = story.get("friend1") if story.get("friend1") in SPECIES else "bear"
    f2 = story.get("friend2") if story.get("friend2") in SPECIES and story.get("friend2") != f1 else None
    cast = [dict(id="bampino", species="rabbit"), dict(id="friend1", species=f1)]
    if f2:
        cast.append(dict(id="friend2", species=f2))
    ids = {c["id"] for c in cast} | {"narrator"}
    scenes = []
    for sc in story["scenes"]:
        lines = []
        for ln in sc.get("lines", []):
            who = ln.get("who") if ln.get("who") in ids else "narrator"
            text = (ln.get("text") or "").strip()
            if text:
                lines.append(dict(who=who, text=text))
        if lines:
            setting = sc.get("setting") if sc.get("setting") in SETTINGS else random.choice(SETTINGS)
            scenes.append(dict(setting=setting, lines=lines))
    return cast, scenes


async def _tts(text, voice, pitch, rate, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path)


def speak(text, who, path):
    voice, pitch, rate = VOICES[who]
    for _ in range(3):
        try:
            asyncio.run(_tts(text, voice, pitch, rate, path))
            return
        except Exception as e:
            print("edge-tts error:", e)
            time.sleep(2)
    from gtts import gTTS
    gTTS(text, lang="ar").save(path)


def to_wav(src, dst):
    run(["ffmpeg", "-y", "-i", src, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", dst])


def read_wav(path):
    with wave.open(path) as w:
        raw = w.readframes(w.getnframes())
    a = array("h")
    a.frombytes(raw)
    return a


def envelope(a):
    chunk = 16000 // FPS
    vals = []
    for i in range(0, len(a), chunk):
        seg = a[i:i + chunk]
        if len(seg):
            vals.append(math.sqrt(sum(x * x for x in seg) / len(seg)))
    if not vals:
        return [0.0]
    ref = sorted(vals)[int(len(vals) * 0.9)] or 1.0
    env = [min(1.0, v / ref) for v in vals]
    sm = []
    for i in range(len(env)):
        lo, hi = max(0, i - 1), min(len(env), i + 2)
        sm.append(sum(env[lo:hi]) / (hi - lo))
    return sm


def mouth_of(e):
    return 0 if e < 0.2 else (1 if e < 0.55 else 2)


# ---------------------------------------------------------------- music
def add_note(buf, sr, freq, start_s, dur_s, amp):
    start = int(start_s * sr)
    length = min(int(dur_s * sr), len(buf) - start)
    for i in range(max(length, 0)):
        x = i / sr
        buf[start + i] += amp * math.exp(-3.2 * x) * (
            math.sin(2 * math.pi * freq * x) + 0.3 * math.sin(4 * math.pi * freq * x)
            + 0.1 * math.sin(6 * math.pi * freq * x))


def make_music(path, seconds=60):
    sr = 22050
    buf = [0.0] * (sr * seconds)
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25]
    idx, t, k = 2, 0.0, 0
    while t < seconds - 2:
        idx = max(0, min(len(scale) - 1, idx + random.choice([-2, -1, 1, 2])))
        add_note(buf, sr, scale[idx], t, 1.1, 1.0)
        if k % 4 == 0:
            add_note(buf, sr, scale[0] / 2 if (k // 4) % 2 == 0 else scale[3] / 2, t, 1.8, 0.55)
        t += 0.35
        k += 1
    peak = max(abs(v) for v in buf) or 1.0
    data = array("h", (int(v / peak * 0.8 * 32767) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def pick_music():
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav")
    if files:
        return random.choice(files)
    path = f"{WORK}/music.wav"
    make_music(path)
    return path


# ---------------------------------------------------------------- build the video
def build_video(story, out_path):
    cast, scenes = clean_story(story)
    rnd = random.Random(random.randint(1, 10 ** 6))
    stage = Stage(cast, rnd)

    # 1. voices and timing
    timeline = []
    narr = bytearray()
    cursor = 0.0
    n = 0
    for si, sc in enumerate(scenes):
        t0 = cursor
        items = []
        for ln in sc["lines"]:
            mp3, wav = f"{WORK}/l{n}.mp3", f"{WORK}/l{n}.wav"
            speak(ln["text"], ln["who"], mp3)
            to_wav(mp3, wav)
            a = read_wav(wav)
            dur = len(a) / 16000
            gap = max(0.0, cursor - (len(narr) / 2 / 16000))
            narr += b"\x00\x00" * int(16000 * gap)
            narr += a.tobytes()
            items.append(dict(who=ln["who"], start=cursor, end=cursor + dur, env=envelope(a)))
            cursor += dur + 0.3
            n += 1
        cursor += 0.5
        timeline.append(dict(setting=sc["setting"], t0=t0, t1=cursor, items=items,
                             party=(si == len(scenes) - 1)))
        print("voices done for scene", si + 1)
    total = cursor + 1.0
    narr += b"\x00\x00" * int(16000 * max(0.0, total - len(narr) / 2 / 16000))
    with wave.open(f"{WORK}/narration.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(narr))

    # 2. frames
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         f"{WORK}/silent.mp4"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    nframes = int(total * FPS)
    si = 0
    for f in range(nframes):
        t = f / FPS
        while si < len(timeline) - 1 and t >= timeline[si]["t1"]:
            si += 1
        sc = timeline[si]
        speaker, mouth = None, 0
        for it in sc["items"]:
            if it["start"] <= t < it["end"]:
                idx = min(int((t - it["start"]) * FPS), len(it["env"]) - 1)
                if it["who"] != "narrator":
                    speaker, mouth = it["who"], mouth_of(it["env"][idx])
                break
        im = stage.frame(sc["setting"], t, t - sc["t0"], speaker, mouth, sc["party"])
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    enc.wait()

    # 3. mix voices + music
    music = pick_music()
    run(["ffmpeg", "-y", "-i", f"{WORK}/silent.mp4", "-i", f"{WORK}/narration.wav",
         "-stream_loop", "-1", "-i", music, "-filter_complex",
         "[1:a]volume=1.6[v];[2:a]volume=0.10[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-shortest", out_path])
    return total


def upload(story, path):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": story["title"][:95],
            "description": story["description"] + "\n\nBampino kids",
            "tags": ["قصص اطفال", "قصص قبل النوم", "Bampino kids", "كرتون اطفال"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": True},
    }
    media = MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    resp = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("Uploaded:", resp["id"], "as", PRIVACY)


def main():
    story = get_story()
    print("Title:", story["title"])
    total = build_video(story, "final.mp4")
    print("Video length: %.0f seconds" % total)
    upload(story, "final.mp4")


if __name__ == "__main__":
    main()
