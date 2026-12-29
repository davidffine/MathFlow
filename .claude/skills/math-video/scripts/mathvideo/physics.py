"""Energy diagrams with a body that really obeys the potential: positions come from integrating m x'' = -U'(x)."""
import math
import numpy as np
from manim import (Mobject, VGroup, VMobject, Line, DashedLine, Arrow, DoubleArrow, Dot, Circle, Ellipse, RoundedRectangle, Polygon,
                   ValueTracker, FadeIn, FadeOut, Create, Transform, GrowFromCenter, linear, smooth,
                   UP, DOWN, LEFT, RIGHT, UR, UL, DR, DL, ORIGIN)
from . import theme as T
from .plot import Plot, fn, mapping, sign_of
from .tex import Eq


def _dashes(a, b, color, n=16):
    """A dashed line with a fixed number of dashes, so that it can be redrawn on every frame."""
    a, b = np.array(a, float), np.array(b, float)
    return VGroup(*[Line(a + (b - a) * (i + 0.05) / n, a + (b - a) * (i + 0.6) / n + UP * 1e-4, color=color, stroke_width=2.5) for i in range(n)])


def _vec(p, L, color, width):
    """A horizontal arrow of signed length L, invisible when it is too short to read."""
    on = abs(L) > 0.12
    m = Arrow(p, p + RIGHT * (L if on else 0.5), buff=0, color=color, stroke_width=width, tip_length=0.2, max_tip_length_to_length_ratio=0.45)
    return m if on else m.set_opacity(0)


def low_axis(y):
    """True when the x axis runs along the bottom of the plot, so that its labels need room under it."""
    base = 0.0 if y[0] <= 0 <= y[1] else y[0]
    return base - y[0] < 0.15 * (y[1] - y[0])


def _lab(tex, size, color):
    """A formula with a dark rim, so that it stays readable where it crosses a curve."""
    t = Eq(tex, size=size, color=color)
    for g in t.family_members_with_points():
        g.set_stroke(T.BG, width=9, background=True)
    return t


class Energy(Plot):
    """U(x) with an energy level, a body on the curve, energy bars, force arrows, and (optionally) the real object above it."""

    def __init__(self, scene, U, x, y, zone="graph", names=("x", "U"), xt=(), yt=(), strip=None, m=1.0, zero=0.0,
                 left=True, color=T.POT, domain=None, xup=False, again=False):
        """again=True: a diagram the viewer has already seen. It comes back as a whole, curve included, instead of being drawn anew."""
        self.whole = scene.zones[zone] if isinstance(zone, str) else zone
        self.strip_kind, self.xup, self.left_, self.m, self.zero = strip, xup, left, m, zero
        self.tks = VGroup(*[self._tick_mark(v, tex, True) for v, tex in xt], *[self._tick_mark(v, tex, False) for v, tex in yt])
        z = self._zone(y, strip)
        self.strip_y = z.y1 + self._lift_strip()
        super().__init__(scene, x=x, y=y, zone=z, ticks=0, names=names, cross=self._cross(x, y), show=False)
        self.f, self.domain, self.color_ = fn(U), domain or x, color
        self.E, self.line, self.live, self.names_, self.twin, self.curve_ = None, None, None, None, None, None
        self.qx, self.qe, self.qv = ValueTracker(0), ValueTracker(0), ValueTracker(0)
        self._place_axes()
        if again:
            self.known(self.f)
            self.curve_ = self._curve(self.f, *self.domain, color)
            self.base_.append(self.curve_)
            scene.play(FadeIn(self.axes), FadeIn(self.tks), FadeIn(self.curve_), run_time=0.7)
            self.add(self.curve_)
        else:
            scene.play(*[Create(a) for a in self.axes[:2]], FadeIn(self.axes[2:]), FadeIn(self.tks), run_time=1.0)
        self.add(self.tks)
        self.base_.append(self.tks)

    # ---- axes ----------------------------------------------------------------------------------
    def _tick_mark(self, v, tex, on_x):
        g = VGroup(Line(ORIGIN, UP * 0.14 if on_x else RIGHT * 0.14, color=T.DIM, stroke_width=2.5), (_lab if on_x else Eq)(tex, size=32, color=T.DIM))
        g.v, g.on_x, g.tex = v, on_x, tex
        return g

    def _zone(self, y, strip, ticks=None):
        """The part of the zone that the axes may use: room is left for tick labels and for the drawing above."""
        z, ticks = self.whole, self.tks if ticks is None else ticks
        xs, ys = [t[1] for t in ticks if t.on_x], [t[1] for t in ticks if not t.on_x]
        room = max([t.height for t in xs], default=0) if low_axis(y) and not self.xup else 0
        margin = max(0.0, max([t.width for t in ys], default=0) - 0.1)
        return T.Zone(z.x0 + margin, z.x1, z.y0 + max(0.3 if xs else 0, room + 0.02), z.y1 - (0.85 + self._lift_strip(strip) if strip else 0))

    def _lift_strip(self, strip=None):
        """How high above the axes the drawing sits. A planet is round and stands over the name of the axis."""
        return 0.8 if (strip or self.strip_kind) == "planet" else 0.5

    def _cross(self, x, y):
        return x[0] if self.left_ else 0.0, 0.0 if y[0] <= 0 <= y[1] else y[0]

    def _place_axes(self):
        """Puts axes, names and ticks where the present scale says."""
        kw = dict(color=T.DIM, stroke_width=3, buff=0, tip_length=0.17, max_tip_length_to_length_ratio=0.1)
        right, top = self.at(self.x[1], self.ax_y), self.at(self.ax_x, self.y[1])
        self.axes[0].become(Arrow(self.at(self.x[0], self.ax_y), right + RIGHT * 0.22, **kw))
        self.axes[1].become(Arrow(self.at(self.ax_x, self.y[0]), top + UP * 0.22, **kw))
        self.axes[2].next_to(right, UR, buff=0.12)
        self.axes[3].next_to(top, UR, buff=0.12)
        far = self.axes[2].get_right()[0] - (self.whole.x1 + 0.2)
        if far > 0:
            self.axes[2].shift(LEFT * far + UP * 0.08)
        for t in self.tks:
            p = self.at(t.v, self.ax_y) if t.on_x else self.at(self.ax_x, t.v)
            t[0].move_to(p)
            t[1].next_to(p, (UP if self.xup else DOWN) if t.on_x else LEFT, buff=0.14 if t.on_x else 0.12)

    def tick(self, x=(), y=()):
        """Adds labelled ticks to axes that are already on stage: [(value, latex), ...]"""
        new = VGroup(*[self._tick_mark(v, tex, True) for v, tex in x], *[self._tick_mark(v, tex, False) for v, tex in y])
        self.tks.add(*new)
        self._place_axes()
        self.scene.play(FadeIn(new), run_time=0.5)
        return new

    def _solid(self, g):
        """A curve with a fixed number of pieces, so that it can be redrawn on every frame."""
        while len(g) < 4:
            g.add(Line(self.o, self.o + RIGHT * 0.01, stroke_width=0, stroke_opacity=0))
        return g

    def _morph_curve(self, step, run_time, label, extra=()):
        """Calls step(k) for k from 0 to 1 and redraws the curve, the body and whatever hangs on them."""
        k, c = ValueTracker(0), self.curve_
        self.scene.remove(c)
        self._solid(c)
        self.scene.add(c)
        driver = Mobject().add_updater(lambda _: step(k.get_value()))
        self.scene.add(driver)
        self._go(lambda: [k.animate.set_value(1)], run_time, label,
                 also=[*extra, (c, lambda m: m.become(self._solid(self._curve(self.f, *self.domain, self.color_))))])
        driver.clear_updaters()
        self.scene.remove(driver, k)

    def reshape(self, U, domain=None, run_time=2.0):
        """The curve bends into another U(x), on the same axes. A body on it rides along."""
        f0, f1, d0, d1 = self.f, fn(U), self.domain, domain or self.domain

        def step(k):
            self.f = lambda x: (1 - k) * f0(x) + k * f1(x)
            self.domain = tuple(a + (b - a) * k for a, b in zip(d0, d1))
        self._morph_curve(step, run_time, "curve changes")
        self.f, self.domain, self.drawn = f1, d1, [sign_of(f1)]
        self._scale_force()

    def view(self, x=None, y=None, domain=None, xt=None, yt=None, run_time=2.2):
        """Zooms the same graph to other axis ranges. xt / yt: the ticks to have at the end (default: the present ones)."""
        x, y, domain = x or self.x, y or self.y, domain or self.domain
        want = [(v, tex, True) for v, tex in xt] if xt is not None else [(t.v, t.tex, True) for t in self.tks if t.on_x]
        want += [(v, tex, False) for v, tex in yt] if yt is not None else [(t.v, t.tex, False) for t in self.tks if not t.on_x]
        have = {(t.v, t.tex, t.on_x): t for t in self.tks}
        old = [t for q, t in have.items() if q not in want]
        new = [self._tick_mark(*q) for q in want if q not in have]
        base = {id(m) for m in self.base() if m is not None}
        marks = [m for m in self.submobjects if id(m) not in base]
        if old or marks:
            self.scene.play(*[FadeOut(m) for m in old + marks], run_time=0.3)
            self.remove(*marks)
            self.tks.remove(*old)
        self.tks.add(*new)
        self._place_axes()
        z = self._zone(y, self.strip_kind)
        ux, uy, o = mapping(z, x, y)
        low, high = self.at(self.x[0], self.y[0]), self.at(self.x[1], self.y[1])
        low1, high1 = o + [ux * x[0], uy * y[0], 0], o + [ux * x[1], uy * y[1], 0]
        now = (low, high, np.array([*self.x, *self.y, *self.domain, self.ax_x, self.ax_y, self.strip_y]))
        end = (low1, high1, np.array([*x, *y, *domain, *self._cross(x, y), z.y1 + self._lift_strip()]))

        def step(k):
            a, b, q = [u + (w - u) * k for u, w in zip(now, end)]
            self.x, self.y, self.domain, self.ax_x, self.ax_y, self.strip_y = tuple(q[:2]), tuple(q[2:4]), tuple(q[4:6]), q[6], q[7], q[8]
            self.ux, self.uy = (b[0] - a[0]) / (q[1] - q[0]), (b[1] - a[1]) / (q[3] - q[2])
            self.o = a - [self.ux * q[0], self.uy * q[2], 0]
            for t in new:
                t.set_opacity(k)
            self._place_axes()
        self._morph_curve(step, run_time, "zoom", extra=[(self.axes, lambda m: None), (self.tks, lambda m: None)])
        self.x, self.y, self.domain = tuple(x), tuple(y), tuple(domain)
        self._scale_force()

    def base(self):
        """The diagram itself, with its level line and body. Marks and arrows are not part of it."""
        return [*self.base_, self.line, self.live, self.names_]

    # ---- the curve and lines on it -------------------------------------------------------------
    def draw(self, label=None, label_x=None, run_time=1.8):
        self.curve_ = self.curve(self.f, domain=self.domain, color=self.color_, label=label, label_x=label_x, run_time=run_time)
        return self.curve_

    def slope(self, x):
        h = 1e-5 * (self.x[1] - self.x[0])
        return (self.f(x + h) - self.f(x - h)) / (2 * h)

    def crossings(self, E):
        """All x with U(x) = E inside the axes."""
        xs = np.linspace(self.domain[0], self.domain[1], 4001)
        v = [self.f(q) - E for q in xs]
        out = []
        for a, b, p, q in zip(xs, xs[1:], v, v[1:]):
            if not (math.isfinite(p) and math.isfinite(q)) or p * q > 0 or (p == 0 and out):
                continue
            for _ in range(60):
                c = (a + b) / 2
                r = self.f(c) - E
                a, b, p = (c, b, r) if p * r > 0 else (a, c, p)
            out.append((a + b) / 2)
        return out

    def level(self, E, label="E", color=T.TOT, side="right", below=False):
        """The horizontal line of total energy. If there is one already, it glides to the new height."""
        if self.line is not None:
            self.set_level(E, run_time=1.4, below=below)
            return self.line
        self.E = E
        self.qe.set_value(E)
        ln = Line(self.at(self.x[0], E), self.at(self.x[1], E), color=color, stroke_width=5)
        g = VGroup(ln)
        g.side = side
        if label:
            t = _lab(label, 36, color)
            end = ln.get_end() if side == "right" else ln.get_start()
            g.off = self._beside(t, side, below)
            t.move_to(end + g.off)
            g.add(t)
        with self.scene.middle("energy level"):
            self.scene.play(Create(ln), *[FadeIn(q) for q in g[1:]], run_time=0.9)
        self.line = g
        self.add(g)
        return g

    @staticmethod
    def _beside(t, side, below):
        """Where the name of the level sits, measured from the end of the line."""
        return np.array([(-1 if side == "right" else 1) * (0.1 + t.width / 2), (-1 if below else 1) * (0.1 + t.height / 2), 0])

    def _place_line(self, g):
        E = self.qe.get_value()
        a, b = self.at(self.x[0], E), self.at(self.x[1], E)
        g[0].put_start_and_end_on(a, b)
        for t in g[1:]:
            t.move_to((b if g.side == "right" else a) + g.off)

    def drop_level(self):
        if self.line is not None:
            self.erase(self.line)
            self.line = self.E = None

    def set_level(self, E, label=None, run_time=2.0, below=None):
        """Raises or lowers the energy line; the kinetic bar of the body changes with it. below: moves its name under the line.
        The turning points of the old level leave, because they are no longer turning points."""
        gone = [t for t in getattr(self, "turns", []) if t in self.submobjects] if abs(E - self.qe.get_value()) > 1e-9 else []
        self.turns = []

        def move(): return [self.qe.animate.set_value(E), *[FadeOut(t) for t in gone]]
        old = self.line[1] if len(self.line) > 1 else None
        E0, g = self.qe.get_value(), self.line
        if old is not None and below is not None and abs(E - E0) > 1e-9:
            a, b = g.off, self._beside(old, g.side, below)

            def slide(_):
                g.off = a + (b - a) * (self.qe.get_value() - E0) / (E - E0)
            self._go(move, run_time, "energy changes", also=[(Mobject(), slide)])
            g.off = b
        else:
            self._go(move, run_time, "energy changes")
        self.remove(*gone)
        self.scene.remove(*gone)
        self.E = E
        if label and old is not None:
            new = _lab(label, 36, old.color).move_to(old, aligned_edge=RIGHT)
            self.scene.play(FadeOut(old), FadeIn(new), run_time=0.4)
            self.line.remove(old)
            self.line.add(new)
            self.line.off = new.get_center() - (self.line[0].get_end() if self.line.side == "right" else self.line[0].get_start())

    def turning(self, labels=None, color=T.MOVE, E=None):
        """Dots where the curve meets the level, dropped to the axis. labels: latex per crossing (None skips one)."""
        E = self.E if E is None else E
        xs = self.crossings(E)
        labels = labels if labels is not None else [""] * len(xs)
        if len(labels) != len(xs):
            raise ValueError(f"U(x)=E at {len(xs)} points {[round(q, 3) for q in xs]}, but {len(labels)} labels were given")
        g = VGroup()
        for q, tex in zip(xs, labels):
            if tex is None:
                continue
            g.add(self._dropped(q, E, tex, color))
        self.scene.play(*[FadeIn(q) for q in g], run_time=0.7)
        self.add(g)
        if self.E is not None and abs(E - self.E) < 1e-9:
            self.turns = [*getattr(self, "turns", []), g]
        return g

    def _dropped(self, x, y, tex, color):
        p, base = self.at(x, y), self.at(x, self.ax_y)
        g = VGroup(Dot(p, radius=0.1, color=color).set_z_index(5))
        below = p[1] >= base[1]
        if abs(p[1] - base[1]) > 0.15:
            g.add(DashedLine(p, base, color=color, stroke_width=2.5))
        if tex:
            g.add(_lab(tex, 34, color).next_to(base, DOWN if below else UP, buff=0.14))
        return g

    def mark(self, x, tex="", color=T.MOVE):
        """A point of the curve, dropped to the axis with a label there."""
        g = self._dropped(x, self.f(x), tex, color)
        self.scene.play(FadeIn(g), run_time=0.6)
        self.add(g)
        return g

    def fill(self, E=None, allowed=True, forbidden=True):
        """Colours the gap between U and E: turquoise where E > U (kinetic energy), red where the body cannot be."""
        E = self.E if E is None else E
        edges = [self.domain[0]] + self.crossings(E) + [self.domain[1]]
        good, bad = VGroup(), VGroup()
        for a, b in zip(edges, edges[1:]):
            if b - a < 1e-6:
                continue
            ok = self.f((a + b) / 2) < E
            top = [self.at(q, min(max(self.f(q), self.y[0]), self.y[1])) for q in np.linspace(a, b, 120)]
            pol = Polygon(*top, self.at(b, E), self.at(a, E), stroke_width=0, fill_color=T.KIN if ok else T.CANCEL, fill_opacity=0.26)
            (good if ok else bad).add(pol)
        out = VGroup()
        for g, on, name in ((good, allowed, "allowed"), (bad, forbidden, "forbidden")):
            if on and len(g):
                with self.scene.middle(name):
                    self.scene.play(FadeIn(g), run_time=0.8)
                out.add(g)
        self.add(out)
        return out

    def gap(self, x, y0, y1, label=None, color=T.NEW, side="right"):
        """A vertical double arrow between two energies, for a barrier height or a binding energy."""
        a = DoubleArrow(self.at(x, y0), self.at(x, y1), buff=0.03, color=color, stroke_width=5, tip_length=0.17, max_tip_length_to_length_ratio=0.3)
        g = VGroup(a)
        if label:
            g.add(_lab(label, 36, color).next_to(a, RIGHT if side == "right" else LEFT, buff=0.12))
        with self.scene.middle("gap"):
            self.scene.play(GrowFromCenter(a), *[FadeIn(q) for q in g[1:]], run_time=0.8)
        self.add(g)
        return g

    def span(self, x0, x1, y, label=None, color=T.INK):
        """A horizontal double arrow, for the distance between two points."""
        a = DoubleArrow(self.at(x0, y), self.at(x1, y), buff=0, color=color, stroke_width=4, tip_length=0.17)
        g = VGroup(a)
        if label:
            g.add(_lab(label, 36, color).next_to(a, UP, buff=0.08))
        self.scene.play(GrowFromCenter(a), *[FadeIn(q) for q in g[1:]], run_time=0.7)
        self.add(g)
        return g

    def erase(self, *obs):
        obs = [o for o in obs if o is not None]
        self.scene.play(*[FadeOut(o) for o in obs], run_time=0.4)
        for o in obs:
            self.remove(o)
            self.scene.remove(o)

    # ---- the body ------------------------------------------------------------------------------
    def _state(self):
        """Always the same parts in the same order, hidden when not needed: Manim matches them one by one on every frame."""
        x, E, v = self.qx.get_value(), self.qe.get_value(), self.qv.get_value()
        u = self.f(x)
        p, g, sh = self.at(x, u), VGroup(), self.show_

        def bar(on, a, b, color):
            g.add(Line(a if on else p, b if on else p + UP * 0.01, color=color, stroke_width=9, stroke_opacity=1 if on else 0))
        top = np.array([p[0], self.strip_y - 0.33, 0]) if self.strip_kind else p
        g.add(_dashes(p, top, T.EDGE))
        bar("U" in sh and abs(u - self.zero) * self.uy > 0.03, self.at(x, self.zero), p, T.POT)
        bar("K" in sh and (E - u) * self.uy > 0.03, p, self.at(x, E), T.KIN)
        s = self.slope(x)
        k = s * self.uy / self.ux
        d = np.array([1, k, 0]) / math.hypot(1, k) * 0.8
        g.add(Line(p - d, p + d, color=T.INK, stroke_width=4, stroke_opacity=1 if "T" in sh else 0))
        g.add(_vec(p, self._force(x) if "F" in sh else 0, T.FORCE, 7))
        g.add(Dot(p, radius=0.14, color=T.INK).set_z_index(6))
        if self.twin:
            q, f2 = self.twin
            w = q.at(x, min(max(f2(x), q.y[0]), q.y[1]))
            g.add(_dashes(p, w, T.EDGE), Dot(w, radius=0.12, color=T.FORCE).set_z_index(6))
        if self.strip_kind:
            g.add(self._strip(x, v if "v" in sh else 0.0))
        return g

    def _force(self, x):
        """Length of the force arrow, signed; cut so that the arrow and its name stay on the screen."""
        X = self.at(x, 0)[0]
        return min(max(-1.5 * math.tanh(1.3 * self.slope(x) / self.fscale), self.whole.x0 + 0.2 - X), self.whole.x1 - X)

    def _tags(self):
        """Names that ride next to the bars. They fade when the bar is too short for them."""
        g = VGroup()
        for key, tex, c in (("U", self.tagU, T.POT), ("K", self.tagK, T.KIN), ("F", "F", T.FORCE)):
            if key in self.show_ and tex:
                t = _lab(tex, 34, c)

                def place(m, key=key):
                    x, E = self.qx.get_value(), self.qe.get_value()
                    u = self.f(x)
                    if key == "F":
                        L = self._force(x)
                        m.next_to(self.at(x, u) + RIGHT * L, RIGHT if L > 0 else LEFT, buff=0.1)
                        m.set_opacity(min(1, max(0, (abs(L) - 0.25) * 5)))
                        return
                    a, b = (self.zero, u) if key == "U" else (u, E)
                    m.next_to(self.at(x, (a + b) / 2), RIGHT, buff=0.14)
                    m.set_opacity(min(1, max(0, (abs(b - a) * self.uy - 0.42) * 6)))
                t.place, t.key = place, (key, tex)
                place(t)
                g.add(t)
        return g

    def _scale_force(self, given=None):
        xs = np.linspace(self.domain[0], self.domain[1], 200)
        inside = [abs(self.slope(q)) for q in xs if self.y[0] <= self.f(q) <= self.y[1]]
        self.fscale = given or max(0.6 * max(inside, default=0), 1e-9)

    def body(self, x, show="UK", E=None, tagU="U", tagK="E_k", fscale=None):
        """Puts the body on the curve. show: any of U K (bars), F (force), T (tangent), v (velocity arrow on the drawing).
        A body that is already there slides to x, and its bars and arrows change in place.
        If a hill above the energy line is in the way, it disappears and appears at x instead."""
        if self.live is not None and self.line is not None and self.E is not None:
            way = np.linspace(self.qx.get_value(), x, 80)
            if max(self.f(q) for q in way) > max(self.E, self.f(way[0]), self.f(x)) + 1e-6:
                self.hide_body()                      # a hill in between: it may not slide through a place it cannot reach
        old = self.live
        if old is not None and abs(x - self.qx.get_value()) > 1e-6:
            self.qv.set_value(0)
            self._go(lambda: [self.qx.animate.set_value(x)], 0.9, "body to its place")
        E = E if E is not None else (self.E if self.E is not None else self.f(x))
        same = old is not None and show == self.show_ and abs(E - self.qe.get_value()) < 1e-9 and self.qv.get_value() == 0
        self.show_, self.tagU, self.tagK = show, tagU, tagK
        self._scale_force(fscale)
        self.qx.set_value(x)
        self.qe.set_value(E)
        self.qv.set_value(0)
        if same:
            return
        state, tags = self._state(), self._tags()
        if old is None:
            self.live, self.names_ = state, tags
            self.scene.play(FadeIn(self.live), FadeIn(self.names_), run_time=0.6)
        else:
            was = {t.key: t for t in self.names_}
            now = {t.key: t for t in tags}
            keep = VGroup(*[was.get(k, t) for k, t in now.items()])
            self.scene.play(Transform(old, state), *[Transform(was[k], t) for k, t in now.items() if k in was],
                            *[FadeIn(t) for k, t in now.items() if k not in was], *[FadeOut(t) for k, t in was.items() if k not in now], run_time=0.5)
            self.remove(self.names_)
            self.scene.remove(self.names_)
            self.names_ = keep
            for t in keep:
                t.place = now[t.key].place
            self._rest()
            self.scene.add(self.live, self.names_)
        self.add(self.live, self.names_)

    def hide_body(self):
        """The body leaves; the curve and the level stay."""
        if self.live is not None:
            self.erase(self.live, self.names_)
            self.live = self.names_ = None

    def drop_strip(self):
        """The drawing above the graph leaves; the body stays on the curve."""
        self.strip_kind = None
        if self.live is not None:
            bare = self._state()
            self.scene.play(FadeOut(self.live[-1]), FadeOut(self.live[0]), run_time=0.5)
            self.remove(self.live)
            self.scene.remove(self.live)
            self.live = bare
            self.scene.add(bare)
            self.add(bare)

    def _fresh(self, m):
        m.become(self._state())

    def _go(self, anims, run_time, label, rate=smooth, also=()):
        """Plays while the curve, the body, its bars, names and the level line all follow the trackers.
        also: (object, how to redraw it) for anything else that changes on every frame."""
        s, ups = self.scene, []
        for m, redraw in also:
            m.add_updater(redraw)
            ups.append(m)
        if self.line is not None:
            self.line.add_updater(self._place_line)
            ups.append(self.line)
        if self.live is not None:
            self.live.add_updater(self._fresh)
            ups.append(self.live)
            for t in self.names_:
                t.add_updater(t.place)
                ups.append(t)
        s.add(*ups)
        with s.middle(label):
            s.play(*anims(), run_time=run_time, rate_func=rate)
        for u in ups:
            u.update(0)
            u.clear_updaters()
        s.remove(*[m for m, _ in also if not m.family_members_with_points()])

    def slide(self, *xs, seconds=2.5):
        """Moves the body along the curve by hand, to read values. This is not the motion of the body."""
        for x in xs:
            self._go(lambda: [self.qx.animate.set_value(x)], seconds, f"slide to {x:g}")

    def _path(self, x0, v0, turns, until, friction, tmax):
        U0 = min(self.f(q) for q in np.linspace(self.domain[0], self.domain[1], 300))
        E0 = 0.5 * self.m * v0 * v0 + self.f(x0)
        unit = (self.x[1] - self.x[0]) / math.sqrt(max(2 * (E0 - U0) / self.m, 1e-9))
        dt = unit / 3000
        x, v, t, n = x0, v0, 0.0, 0
        out = [(0.0, x, v)]
        a = -self.slope(x) / self.m - friction * v / unit
        while t < tmax * unit:
            xn = x + v * dt + 0.5 * a * dt * dt
            an = -self.slope(xn) / self.m - friction * v / unit
            vn = v + 0.5 * (a + an) * dt
            t += dt
            turned = v * vn < 0
            crossed = until is not None and (x - until) * (xn - until) <= 0 and t > 3 * dt
            x, v, a = xn, vn, an
            out.append((t, x, v))
            n += turned
            if not self.domain[0] <= x <= self.domain[1]:
                out[-1] = (t, min(max(x, self.domain[0]), self.domain[1]), v)
                break
            if (turns and n >= turns) or crossed or not self.y[0] <= self.f(x) <= self.y[1]:
                break
        return np.array(out[::4] + [out[-1]])

    def run(self, x0=None, v0=None, dir=1, turns=None, until=None, seconds=6.0, friction=0.0, tmax=6.0, label="motion"):
        """Real motion under U. Starts at x0 with v0, or with the speed that the level E gives there (at rest if E = U).
        Stops after `turns` reversals, at x = `until`, when the body leaves the axes, or after tmax.
        friction > 0 takes energy out, and the level line sinks with it."""
        x0 = self.qx.get_value() if x0 is None else x0
        if v0 is None:
            v0 = dir * math.sqrt(max(0.0, 2 * (self.qe.get_value() - self.f(x0)) / self.m))
        p = self._path(x0, v0, turns, until, friction, tmax)
        E0 = 0.5 * self.m * v0 ** 2 + self.f(x0)
        clock = ValueTracker(0)

        def follow(_):
            t = clock.get_value()
            x, v = float(np.interp(t, p[:, 0], p[:, 1])), float(np.interp(t, p[:, 0], p[:, 2]))
            self.qx.set_value(x)
            self.qv.set_value(v)
            self.qe.set_value(0.5 * self.m * v * v + self.f(x) if friction else E0)
        # A separate object drives the body: Manim suspends the updaters of whatever it is animating.
        driver = Mobject().add_updater(follow)
        self.scene.add(driver)
        self._go(lambda: [clock.animate.set_value(p[-1, 0])], seconds, label, rate=linear)
        driver.clear_updaters()
        self.scene.remove(driver, clock)
        follow(None)
        self.E = self.qe.get_value()
        self._rest()
        return p

    def _rest(self):
        self._fresh(self.live)
        for t in self.names_:
            t.place(t)

    # ---- the real object, drawn above the graph on the same x axis -------------------------------
    def _strip(self, x, v):
        X, y = self.at(x, 0)[0], self.strip_y
        L, R = self.at(self.x[0], 0)[0], self.at(self.x[1], 0)[0]
        g = VGroup()
        if self.strip_kind == "cart":
            floor = y - 0.33
            g.add(Line([L - 0.1, floor, 0], [R, floor, 0], color=T.DIM, stroke_width=3), Line([L - 0.1, floor, 0], [L - 0.1, y + 0.45, 0], color=T.DIM, stroke_width=5))
            a, b, n = L - 0.1, X - 0.36, 7
            pts = [[a, y, 0], [a + 0.12, y, 0]]
            for i in range(2 * n):
                pts.append([a + 0.12 + (b - a - 0.24) * (i + 0.5) / (2 * n), y + (0.15 if i % 2 == 0 else -0.15), 0])
            pts += [[b - 0.12, y, 0], [b, y, 0]]
            g.add(VMobject(stroke_color=T.POT, stroke_width=4).set_points_as_corners([np.array(q, float) for q in pts]))
            g.add(RoundedRectangle(width=0.72, height=0.42, corner_radius=0.06, color=T.INK, stroke_width=3, fill_color=T.PANEL, fill_opacity=1).move_to([X, y, 0]))
            g.add(*[Circle(radius=0.09, color=T.INK, stroke_width=3).set_fill(T.BG, 1).move_to([X + s * 0.21, floor + 0.09, 0]) for s in (-1, 1)])
        elif self.strip_kind == "molecule":
            X0 = self.at(0, 0)[0]
            g.add(Ellipse(width=X - X0 + 1.0, height=0.8, stroke_width=0, fill_color=T.FOCUS, fill_opacity=max(0.06, 0.42 - 0.075 * (X - X0))).move_to([(X + X0) / 2, y, 0]))
            for q in (X0, X):
                c = Circle(radius=0.2, stroke_width=0, fill_color=T.CANCEL, fill_opacity=1).move_to([q, y, 0])
                g.add(c, Line(c.get_center() + LEFT * 0.09, c.get_center() + RIGHT * 0.09, color=T.INK, stroke_width=3), Line(c.get_center() + DOWN * 0.09, c.get_center() + UP * 0.09, color=T.INK, stroke_width=3))
        elif self.strip_kind == "planet":
            X0 = self.at(0, 0)[0]
            rad = min(0.5, self.at(1, 0)[0] - X0)          # the axis unit is the radius of the planet
            g.add(Circle(radius=rad, stroke_width=0, fill_color=T.FOCUS, fill_opacity=0.85).move_to([X0, y, 0]), Dot([X, y, 0], radius=0.11, color=T.INK))
        elif callable(self.strip_kind):
            g.add(self.strip_kind(self, x, v))
        low = min(self.f(q) for q in np.linspace(*self.domain, 60))
        top = math.sqrt(max(1e-9, 2 * (self.qe.get_value() - low) / self.m))
        g.add(_vec(np.array([X, y + 0.42, 0]), 1.3 * v / top, T.KIN, 6))
        return g
