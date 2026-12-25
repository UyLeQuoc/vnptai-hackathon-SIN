"""Illustrations for the slides, drawn in code for this project. Every scene is a plain SVG: shapes, gradients, no filters, no text.

    python proposal/art/art.py <out dir>      writes <name>.svg and <name>.png (2x) for every scene
Used by proposal/build/make_deck.py, which puts both in the .pptx (the PNG is the fallback for the SVG).
"""
import math, pathlib, random, sys

NAVY, DEEP, TEAL, SKY, PALE, WHITE = "#0B2236", "#061726", "#0F4F6E", "#6FA9C4", "#DCE8EF", "#FFFFFF"
AMBER, GOLD, RED, ROSE, GREEN, WOOD = "#E6A517", "#FFC94A", "#C8402B", "#F6D9D2", "#1E8A5A", "#9A6435"


def shade(c, k):
    """k > 0 is lighter, k < 0 is darker."""
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (255 - x) * k if k > 0 else x * (1 + k)):02X}" for x in v)


class Art:
    def __init__(self, w=1280, h=720):
        self.w, self.h, self.defs, self.e, self.g = w, h, [], [], {}

    # --- paint
    def grad(self, c, way="h", a=.22, b=-.22):
        k = (c, way, a, b)
        if k not in self.g:
            i = self.g[k] = f"g{len(self.g)}"
            x2, y2 = (1, 0) if way == "h" else (0, 1) if way == "v" else (1, 1)
            self.defs.append(f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{shade(c, a)}"/><stop offset=".45" stop-color="{c}"/><stop offset="1" stop-color="{shade(c, b)}"/></linearGradient>')
        return f"url(#{self.g[k]})"

    def fade(self, c, o1, o2, x1=0, y1=0, x2=0, y2=1):
        i = f"f{len(self.defs)}"; self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{c}" stop-opacity="{o1}"/><stop offset="1" stop-color="{c}" stop-opacity="{o2}"/></linearGradient>'); return f"url(#{i})"

    def glow(self, inner, outer, cx, cy, r, o=1):
        i = f"r{len(self.defs)}"; self.defs.append(f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{inner}" stop-opacity="1"/><stop offset="1" stop-color="{outer}" stop-opacity="{o}"/></radialGradient>'); return f"url(#{i})"

    # --- marks
    def add(self, s): self.e.append(s); return self
    def rect(self, x, y, w, h, f, r=0, **k): return self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{f}"{at(k)}/>')
    def circ(self, x, y, r, f, **k): return self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{f}"{at(k)}/>')
    def oval(self, x, y, rx, ry, f, **k): return self.add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{f}"{at(k)}/>')
    def path(self, d, f="none", **k): return self.add(f'<path d="{d}" fill="{f}"{at(k)}/>')
    def line(self, d, c, w, **k): return self.path(d, stroke=c, stroke_width=w, stroke_linecap="round", stroke_linejoin="round", **k)
    def open(self, **k): return self.add(f"<g{at(k)}>")
    def shut(self): return self.add("</g>")
    def sky(self, a, b, cx=640, cy=300, r=860): return self.rect(0, 0, self.w, self.h, self.glow(a, b, cx, cy, r))

    # --- the cast: a turned wooden figure, as in the film
    def person(self, x, y, s, c, hair=None, bun=False, glasses=False, cap=False, headset=False, look=0):
        """x, y = middle of the foot; s = height."""
        w, r = s * .27, s * .185; hy = y - s + r
        self.oval(x + s * .1, y, w * 1.35, s * .045, "#000000", opacity=.16)
        self.path(f"M{x - w:.1f} {y - s * .03:.1f}C{x - w:.1f} {y - s * .36:.1f} {x - w * .62:.1f} {y - s * .56:.1f} {x - w * .3:.1f} {y - s * .63:.1f}L{x + w * .3:.1f} {y - s * .63:.1f}C{x + w * .62:.1f} {y - s * .56:.1f} {x + w:.1f} {y - s * .36:.1f} {x + w:.1f} {y - s * .03:.1f}C{x + w * .6:.1f} {y + s * .02:.1f} {x - w * .6:.1f} {y + s * .02:.1f} {x - w:.1f} {y - s * .03:.1f}Z", self.grad(c))
        if bun: self.circ(x + r * .15, hy - r * 1.12, r * .42, self.grad(hair))
        self.circ(x, hy, r, self.grad(shade(c, .12) if not hair else "#F0C9A4", "d", .25, -.2))
        if hair:
            self.path(f"M{x - r * 1.05:.1f} {hy + r * .12:.1f}C{x - r * 1.12:.1f} {hy - r * 1.42:.1f} {x + r * 1.12:.1f} {hy - r * 1.42:.1f} {x + r * 1.05:.1f} {hy + r * .12:.1f}C{x + r * .75:.1f} {hy - r * .42:.1f} {x + r * .1:.1f} {hy - r * .62:.1f} {x - r * .35:.1f} {hy - r * .58:.1f}C{x - r * .7:.1f} {hy - r * .45:.1f} {x - r * .92:.1f} {hy - r * .2:.1f} {x - r * 1.05:.1f} {hy + r * .12:.1f}Z", self.grad(hair))
            for q in (-1, 1): self.circ(x + (q * .34 + look) * r, hy + r * .16, r * .085, NAVY)
        if glasses:
            for q in (-1, 1): self.circ(x + (q * .36 + look) * r, hy + r * .16, r * .27, "none", stroke=NAVY, stroke_width=round(r * .09, 1))
            self.line(f"M{x + (look - .09) * r:.1f} {hy + r * .16:.1f}h{r * .18:.1f}", NAVY, round(r * .09, 1))
        if cap:
            self.path(f"M{x - r * 1.05:.1f} {hy - r * .38:.1f}C{x - r * 1.2:.1f} {hy - r * 1.35:.1f} {x + r * 1.2:.1f} {hy - r * 1.35:.1f} {x + r * 1.05:.1f} {hy - r * .38:.1f}Z", self.grad("#3E5B45")); self.rect(x - r * 1.18, hy - r * .5, r * 2.36, r * .26, "#22352A", 3); self.circ(x, hy - r * .85, r * .2, GOLD)
        if headset:
            self.line(f"M{x - r * 1.04:.1f} {hy + r * .1:.1f}C{x - r * 1.1:.1f} {hy - r * 1.5:.1f} {x + r * 1.1:.1f} {hy - r * 1.5:.1f} {x + r * 1.04:.1f} {hy + r * .1:.1f}", AMBER, round(r * .16, 1))
            for q in (-1, 1): self.rect(x + q * r * 1.02 - r * .17, hy - r * .22, r * .34, r * .6, AMBER, round(r * .15, 1))
            self.line(f"M{x - r * 1.0:.1f} {hy + r * .3:.1f}C{x - r * .95:.1f} {hy + r * .85:.1f} {x - r * .6:.1f} {hy + r * .8:.1f} {x - r * .3:.1f} {hy + r * .72:.1f}", AMBER, round(r * .11, 1))
        return self

    def bars(self, x, y, h, gap=None, w=None, c=AMBER):
        """The pause: two bars standing on y, centred on x."""
        w = w or h * .16; gap = gap or w * 1.05
        for q in (-1, 1):
            X = x + q * (gap + w) / 2 - w / 2; self.path(f"M{X + w:.1f} {y - h + w * .3:.1f}l{w * .32:.1f} {-w * .2:.1f}V{y - w * .3:.1f}l{-w * .32:.1f} {w * .3:.1f}Z", shade(c, -.32)); self.rect(X, y - h, w, h, self.grad(c, "h", .22, -.06), round(w * .22, 1))
        return self

    def phone(self, x, y, w, h, body=NAVY, screen="#F6F9FB"):
        self.rect(x + w * .05, y + w * .04, w, h, "#000000", w * .13, opacity=.18); self.rect(x, y, w, h, self.grad(body, "h", .25, -.3), round(w * .13, 1)); return self.rect(x + w * .055, y + w * .055, w * .89, h - w * .11, screen, round(w * .085, 1))

    def block(self, x, y, w, h, d, c, r=6):
        """A slab with a lit top: x, y = front top left; d = depth."""
        self.path(f"M{x + r:.1f} {y:.1f}L{x + d:.1f} {y - d * .62:.1f}H{x + w + d - r:.1f}L{x + w:.1f} {y:.1f}Z", shade(c, .3)); self.path(f"M{x + w:.1f} {y + r:.1f}L{x + w + d:.1f} {y - d * .62 + r:.1f}V{y + h - d * .62 - r:.1f}L{x + w:.1f} {y + h - r:.1f}Z", shade(c, -.3)); return self.rect(x, y, w, h, self.grad(c, "v", .06, -.1), r)

    def coil(self, pts, c=RED, amp=9, turns=40, w=4, back=None):
        """A telephone cord along a smooth curve through pts."""
        P = spline(pts, 1600); D = [0]
        for a, b in zip(P, P[1:]): D.append(D[-1] + math.dist(a, b))
        out = []; k = 0; steps = turns * 16
        for i in range(steps + 1):
            t = D[-1] * i / steps
            while k < len(D) - 2 and D[k + 1] < t: k += 1
            u = (t - D[k]) / (D[k + 1] - D[k] or 1); x, y = (P[k][j] + u * (P[k + 1][j] - P[k][j]) for j in (0, 1)); dx, dy = P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]; n = math.hypot(dx, dy) or 1; q = 2 * math.pi * turns * i / steps
            out.append((x + dx / n * amp * .75 * math.sin(q) - dy / n * amp * math.cos(q), y + dy / n * amp * .75 * math.sin(q) + dx / n * amp * math.cos(q)))
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in out); self.line(d, back or shade(c, -.45), w + 2.4, opacity=.85); return self.line(d, c, w)

    def handset(self, x, y, s, turn=-24, c=NAVY):
        self.open(transform=f"translate({x} {y}) rotate({turn}) scale({s / 100})")
        self.path("M-58 6C-58 -34 58 -34 58 6L30 6C26 -8 -26 -8 -30 6Z", self.grad(c, "v", .35, -.2)); self.rect(-64, 0, 40, 30, self.grad(c, "h", .3, -.3), 8); self.rect(24, 0, 40, 30, self.grad(c, "h", .3, -.3), 8); self.rect(-62, 26, 36, 7, RED, 3); self.rect(26, 26, 36, 7, RED, 3); return self.shut()

    def coin(self, x, y, r): self.circ(x + r * .12, y + r * .14, r, shade(AMBER, -.35)); self.circ(x, y, r, self.grad(AMBER, "d", .35, -.12)); return self.circ(x, y, r * .72, "none", stroke=shade(AMBER, -.25), stroke_width=round(r * .09, 1))
    def tick(self, x, y, r, c=GREEN): self.circ(x, y, r, c); return self.line(f"M{x - r * .42:.1f} {y + r * .04:.1f}l{r * .3:.1f} {r * .32:.1f}l{r * .56:.1f} {-r * .66:.1f}", WHITE, round(r * .22, 1))
    def cross(self, x, y, r, c=RED): self.circ(x, y, r, c); return self.line(f"M{x - r * .36:.1f} {y - r * .36:.1f}l{r * .72:.1f} {r * .72:.1f}M{x + r * .36:.1f} {y - r * .36:.1f}l{-r * .72:.1f} {r * .72:.1f}", WHITE, round(r * .22, 1))
    def clock(self, x, y, r, face=WHITE, rim=NAVY, hand=NAVY, wedge=None):
        self.circ(x + r * .07, y + r * .09, r, "#000000", opacity=.16); self.circ(x, y, r, rim); self.circ(x, y, r * .84, face)
        if wedge: self.path(f"M{x} {y}V{y - r * .76:.1f}A{r * .76:.1f} {r * .76:.1f} 0 0 1 {x + r * .76 * math.sin(wedge):.1f} {y - r * .76 * math.cos(wedge):.1f}Z", RED)
        for i in range(12): a = i * math.pi / 6; self.circ(x + r * .68 * math.sin(a), y - r * .68 * math.cos(a), r * (.05 if i % 3 else .075), hand)
        return self.line(f"M{x} {y}V{y - r * .52:.1f}M{x} {y}l{r * .34:.1f} {r * .2:.1f}", hand, round(r * .1, 1))

    def paper(self, x, y, w, h, c="#FFF8E7", lines=4, ink="#B79A62", seal=False):
        f = w * .2; self.path(f"M{x + 5} {y + 6}h{w:.1f}v{h:.1f}h{-w:.1f}Z", "#000000", opacity=.14); self.path(f"M{x} {y}h{w - f:.1f}l{f:.1f} {f:.1f}v{h - f:.1f}h{-w:.1f}Z", c); self.path(f"M{x + w - f:.1f} {y}v{f:.1f}h{f:.1f}Z", shade(c, -.14))
        for i in range(lines): self.line(f"M{x + w * .14:.1f} {y + h * (.3 + .14 * i):.1f}h{w * (.72 if i < lines - 1 else .42):.1f}", ink, max(2, round(h * .03, 1)))
        if seal: self.circ(x + w * .74, y + h * .8, w * .13, "none", stroke=RED, stroke_width=max(2, round(w * .035, 1)))
        return self

    def bubble(self, x, y, w, h, c, tail=-1):
        cx = x + w / 2; self.oval(cx, y + h / 2, w / 2, h / 2, c); return self.path(f"M{cx + tail * w * .3:.1f} {y + h * .78:.1f}L{cx + tail * w * .4:.1f} {y + h * 1.16:.1f}L{cx + tail * w * .04:.1f} {y + h * .97:.1f}Z", c)

    def building(self, x, y, s, c, win=WHITE, o=1):
        """A small bank: pediment, columns, steps. y = ground."""
        self.open(opacity=o); self.path(f"M{x} {y - s * .66:.1f}L{x + s / 2:.1f} {y - s:.1f}L{x + s:.1f} {y - s * .66:.1f}Z", c); self.rect(x + s * .04, y - s * .63, s * .92, s * .09, c)
        for i in range(4): self.rect(x + s * (.1 + .22 * i), y - s * .52, s * .13, s * .38, c)
        self.rect(x, y - s * .12, s, s * .12, c); return self.shut()

    def house(self, x, y, s, wall="#FFF4DC", roof=RED):
        self.rect(x + s * .12, y - s * .56, s * .76, s * .56, self.grad(wall, "h", .3, -.1)); self.path(f"M{x} {y - s * .52:.1f}L{x + s / 2:.1f} {y - s:.1f}L{x + s:.1f} {y - s * .52:.1f}Z", self.grad(roof)); self.rect(x + s * .42, y - s * .32, s * .18, s * .32, NAVY, 2); return self.rect(x + s * .2, y - s * .42, s * .15, s * .15, SKY, 2)

    def svg(self): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}"><defs>{"".join(self.defs)}</defs>{"".join(self.e)}</svg>'


def at(k): return "".join(f' {a.replace("_", "-")}="{v}"' for a, v in k.items() if v is not None)


def spline(P, n):
    P = [P[0], *P, P[-1]]; out = []; m = len(P) - 3
    for i in range(n + 1):
        t = m * i / n; k = min(int(t), m - 1); u = t - k; a, b, c, d = P[k:k + 4]; out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in (0, 1)))
    return out


# =========================================================================== scenes
def acts():
    """Five scenes hanging from one hand. The fourth is in the light."""
    a = Art(); a.sky("#164761", DEEP, 640, 330, 800); X = [64 + i * 234 for i in range(5)]; Y = [232, 250, 236, 214, 246]
    a.path("M806 150L700 720H1040L934 150Z", a.fade(GOLD, .34, .0))
    for x, y in zip(X, Y):
        for d in (26, 190): a.line(f"M{x + d + (640 - x - 108) * .12:.1f} 166L{x + d} {y + 6}", "#E9B9A0", 1.6, opacity=.8)
    a.rect(150, 150, 980, 17, a.grad(WOOD, "v", .3, -.35), 8); a.rect(560, 164, 160, 10, "#000000", 5, opacity=.25)
    for i, (x, y) in enumerate(zip(X, Y)):
        hot = i == 3; c = AMBER if hot else "#174E69"; h = 430 if hot else 400
        a.rect(x + 7, y + 9, 216, h, "#000000", 16, opacity=.28); a.rect(x, y, 216, h, a.grad(c, "d", .1, -.14), 16); a.rect(x + 12, y + 12, 192, 138, shade(c, .16) if hot else "#0E3A51", 10)
        for d in (26, 190): a.circ(x + d, y + 7, 4, "#F3D6C4")
        cx, cy = x + 108, y + 81
        if i == 0:  # a note on a hook
            a.line(f"M{cx + 18} {y + 14}V{cy + 14}C{cx + 18} {cy + 52} {cx - 34} {cy + 52} {cx - 34} {cy + 18}l14 10", "#C9D8E1", 7); a.open(transform=f"rotate(-14 {cx - 30} {cy + 4})"); a.rect(cx - 74, cy - 24, 78, 42, a.grad(GREEN), 5); a.circ(cx - 35, cy - 3, 12, "#BFE3CF"); a.shut()
        if i == 1: a.clock(cx, cy, 56, wedge=1.55)
        if i == 2:  # under a glass
            a.person(cx, cy + 56, 84, SKY); a.path(f"M{cx - 52} {cy + 58}V{cy - 8}C{cx - 52} {cy - 78} {cx + 52} {cy - 78} {cx + 52} {cy - 8}V{cy + 58}Z", WHITE, opacity=.17); a.line(f"M{cx - 52} {cy + 58}V{cy - 8}C{cx - 52} {cy - 78} {cx + 52} {cy - 78} {cx + 52} {cy - 8}V{cy + 58}Z", "#D9EAF2", 3); a.line(f"M{cx - 36} {cy - 4}C{cx - 34} {cy - 30} {cx - 22} {cy - 42} {cx - 10} {cy - 46}", WHITE, 5, opacity=.8)
        if i == 3:  # the mask
            a.path(f"M{cx - 56} {cy - 44}C{cx - 20} {cy - 58} {cx + 20} {cy - 58} {cx + 56} {cy - 44}C{cx + 62} {cy + 16} {cx + 34} {cy + 56} {cx} {cy + 62}C{cx - 34} {cy + 56} {cx - 62} {cy + 16} {cx - 56} {cy - 44}Z", a.grad("#FFF9EC", "h", .5, -.14))
            for q in (-1, 1): a.path(f"M{cx + q * 40} {cy - 14}C{cx + q * 34} {cy - 30} {cx + q * 16} {cy - 28} {cx + q * 12} {cy - 12}C{cx + q * 20} {cy - 6} {cx + q * 32} {cy - 6} {cx + q * 40} {cy - 14}Z", NAVY)
            a.path(f"M{cx - 30} {cy + 16}C{cx - 14} {cy + 28} {cx + 14} {cy + 28} {cx + 30} {cy + 16}C{cx + 22} {cy + 46} {cx - 22} {cy + 46} {cx - 30} {cy + 16}Z", RED)
        if i == 4:  # one sum, three ways
            for q in (-1, 0, 1): a.line(f"M{cx - 44} {cy}C{cx} {cy} {cx} {cy + q * 42} {cx + 42} {cy + q * 42}", "#7FB3CB", 5); a.circ(cx + 56, cy + q * 42, 13, a.grad(RED))
            a.coin(cx - 56, cy, 28)
    return a


def users():
    a = Art(); W = [("#0F4F6E", 0), ("#0A1E30", 320), ("#F0B02A", 640), ("#C9DCE6", 960)]
    for c, x in W: a.rect(x, 0, 321, 720, a.grad(c, "v", .06, -.12))
    a.open(transform="translate(0 -38)")
    # 1. Mrs Lan: every answer on a string
    for x, y in ((92, 610), (160, 420), (228, 600)): a.line(f"M{x + (160 - x) * .15:.0f} 388L{x} {y}", "#F0C9B4", 2.2)
    a.rect(84, 380, 152, 12, a.grad(WOOD, "v", .3, -.3), 6)
    a.person(160, 716, 296, "#C65B46", hair="#D9DEE2", bun=True, glasses=True); a.phone(222, 596, 58, 104); a.rect(230, 616, 42, 28, ROSE, 4); a.rect(230, 650, 42, 8, "#CFDCE4", 3); a.rect(230, 664, 28, 8, "#CFDCE4", 3)
    # 2. alone in a hotel room, lit by a call
    a.rect(356, 436, 92, 118, "#16374F", 6); a.rect(362, 442, 38, 106, "#1F4C69"); a.rect(404, 442, 38, 106, "#1F4C69"); a.circ(424, 462, 9, "#F3E3B4"); a.oval(480, 720, 170, 40, "#12334A"); a.person(476, 716, 272, "#2F7F9F", hair="#1A1A22", look=.18)
    a.path("M540 606L622 588V682L540 672Z", a.fade("#8FD0EA", .55, .0, 1, 0, 0, 0)); a.rect(566, 586, 58, 92, a.grad("#20303E"), 7); a.rect(571, 592, 48, 80, "#8FD0EA", 4); a.person(595, 670, 52, "#3E5B45", cap=True)
    # 3. Mr Hòa and the house
    a.house(792, 712, 150); a.person(740, 716, 280, "#0F4F6E", hair="#8C949B"); a.tick(904, 560, 24)
    # 4. the specialist
    a.person(1086, 716, 290, NAVY, hair="#2A1D18", headset=True); a.rect(1136, 566, 136, 96, NAVY, 8); a.rect(1143, 573, 122, 82, "#F6F9FB", 4); a.rect(1194, 662, 20, 34, NAVY); a.rect(1170, 692, 70, 8, NAVY, 4)
    for i, c in enumerate((AMBER, AMBER, SKY)): a.rect(1151, 582 + i * 23, 62, 16, c, 3); a.rect(1219, 582 + i * 23, 38, 16, "#DCE8EF", 3)
    a.rect(960, 700, 320, 20, "#8FB0C2"); a.shut(); a.rect(0, 0, 1280, 124, WHITE); a.rect(0, 680, 1280, 40, WHITE)
    return a


def gates():
    """Three gates let her through. The cord came through all of them too."""
    a = Art(); a.sky("#F7FAFB", "#D3E0E8", 640, 260, 820); G = 440; a.rect(0, G, 1280, 280, "#FFFFFF"); a.rect(0, G - 2, 1280, 4, "#B9CBD6")
    def gate(x, c=TEAL):
        a.path(f"M{x - 92} {G}V{G - 160}C{x - 92} {G - 262} {x + 92} {G - 262} {x + 92} {G - 160}V{G}H{x + 60}V{G - 156}C{x + 60} {G - 218} {x - 60} {G - 218} {x - 60} {G - 156}V{G}Z", a.grad(c)); a.path(f"M{x - 60} {G}V{G - 156}C{x - 60} {G - 218} {x + 60} {G - 218} {x + 60} {G - 156}V{G}Z", "#EAF2F6")
    X = [212, 500, 788]
    for x in X: gate(x)
    a.coil([(30, 372), (90, 424), (212, 414), (356, 426), (500, 412), (644, 426), (788, 412), (900, 420), (962, 366)], amp=8, turns=96, w=4); a.handset(62, 330, 104, -32)
    # signs on the arches
    x, y = X[0], G - 252; a.circ(x, y, 42, WHITE); a.circ(x, y, 42, "none", stroke=TEAL, stroke_width=5)
    for i, r in enumerate((7, 14, 21, 28)): a.line(f"M{x - r} {y + 10 + i}V{y - 1}A{r} {r} 0 0 1 {x + r} {y - 1}V{y + 10 - i * 2}", TEAL, 3.6)
    x = X[1]; a.circ(x, y, 42, WHITE); a.circ(x, y, 42, "none", stroke=TEAL, stroke_width=5); a.rect(x - 27, y - 17, 46, 32, TEAL, 5); a.rect(x - 27, y - 9, 46, 7, WHITE); a.circ(x + 14, y + 11, 11, WHITE); a.circ(x + 14, y + 11, 11, "none", stroke=AMBER, stroke_width=4); a.line(f"M{x + 22} {y + 19}l8 8", AMBER, 5)
    a.clock(X[2], y, 42, rim=TEAL)
    for x in X: a.tick(x + 66, G - 214, 17)
    a.person(966, G + 6, 150, "#C65B46", hair="#D9DEE2", bun=True, glasses=True, look=.2); a.block(1012, G - 38, 46, 38, 12, AMBER, 4)
    a.oval(1160, G + 2, 110, 12, "#000000", opacity=.13); a.bars(1152, G + 4, 316, gap=52, w=54)
    return a


def desk():
    """A screen to hold the evidence page (the screenshot goes at 470,128, 746 x 500)."""
    a = Art(); a.sky("#F4F8FA", "#C6D7E1", 820, 330, 800); a.rect(0, 660, 1280, 60, a.grad("#8FB0C2", "v", .2, -.1)); a.rect(790, 640, 110, 26, NAVY); a.rect(716, 656, 258, 12, a.grad(NAVY), 6)
    a.rect(466, 126, 766, 526, "#000000", 18, opacity=.16); a.rect(456, 114, 774, 528, a.grad(NAVY, "h", .16, -.3), 18)
    return a


def desk_front():
    a = Art(300, 330); a.person(150, 322, 300, TEAL, hair="#2A1D18", headset=True, look=-.25); return a


def detours():
    """One gate, three ways round it, and two bars on each."""
    a = Art(); a.sky("#F4F8FA", "#CFDDE6", 420, 360, 760); road = "#AFC4D0"; a.open(transform="translate(-14 -44) scale(.93)")
    a.line("M132 420H716", road, 30); a.line("M132 420H716", WHITE, 3, stroke_dasharray="2 16")
    for q in (-15, -5, 5, 15): a.line(f"M132 420C220 {250 + q} 270 {228 + q} 420 {228 + q}S620 {250 + q} 716 420", road, 5.5)
    a.line("M132 420C190 420 250 420 292 442S360 516 428 516 520 500 556 456 640 420 716 420", road, 16, stroke_dasharray="2 24"); a.line("M132 420C160 560 210 640 420 640S690 560 716 420", road, 26); a.line("M132 420C160 560 210 640 420 640S690 560 716 420", WHITE, 3, stroke_dasharray="2 16")
    # the gate itself
    a.rect(384, 362, 14, 78, NAVY, 4); a.rect(452, 362, 14, 78, NAVY, 4); a.rect(374, 372, 102, 22, WHITE, 5)
    for i in range(4): a.path(f"M{380 + i * 26} 394l10 -22h12l-10 22Z", RED)
    a.clock(425, 336, 34, rim=NAVY)
    # way 1: small coins; way 2: a switch turned off; way 3: a counter
    for x, y in ((214, 268), (250, 236), (286, 252), (318, 218), (350, 240)): a.coin(x, y, 11)
    a.rect(300, 494, 78, 38, "#93A7B4", 19); a.circ(320, 513, 15, WHITE)
    a.building(238, 640, 86, TEAL); a.person(352, 648, 62, "#C65B46")
    for x, y in ((520, 262), (508, 548), (560, 664)): a.oval(x, y, 46, 9, "#000000", opacity=.14); a.bars(x, y, 74, gap=13, w=15)
    # start and end
    a.phone(92, 366, 62, 112); a.rect(100, 388, 46, 30, "#FFE5A0", 4); a.rect(100, 424, 46, 8, PALE, 3); a.rect(100, 438, 32, 8, PALE, 3); a.oval(722, 424, 62, 28, RED); a.oval(722, 424, 50, 20, "#0A1522"); a.person(724, 400, 92, "#3E5B45", cap=True)
    a.shut(); a.rect(840, 0, 440, 720, a.grad(NAVY, "v", .07, -.35))
    for i, n in enumerate((1, 1, 2, 3)):  # the pile of evidence only grows
        x = 884 + i * 90; a.oval(x + 38, 600, 46, 7, "#000000", opacity=.3)
        for k in range(n): a.block(x, 562 - k * 56, 62, 34, 16, AMBER if k == n - 1 and i != 1 else shade(AMBER, -.18), 5); a.rect(x + 9, 572 - k * 56, 34, 5, NAVY, 2, opacity=.55); a.rect(x + 9, 582 - k * 56, 22, 5, NAVY, 2, opacity=.35)
    return a


def machine():
    """Ten signals from speech and paper, eight from facts, one set of rules, three ways out."""
    a = Art(); a.sky("#F6F9FB", "#D8E4EB", 700, 340, 820); S = [(190, 196), (190, 262), (190, 328), (190, 394)]
    for i, (_, y) in enumerate(S): a.line(f"M356 {y}C450 {y} 470 {300 + i * 14} 640 {300 + i * 14}", "#EBCB85", 5)
    a.line("M356 518C460 518 480 372 640 372", "#A9C6D5", 14); c = [(382, 196), (424, 208), (382, 262), (430, 270), (478, 288), (382, 328), (430, 328), (480, 329), (400, 390), (452, 366)]
    for x, y in c: a.circ(x + 2, y + 3, 14, "#000000", opacity=.14); a.circ(x, y, 14, a.grad(AMBER, "d", .4, -.1))
    for x, y in ((374, 518), (404, 512), (431, 497), (454, 476), (476, 453), (498, 430), (521, 409), (548, 391)): a.rect(x - 11, y - 9, 25, 25, "#000000", 6, opacity=.14); a.rect(x - 13, y - 12, 25, 25, a.grad(TEAL, "d", .3, -.1), 6)
    # the rules: a balance in a solid block
    a.block(620, 214, 210, 270, 30, NAVY, 14); x = 725
    a.rect(x - 5, 262, 10, 116, AMBER, 4); a.rect(x - 34, 374, 68, 11, AMBER, 5); a.rect(x - 66, 268, 132, 9, "#E8F1F6", 4); a.circ(x, 262, 10, AMBER)
    for q in (-1, 1): a.line(f"M{x + q * 60} 274l-20 44M{x + q * 60} 274l20 44", "#8FB0C2", 2); a.path(f"M{x + q * 60 - 25} 318h50c-4 20 -46 20 -50 0Z", SKY)
    # three ways out, each a step higher
    for i, (y, c, r) in enumerate(((444, SKY, 0), (314, AMBER, 0), (184, RED, 0))): a.line(f"M864 {332}C900 {332} 892 {y + 10} 934 {y + 10}", c, 6); a.path(f"M932 {y - 3}l18 13l-18 13Z", c)
    return a


def dots(rows=((0, None), (5, None), (21, None))):
    """29 people a row; the ones who were noticed are in colour."""
    a = Art(560, 168)
    for r, (n, _) in enumerate(rows):
        for i in range(29):
            x, y, on = 10 + i * 19.1, 40 + r * 56, i < n; c = (AMBER if r == 2 else TEAL) if on else "#B4C4CE"; a.circ(x, y - 23, 6.4, c); a.path(f"M{x - 8.2:.1f} {y}C{x - 8.2:.1f} {y - 14} {x - 4:.1f} {y - 17} {x:.1f} {y - 17}S{x + 8.2:.1f} {y - 14} {x + 8.2:.1f} {y}Z", c)
    return a


def rules():
    """Four promises: never "safe", evidence stays, buttons when AI fails, hidden orders bounce off."""
    a = Art(); a.sky("#15607F", "#0A3148", 640, 250, 840)
    for i in range(4): a.rect(64 + i * 293, 160, 273, 250, "#FFFFFF", 18, opacity=.09)
    x = 200  # 1: a shield with "OK", struck out
    a.path(f"M{x} 186l70 24v52c0 52 -34 86 -70 104c-36 -18 -70 -52 -70 -104v-52Z", a.grad("#DCE8EF")); a.line(f"M{x - 30} 274l22 24l42 -52", TEAL, 14); a.line(f"M{x - 76} 366L{x + 76} 196", RED, 16)
    x = 493  # 2: papers held by one pin
    for d, c in ((-13, "#E9D7AE"), (7, "#F4E6C6")): a.open(transform=f"rotate({d} {x} 220)"); a.paper(x - 58, 204, 116, 158, c, 0); a.shut()
    a.paper(x - 58, 204, 116, 158, "#FFF8E7", 4); a.line(f"M{x} 214v26", "#8C2A1B", 5); a.circ(x, 206, 17, a.grad(RED, "d", .35, -.2))
    x = 786  # 3: the voice stops, two big buttons take over
    for i, h in enumerate((16, 36, 58, 30, 50, 22)): a.rect(x - 92 + i * 15, 238 - h / 2, 8, h, "#8FC0D6", 4, opacity=1 - i * .13)
    a.line(f"M{x + 6} 238h84", "#8FC0D6", 5, stroke_dasharray="1 12"); a.rect(x - 90, 292, 84, 66, shade(AMBER, -.35), 16); a.rect(x - 90, 284, 84, 66, a.grad(AMBER, "v", .2, -.05), 16); a.rect(x + 8, 292, 84, 66, "#8FA9B7", 16); a.rect(x + 8, 284, 84, 66, a.grad("#F2F7FA", "v", .2, -.08), 16); a.line(f"M{x - 62} 318l10 11l22 -24", NAVY, 7); a.line(f"M{x + 38} 306l24 24M{x + 62} 306l-24 24", NAVY, 7)
    x = 1079  # 4: an order hidden in a paper meets a wall
    a.paper(x - 104, 214, 92, 128, "#FFF8E7", 2); a.rect(x - 92, 292, 68, 14, RED, 4); a.line(f"M{x - 12} 299h36", RED, 6, stroke_dasharray="1 11"); a.line(f"M{x + 26} 299c-10 -28 -20 -36 -38 -46", RED, 5); a.path(f"M{x - 22} 246l22 2l-10 16Z", RED)
    for r in range(6):
        for k in range(2): a.rect(x + 38 + k * 34 - (16 if r % 2 else 0), 200 + r * 27, 31, 24, a.grad(NAVY, "v", .18, -.1), 3)
    return a


def net():
    """What the net holds, and the one that slips through."""
    a = Art(560, 420); random.seed(4); w, y0 = 470, 190
    a.line(f"M44 {y0 - 76}C44 {y0 + 210} {44 + w} {y0 + 210} {44 + w} {y0 - 76}", TEAL, 6)
    rope = [(44 + w * (3 * u * u - 2 * u ** 3), y0 - 76 + 858 * u * (1 - u)) for u in (k / 400 for k in range(401))]
    for i in range(1, 12): x = 44 + w * i / 12; a.line(f"M{x:.1f} {y0 - 76}V{min(rope, key=lambda p: abs(p[0] - x))[1]:.1f}", "#8FB0C2", 2.2)
    for k in range(1, 6): yy = y0 - 76 + k * 38; X = [p[0] for p in rope if p[1] >= yy]; a.line(f"M{X[0]:.1f} {yy}H{X[-1]:.1f}", "#8FB0C2", 2.2)
    a.line(f"M30 {y0 - 76}H{58 + w}", NAVY, 10)
    for x, y, r, c in ((150, 176, 27, RED), (206, 214, 30, RED), (270, 252, 31, RED), (338, 232, 28, RED), (394, 190, 27, RED), (244, 188, 26, RED), (308, 176, 27, RED), (180, 126, 22, RED), (356, 134, 24, RED)): a.circ(x + 2, y + 3, r, "#000000", opacity=.13); a.circ(x, y, r, a.grad(c, "d", .32, -.2))
    a.line("M430 302v26", RED, 4, stroke_dasharray="1 9"); a.circ(430, 372, 21, a.grad(RED, "d", .32, -.2)); a.circ(430, 372, 32, "none", stroke=AMBER, stroke_width=5)
    return a


def balance():
    """Three cases weigh a little more than a year's fee (1.35 against 1.32)."""
    a = Art(); a.rect(0, 0, 560, 720, a.grad(NAVY, "v", .08, -.35)); x = 280; a.oval(x, 624, 170, 14, "#000000", opacity=.35); a.path(f"M{x - 13} 300L{x + 13} 300L{x + 22} 604H{x - 22}Z", a.grad(AMBER)); a.rect(x - 96, 600, 192, 22, a.grad(AMBER), 10)
    a.open(transform=f"rotate(2.2 {x} 306)"); a.rect(x - 192, 298, 384, 15, a.grad("#E8F1F6", "v", .3, -.2), 7); a.shut(); a.circ(x, 304, 17, a.grad(GOLD))
    for q, y in ((-1, 298), (1, 314)):
        cx = x + q * 180; a.line(f"M{cx} {y}L{cx - 70} {y + 150}M{cx} {y}L{cx + 70} {y + 150}", "#8FB0C2", 2.4)
        a.path(f"M{cx - 84} {y + 148}H{cx + 84}C{cx + 74} {y + 186} {cx - 74} {y + 186} {cx - 84} {y + 148}Z", a.grad(TEAL))
    a.block(46, 372, 98, 72, 16, SKY, 6)
    for i, (dx, dy) in enumerate(((-54, 0), (2, 0), (-26, -48))): a.block(460 + dx, 420 + dy, 46, 40, 14, AMBER, 5)
    return a


def banks():
    """35 banks: four in the plan, twelve more within reach, nineteen after that."""
    a = Art(640, 170)
    for i in range(35): r, c = divmod(i, 12); a.building(4 + c * 53, 46 + r * 58, 42, AMBER if i < 4 else TEAL if i < 16 else "#B9CBD6")
    return a


def steps():
    """What stands, what is being wired, what is only drawn."""
    a = Art(); a.sky("#F6F9FB", "#CFDEE7", 640, 260, 820)
    a.rect(0, 672, 1280, 48, WHITE)
    a.block(64, 316, 352, 356, 34, TEAL, 4)
    a.rect(456, 256, 352, 416, "#FBEFD2"); a.path("M456 256l34 -21h352l-34 21Z", "#FFF8E8"); a.path("M808 256l34 -21v416l-34 21Z", "#EBD6A2"); a.line("M456 256H808V671M456 256V671M456 256l34 -21h352l-34 21M842 235V650L808 671", AMBER, 3, stroke_dasharray="9 8")
    a.line("M848 196H1200V671M848 196V671M848 196l34 -21h352l-34 21M1234 175V650L1200 671", "#7F9BAA", 2.4, stroke_dasharray="3 7")
    # on step one: it runs. on step two: the plugs. on step three: a bank and a mast
    a.person(150, 312, 96, AMBER); a.phone(214, 214, 56, 96); a.rect(222, 236, 40, 22, "#FFE5A0", 4); a.rect(222, 264, 40, 8, PALE, 3); a.rect(222, 278, 28, 8, PALE, 3); a.tick(336, 270, 30)
    for i, c in enumerate((TEAL, SKY, RED)): x = 514 + i * 96; a.rect(x, 196, 44, 44, a.grad(c), 9); a.rect(x + 9, 180, 7, 18, NAVY, 2); a.rect(x + 28, 180, 7, 18, NAVY, 2); a.line(f"M{x + 22} 240v8", NAVY, 5)
    return a


def mast():
    a = Art(330, 220); a.open(transform="translate(0 32)"); a.building(8, 180, 104, TEAL); x = 236; a.line(f"M{x} 40L{x - 34} 180M{x} 40L{x + 34} 180M{x - 12} 92H{x + 12}M{x - 22} 136H{x + 22}M{x - 12} 92L{x + 22} 136M{x + 12} 92L{x - 22} 136M{x - 22} 136L{x + 34} 180M{x + 22} 136L{x - 34} 180", NAVY, 4); a.circ(x, 38, 9, RED)
    for r in (26, 44, 62): a.line(f"M{x + r * .72:.1f} {38 - r * .69:.1f}A{r} {r} 0 0 1 {x + r * .72:.1f} {38 + r * .69:.1f}", AMBER, 5); a.line(f"M{x - r * .72:.1f} {38 - r * .69:.1f}A{r} {r} 0 0 0 {x - r * .72:.1f} {38 + r * .69:.1f}", AMBER, 5)
    return a.shut()


def pause():
    """The poster page: two bars the size of the slide."""
    a = Art(); a.rect(0, 0, 1280, 720, a.grad("#F2B632", "d", .1, -.06)); a.rect(780, -30, 150, 780, "#D9940C", 26, opacity=.6); a.rect(1010, -30, 150, 780, "#D9940C", 26, opacity=.6); return a


SCENES = dict(acts=acts, users=users, gates=gates, desk=desk, desk_front=desk_front, detours=detours, machine=machine, dots=dots, rules=rules, net=net, balance=balance, banks=banks, steps=steps, mast=mast, pause=pause)


def main(out):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "icons")); from make_icons import shoot
    import concurrent.futures as cf
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    def one(n):
        a = SCENES[n](); s = a.svg(); (out / f"{n}.svg").write_text(s, encoding="utf8"); h = out / f"{n}.html"; h.write_text(f'<!doctype html><meta charset="utf8"><style>body{{margin:0}}svg{{display:block;width:{a.w * 2}px;height:{a.h * 2}px}}</style>{s}', encoding="utf8"); shoot(h, out / f"{n}.png", a.w * 2, a.h * 2, transparent=True); h.unlink()
    with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, SCENES))


if __name__ == "__main__":
    main(sys.argv[1])
