"""Graphs and plane maps that live inside the graph zone and never spill out of it."""
import numpy as np
import sympy as sp
from manim import (VGroup, VMobject, Line, Arrow, DashedLine, Dot, Circle, Polygon, ValueTracker, FadeIn, FadeOut, Create,
                   always_redraw, UP, DOWN, LEFT, RIGHT, UR, UL)
from . import theme as T
from .tex import Eq


def fn(f):
    """'x**2' / sympy expression / python function -> python function of one number."""
    if callable(f) and not isinstance(f, sp.Basic):
        return f
    e = sp.sympify(f)
    v = sorted(e.free_symbols, key=str)
    g = sp.lambdify(v[0] if v else sp.Symbol("x"), e, "numpy")
    return lambda x: float(np.real(g(x)))


def sign_of(f):
    """A few values of a function, to see whether two graphs show the same curve."""
    return ",".join("-" if v is None else f"{v:.3g}" for v in (_safe(fn(f), x) for x in (-2.3, -1.1, -0.4, 0.4, 1.1, 2.3, 5.0)))


def _safe(f, x):
    try:
        with np.errstate(all="ignore"):
            y = float(f(x))
        return y if np.isfinite(y) else None
    except Exception:
        return None


def mapping(z, x, y, equal=False):
    """Screen units per axis unit, and the place of the origin, for axes that fill a zone."""
    ux, uy = (z.w - 0.7) / (x[1] - x[0]), (z.h - 0.55) / (y[1] - y[0])
    if equal:
        ux = uy = min(ux, uy)
    return ux, uy, np.array([z.center[0] - 0.1 - ux * (x[0] + x[1]) / 2, z.center[1] - 0.05 - uy * (y[0] + y[1]) / 2, 0])


class _OnScene(VGroup):
    """A drawing that knows its scene. A copy of it (every fade makes one) shares the scene instead of copying it."""

    def __deepcopy__(self, memo):
        memo[id(self.scene)] = self.scene
        return super().__deepcopy__(memo)


class Plot(_OnScene):
    """Axes in a zone. Every method draws itself with an animation and returns the object it drew."""

    def __init__(self, scene, x=(-4, 4), y=(-3, 3), zone="graph", ticks=1, names=("x", "y"), equal=False, cross=None, show=True):
        """cross=(x, y): where the axes meet; default is the origin, or the nearest edge."""
        super().__init__()
        self.scene = scene
        z = scene.zones[zone] if isinstance(zone, str) else zone
        self.x, self.y = x, y
        self.ux, self.uy, self.o = mapping(z, x, y, equal)
        ax_y = min(max(0, y[0]), y[1])
        ax_x = min(max(0, x[0]), x[1])
        if cross:
            ax_x, ax_y = cross
        self.ax_x, self.ax_y = ax_x, ax_y
        kw = dict(color=T.DIM, stroke_width=3, buff=0, tip_length=0.17, max_tip_length_to_length_ratio=0.1)
        self.axes = VGroup(Arrow(self.at(x[0], ax_y), self.at(x[1], ax_y) + RIGHT * 0.22, **kw),
                           Arrow(self.at(ax_x, y[0]), self.at(ax_x, y[1]) + UP * 0.22, **kw))
        self.axes.add(Eq(names[0], size=34, color=T.DIM).next_to(self.at(x[1], ax_y), UR, buff=0.12),
                      Eq(names[1], size=34, color=T.DIM).next_to(self.at(ax_x, y[1]), UR, buff=0.12))
        self.marks = VGroup()
        if ticks:
            tx = ticks if isinstance(ticks, (list, tuple)) else np.arange(np.ceil(x[0] / ticks), np.floor(x[1] / ticks) + 1) * ticks
            for t in tx:
                self._tick(float(t), ax_y, True)
            if not isinstance(ticks, (list, tuple)):
                step = ticks * max(1, int(np.ceil(0.42 / (self.uy * ticks))))
                for t in np.arange(np.ceil(y[0] / step), np.ceil(y[1] / step)) * step:
                    self._tick(float(t), ax_x, False)
        self.add(self.axes, self.marks)
        scene.plots = getattr(scene, "plots", []) + [self]
        self.base_ = [self.axes, self.marks]        # what stays when the next section begins
        if show:
            scene.play(*[Create(a) for a in self.axes[:2]], FadeIn(self.axes[2:]), FadeIn(self.marks), run_time=1.0)

    def base(self): return self.base_

    def at(self, x, y): return self.o + np.array([self.ux * x, self.uy * y, 0])

    def _tick(self, t, other, horizontal):
        if abs(t) < 1e-9:
            return
        p = self.at(t, other) if horizontal else self.at(other, t)
        d = UP if horizontal else RIGHT
        self.marks.add(Line(p - d * 0.06, p + d * 0.06, color=T.DIM, stroke_width=2))
        s = str(int(t)) if t == int(t) else sp.latex(sp.nsimplify(t, rational=True))
        self.marks.add(Eq(s, size=26, color=T.DIM).next_to(p, DOWN if horizontal else LEFT, buff=0.1))

    def known(self, f):
        """Remembers a curve, so that the same graph is not cleared and drawn again."""
        self.scene._enters("curve", sign_of(f))
        self.drawn = [*getattr(self, "drawn", []), sign_of(f)]

    def _curve(self, f, a, b, color, width=5, n=700):
        f = fn(f)
        lo, hi = self.y
        g, run, last = VGroup(), [], None
        pad = 1e-6 * (b - a)
        for x in np.linspace(a + pad, b - pad, n):
            y = _safe(f, x)
            inside = y is not None and lo <= y <= hi
            jump = last is not None and y is not None and abs(y - last) > 0.35 * (hi - lo)
            if (not inside or jump) and run:
                if len(run) > 1:
                    g.add(VMobject(stroke_color=color, stroke_width=width).set_points_as_corners(run))
                run = []
            if inside:
                run.append(self.at(x, y))
            last = y
        if len(run) > 1:
            g.add(VMobject(stroke_color=color, stroke_width=width).set_points_as_corners(run))
        return g

    def curve(self, f, domain=None, color=T.FOCUS, label=None, label_x=None, run_time=1.8):
        """Breaks by itself at jumps and asymptotes and stops at the edge of the axes."""
        a, b = domain or self.x
        self.known(f)
        g = self._curve(f, max(a, self.x[0]), min(b, self.x[1]), color)
        with self.scene.middle("curve ..."):
            self.scene.play(*[Create(c) for c in g], run_time=run_time)
        self.add(g)
        self.base_.append(g)
        if label:
            x = label_x if label_x is not None else b - 0.12 * (b - a)
            y0, y1 = _safe(fn(f), x), _safe(fn(f), x + 1e-3)
            rising = y0 is not None and y1 is not None and y1 > y0
            self.base_.append(self.text(label, x, y0 or 0, color=color, side=UL if rising else UR))
        return g

    def text(self, tex, x, y, color=T.INK, side=UR, size=38):
        m = Eq(tex, size=size, color=color).next_to(self.at(x, y), side, buff=0.12)
        self.scene.play(FadeIn(m), run_time=0.4)
        self.add(m)
        return m

    def point(self, x, y, hollow=False, color=T.MOVE, label=None, side=UR, guides=False):
        """hollow=True draws the open circle of a point that is not on the graph."""
        p = self.at(x, y)
        d = Circle(radius=0.1, color=color, stroke_width=4).set_fill(T.BG, 1) if hollow else Dot(p, radius=0.1, color=color)
        d.move_to(p).set_z_index(5)
        g = VGroup(d)
        if guides:
            g.add(DashedLine(p, self.at(x, 0), color=T.DIM, stroke_width=2.5), DashedLine(p, self.at(0, y), color=T.DIM, stroke_width=2.5))
        if label:
            g.add(Eq(label, size=34, color=color).next_to(p, side, buff=0.14))
        self.scene.play(FadeIn(g, scale=1.4 if not guides else 1), run_time=0.5)
        self.add(g)
        return g

    def vline(self, x, label=None, color=T.CANCEL):
        m = VGroup(DashedLine(self.at(x, self.y[0]), self.at(x, self.y[1]), color=color, stroke_width=3))
        if label:
            m.add(Eq(label, size=34, color=color).next_to(self.at(x, self.y[0]), UR, buff=0.12))
        self.scene.play(Create(m[0]), *[FadeIn(q) for q in m[1:]], run_time=0.7)
        self.add(m)
        return m

    def hline(self, y, label=None, color=T.CANCEL):
        m = VGroup(DashedLine(self.at(self.x[0], y), self.at(self.x[1], y), color=color, stroke_width=3))
        if label:
            m.add(Eq(label, size=34, color=color).next_to(self.at(self.x[0], y), UR, buff=0.12))
        self.scene.play(Create(m[0]), *[FadeIn(q) for q in m[1:]], run_time=0.7)
        self.add(m)
        return m

    def _line(self, x0, y0, slope, color, width=4.5):
        """Straight line through a point, cut at the edges of the axes."""
        xs = [self.x[0], self.x[1]]
        if abs(slope) > 1e-9:
            xs += [x0 + (self.y[0] - y0) / slope, x0 + (self.y[1] - y0) / slope]
        ok = sorted(x for x in xs if self.x[0] - 1e-9 <= x <= self.x[1] + 1e-9 and self.y[0] - 1e-6 <= y0 + slope * (x - x0) <= self.y[1] + 1e-6)
        if len(ok) < 2:
            return Line(self.at(x0, y0), self.at(x0, y0) + RIGHT * 0.01, color=color)
        return Line(self.at(ok[0], y0 + slope * (ok[0] - x0)), self.at(ok[-1], y0 + slope * (ok[-1] - x0)), color=color, stroke_width=width)

    def tangent(self, f, x0, color=T.NEW, h=1e-5):
        f = fn(f)
        m = self._line(x0, f(x0), (f(x0 + h) - f(x0 - h)) / (2 * h), color)
        self.scene.play(Create(m), run_time=0.8)
        self.add(m)
        return m

    def secant_to_tangent(self, f, x0, h=2.0, end=0.02, run_time=5, base="x", color=T.MOVE):
        """The secant through x and x+h turns into the tangent while h shrinks."""
        f, s = fn(f), self.scene
        t = ValueTracker(h)

        def build():
            v = t.get_value()
            a, b = self.at(x0, f(x0)), self.at(x0 + v, f(x0 + v))
            corner = self.at(x0 + v, f(x0))
            g = VGroup(self._line(x0, f(x0), (f(x0 + v) - f(x0)) / v, color),
                       Line(a, corner, color=T.FOCUS, stroke_width=4), Line(corner, b, color=T.ALT, stroke_width=4),
                       Dot(a, radius=0.09, color=T.INK), Dot(b, radius=0.09, color=T.INK))
            return g
        live = always_redraw(build)
        names = VGroup(Eq("h", size=36, color=T.FOCUS), Eq(rf"f({base}+h)-f({base})", size=30, color=T.ALT))
        names[0].add_updater(lambda m: m.next_to(live[1], DOWN, buff=0.1).set_opacity(min(1, max(0, (live[1].get_length() - 0.35) * 3))))
        names[1].add_updater(lambda m: m.next_to(live[2], RIGHT, buff=0.1).set_opacity(min(1, max(0, (live[2].get_length() - 0.35) * 3))))
        s.play(FadeIn(live), FadeIn(names), run_time=0.8)
        s.pause(1.0)
        with s.middle("secant -> tangent"):
            s.play(t.animate.set_value(end), run_time=run_time)
        live.clear_updaters()
        for n in names:
            n.clear_updaters()
        s.play(FadeOut(names), live[0].animate.set_color(T.NEW), FadeOut(live[1]), FadeOut(live[2]), run_time=0.5)
        s.remove(live, names)
        keep = VGroup(live[0], live[3])
        s.add(keep)
        self.add(keep)
        return keep

    def area(self, f, a, b, color=T.FOCUS, opacity=0.35):
        f = fn(f)
        pts = [self.at(a, 0)] + [self.at(x, min(max(f(x), self.y[0]), self.y[1])) for x in np.linspace(a, b, 160)] + [self.at(b, 0)]
        m = Polygon(*pts, stroke_width=0, fill_color=color, fill_opacity=opacity)
        self.scene.play(FadeIn(m), run_time=0.8)
        self.add(m)
        return m

    def _bars(self, f, a, b, n, color):
        d = (b - a) / n
        g = VGroup()
        for i in range(n):
            x, y = a + i * d, f(a + (i + 0.5) * d)
            g.add(Polygon(self.at(x, 0), self.at(x, y), self.at(x + d, y), self.at(x + d, 0), stroke_color=T.BG,
                          stroke_width=min(2, 40 / n), fill_color=color, fill_opacity=0.55))
        return g

    def riemann(self, f, a, b, steps=(4, 8, 16, 40), color=T.FOCUS, run_time=1.2):
        """Rectangles that get thinner until they fill the area."""
        f, s = fn(f), self.scene
        g = self._bars(f, a, b, steps[0], color)
        s.play(FadeIn(g), run_time=0.8)
        for n in steps[1:]:
            s.pause(0.5)
            new = self._bars(f, a, b, n, color)
            with s.middle(f"riemann {n}"):
                s.play(FadeOut(g), FadeIn(new), run_time=run_time)
            g = new
        self.add(g)
        return g


def _clip(p, q, z):
    d, t0, t1 = q - p, 0.0, 1.0
    for num, den in ((p[0] - z.x0, -d[0]), (z.x1 - p[0], d[0]), (p[1] - z.y0, -d[1]), (z.y1 - p[1], d[1])):
        if abs(den) < 1e-12:
            if num < 0:
                return None
            continue
        r = num / den
        if den < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
    return (p + t0 * d, p + t1 * d) if t0 < t1 else None


class Plane(_OnScene):
    """A grid that a 2x2 matrix bends in front of the viewer. Vectors move with it."""

    def __init__(self, scene, unit=0.75, zone="graph", reach=14):
        super().__init__()
        self.scene, self.unit, self.z = scene, unit, scene.zones[zone] if isinstance(zone, str) else zone
        self.o, self.M, self.reach = np.array(self.z.center, dtype=float), np.eye(2), reach
        self.still = self._grid(np.eye(2), T.EDGE, 1.2)
        self.grid = self._grid(np.eye(2), T.FOCUS, 2.2)
        self.vecs = {}
        self.add(self.still, self.grid)
        scene.plots = getattr(scene, "plots", []) + [self]
        scene.play(FadeIn(self.still), Create(self.grid), run_time=1.2)

    def base(self): return [self]

    def at(self, v): return self.o + self.unit * np.array([v[0], v[1], 0.0])

    def _grid(self, M, color, width):
        g, r = VGroup(), self.reach
        for k in range(-r, r + 1):
            for a, b in (((k, -r), (k, r)), ((-r, k), (r, k))):
                s = _clip(self.at(M @ np.array(a, float)), self.at(M @ np.array(b, float)), self.z)
                if s:
                    g.add(Line(*s, color=T.INK if k == 0 else color, stroke_width=width * (1.5 if k == 0 else 1), stroke_opacity=0.8))
        return g

    def _arrow(self, v, color):
        p = self.at(v)
        return Arrow(self.o, p, buff=0, color=color, stroke_width=6, tip_length=0.22, max_tip_length_to_length_ratio=0.35)

    def vector(self, name, v, color=T.NEW, label=None):
        v = np.array(v, float)
        a = self._arrow(self.M @ v, color)
        t = Eq(label or name, size=36, color=color).next_to(a.get_end(), UR, buff=0.08)
        self.vecs[name] = [v, color, a, t]
        self.scene.play(FadeIn(a), FadeIn(t), run_time=0.6)
        self.add(a, t)
        return a

    def apply(self, M, run_time=3):
        """Animates the plane by the matrix (on top of what was already applied)."""
        start, end = self.M.copy(), np.array(sp.Matrix(M).tolist(), dtype=float) @ self.M
        t = ValueTracker(0)

        def now(): return start + (end - start) * t.get_value()
        moving = always_redraw(lambda: self._grid(now(), T.FOCUS, 2.2))
        arrows = [always_redraw(lambda v=v, c=c: self._arrow(now() @ v, c)) for v, c, _, _ in self.vecs.values()]
        tags = [q[3] for q in self.vecs.values()]
        self.scene.remove(self.grid, *[q[2] for q in self.vecs.values()], self)
        self.scene.add(self.still, moving, *arrows)
        for (v, *_), tag in zip(self.vecs.values(), tags):
            tag.add_updater(lambda m, v=v: m.next_to(self.at(now() @ v), UR, buff=0.08))
            self.scene.add(tag)
        with self.scene.middle("plane map"):
            self.scene.play(t.animate.set_value(1), run_time=run_time)
        for m in [moving, *arrows, *tags]:
            m.clear_updaters()
        self.scene.remove(moving, *arrows, *tags)
        self.M, self.grid = end, moving
        for q, a in zip(self.vecs.values(), arrows):
            q[2] = a
        self.submobjects = [self.still, moving, *arrows, *tags]
        self.scene.add(self)
        for q in self.vecs.values():
            p = self.at(self.M @ q[0])
            if not (self.z.x0 <= p[0] <= self.z.x1 and self.z.y0 <= p[1] <= self.z.y1):
                self.scene.warn("a vector leaves the graph zone; use a smaller unit")
        self.scene.pause(0.8)
