import math, subprocess
from PIL import Image, ImageDraw, ImageFont, features
import art
from art import (Stage, W_, H_, FPS, clamp, ease, build_character, shadow, make_sprite,
                 E, P, R, L, A, qrot)

# ---------------------------------------------------------------- Arabic text
_FONT_PATH = None
_FONTS = {}
_TEXT = {}
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAVE_SHAPER = True
except Exception:
    HAVE_SHAPER = False
HAVE_RAQM = features.check("raqm")


def font_path():
    global _FONT_PATH
    if _FONT_PATH is None:
        try:
            out = subprocess.run(["fc-match", "-f", "%{file}", ":lang=ar:weight=bold"],
                                 capture_output=True, text=True).stdout.strip()
        except Exception:
            out = ""
        _FONT_PATH = out or "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return _FONT_PATH


def get_font(size):
    if size not in _FONTS:
        try:
            if HAVE_RAQM:
                _FONTS[size] = ImageFont.truetype(font_path(), size, layout_engine=ImageFont.Layout.RAQM)
            else:
                _FONTS[size] = ImageFont.truetype(font_path(), size)
        except Exception:
            _FONTS[size] = ImageFont.load_default(size)
    return _FONTS[size]


def shape(text):
    if HAVE_RAQM:
        return text
    if HAVE_SHAPER:
        return get_display(arabic_reshaper.reshape(text))
    return text


def wrap_lines(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        cand = (cur + " " + w_).strip()
        if font.getlength(shape(cand)) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def text_box(text, size, color=(255, 255, 255), maxw=1100, bg=(20, 20, 40, 120), pad=18, stroke=4):
    key = (text, size, color, maxw, bg)
    if key in _TEXT:
        return _TEXT[key]
    f = get_font(size)
    lines = wrap_lines(text, f, maxw)
    lh = int(size * 1.35)
    w = int(max(f.getlength(shape(l)) for l in lines)) + 2 * pad + 2 * stroke
    h = lh * len(lines) + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if bg:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=bg)
    for i, l in enumerate(lines):
        s_ = shape(l)
        tw = f.getlength(s_)
        d.text(((w - tw) / 2, pad + i * lh), s_, font=f, fill=color, stroke_width=stroke,
               stroke_fill=(30, 20, 50, 255))
    _TEXT[key] = im
    return im


def paste_text(im, text, y, size=54, color=(255, 255, 255), bg=(20, 20, 40, 120)):
    if not text:
        return
    box = text_box(text, size, color, 1100, bg)
    im.paste(box, (int((W_ - box.size[0]) / 2), int(y)), box)


# ---------------------------------------------------------------- props
_PROP = {}


def ball_sprite():
    if "ball" not in _PROP:
        def f(d, s):
            E(d, s, (4, 4, 76, 76), (255, 90, 80), (170, 40, 40), 3)
            E(d, s, (26, 4, 54, 76), (255, 255, 255))
            E(d, s, (4, 26, 76, 54), (80, 170, 240))
            E(d, s, (28, 28, 52, 52), (255, 210, 60), (200, 150, 20), 2)
            E(d, s, (4, 4, 76, 76), None, (170, 40, 40), 3)
            E(d, s, (16, 14, 30, 26), (255, 255, 255, 190))
        _PROP["ball"] = make_sprite(80, 80, f)
    return _PROP["ball"]


def note_sprite(color):
    key = ("note", color)
    if key not in _PROP:
        def f(d, s):
            E(d, s, (6, 44, 32, 62), color, (60, 40, 80), 2)
            R(d, s, (28, 8, 33, 54), color, None, 0, 2)
            P(d, s, [(33, 8), (54, 22), (33, 26)], color)
        _PROP[key] = make_sprite(60, 70, f)
    return _PROP[key]


# ---------------------------------------------------------------- the show
class Show(Stage):
    def slot_x(self, ch, i, t_scene, sc_idx):
        p = clamp((t_scene - i * 0.18) / 1.0, 0, 1)
        side = -260 if ch["x"] < 640 else 1540
        if len(self.cast) == 3 and ch["x"] == 640:
            side = -260 if sc_idx % 2 == 0 else 1540
        return side + (ch["x"] - side) * ease(p), p

    def finish(self, im, sc_idx, t_scene, scene_len):
        prog = clamp(t_scene / max(1.0, scene_len), 0, 1)
        z = 1.0 + 0.06 * prog if sc_idx % 2 == 0 else 1.06 - 0.06 * prog
        pan = (prog - 0.5) * 36 * (1 if sc_idx % 3 == 0 else -1)
        cw, chh = W_ / z, H_ / z
        left = clamp(W_ / 2 - cw / 2 + pan, 0, W_ - cw)
        top = clamp(H_ / 2 - chh / 2, 0, H_ - chh)
        im = im.resize((W_, H_), Image.BILINEAR, box=(left, top, left + cw, top + chh))
        if t_scene < 0.4:
            im = Image.blend(im, Image.new("RGB", (W_, H_), (255, 255, 255)), 1 - t_scene / 0.4)
        return im

    def _draw_char(self, im, ch, x, bob, arm_l, arm_r, tilt, squash, emo, mouth, t):
        blink = any(b <= t < b + 0.14 for b in ch["blinks"])
        layer = build_character(ch["species"], emo, mouth, blink, self.k, arm_l, arm_r, tilt, squash)
        w, h = layer.size
        base = 668
        sh = shadow(w, clamp(-bob / 120.0, 0, 1))
        im.paste(sh, (int(x - sh.size[0] / 2), int(base - sh.size[1] / 2)), sh)
        im.paste(layer, (int(x - w / 2), int(base - h + bob)), layer)
        return h

    def dance_frame(self, sc_idx, setting, t, t_scene, scene_len, st, bpm=112, title=None, lyric=None,
                    notes=True):
        scn = self.scene(setting)
        im = scn.base.copy()
        for fn in scn.back:
            fn(im, t)
        beat_n = t * bpm / 60.0
        speaker = st["speaker"] if st else None
        order = sorted(range(len(self.cast)), key=lambda i: self.cast[i]["x"])
        heads = []
        for i in order:
            ch = self.cast[i]
            x, p = self.slot_x(ch, i, t_scene, sc_idx)
            b = beat_n + i * 0.25
            bob = -40 * abs(math.sin(math.pi * b))
            if p < 1.0:
                bob = -18 * abs(math.sin(p * 16))
            sway = 22 * math.sin(math.pi * b / 2)
            arm_l = -105 - 45 * math.sin(math.pi * b)
            arm_r = 105 + 45 * math.sin(math.pi * b + 1.2)
            tilt = 7 * math.sin(math.pi * b)
            squash = 1 + 0.05 * abs(math.cos(math.pi * b))
            if ch["id"] == speaker:
                mouth = st["mouth"]
            else:
                mouth = [0, 1, 2, 1][int(t * 8 + i) % 4] if st is None or lyric else 0
            h = self._draw_char(im, ch, x + sway, bob, arm_l, arm_r, tilt, squash, "happy", mouth, t)
            heads.append((x + sway, 668 - h + bob))
        for scn_fn in scn.front:
            scn_fn(im, t)
        if notes:
            cols = [(255, 120, 150), (90, 170, 240), (255, 190, 60), (130, 210, 120)]
            for j, (hx, hy) in enumerate(heads):
                for k_ in range(3):
                    q = ((t * 0.5 + k_ / 3.0 + j * 0.17) % 1.0)
                    nx = hx + 50 + 50 * math.sin(q * 6 + j + k_)
                    ny = hy + 40 - q * 260
                    nsp = note_sprite(cols[(j + k_) % 4])
                    im.paste(nsp, (int(nx), int(ny)), nsp)
        im = self.finish(im, sc_idx, t_scene, scene_len)
        if title and t_scene < 3.2:
            paste_text(im, title, 30, 84, (255, 232, 90), (60, 30, 110, 170))
            paste_text(im, "Bampino Kids", 175, 46, (255, 255, 255), (20, 20, 60, 140))
        elif st and st.get("text"):
            paste_text(im, st["text"], 26)
        if lyric:
            paste_text(im, lyric, 26, 60, (255, 240, 140), (60, 30, 110, 170))
        return im

    def ball_frame(self, sc_idx, setting, t, t_scene, scene_len, st):
        scn = self.scene(setting)
        im = scn.base.copy()
        for fn in scn.back:
            fn(im, t)
        n = len(self.cast)
        order = sorted(range(n), key=lambda i: self.cast[i]["x"])
        seq = list(range(n)) + list(range(n - 2, 0, -1)) if n > 2 else [0, 1]
        T = 0.95
        tt = max(0.0, t_scene - 1.3)
        step = int(tt / T)
        q = (tt / T) % 1.0
        a, b = seq[step % len(seq)], seq[(step + 1) % len(seq)]
        xa = self.cast[order[a]]["x"]
        xb = self.cast[order[b]]["x"]
        bx = xa + (xb - xa) * q
        by = 500 - 250 * math.sin(math.pi * q)
        playing = t_scene > 1.3
        for i in order:
            ch = self.cast[i]
            rank = order.index(i)
            x, p = self.slot_x(ch, i, t_scene, sc_idx)
            bob = -18 * abs(math.sin(p * 16)) if p < 1.0 else -3 * (1 + math.sin(t * 2.2 + ch["phase"]))
            arm_l, arm_r = -8, 8
            tilt, squash, emo = 0.0, 1.0, "happy"
            if playing and p >= 1.0:
                if rank == b and q > 0.62:
                    k_ = (q - 0.62) / 0.38
                    arm_l, arm_r = -140, 140
                    bob = -45 * math.sin(math.pi * k_)
                    emo = "surprised" if k_ > 0.5 else "happy"
                elif rank == a and q < 0.3:
                    k_ = q / 0.3
                    arm_l = -130 + 90 * k_
                    arm_r = 130 - 90 * k_
                    bob = -30 * math.sin(math.pi * k_)
                    tilt = 5 * (1 if xb > xa else -1) * math.sin(math.pi * k_)
                else:
                    tilt = 4 * math.sin(t * 3 + ch["phase"])
                    arm_l = -20 + 10 * math.sin(t * 4 + i)
                    arm_r = 20 - 10 * math.sin(t * 4 + i)
            mouth = 1 if (playing and rank in (a, b) and 0.05 < q < 0.5) else 0
            self._draw_char(im, ch, x, bob, arm_l, arm_r, tilt, squash, emo, mouth, t)
        if playing:
            gw = int(60 - 25 * math.sin(math.pi * q))
            gs = Image.new("RGBA", (gw * 2, 14), (0, 0, 0, 0))
            ImageDraw.Draw(gs).ellipse([0, 0, gw * 2 - 1, 13], fill=(0, 0, 0, 70))
            im.paste(gs, (int(bx - gw), 676), gs)
            bs = qrot(ball_sprite(), (tt * 420) % 360, None, step=10)
            im.paste(bs, (int(bx - bs.size[0] / 2), int(by - bs.size[1] / 2)), bs)
        for fn in scn.front:
            fn(im, t)
        im = self.finish(im, sc_idx, t_scene, scene_len)
        return im

    def hits(self, scene_t0, scene_len):
        """times (in seconds, absolute) when the ball is hit, for sound effects"""
        out, t = [], 1.3
        while t < scene_len:
            out.append(scene_t0 + t)
            t += 0.95
        return out

    def story_frame(self, sc_idx, setting, t, t_scene, scene_len, st, party):
        im = Stage.frame(self, sc_idx, setting, t, t_scene, scene_len, st, party)
        if st and st.get("text"):
            paste_text(im, st["text"], 26)
        return im
