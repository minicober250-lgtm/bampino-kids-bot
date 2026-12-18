import art
from art import E, P, R, L, A, Image, ImageDraw, CW, CH, PAL

NEW = ["panda", "lion", "monkey", "fox", "pig", "duck", "mouse"]
OLD = ["rabbit", "bear", "cat", "puppy"]
ALL = OLD + NEW

PAL.update({
    "panda": dict(body=(250, 250, 250), belly=(255, 255, 255), line=(40, 40, 50), inner=(40, 40, 50)),
    "lion": dict(body=(244, 190, 90), belly=(255, 232, 180), line=(150, 90, 30), inner=(255, 200, 150)),
    "monkey": dict(body=(160, 106, 64), belly=(240, 208, 164), line=(90, 56, 30), inner=(240, 208, 164)),
    "fox": dict(body=(238, 120, 50), belly=(255, 244, 232), line=(140, 60, 20), inner=(255, 244, 232)),
    "pig": dict(body=(255, 182, 193), belly=(255, 214, 220), line=(180, 90, 110), inner=(240, 140, 160)),
    "duck": dict(body=(255, 224, 80), belly=(255, 240, 160), line=(190, 140, 20), inner=(255, 160, 40)),
    "mouse": dict(body=(190, 190, 200), belly=(235, 235, 242), line=(100, 100, 115), inner=(255, 176, 196)),
})
ARM_COLOR = {"panda": (40, 40, 50)}
SCARF = {"panda": (230, 60, 70), "lion": (60, 150, 220), "monkey": (250, 200, 50),
         "fox": (60, 160, 90), "pig": (140, 90, 200), "duck": (230, 100, 60), "mouse": (90, 170, 220)}

_old_draw_body = art.draw_body
_old_draw_arm = art.draw_arm
_NEWBODY = {}


def _draw_new(species, emotion, mouth, blink, k):
    key = (species, emotion, mouth, blink, k)
    if key in _NEWBODY:
        return _NEWBODY[key]
    s = 4
    c = PAL[species]
    ol = c["line"]
    im = Image.new("RGBA", (CW * s, CH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ow = 4

    # things behind the head
    if species == "panda":
        E(d, s, (52, 128, 140, 216), c["inner"], ol, ow)
        E(d, s, (220, 128, 308, 216), c["inner"], ol, ow)
    elif species == "lion":
        E(d, s, (14, 84, 346, 378), (196, 112, 40), (140, 70, 20), ow)
        E(d, s, (80, 126, 146, 190), c["body"], ol, ow)
        E(d, s, (214, 126, 280, 190), c["body"], ol, ow)
        E(d, s, (98, 142, 128, 174), c["inner"])
        E(d, s, (232, 142, 262, 174), c["inner"])
    elif species == "monkey":
        E(d, s, (20, 168, 112, 268), c["body"], ol, ow)
        E(d, s, (248, 168, 340, 268), c["body"], ol, ow)
        E(d, s, (42, 192, 92, 244), c["inner"])
        E(d, s, (268, 192, 318, 244), c["inner"])
    elif species == "fox":
        P(d, s, [(64, 215), (80, 60), (168, 135)], c["body"], ol)
        P(d, s, [(296, 215), (280, 60), (192, 135)], c["body"], ol)
        P(d, s, [(84, 190), (90, 110), (146, 148)], c["inner"])
        P(d, s, [(276, 190), (270, 110), (214, 148)], c["inner"])
        P(d, s, [(74, 105), (80, 60), (112, 82)], (50, 40, 40))
        P(d, s, [(286, 105), (280, 60), (248, 82)], (50, 40, 40))
    elif species == "pig":
        P(d, s, [(70, 200), (58, 104), (150, 146)], c["body"], ol)
        P(d, s, [(290, 200), (302, 104), (210, 146)], c["body"], ol)
        P(d, s, [(86, 186), (80, 126), (136, 152)], c["inner"])
        P(d, s, [(274, 186), (280, 126), (224, 152)], c["inner"])
    elif species == "mouse":
        E(d, s, (34, 96, 146, 206), c["body"], ol, ow)
        E(d, s, (214, 96, 326, 206), c["body"], ol, ow)
        E(d, s, (54, 116, 126, 186), c["inner"])
        E(d, s, (234, 116, 306, 186), c["inner"])

    # body and feet
    E(d, s, (88, 296, 272, 458), c["body"], ol, ow)
    E(d, s, (122, 330, 238, 450), c["belly"])
    foot = (255, 160, 40) if species == "duck" else (c["inner"] if species == "panda" else c["body"])
    E(d, s, (96, 440, 172, 484), foot, ol, ow)
    E(d, s, (188, 440, 264, 484), foot, ol, ow)
    if species == "monkey":
        L(d, s, [(262, 430), (330, 400), (340, 340), (308, 316)], c["line"], 14)
        L(d, s, [(262, 430), (330, 400), (340, 340), (308, 316)], c["body"], 8)

    # scarf
    sc = SCARF[species]
    R(d, s, (118, 306, 242, 330), sc, ol, 3, 10)
    P(d, s, [(200, 326), (232, 326), (240, 372), (212, 366)], sc, ol)

    # head
    E(d, s, (62, 128, 298, 334), c["body"], ol, ow)
    if species == "monkey":
        E(d, s, (96, 180, 264, 322), c["inner"])
        E(d, s, (96, 172, 180, 250), c["inner"])
        E(d, s, (180, 172, 264, 250), c["inner"])
    if species == "lion":
        E(d, s, (122, 236, 238, 322), c["belly"])
    if species == "fox":
        E(d, s, (104, 244, 256, 332), c["belly"])
        P(d, s, [(62, 270), (150, 236), (130, 332), (80, 322)], c["belly"])
        P(d, s, [(298, 270), (210, 236), (230, 332), (280, 322)], c["belly"])
    if species == "mouse":
        E(d, s, (136, 232, 224, 316), c["belly"])
    if species == "panda":
        E(d, s, (104, 194, 176, 270), (40, 40, 50))
        E(d, s, (184, 194, 256, 270), (40, 40, 50))
    if species == "duck":
        L(d, s, [(180, 130), (176, 100)], ol, 6)
        L(d, s, [(164, 132), (150, 106)], ol, 6)
        L(d, s, [(196, 132), (210, 106)], ol, 6)

    # eyes and eyebrows
    big = emotion == "surprised"
    for side, ex in ((-1, 140), (1, 220)):
        if blink:
            col = (255, 255, 255) if species == "panda" else (40, 30, 30)
            A(d, s, (ex - 17, 214, ex + 17, 248), 20, 160, col, 5)
        else:
            rx, ry = (20, 30) if big else (16, 27)
            if species == "panda":
                E(d, s, (ex - rx, 227 - ry, ex + rx, 227 + ry), (255, 255, 255))
                E(d, s, (ex - 9, 227 - 14, ex + 9, 227 + 14), (20, 20, 30))
                E(d, s, (ex - 5, 214, ex + 1, 220), (255, 255, 255))
            else:
                E(d, s, (ex - rx, 227 - ry, ex + rx, 227 + ry), (35, 28, 40))
                E(d, s, (ex - 9, 205, ex + 3, 219), (255, 255, 255))
                E(d, s, (ex + 3, 232, ex + 10, 239), (255, 255, 255))
        if emotion in ("sad", "worried"):
            L(d, s, [(ex + side * 20, 196), (ex - side * 18, 178)], ol if species != "panda" else (255, 255, 255), 5)
        elif emotion == "surprised":
            A(d, s, (ex - 20, 168, ex + 20, 196), 200, 340, ol, 5)
    if emotion == "sad":
        E(d, s, (128, 258, 142, 284), (130, 200, 245), (80, 150, 210), 2)

    chk = (255, 170, 176)
    if species not in ("panda", "pig"):
        E(d, s, (84, 262, 124, 292), chk)
        E(d, s, (236, 262, 276, 292), chk)
    elif species == "panda":
        E(d, s, (80, 264, 120, 294), chk)
        E(d, s, (240, 264, 280, 294), chk)

    # nose
    if species in ("panda", "fox", "lion", "monkey"):
        nose = (45, 35, 40) if species != "lion" else (120, 70, 40)
        E(d, s, (162, 250, 198, 274), nose)
        E(d, s, (171, 253, 182, 260), (255, 255, 255))
    elif species == "pig":
        E(d, s, (138, 238, 222, 282), (255, 150, 170), ol, 3)
        E(d, s, (158, 252, 170, 268), (190, 80, 110))
        E(d, s, (190, 252, 202, 268), (190, 80, 110))
    elif species == "duck":
        E(d, s, (140, 248, 220, 278), (255, 150, 40), (200, 100, 10), 3)
    elif species == "mouse":
        E(d, s, (167, 254, 193, 272), (255, 120, 150), (190, 70, 100), 2)
        wc = (110, 100, 110)
        L(d, s, [(118, 268), (64, 256)], wc, 3)
        L(d, s, [(118, 280), (62, 284)], wc, 3)
        L(d, s, [(242, 268), (296, 256)], wc, 3)
        L(d, s, [(242, 280), (298, 284)], wc, 3)

    # mouth
    mcol = (70, 40, 50)
    if mouth == 0:
        if emotion == "sad":
            A(d, s, (154, 292, 206, 322), 195, 345, mcol, 5)
        elif emotion == "surprised":
            E(d, s, (168, 288, 192, 314), (150, 40, 60), (70, 20, 30), 3)
        elif emotion == "worried":
            L(d, s, [(160, 300), (180, 294), (200, 300)], mcol, 5)
        else:
            A(d, s, (154, 272, 206, 306), 15, 165, mcol, 5)
    elif mouth == 1:
        E(d, s, (160, 284, 200, 308), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (170, 296, 190, 308), (255, 130, 150))
    else:
        E(d, s, (150, 280, 210, 324), (150, 40, 60), (70, 20, 30), 3)
        E(d, s, (162, 305, 198, 324), (255, 130, 150))

    out = im.resize((int(CW * k), int(CH * k)), Image.LANCZOS)
    _NEWBODY[key] = out
    return out


def draw_body(species, emotion, mouth, blink, k):
    if species in NEW:
        return _draw_new(species, emotion, mouth, blink, k)
    return _old_draw_body(species, emotion, mouth, blink, k)


_ARM2 = {}


def draw_arm(species, k):
    if species not in ARM_COLOR:
        return _old_draw_arm(species, k)
    key = (species, k)
    if key not in _ARM2:
        s, AC = 4, art.AC
        c = PAL[species]
        im = Image.new("RGBA", (2 * AC * s, 2 * AC * s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        E(d, s, (AC - 24, AC - 16, AC + 24, AC + 98), ARM_COLOR[species], c["line"], 4)
        _ARM2[key] = im.resize((int(2 * AC * k), int(2 * AC * k)), Image.LANCZOS)
    return _ARM2[key]


art.draw_body = draw_body
art.draw_arm = draw_arm
