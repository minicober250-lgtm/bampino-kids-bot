import math, random
from PIL import Image, ImageDraw, ImageChops
import art
from art import (clamp, ease, W_, H_, make_sprite, build_character, shadow, E, P, R, L, A)
from show import Show, paste_text

MOODS = ["day", "sunset", "night", "rain", "rainbow"]
TINT = {"sunset": (255, 206, 165), "night": (125, 145, 220), "rain": (196, 206, 222)}
SKY = {
    "sunset": ((70, 90, 175), (255, 176, 112)),
    "night": ((14, 20, 62), (52, 72, 135)),
    "rain": ((140, 156, 180), (205, 214, 226)),
}
_orig_gradient = art.gradient
_orig_sun = art.sun_sprite


def _sun_variant(mood):
    def f(r):
        size = int(r * 4.2)

        def draw(d, s):
            c = size / 2
            if mood == "sunset":
                for k, a in ((2.2, 40), (1.6, 80), (1.25, 140)):
                    E(d, s, (c - r * k, c - r * k, c + r * k, c + r * k), (255, 170, 80, a))
                E(d, s, (c - r * 1.1, c - r * 1.1, c + r * 1.1, c + r * 1.1), (255, 140, 50), (255, 110, 30), 4)
            elif mood == "night":
                E(d, s, (c - r * 1.5, c - r * 1.5, c + r * 1.5, c + r * 1.5), (255, 255, 220, 50))
                E(d, s, (c - r, c - r, c + r, c + r), (252, 248, 214), (225, 220, 170), 3)
                E(d, s, (c - r * 0.5, c - r * 0.4, c - r * 0.1, c), (232, 226, 186))
                E(d, s, (c + r * 0.1, c + r * 0.1, c + r * 0.5, c + r * 0.5), (232, 226, 186))
            else:
                E(d, s, (c, c, c + 1, c + 1), (0, 0, 0, 0))
        return make_sprite(size, size, draw)
    return f


def rainbow_sprite():
    w, h = 1100, 560

    def f(d, s):
        cols = [(255, 80, 80), (255, 160, 60), (255, 230, 80), (110, 210, 100), (80, 170, 240),
                (110, 100, 220), (170, 100, 210)]
        for i, c in enumerate(cols):
            m = i * 22
            A(d, s, (m, m, w - m, 2 * h - m), 180, 360, c + (170,), 22)
    return make_sprite(w, h, f, 2)


def grass_strips():
    out = []
    rnd = random.Random(5)
    blades = [(rnd.randint(0, 1700), rnd.randint(30, 70), rnd.randint(8, 18)) for _ in range(120)]
    for ph in range(4):
        def f(d, s, ph=ph):
            R(d, s, (0, 90, 1700, 120), (58, 130, 56), None, 0, 0)
            for i, (x, hgt, wd) in enumerate(blades):
                sway = math.sin(ph * math.pi / 2 + i) * 9
                col = (62 + i % 3 * 12, 140 + i % 4 * 8, 60)
                P(d, s, [(x - wd, 118), (x + sway, 118 - hgt), (x + wd, 118)], col)
        out.append(make_sprite(1700, 120, f, 2))
    return out


def puff_sprites():
    out = []
    for k in range(6):
        size = 26 + k * 16
        a = max(20, 150 - k * 24)

        def f(d, s, a=a, size=size):
            E(d, s, (2, 2, size - 2, size - 2), (255, 255, 255, a))
        out.append(make_sprite(size, size, f, 2))
    return out


class Studio(Show):
    def __init__(self, cast, rnd):
        Show.__init__(self, cast, rnd)
        self.mood = "day"
        self.cams = {}
        self.cam = [1.0, 640.0, 360.0]
        self.tints = {}
        self.vignette = Image.radial_gradient("L").resize((W_, H_)).point(lambda v: int(max(0, v - 120) * 0.8))
        self.black = Image.new("RGB", (W_, H_), (0, 0, 0))
        self.rainbow = rainbow_sprite()
        self.grass = grass_strips()
        self.puffs = puff_sprites()
        rr = random.Random(9)
        self.rain = [(rr.randint(0, W_), rr.randint(0, H_), rr.randint(700, 1100)) for _ in range(150)]
        self.stars_bg = [(rr.randint(0, W_), rr.randint(0, 330), rr.random() * 6) for _ in range(70)]

    # ----- scenes with moods
    def scene(self, setting):
        self._setting = setting
        key = (setting, self.mood)
        if key not in self.scenes:
            mood = self.mood
            if mood in SKY:
                top, bottom = SKY[mood]
                art.gradient = lambda w, h, t_, b_: _orig_gradient(w, h, top, bottom)
                art.sun_sprite = _sun_variant(mood)
            try:
                scn = art.Scene(setting, random.Random(11))
            finally:
                art.gradient = _orig_gradient
                art.sun_sprite = _orig_sun
            if mood == "night":
                stars = self.stars_bg

                def twinkle(im, t):
                    d = ImageDraw.Draw(im)
                    for x, y, p in stars:
                        if setting == "room":
                            break
                        r = 1.5 + 1.2 * (0.5 + 0.5 * math.sin(t * 2.5 + p))
                        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
                scn.back.insert(0, twinkle)
            if mood == "rainbow" and setting != "room":
                rb = self.rainbow
                scn.back.insert(1, lambda im, t: im.paste(rb, (110, 40), rb))
            self.scenes[key] = scn
        return self.scenes[key]

    def reset_camera(self):
        self.cam = [1.0, 640.0, 360.0]

    # ----- grading
    def grade(self, im, t):
        mood = self.mood
        if mood in TINT:
            key = mood
            if key not in self.tints:
                self.tints[key] = Image.new("RGB", (W_, H_), TINT[mood])
            im = ImageChops.multiply(im, self.tints[key])
        if mood == "rain" and getattr(self, "_setting", "") != "room":
            d = ImageDraw.Draw(im)
            for x, y, sp in self.rain:
                yy = (y + t * sp) % (H_ + 60) - 30
                xx = (x - t * sp * 0.12) % W_
                d.line([(xx, yy), (xx - 7, yy + 24)], fill=(218, 232, 250), width=2)
        im.paste(self.black, (0, 0), self.vignette)
        return im

    def finish(self, im, sc_idx, t_scene, scene_len):
        im = Show.finish(self, im, sc_idx, t_scene, scene_len)
        return self.grade(im, t_scene)

    # ----- camera that follows the action
    def camera(self, im, tz, tcx, tcy, rate=0.1):
        c = self.cam
        c[0] += (tz - c[0]) * rate
        c[1] += (tcx - c[1]) * rate
        c[2] += (tcy - c[2]) * rate
        z = max(1.0, c[0])
        cw, chh = W_ / z, H_ / z
        left = clamp(c[1] - cw / 2, 0, W_ - cw)
        top = clamp(c[2] - chh / 2, 0, H_ - chh)
        return im.resize((W_, H_), Image.BILINEAR, box=(left, top, left + cw, top + chh)), left

    def foreground(self, im, setting, t, cam_left):
        if setting in ("garden", "forest"):
            g = self.grass[int(t * 3) % 4]
            off = int(-120 - (cam_left * 0.5))
            im.paste(g, (off, H_ - 96), g)

    # ----- story scenes
    def story_frame(self, sc_idx, setting, t, t_scene, scene_len, st, party):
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
        spk_pos = None
        for i in order:
            ch = self.cast[i]
            is_spk = ch["id"] == speaker
            my_emo = emo if is_spk else ("worried" if emo in ("sad", "worried") and speaker else
                                         ("surprised" if emo == "surprised" and speaker else "happy"))
            if party:
                my_emo = "happy"
            dirn = 1 if ch["x"] < 640 else -1
            x, p = self.slot_x(ch, i, t_scene, sc_idx)
            target = 30 * dirn if (is_spk and not party) else 0
            ch["off"] += (target - ch["off"]) * 0.12
            x += ch["off"]
            walking = p < 1.0
            bob = -18 * abs(math.sin(p * 16)) if walking else 0.0
            arm_l = -6 + 4 * math.sin(t * 2 + ch["phase"])
            arm_r = 6 - 4 * math.sin(t * 2 + ch["phase"] + 1)
            tilt = 0.0
            squash = 1.0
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
            sh = shadow(w, clamp(-bob / 120.0, 0, 1))
            im.paste(sh, (int(x - sh.size[0] / 2), int(base - sh.size[1] / 2)), sh)
            im.paste(layer, (int(x - w / 2), int(base - h + bob)), layer)
            if is_spk:
                spk_pos = (x, base - h * 0.55 + bob)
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
        # camera follows the speaker
        if spk_pos is None or t_scene < 1.5 or party:
            tz, tcx, tcy = 1.04, 640, 372
        elif emo in ("surprised", "sad", "worried"):
            tz, tcx, tcy = 1.42, spk_pos[0], spk_pos[1] + 30
        else:
            tz, tcx, tcy = 1.2, 640 + (spk_pos[0] - 640) * 0.6, 400
        im, cam_left = self.camera(im, tz, tcx, tcy)
        self.foreground(im, setting, t, cam_left)
        if t_scene < 0.4:
            im = Image.blend(im, Image.new("RGB", (W_, H_), (255, 255, 255)), 1 - t_scene / 0.4)
        im = self.grade(im, t)
        if st and st.get("text"):
            paste_text(im, st["text"], 26)
        return im

    # ----- tag / chase game
    def chase_frame(self, sc_idx, setting, t, t_scene, scene_len, st):
        scn = self.scene(setting)
        im = scn.base.copy()
        for fn in scn.back:
            fn(im, t)
        n = len(self.cast)
        lap_len = 3.4
        d = ImageDraw.Draw(im)
        for j in range(7):
            yy = 210 + j * 62
            xx = (-(t * 1400) + j * 410) % (W_ + 300) - 150
            d.line([(xx, yy), (xx + 120, yy)], fill=(255, 255, 255), width=3)
        leader_x = 640
        for i, ch in enumerate(self.cast):
            q = t_scene / lap_len - i * 0.17
            lap = math.floor(q)
            pr = q - lap
            if q < 0:
                continue
            dirn = 1 if lap % 2 == 0 else -1
            span = W_ + 520
            x = -260 + pr * span if dirn == 1 else 1540 - pr * span
            if i == 0:
                leader_x = x
            bob = -30 * abs(math.sin(t * 13 + i))
            tilt = -8 * dirn
            sw = math.sin(t * 13 + i)
            layer = build_character(ch["species"], "happy", 1 if int(t * 6) % 2 else 2, False, self.k,
                                    -70 * sw, 70 * sw, tilt, 1 + 0.03 * math.sin(t * 13))
            w, h = layer.size
            base = 668
            for k_ in range(6):
                px = x - dirn * (50 + k_ * 38)
                pf = self.puffs[k_]
                im.paste(pf, (int(px - pf.size[0] / 2), int(base - pf.size[1] - 4 - k_ * 3)), pf)
            sh = shadow(w, clamp(-bob / 120.0, 0, 1))
            im.paste(sh, (int(x - sh.size[0] / 2), int(base - sh.size[1] / 2)), sh)
            im.paste(layer, (int(x - w / 2), int(base - h + bob)), layer)
        for fn in scn.front:
            fn(im, t)
        tz, tcx = 1.12, 640 + (leader_x - 640) * 0.3
        im, cam_left = self.camera(im, tz, tcx, 380, 0.12)
        self.foreground(im, setting, t, cam_left)
        if t_scene < 0.4:
            im = Image.blend(im, Image.new("RGB", (W_, H_), (255, 255, 255)), 1 - t_scene / 0.4)
        return self.grade(im, t)
