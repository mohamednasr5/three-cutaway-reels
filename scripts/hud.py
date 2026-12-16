"""HUD overlay for vertical reels (1080x1920 by default), drawn with Pillow.

Everything is a pure function of time t, so the overlay can never drift from the
voice: the timeline (built from the *measured* audio durations) is the only clock.

Elements
- Header: reel title + "what the info is about"
- Circular countdown ring (decreasing with the reel) with seconds left
- Step bar: each explained number pops in at the moment its narration starts, and
  the line keeps growing toward the next number while the current one is explained
- Chip with the current step label
- Captions chunked and timed from the audio
- Outro card that appears at the exact moment the outro voice line starts
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_out_back(x):
    x = clamp(x)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def comp(dst, layer, x, y):
    """alpha_composite with clipping so layers may hang off the canvas."""
    x, y = int(round(x)), int(round(y))
    w, h = layer.size
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(w, dst.width - x), min(h, dst.height - y)
    if ex <= sx or ey <= sy:
        return
    dst.alpha_composite(layer.crop((sx, sy, ex, ey)), (x + sx, y + sy))


def fade(layer, a):
    if a >= 0.999:
        return layer
    out = layer.copy()
    out.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return out


def round_rect(w, h, r, fill, outline=None, ow=0):
    k = 3
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=r * k, fill=fill,
                        outline=outline, width=ow * k)
    return im.resize((w, h), Image.LANCZOS)


def circle(d, fill):
    k = 4
    im = Image.new("RGBA", (d * k, d * k), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, d * k - 1, d * k - 1), fill=fill)
    return im.resize((d, d), Image.LANCZOS)


class HUD:
    def __init__(self, reel, tl, assets):
        self.reel, self.tl = reel, tl
        self.W, self.H, self.fps, self.total = tl["w"], tl["h"], tl["fps"], tl["total"]
        self.acc = tuple(reel.get("accent", [255, 200, 87]))
        self.dark = (10, 14, 26)
        self.fonts_dir = Path(assets) / "fonts"
        self._fc, self._tc, self._cc = {}, {}, {}
        self.latin_digits = reel.get("digits", "latin") != "arabic"
        segs = tl["segments"]
        self.steps = [g for g in segs if g["kind"] == "step"]
        self.outro = next((g for g in segs if g["kind"] == "outro"), None)
        self.N = len(self.steps)
        self.step_next = [self.steps[i + 1]["start"] if i + 1 < self.N else
                          (self.outro["start"] if self.outro else self.total)
                          for i in range(self.N)]
        self.header = self._build_header()
        self.outro_card = self._build_outro_card() if self.outro else None

    # ---------- text helpers ----------
    def font(self, w, size):
        key = (w, size)
        if key not in self._fc:
            name = {"m": "Tajawal-Medium.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[w]
            self._fc[key] = ImageFont.truetype(str(self.fonts_dir / name), size)
        return self._fc[key]

    def num(self, n):
        s = str(n)
        return s if self.latin_digits else s.translate(AR_DIGITS)

    def txt(self, text, w, size, fill, direction="rtl"):
        key = (text, w, size, fill, direction)
        if key in self._tc:
            return self._tc[key]
        f = self.font(w, size)
        l, t, r, b = f.getbbox(text, direction=direction)
        pad = 6
        im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=fill, direction=direction)
        self._tc[key] = im
        return im

    def fit(self, text, w, size, max_w, fill, direction="rtl"):
        while size > 18:
            im = self.txt(text, w, size, fill, direction)
            if im.width <= max_w:
                return im
            size -= 2
        return self.txt(text, w, 18, fill, direction)

    def wrap(self, text, size, max_w):
        f = self.font("b", size)
        words, lines, cur = text.split(), [], ""
        for wd in words:
            test = (cur + " " + wd).strip()
            if f.getlength(test, direction="rtl") <= max_w or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    # ---------- static builders ----------
    def _build_header(self):
        W = self.W
        w, h = W - 72, 204
        im = round_rect(w, h, 44, self.dark + (175,), self.acc + (150,), 3)
        title = self.reel["title"]
        topic = f'{self.reel.get("topic_label", "المعلومة عن")}: {self.reel["topic"]}'
        t_im = self.fit(title, "x", 64, w - 330, (255, 255, 255, 255))
        s_im = self.fit(topic, "m", 36, w - 330, self.acc + (255,))
        im.alpha_composite(t_im, (w - 38 - t_im.width, 28))
        im.alpha_composite(s_im, (w - 38 - s_im.width, 122))
        return im

    def _build_outro_card(self):
        w, h = 900, 810
        im = round_rect(w, h, 64, (12, 17, 32, 238), self.acc + (255,), 6)
        page = self.reel.get("page", "mohamed hammad")
        initials = "".join(p[0].upper() for p in page.split()[:2]) or "M"
        av = circle(190, self.acc + (255,))
        im.alpha_composite(av, ((w - 190) // 2, 52))
        ini = self.txt(initials, "x", 84, self.dark + (255,), "ltr")
        im.alpha_composite(ini, ((w - ini.width) // 2, 52 + (190 - ini.height) // 2))
        l1 = self.txt(self.reel.get("outro_line1", "تابع صفحة"), "m", 50, (255, 255, 255, 215))
        im.alpha_composite(l1, ((w - l1.width) // 2, 270))
        l2 = self.fit(page, "x", 104, w - 80, (255, 255, 255, 255), "ltr")
        im.alpha_composite(l2, ((w - l2.width) // 2, 336))
        l3 = self.txt(self.reel.get("outro_line2", "علشان تشوف معلومات كتير"), "b", 46, self.acc + (255,))
        im.alpha_composite(l3, ((w - l3.width) // 2, 478))
        sig = self.reel.get("signature")
        if sig:
            s = self.txt(sig, "m", 36, (255, 255, 255, 150))
            im.alpha_composite(s, ((w - s.width) // 2, h - 78))
        return im

    # ---------- dynamic pieces ----------
    def ring(self, frac, seconds):
        d = 150
        k = 4
        big = Image.new("RGBA", (d * k, d * k), (0, 0, 0, 0))
        g = ImageDraw.Draw(big)
        wd = 13 * k
        box = (wd // 2, wd // 2, d * k - wd // 2 - 1, d * k - wd // 2 - 1)
        g.ellipse(box, outline=(255, 255, 255, 60), width=wd)
        if frac > 0.002:
            g.arc(box, -90, -90 + 360 * frac, fill=self.acc + (255,), width=wd)
        im = big.resize((d, d), Image.LANCZOS)
        n = self.txt(self.num(seconds), "x", 62, (255, 255, 255, 255), "ltr")
        im.alpha_composite(n, ((d - n.width) // 2, (d - n.height) // 2))
        return im

    def node(self, n, scale, active, pulse):
        r = 36
        d = max(4, int(2 * r * scale))
        im = Image.new("RGBA", (d + 60, d + 60), (0, 0, 0, 0))
        c = (d + 60) // 2
        if active:
            gd = int(d + 30 + 14 * pulse)
            glow = circle(gd, self.acc + (70,))
            im.alpha_composite(glow, (c - gd // 2, c - gd // 2))
            ring = circle(d + 10, (255, 255, 255, 255))
            im.alpha_composite(ring, (c - (d + 10) // 2, c - (d + 10) // 2))
        im.alpha_composite(circle(d, self.acc + (255,)), (c - d // 2, c - d // 2))
        t = self.txt(self.num(n), "x", max(10, int(44 * scale)), self.dark + (255,), "ltr")
        im.alpha_composite(t, (c - t.width // 2, c - t.height // 2))
        return im

    def node_x(self, i):  # i is 1-based; RTL => step 1 on the right
        left, right = 140, self.W - 130
        if self.N <= 1:
            return (left + right) / 2
        return right - (i - 1) * (right - left) / (self.N - 1)

    def caption_at(self, t):
        for g in self.tl["segments"]:
            if g["kind"] == "outro":
                continue
            if g["start"] <= t < g["end"] + 0.15:
                for c0, c1, text in g["caps"]:
                    if c0 <= t < c1 + 0.05:
                        return c0, text
        return None

    # ---------- main ----------
    def frame(self, t):
        W, H = self.W, self.H
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        # header (slides/fades in)
        k = ease_out(t / 0.6)
        comp(img, fade(self.header, k), 36, 96 - int((1 - k) * 90))
        frac = clamp(1 - t / self.total)
        secs = max(0, math.ceil(self.total - t - 1e-6))
        ring = self.ring(frac, secs)
        comp(img, fade(ring, k), 36 + 34, 96 + (204 - 150) // 2 - int((1 - k) * 90))

        # step bar
        y = 396
        cur = None
        for i, g in enumerate(self.steps):
            if t >= g["start"]:
                cur = i
        if cur is not None:
            n = cur + 1
            x_first = self.node_x(1)
            x_last = self.node_x(self.N)
            track = Image.new("RGBA", (int(abs(x_first - x_last)) + 4, 12), (255, 255, 255, 38))
            comp(img, round_rect(track.width, 12, 6, (255, 255, 255, 38)), min(x_first, x_last) - 2, y - 6)
            prog = clamp((t - self.steps[cur]["start"]) / max(1e-3, self.step_next[cur] - self.steps[cur]["start"]))
            if cur + 1 < self.N and not (self.outro and t >= self.outro["start"]):
                x_end = self.node_x(n) + (self.node_x(n + 1) - self.node_x(n)) * prog
            else:
                x_end = self.node_x(n)
            if self.outro and t >= self.outro["start"]:
                x_end = self.node_x(self.N)
            x0, x1 = sorted((self.node_x(1), x_end))
            if x1 - x0 > 2:
                comp(img, round_rect(int(x1 - x0) + 2, 12, 6, self.acc + (255,)), int(x0) - 1, y - 6)
            for i in range(cur + 1):
                g = self.steps[i]
                sc = ease_out_back((t - g["start"]) / 0.4)
                active = (i == cur) and not (self.outro and t >= self.outro["start"])
                pulse = 0.5 + 0.5 * math.sin((t - g["start"]) * 5)
                nd = self.node(i + 1, max(0.05, sc), active, pulse)
                comp(img, nd, self.node_x(i + 1) - nd.width / 2, y - nd.height / 2)
            if not (self.outro and t >= self.outro["start"]):
                g = self.steps[cur]
                sc = ease_out_back((t - g["start"]) / 0.45)
                chip_t = self.txt(g["label"], "x", 46, self.dark + (255,))
                cw, ch = chip_t.width + 80, 86
                chip = round_rect(cw, ch, 43, self.acc + (255,))
                chip.alpha_composite(chip_t, ((cw - chip_t.width) // 2, (ch - chip_t.height) // 2))
                if sc < 0.999:
                    s2 = max(0.05, sc)
                    chip = chip.resize((max(2, int(cw * s2)), max(2, int(ch * s2))), Image.LANCZOS)
                comp(img, chip, W / 2 - chip.width / 2, 490 - chip.height / 2)

        # captions
        in_outro = self.outro and t >= self.outro["start"]
        if not in_outro and self.reel.get("captions", True):
            cap = self.caption_at(t)
            if cap:
                c0, text = cap
                size = 56
                lines = self.wrap(text, size, 840)
                ims = [self.txt(l, "b", size, (255, 255, 255, 255)) for l in lines]
                lh = int(size * 1.5)
                bw = max(i.width for i in ims) + 90
                bh = lh * len(ims) + 50
                box = round_rect(bw, bh, 40, self.dark + (200,))
                for j, im in enumerate(ims):
                    box.alpha_composite(im, ((bw - im.width) // 2, 25 + j * lh + (lh - im.height) // 2))
                a = clamp((t - c0) / 0.15)
                comp(img, fade(box, a), (W - bw) / 2, 1290 - bh / 2 + (1 - a) * 14)

        # outro card (appears exactly when the outro line starts)
        if in_outro:
            dt = t - self.outro["start"]
            s = ease_out_back(dt / 0.5)
            card = self.outro_card.copy()
            pulse = 1 + 0.045 * math.sin(dt * 6)
            bw, bh = int(520 * pulse), int(104 * pulse)
            btn = round_rect(bw, bh, bh // 2, self.acc + (255,))
            bt = self.txt("+  متابعة", "x", int(52 * pulse), self.dark + (255,))
            btn.alpha_composite(bt, ((bw - bt.width) // 2, (bh - bt.height) // 2))
            card.alpha_composite(btn, ((card.width - bw) // 2, 585 - (bh - 104) // 2))
            if s < 0.999:
                s = max(0.05, s)
                card = card.resize((max(2, int(card.width * s)), max(2, int(card.height * s))), Image.LANCZOS)
            float_y = 8 * math.sin(dt * 2.2)
            comp(img, fade(card, clamp(dt / 0.2)), W / 2 - card.width / 2, 1010 - card.height / 2 + float_y)
        return img
