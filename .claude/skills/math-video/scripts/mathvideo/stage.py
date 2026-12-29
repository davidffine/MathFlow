"""Lesson: the scene every video is made of. See references/api.md for the vocabulary.

The page works like a notebook. The live line is transformed into the next one, one row lower, and leaves behind a dim copy
with the mark of the operation at its end ("/ -3"). Words appear next to what moves, never in a fixed place far from it."""
import contextlib
import json
import os
import re
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np
import sympy as sp
from manim import (Scene, Mobject, VMobject, smooth, FadeTransform, VGroup, RoundedRectangle, Line, Dot, Circle, Brace, CurvedArrow, SurroundingRectangle,
                   FadeIn, FadeOut, Create, LaggedStart, Transform, interpolate_color, UP, DOWN, LEFT, RIGHT, ORIGIN, config)
from . import theme as T
from .theme import LAYOUTS, LayoutError, MathError
from .tex import SEEN, Eq, bare, entries, strip_tags, symbols_of, tag_text, under_bar
from .hebrew import HEB, He, lint, plain, reading_time
from .morph import plan
from . import verify


def _related(a, b):
    """True when most of one formula is seen in the other: nearly the same line, or one that stands whole inside the other."""
    m = SequenceMatcher(None, a, b, autojunk=False)
    small = min(len(a), len(b))
    return m.ratio() >= 0.6 or small >= 4 and m.find_longest_match(0, len(a), 0, len(b)).size >= 0.7 * small


def _early(t): return smooth(min(1.0, t / 0.5))          # leaves first ...


def _late(t): return smooth(min(1.0, max(0.0, (t - 0.25) / 0.55)))    # ... then the line moves through the empty place ...


def _last(t): return smooth(max(0.0, (t - 0.76) / 0.24))    # ... then the new words come


def _tags(x): return [x] if isinstance(x, str) else list(x)


class _Fade:
    """Text that comes in, leaves or changes colour by itself, at its own speed, while other animations run."""

    def __init__(self, mob, rows, seconds, lag=0.0, out=False):
        """rows: (part, start look, end look). lag: how much of one part passes before the next one starts."""
        self.mob, self.t, self.total, self.out = mob, 0.0, seconds, out
        one = seconds / (1 + lag * (len(rows) - 1))
        self.rows = [(list(zip(p.get_family(), a.get_family(), b.get_family())), i * lag * one, one) for i, (p, a, b) in enumerate(rows)]
        self.step(0)
        mob.add_updater(lambda m, dt: self.step(dt))

    @property
    def left(self): return self.total - self.t

    def step(self, dt):
        if dt and self.left <= 0:
            return
        self.t = min(self.total, self.t + dt)
        for fam, t0, d in self.rows:
            k = smooth(min(1.0, max(0.0, (self.t - t0) / d)))
            for m, a, b in fam:
                m.interpolate(a, b, k)


GAP = 0.5            # between a finished line and the next one
MARK_ROOM = 1.65     # kept free at the end of a line for the mark
UNDER = 0.48         # between the live line and the words under it


def _past(color, k=0.5): return interpolate_color(color, T.BG, k)


class Lesson(Scene):
    title = ""            # short Hebrew title, on top
    layout = "derive"     # derive | split | matrix | full
    big = 1.0             # size of the equations: 1.25 when every line of the scene is short
    pace = 1.0            # 1.2 = slower reading and longer pauses
    colors = {}           # {"part name": colour} kept for the whole scene, also for {name|words} in sentences
    var = None            # unknown to solve for when checking equations ("x")
    positive = ()         # letters known to be > 0, for the check only. The viewer is told with cond=r"m>0"
    fresh = False         # True: this scene shows again, on purpose, what the scene before it ended with

    # ---- setup / bookkeeping -----------------------------------------------------------------
    def setup(self):
        self.camera.background_color = T.BG
        self.zones = LAYOUTS[self.layout]
        self.eq = self.words = self.card = self.card_eq = self._card_look = None
        self.rows, self.notes, self.steps, self.warnings = [], VGroup(), [], []
        self.clock, self.shots, self._fades = 0.0, [], []
        self._read_until, self._new, self._new_card, self._card_pinned = 0.0, None, None, False
        self._aim, self._known, self.said = None, set(), []
        self._above = set(self.positive)
        self._left, self._first, self.plots = {}, {}, []
        SEEN.clear()
        self._sketch = os.environ.get("MV_MODE") == "check"
        self._shot_dir = Path(os.environ.get("MV_SHOTS", "."))
        self._part, self._parts = int(os.environ.get("MV_INDEX", 0)), int(os.environ.get("MV_COUNT", 0))
        self.sections = [(self.title, 0.0)]
        self._name = None
        self._bar = VGroup()
        if self._parts > 1:                # the bar continues from the previous scene, and its next piece lights up
            n, gap = self._parts, 0.1
            w = (T.X1 - T.X0 - gap * (n - 1)) / n
            for i in range(n):
                p = RoundedRectangle(width=w, height=0.07, corner_radius=min(0.034, w / 2.1), stroke_width=0, fill_opacity=1,
                                     fill_color=T.SOFT if i < max(self._part, 1) else T.EDGE)
                self._bar.add(p.move_to([T.X1 - w / 2 - i * (w + gap), T.BAR_Y, 0]))
            self.add(self._bar)
        self._header(self.title)

    def _header(self, title):
        """Changes the title and lights the piece of this part. Runs in the background, over whatever comes next."""
        if self._name is not None:
            self._leave(self._name)
            self._name = None
        if title:
            t = He(title, size=T.TITLE_SIZE, weight="BOLD", width=20, max_lines=1)
            t.scale(min(1, (T.X1 - T.X0) / t.width)).move_to([0, T.TITLE_Y, 0])
            for g in t.family_members_with_points():
                g.set_color(interpolate_color(T.FOCUS, T.ALT, (t.get_right()[0] - g.get_x()) / t.width))
            self._name = t
            self._enter(t, seconds=0.4)
        if 0 < self._part < len(self._bar):
            d = self._bar[self._part]
            self._fades.append(_Fade(d, [(d, d.copy(), d.copy().set_color(T.SOFT))], 0.4))

    def tear_down(self):
        """The last words are read to their end; then the stage empties softly, so that no scene starts with a cut."""
        self._flush()
        self._read()
        self._sweep(force=True)
        last = self._on_stage()
        if self._part + 1 < self._parts:
            anims = self._leaving([self._bar])
            if anims:
                self.play(*anims, run_time=0.35)
        out = os.environ.get("MV_REPORT")
        if out:
            Path(out).write_text(json.dumps(dict(scene=type(self).__name__, title=self.title, duration=self.clock, sections=self.sections,
                                                 steps=self.steps, warnings=self.warnings, shots=self.shots, said=self.said,
                                                 first=self._first, last=last, fresh=self.fresh, symbols=symbols_of(SEEN)),
                                            ensure_ascii=False, indent=1))
        super().tear_down()

    # ---- nothing is cleared and built again --------------------------------------------------
    def _on_stage(self):
        """What the viewer sees now, in a form that can be compared: the line, the matrix, the curves and the goal."""
        out = {}
        if self.eq is not None:
            out["line"] = bare(self.eq.latex)
            out["matrix"] = entries(self.eq.latex)
        if getattr(self, "mat", None) is not None:
            out["matrix"] = "|".join(bare(sp.latex(v)) for v in self.mat.M)
        out["curve"] = [c for p in self.plots for c in getattr(p, "drawn", [])]
        out["goal"] = self._aim[1].text if self._aim is not None and not getattr(self._aim, "met", False) else None
        return {k: v for k, v in out.items() if v}

    def _enters(self, kind, sign):
        """Called when a line, a matrix or a curve is drawn from nothing. The same thing may not leave the stage and come right back."""
        self._first.setdefault(kind, sign)
        was, self._left[kind] = self._left.get(kind), None
        if sign and was and (sign in was if kind == "curve" else sign == was):
            raise LayoutError(f"this {kind} was on screen a moment ago, was cleared, and is now built again. Keep it on the stage: "
                              "goal() empties the finished lines and lifts the current one, section() changes the title and keeps the line and the graph")

    # ---- text that moves by itself -----------------------------------------------------------
    def _enter(self, mob, parts=None, shift=ORIGIN, seconds=0.4, lag=0.0):
        rows = [(p, p.copy().shift(-np.array(shift)).set_opacity(0), p.copy()) for p in (parts or [mob])]
        self._fades.append(_Fade(mob, rows, seconds, lag))
        self.add(mob)

    def _finish(self, mob):
        """Ends the entrance of this object now, so that another animation can take it."""
        for f in [f for f in self._fades if f.mob is mob]:
            f.step(f.total)
            mob.clear_updaters()
            self._fades.remove(f)

    def _leave(self, mob, shift=ORIGIN, seconds=0.25):
        self._finish(mob)
        self._fades.append(_Fade(mob, [(mob, mob.copy(), mob.copy().shift(shift).set_opacity(0))], seconds, out=True))

    def _sweep(self, force=False):
        """Lets go of text that has finished moving."""
        for f in list(self._fades):
            if force or f.left < 1 / config.frame_rate:
                f.step(max(f.left, 1e-9))
                f.mob.clear_updaters()
                self._fades.remove(f)
                if f.out:
                    self.remove(f.mob)

    def _read(self):
        """Waits until the words on screen have been up long enough to be read."""
        left, self._read_until = self._read_until - self.clock, 0.0
        if left > 0.05:
            self.wait(left)

    def _gate(self, row=True):
        """The start of a step. New words start together with it. Without new words, the old ones are read to the end first;
        a step that writes a new row takes their place, so they leave."""
        if self._new is None:
            if self._new_card is None:
                self._read()
            if row:
                self._drop_words()
                if self._new_card is None and not self._card_pinned:
                    self._drop_card()

    def _leaving(self, stay):
        """FadeOuts for everything on screen that is not part of `stay`."""
        keep = {id(f) for m in stay if m is not None for f in m.get_family()} | {id(f) for q in self._fades for f in q.mob.get_family()}
        out = []
        for m in self.mobjects:
            pts = m.family_members_with_points()
            rest = [f for f in pts if id(f) not in keep]
            if rest:
                out += [FadeOut(m)] if len(rest) == len(pts) else [FadeOut(f) for f in rest]
        return out

    def warn(self, msg): self.warnings.append(f"[{self.clock:5.1f}s] {msg}")

    # In check mode nothing is encoded: each animation is sampled at its middle and jumped to its end.
    def play(self, *anims, **kw):
        self._flush()
        self._sweep()
        if not self._sketch:
            super().play(*anims, **kw)
            self.clock = self.renderer.time
            return
        shot = getattr(self, "_mid", None)
        self.compile_animation_data(*anims, **kw)
        for a in self.animations:
            a._setup_scene(self)
            a.begin()
        total = float(np.max([a.run_time for a in self.animations]))
        for frac in ((0.5, 1.0) if shot else (1.0,)):
            for a in self.animations:
                a.update_mobjects(total * frac)
                a.interpolate(min(1.0, frac * total / max(a.run_time, 1e-6)))
            self.update_mobjects(total * (0.5 if shot else 1.0))
            if frac < 1:
                self._snap(shot)
        for a in self.animations:
            a.finish()
            a.clean_up_from_scene(self)
        self.clock += total

    def remove(self, *mobjects):
        """Also removes parts that an animation has pulled out of their group."""
        return super().remove(*{id(f): f for m in mobjects for f in m.get_family()}.values())

    def wait(self, duration=1.0, **kw):
        self._flush()
        self._sweep()
        moving = max((f.left for f in self._fades), default=0.0)
        if 0 < moving < duration - 0.1:            # after the text has landed, nothing moves and one frame is enough
            self._still(moving, **kw)
            self._sweep()
            duration -= moving
        self._still(duration, **kw)

    def _still(self, duration, **kw):
        if self._sketch:
            self.update_mobjects(duration)
            self.clock += duration
        else:
            super().wait(max(duration, 1.5 / config.frame_rate), **kw)
            self.clock = self.renderer.time

    def _snap(self, label):
        cam = self.camera
        cam.reset()
        cam.capture_mobjects(self.mobjects)
        self._shot_dir.mkdir(parents=True, exist_ok=True)
        f = self._shot_dir / f"{type(self).__name__}_{len(self.shots):03d}.png"
        from PIL import Image
        Image.fromarray(cam.pixel_array).convert("RGB").save(f)
        self.shots.append(dict(file=str(f), t=round(self.clock, 1), label=label))

    @contextlib.contextmanager
    def middle(self, label):
        """Animations played inside also get a picture of their half-way point in check mode."""
        self._mid = label
        try:
            yield
        finally:
            self._mid = None

    def snap(self, label="now"):
        """Adds a picture of this moment to the check sheet. No effect in the video."""
        if self._sketch:
            self._snap(label)

    def pause(self, sec=1.0): self.wait(sec * self.pace)

    def done(self, kind, shown="", status="n/a", note=""):
        """Marks the end of a step: checks the layout and records it in the report."""
        self.steps.append(dict(n=len(self.steps) + 1, t=round(self.clock, 1), kind=kind, shown=shown, status=status,
                               note=note, words=self.words.text if self.words else ""))
        self.audit()
        if self._sketch:
            self._snap(f"{kind} [{status}]" if status != "n/a" else kind)

    # ---- layout ------------------------------------------------------------------------------
    def fit(self, mob, zone="main", what="object", min_scale=T.EQ_MIN_SCALE, center=True):
        """Shrinks mob if needed and puts it in the middle of a zone."""
        z = self.zones.get(zone) if isinstance(zone, str) else zone
        if z is None:
            raise LayoutError(f"layout '{self.layout}' has no '{zone}' zone")
        k = min(1.0, z.w / max(mob.width, 1e-6), z.h / max(mob.height, 1e-6))
        if k < min_scale:
            raise LayoutError(f"{what} is {mob.width:.1f}x{mob.height:.1f} but zone '{zone}' is {z.w:.1f}x{z.h:.1f}. "
                              f"It would shrink to {k:.0%} and be unreadable on a phone. Split the line, or name a long "
                              f"sub-expression with one letter.")
        if k < 1:
            mob.scale(k)
        if center:
            mob.move_to(z.center)
        return mob

    @staticmethod
    def _extent(mob):
        """x0, x1, y0, y1 of what can be seen of an object; parts that are fully transparent do not count."""
        pts = [f.points for f in mob.get_family() if len(f.points) and
               (not isinstance(f, VMobject) or f.get_fill_opacity() > 0 or (f.get_stroke_opacity() > 0 and f.get_stroke_width() > 0))]
        if not pts:
            return 0.0, 0.0, 0.0, 0.0
        q = np.concatenate(pts)
        return q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()

    @classmethod
    def _touches(cls, name, mob, box, pad=0.04):
        """True when an object on screen covers part of the box (x0, x1, y0, y1). A graph covers only its lines and labels, not the
        empty space between them, so a note can stand inside it."""
        x0, x1, y0, y1 = box
        a0, a1, b0, b1 = cls._extent(mob)
        if min(x1, a1) - max(x0, a0) < pad or min(y1, b1) - max(y0, b0) < pad:
            return False
        if name != "graph":
            return True
        for f in mob.get_family():
            if len(f.points) < 4 or not isinstance(f, VMobject) or not (f.get_fill_opacity() > 0 or (f.get_stroke_opacity() > 0 and f.get_stroke_width() > 0)):
                continue
            q = f.points[:len(f.points) // 4 * 4].reshape(-1, 4, 3)
            t = np.linspace(0, 1, 50 if len(q) < 5 else 4)[:, None, None]
            p = ((1 - t) ** 3 * q[:, 0] + 3 * (1 - t) ** 2 * t * q[:, 1] + 3 * (1 - t) * t ** 2 * q[:, 2] + t ** 3 * q[:, 3]).reshape(-1, 3)
            if ((p[:, 0] > x0 - pad) & (p[:, 0] < x1 + pad) & (p[:, 1] > y0 - pad) & (p[:, 1] < y1 + pad)).any():
                return True
        return False

    def _blocks(self):
        """(name, object) for everything that is on screen now and must not be covered."""
        blocks = [("title", self._name), ("goal", self._aim), ("words", self.words), ("card", self.card), ("equation", self.eq), ("notes", self.notes)]
        blocks += [("line", p) for r in self.rows for p in r] + [("matrix", getattr(self, "mat", None)), ("log", getattr(self, "log", None))]
        blocks += [("graph", p) for p in getattr(self, "plots", [])] + list(getattr(self, "extras", []))
        on = {id(f) for r in self.mobjects for f in r.get_family()}
        return [(n, m) for n, m in blocks if m is not None and m.width > 0 and any(id(f) in on for f in m.get_family())]

    def audit(self):
        """Warns about overlaps and things off screen."""
        live = self._blocks()
        ex, ey = T.W / 2 - 0.12, T.H / 2 - 0.12
        for i, (n, m) in enumerate(live):
            x0, x1, y0, y1 = self._extent(m)
            if x0 < -ex or x1 > ex or y0 < -ey or y1 > ey:
                self.warn(f"{n} leaves the screen: x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f}")
            for n2, m2 in live[i + 1:]:
                if n == n2 == "line" or ("notes" in (n, n2) and not {n, n2} & {"words", "line", "title", "goal"}):
                    continue
                a0, a1, b0, b1 = self._extent(m2)
                dx, dy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
                if "graph" in (n, n2) and {n, n2} & {"words", "card"}:
                    g, box = (m, (a0, a1, b0, b1)) if n == "graph" else (m2, (x0, x1, y0, y1))
                    if not self._touches("graph", g, box, 0.0):
                        continue
                if dx > 0.05 and dy > 0.05:
                    self.warn(f"{n} overlaps {n2} by {dx:.2f}x{dy:.2f}")

    def track(self, name, mob):
        """Include a hand-made object in the overlap check."""
        self.extras = getattr(self, "extras", []) + [(name, mob)]
        return mob

    # ---- words -------------------------------------------------------------------------------
    def _he(self, text, **kw):
        for problem in lint(text):
            self.warn(problem)
        return He(text, palette=self.colors, **kw)

    def _sentence(self, text, size, width, max_lines=2, **kw):
        """One or two lines of about equal length, with no single word left over."""
        m = self._he(text, size=size, width=width, max_lines=max_lines, **kw)
        if len(m.lines) > 1:
            for k in (0.55, 0.62, 0.7, 0.8, 0.9):
                with contextlib.suppress(LayoutError):
                    m = He(text, size=size, width=width * k, max_lines=len(m.lines), palette=self.colors, **kw)
                    break
        return m

    def say(self, text, at=None, hold=None):
        """A short sentence next to what it is about. It writes itself while the next animation already runs: under the line that
        the next step writes, or under the graph when the next thing to move is the graph.
        at: a part name, a point such as D.at(x, y), or an object; the words then stand right beside it.
        They stay long enough to read (or `hold` seconds) before anything replaces them."""
        self._flush()
        self._read()
        self._drop_words()
        if not self._card_pinned:
            self._drop_card()
        z = self.zones.get("words") or self.zones["main"]
        n = len(plain(text).split())
        if n > T.MAX_WORDS:
            self.warn(f"{n} words in one sentence; the viewer reads instead of watching. Mark the operation, and keep only the reason: {text}")
        w = self._sentence(text, T.WORDS_SIZE, z.w - 0.2, 4 if z.w < 4.5 else 2, color=T.SOFT) if at is None else self._sentence(text, 30, 3.7, 3, color=T.SOFT)
        w.at, w.raw = at, text
        w.hold = hold if hold is not None else (reading_time(text) * 1.1 + 0.2) * self.pace
        self._new = w
        return w

    def why(self, text=None, tex=None, pin=False, head=None):
        """The rule that a step uses, on a small card beside the words. Parts named in tex can fly from it into the equation.
        For a condition such as m != 0 use cond= on the step; it needs no card."""
        self._flush_card()
        if self._new is None:
            self._read()
        self._drop_card()
        room = self.zones["main"].w - 0.6
        inside = VGroup()
        if head:
            inside.add(He(head, size=24, color=T.FOCUS, weight="BOLD", width=room, max_lines=1))
        eq = None
        if tex:
            eq = Eq(tex, size=50, colors=self.colors)
            if eq.width > room:
                if room / eq.width < 0.5:
                    raise LayoutError(f"the card formula is too wide ({eq.width:.1f} for {room:.1f}): {tex}")
                eq.scale(room / eq.width)
            inside.add(eq)
        if text:
            inside.add(self._sentence(text, T.CARD_SIZE, room, color=T.SOFT))
        inside.arrange(DOWN, buff=0.24)
        panel = RoundedRectangle(width=inside.width + 0.6, height=inside.height + 0.42, corner_radius=0.18, stroke_color=T.FOCUS, stroke_width=2,
                                 stroke_opacity=0.6, fill_color=T.PANEL, fill_opacity=1).move_to(inside)
        c = VGroup(panel, inside)
        c.eq, c.pin = eq, pin
        c.hold = ((reading_time(text) * 0.7 if text else 0.6) + (1.6 if tex else 0)) * self.pace
        self._new_card = c
        return c

    def unpin(self): self._card_pinned = False

    def _drop_words(self):
        if self.words is not None:
            self._leave(self.words, shift=UP * 0.12)
            self.words = None

    def _drop_card(self):
        if self.card is not None:
            self._leave(self.card)
            self.card = self.card_eq = self._card_look = None
            self._card_pinned = False

    def hush(self):
        """The words leave once they were read."""
        self._flush()
        self._read()
        self._drop_words()

    def _need(self):
        """Height that waiting words and a waiting card will take under a line."""
        return sum(m.height + UNDER for m in (self._new, self._new_card) if m is not None and getattr(m, "at", None) is None)

    def _spot(self, where):
        """(zone, top edge) for words about the "eq" or the "graph". None: whatever is about to move."""
        z, strip, mat = self.zones["main"], self.zones.get("words"), getattr(self, "mat", None)
        if where is None:
            where = "graph" if strip is not None and (getattr(self, "plots", []) or mat is not None) else "eq"
        if where == "graph" and strip is not None:
            if mat is not None and not T.WIDE:
                return z, mat.get_bottom()[1] - 0.4
            return strip, strip.y1
        if self.eq is not None:
            low = min([self.eq.get_bottom()[1]] + [n.get_bottom()[1] for n in self.notes])
            return z, low - UNDER
        if mat is not None:
            return z, mat.get_bottom()[1] - 0.4
        return z, z.start + 0.6

    def _flush(self, where=None, top=None, about=None):
        """Puts waiting words and a waiting card on screen, in the background. Called by whatever moves next."""
        w, c = self._new, self._new_card
        if w is None and c is None:
            return
        self._new = self._new_card = None
        mat = getattr(self, "mat", None)
        over = top is None and where is None and mat is not None and self.eq is None and not T.WIDE
        if over:                                         # words above the matrix, because numbers fly below it
            z = self.zones["main"]
            y = mat.get_top()[1] + 0.3 + (w.height if w is not None else 0)
        else:
            z, y = self._spot(where) if top is None else (self.zones["main"], top)
        if w is not None:
            if w.at is not None:
                self._beside(w)
            else:
                w.move_to([z.center[0], y - w.height / 2, 0])
                y -= w.height + 0.34
                if about is None:
                    about = self.eq.get_y() if z is self.zones["main"] and self.eq is not None else z.y1 + 2.5 if z is self.zones.get("words") else None
            self.said.append(dict(t=round(self.clock, 1), text=w.text, n=len(w.text.split()), far=round(abs(w.get_y() - about), 2) if about is not None else 0))
            words = w.words()
            self._enter(w, words + [m for m in w if m not in w.lines], RIGHT * 0.12, min(0.9, 0.3 + 0.05 * len(words)), lag=0.12)
            self.words = w
            self._read_until = max(self._read_until, self.clock) + w.hold
        if c is not None:
            z = self.zones["main"]
            y = c.height + z.y0 if c.pin else mat.get_bottom()[1] - 0.5 if over else y
            c.move_to([z.center[0], y - c.height / 2, 0])
            if c.get_bottom()[1] < z.y0 - 0.05:
                raise LayoutError("no room for the card under the words; shorten it, or set the next goal(), which empties the page and keeps the line")
            self.card, self.card_eq, self._card_pinned = c, c.eq, c.pin
            self._card_look = c.eq.copy() if c.eq else None        # as it will look when it has landed
            self._enter(c, shift=UP * 0.15, seconds=0.45)
            self._read_until = max(self._read_until, self.clock) + c.hold

    def _flush_card(self):
        if self._new_card is not None:
            self._flush()

    def _beside(self, w):
        """Words next to a point, with a thin line to it."""
        at = w.at
        p = Dot(np.array(at, float), radius=0.05) if isinstance(at, (np.ndarray, list, tuple)) and np.isscalar(at[0]) else self.pick(at)
        try:
            d = self._free_spot(w, p, gap=0.55)
        except LayoutError:                              # the same words, narrower
            slim = self._sentence(w.raw, 30, 2.4, 4, color=T.SOFT)
            d = self._free_spot(slim, p, gap=0.55)
            w.lines, w.submobjects = slim.lines, slim.submobjects
        a = p.get_edge_center(d) + 0.1 * d
        b = w.get_edge_center(-d) - 0.1 * d
        b[0 if d[1] else 1] = min(max(a[0 if d[1] else 1], w.get_left()[0] + 0.1 if d[1] else w.get_bottom()[1]), w.get_right()[0] - 0.1 if d[1] else w.get_top()[1])
        if np.linalg.norm(b - a) > 0.15:
            w.add(Line(b, a, color=T.DIM, stroke_width=2.5))

    def _new_page(self, eq=None):
        """Animations that empty the page around the current line: the finished lines leave upwards, and the line rises to the top in its
        own colours. Returns (animations, the line as it will stand)."""
        z, eq = self.zones["main"], eq if eq is not None else self.eq
        to = self.fit(eq.copy().restore_colors(), "main", "the formula", center=False)
        self._seat(to, min(z.start, z.y1 - to.height / 2))
        d = to.get_center() - eq.get_center()
        out = [FadeOut(r, shift=np.array([0, 0.5, 0]), rate_func=_early) for r in self.rows]
        out += [FadeOut(self.notes, rate_func=_early)] if len(self.notes) else []
        same = np.linalg.norm(d) < 0.01 and abs(to.width - eq.width) < 0.01 and all(a.get_fill_color() == b.get_fill_color() for a, b in zip(eq, to))
        self.rows, self.notes = [], VGroup()
        return out + ([] if same else [Transform(eq, to, rate_func=_late)]), to

    def goal(self, text, history=False):
        """Why the next moves are made: "לבודד את $v$". It is read where the work happens, then rises to its place on top and stays
        there until result() ticks it off or another goal replaces it.
        In the middle of a derivation the stage is not cleared: the finished lines leave, and the current line rises to the top and goes on
        from there. history=True keeps the finished lines too."""
        self._flush()
        self._read()
        self._drop_words()
        if not self._card_pinned:
            self._drop_card()
        t = self._sentence(text, 46, T.GOAL.w - 0.9, weight="MEDIUM")
        ring = VGroup(Circle(radius=0.2, color=T.MOVE, stroke_width=5), Dot(radius=0.08, color=T.MOVE))
        g = VGroup(ring.next_to(t.lines[0], RIGHT, buff=0.24), t)
        k = min(33 / 46, (T.GOAL.h if len(t.lines) == 1 else T.GOAL.h + 0.35) / g.height)
        home = g.copy().scale(k).move_to(T.GOAL.center)
        self._first.setdefault("goal", t.text)
        page = []
        if self.eq is None and not self._stage_busy():
            g.move_to([0, 0.4 if T.WIDE else 1.2, 0])
        else:
            z, y = self._spot("eq" if self.eq is not None else None)
            if self.eq is not None and not history:
                page, to = self._new_page()
                y = to.get_bottom()[1] - UNDER
            g.scale(min(1, z.w / g.width)).move_to([z.center[0], y - g.height / 2, 0])
        self.said.append(dict(t=round(self.clock, 1), text=t.text, n=len(t.text.split()), far=0))
        if page:
            with self.middle("goal: page empties"):
                self.play(*page, FadeIn(g, scale=0.85, rate_func=_last), run_time=1.3)
        else:
            self.play(FadeIn(g, scale=0.85), run_time=0.45)
        self.pause(reading_time(text) * 0.75)
        self.done("goal")
        if self._aim is not None:
            self._leave(self._aim)
        self._fades.append(_Fade(g, [(g, g.copy(), home)], 0.7))
        self._aim = g

    def reached(self):
        """The goal on top gets a green tick."""
        if self._aim is None or getattr(self._aim, "met", False):
            return
        self._finish(self._aim)
        ring = self._aim[0]
        end = VGroup(ring[0].copy().set_stroke(T.NEW).set_fill(T.NEW, 0.25), ring[1].copy().set_opacity(0))
        self._fades.append(_Fade(ring, [(ring, ring.copy(), end)], 0.4))
        s = ring.height
        tick = VMobject(stroke_color=T.NEW, stroke_width=5).set_points_as_corners([ring.get_center() + s * np.array(p) for p in ((-0.24, 0, 0), (-0.06, -0.2, 0), (0.28, 0.24, 0))])
        self._aim.add(tick)
        self._aim.met = True
        self._fades.append(_Fade(tick, [(tick, tick.copy().set_opacity(0), tick.copy())], 0.4))

    def _stage_busy(self):
        return bool(self.rows or getattr(self, "plots", []) or getattr(self, "mat", None) is not None or getattr(self, "extras", []))

    # ---- the page ------------------------------------------------------------------------------
    def make(self, tex, sym=None, size=None):
        e = Eq(tex, size=size or T.EQ_SIZE * self.big, sym=sym, colors=self.colors)
        return self.fit(e, "main", f"'{e.latex.strip()}'", center=False)

    def _seat(self, e, y, under=None):
        """Puts a line on the page. Its = stands below the = of the line above, so that the eye sees what changed sides."""
        z = self.zones["main"]
        x = z.center[0]
        e.move_to([x, y, 0])
        a, b = under.relation() if under is not None else None, e.relation()
        if a is not None and b is not None:
            x = min(max(x + a - b, z.center[0] - 2), z.center[0] + 2)
        if under is None:                                    # leaves the end of the line to the mark
            x = min(x, z.x1 - MARK_ROOM - e.width / 2)
        x = min(max(x, z.x0 + e.width / 2), z.x1 - e.width / 2)
        return e.move_to([x, y, 0])

    def _mark(self, op, cond):
        """The note at the end of a line: what is done to it, and under that the condition that allows it."""
        g = VGroup()
        if op:
            g.add(He(op, size=30, color=T.MOVE, weight="MEDIUM", width=2.7) if HEB.search(op) else Eq((r"" if re.search(r"=|\\to\b", op) else r"\big/\;") + op.strip("$"), size=T.MARK_SIZE, color=T.MOVE))
        if cond:
            g.add(He(cond, size=28, color=T.FOCUS, width=2.7, palette=self.colors) if HEB.search(cond) else Eq(cond.strip("$"), size=36, color=T.FOCUS))
        for m in g:
            m.scale(min(1, 3.2 / m.width))
        return g.arrange(DOWN, buff=0.15, aligned_edge=RIGHT) if len(g) else None

    def _place_mark(self, A, mark):
        """The mark stands at the end of the line. Returns how far the line slides to make room, and the extra height it takes below."""
        z = self.zones["main"]
        k = (z.w - A.width - 0.35) / mark.width
        if 0.75 < k < 1:                          # a tall fraction in the mark: a little smaller, but on the same line
            mark.scale(k - 1e-3)
        free, want = z.x1 - A.get_right()[0], mark.width + 0.35
        y = A.get_y()
        if A.width + want <= z.w:
            dx = min(0.0, free - want)
            x = min(z.x1, A.get_right()[0] + dx + 1.0 + mark.width)            # close to the line, and never past the edge
            mark.shift(np.array([x - mark.get_right()[0], y - mark[0].get_y(), 0]))
            return dx, max(0.0, A.get_bottom()[1] - mark.get_bottom()[1] - 0.25)
        mark.arrange(LEFT, buff=0.4)
        mark.move_to([z.x1 - mark.width / 2, A.get_bottom()[1] - 0.12 - mark.height / 2, 0])
        return 0.0, mark.height + 0.05

    def _raise(self, d, *more, dx=0.0):
        """Animations that scroll the page up by d (and sideways by dx). Lines that pass its top edge fade out."""
        if d < 0.02 and not dx:
            return []
        z, out, stay = self.zones["main"], [], []
        for r in self.rows:
            if r.get_top()[1] + d > z.y1 + 0.02:
                out.append(FadeOut(r, shift=np.array([dx, d, 0.0])))
            else:
                stay.append(r)
        self.rows = stay
        return out + [m.animate.shift(np.array([dx, d, 0.0])) for m in [*stay, *more]]

    def _clear_above(self, mob):
        """Moves the finished lines up when something is about to be drawn above the live line."""
        if self.rows:
            d = mob.get_top()[1] + 0.15 - self.rows[-1].get_bottom()[1]
            anims = self._raise(d)
            if anims:
                self.play(*anims, run_time=0.35)

    def _next_place(self, A, B, extra=0.0, keep=True):
        """(y of the next line, how far the page must scroll) so that the line and the words under it fit."""
        z = self.zones["main"]
        y = A.get_y()
        if keep:
            y -= max(1.12, A.height / 2 + GAP + B.height / 2) + extra
        elif self.rows:
            y = min(y, self.rows[-1].get_bottom()[1] - 0.35 - B.height / 2)
        low = z.y0 + (self.card.height + 0.2 if self._card_pinned and self.card is not None else 0)
        up = max(0.0, z.floor - y if keep else 0.0, low - (y - B.height / 2 - self._need()))
        if y + up + B.height / 2 > z.y1:
            raise LayoutError(f"the line, its words and its card do not fit on the page; shorten the card: {B.latex}")
        return y, up if up > 0.02 else 0.0

    def show(self, tex, sym=None, below=False, glide=None):
        """Puts a new formula on the page. It is a starting point, so it is not compared to anything. The page is emptied first.
        below=True: it is written under what is there. If it looks much like the line before it, or one contains the other, only the difference changes
        (glide=False: always write it anew)."""
        old = self.eq
        if old is not None and not below and glide is not False and bare(strip_tags(tex)) == bare(old.latex):
            return self.retag(tex, sym)
        e = self.make(tex, sym)
        alike = old is not None and _related(old.classes, e.classes)
        alike = not below and (alike if glide is None else (glide and old is not None))
        self._gate(row=not alike)
        z, notes = self.zones["main"], [FadeOut(self.notes)] if len(self.notes) else []
        self.notes = VGroup()
        if alike:
            self._seat(e, self._next_place(old, e, keep=False)[0], old)
            self._flush(top=e.get_bottom()[1] - UNDER, about=e.get_y())
            anim, movers = plan(old, e).animate(1.2)
            self.remove(old)
            with self.middle("show ..."):
                self.play(anim, *notes)
            self.remove(movers, *movers)
            self.add(e)
        else:
            if below and old is not None:
                y, up = self._next_place(old, e)
                self._seat(e, y + up)
                self._flush(top=e.get_bottom()[1] - UNDER, about=e.get_y())
                moves = self._raise(up, old) + notes
                if moves:
                    self.play(*moves, run_time=0.4)
                self.play(*[g.animate.set_color(_past(old.base[i])) for i, g in enumerate(old)], run_time=0.25)
                self.rows.append(VGroup(old))
            else:
                gone = [FadeOut(r) for r in self.rows] + notes + ([FadeOut(old)] if old is not None else [])
                self.rows = []
                for kind, sign in (("line", bare(e.latex)), ("matrix", entries(e.latex))):
                    if sign:
                        self._enters(kind, sign)
                self._seat(e, min(z.start, z.y1 - e.height / 2))
                self._flush(top=e.get_bottom()[1] - UNDER, about=e.get_y())
                if gone:
                    self.play(*gone, run_time=0.3)
            self.play(LaggedStart(*[FadeIn(g, shift=UP * 0.12) for g in e], lag_ratio=0.06), run_time=min(1.6, 0.5 + 0.04 * len(e)))
        self.eq = e
        self.pause(0.5)
        self.done("show", e.latex.strip())
        return e

    def retag(self, tex, sym=None):
        """The same line with other part names, for the steps that come next. Nothing moves."""
        old = self.eq
        if old is None or bare(strip_tags(tex)) != bare(old.latex):
            raise ValueError("retag() needs the formula that is on screen now, with other @names")
        self._gate(row=False)
        e = Eq(tex, size=T.EQ_SIZE * self.big, sym=sym if sym is not None else old.sym, colors=self.colors)
        e.scale(old.width / e.width).move_to(old)
        now = [g.get_fill_color() for g in old]
        tint = [(g, e.base[i]) for i, g in enumerate(e) if len(now) == len(e) and now[i] != e.base[i]]
        for g, c in zip(e, now):
            g.set_color(c)
        self.remove(old)
        self.add(e)
        self.eq = e
        if tint:
            self.play(*[g.animate.set_color(c) for g, c in tint], run_time=0.3)
        return e

    def _check(self, A, B, check, why_not):
        """(status, note, factors that must not be zero)"""
        if check is False:
            if not why_not:
                raise MathError(f"check=False needs because='...' saying how you know this step holds: {B.latex}")
            return "by hand", why_not, []
        a, b = verify.form(A.sym) or A.latex, verify.form(B.sym) or B.latex
        st, note = verify.compare(a, b, var=self.var, one_way=(check == "implies"), positive=self._above)
        if st == "failed":
            raise MathError(f"{type(self).__name__}, step {len(self.steps) + 1}: this step is wrong.\n   {A.latex.strip()}\n"
                            f"-> {B.latex.strip()}\n   {note}\nFix the line. If it is right but one-directional use "
                            f"check='implies'; if the parser misread it pass sym=<sympy expression>.")
        return st, note, verify.domain_change(a, b)

    def _condition(self, cond, lost):
        """What to write under the mark. None: work it out, and say each condition once in a scene. False: nothing."""
        if cond is False:
            return None
        if cond is None:
            new = [t for t in (sp.latex(f) for f in lost) if t not in self._known]
            cond = r",\ ".join(rf"{t}\neq 0" for t in new[:2]) or None
        if cond:
            self._known.update(re.sub(r"\s*(\\neq?|[<>]).*", "", c).strip() for c in cond.replace("$", "").split(r",\ "))
        return cond

    def morph(self, to, kind="morph", op=None, cond=None, sym=None, check="auto", because="", run_time=1.5, keep=True, lead=None, tail=True, **how):
        """The general step: the current line becomes `to`, one row lower; parts with equal names travel.
        op: the mark at the end of the line, as LaTeX (r"\\cdot 2") or two Hebrew words. cond: the condition under it.
        keep=False: the line changes in place and leaves no copy behind."""
        if self.eq is None:
            raise ValueError("call show() before the first step")
        self._gate(row=keep)
        A, B = self.eq, self.make(to, sym)
        self._above |= set(re.findall(r"([A-Za-z](?:_\{?\w+\}?)?)\s*>\s*0", cond or ""))
        status, note, lost = self._check(A, B, check, because)
        cond = self._condition(cond, lost)
        if lost:
            hidden = [str(f) for f in lost if sp.latex(f) not in self._known]
            note = (note + "; " if note else "") + ("needs " + ", ".join(f"{f} != 0" for f in hidden) + " and it is not on screen" if hidden else "condition shown")
        mark = self._mark(op, cond)
        dx, extra = self._place_mark(A, mark) if mark is not None else (0.0, 0.0)
        y, up = self._next_place(A, B, extra, keep)
        first = [FadeOut(self.notes)] if len(self.notes) else []
        self.notes = VGroup()
        slid = A.copy().shift([dx, up, 0])
        self._seat(B, y + up, slid)
        # The page slides as one piece, so that the = signs stay under each other: for the mark of this line, and for the next one
        z, lefts = self.zones["main"], [r.get_left()[0] for r in self.rows if r.get_top()[1] + up <= self.zones["main"].y1 + 0.02]
        over = max(0.0, B.get_right()[0] + MARK_ROOM - z.x1)
        s = -min(over, max(0.0, min([slid.get_left()[0], B.get_left()[0]] + [x + dx for x in lefts]) - z.x0))
        B.shift([s, 0, 0])
        whole = all(x + dx + s >= z.x0 - 0.02 for x in lefts)
        dx += s
        if mark is not None:
            mark.shift([s, 0, 0])
        first += self._raise(up, dx=dx if whole else 0.0)
        if dx or up:
            first.append(A.animate.shift([dx, up, 0]))
        fresh = self._new_card is not None
        self._flush(top=B.get_bottom()[1] - UNDER, about=B.get_y())
        if mark is not None:
            self._enter(mark.shift(UP * up), shift=LEFT * 0.2, seconds=0.35)
        if first:
            self.play(*first, run_time=0.4)
        plainly = A.copy().restore_colors()
        marks = lead(A) if lead else None
        if fresh and self.card is not None:        # the rule is seen before it is used
            self.pause(1.3)
        elif mark is not None and not lead:
            self.wait(0.55)
        color = how.pop("color", T.MOVE)
        for n in how.pop("colored", ()):
            if B.has(n):
                B[n].set_color(color)
        out_of = how.pop("born", None)
        if out_of and mark is not None:
            how["born"] = {n: mark[0] for n in out_of}
            how.pop("drop", None)
        P = plan(A, B, extra=self._card_look, **how)
        self.remove(A)
        side = []
        if mark is not None:
            self._finish(mark)
        if keep:
            left = VGroup(*A.submobjects).copy()
            gone = {i for n in how.get("gone", ()) for o in A.indices(n) for i in o}
            for i, g in enumerate(plainly):
                g.set_color(_past(T.CANCEL if i in gone else A.base[i]))
            row = VGroup(left, *([marks] if marks is not None else []), *([mark] if mark is not None else []))
            self.add(row)
            side = [Transform(left, VGroup(*plainly.submobjects))]
            side += [marks.animate.set_color(_past(T.CANCEL))] if marks is not None else []
            side += [m.animate.set_color(_past(c, 0.35)) for m, c in zip(mark, [T.MOVE, T.FOCUS] if op else [T.FOCUS])] if mark is not None else []
        else:
            side = [FadeOut(m) for m in (mark, marks) if m is not None]
        anim, movers = P.animate(run_time)
        with self.middle(f"{kind} ..."):
            self.play(anim, *side, run_time=run_time)
        self.remove(movers, *movers)
        if keep:
            self.rows.append(row)
            self.add(row)
        self.add(B)
        self.eq = B
        if tail:
            self._settle(B)
        self.done(kind, B.latex.strip(), status, note)
        return B

    def _settle(self, B, hold=0.45):
        self.pause(hold)
        if any(g.get_fill_color() != B.base[i] for i, g in enumerate(B)):
            self.play(*[g.animate.set_color(B.base[i]) for i, g in enumerate(B)], run_time=0.35)

    def _lift(self, names, color, scale=1.12):
        def lead(A):
            occ = [o for n in names for o in A.occurrences(n)]
            self.play(*[o.animate.set_color(color).scale(scale) for o in occ], run_time=0.4)
            self.pause(0.2)
        return lead

    # ---- named steps ---------------------------------------------------------------------------
    def _both_sides_mark(self, name, tex, other=""):
        """The mark of an operation on both sides, read from the part that carries it: +3 on one side, -3 on the other."""
        t = (tag_text(tex, name) or [""])[0]
        if under_bar(tex, name) and not under_bar(other, name):
            return ":" + t
        if t[:1] in ("+", "-"):
            return t
        if re.match(r"\\(cdot|times)\b", t):
            return t
        return None

    def move_across(self, names, to, op=None, **kw):
        """העברת אגף: the part lifts, flies over the = sign and lands with its new sign. The mark shows what was done to both sides."""
        n, A = _tags(names), self.eq
        if op is None:
            marks = [self._both_sides_mark(x, to, A.src) for x in n]
            if None in marks and len(n) == 1:
                t = tag_text(A.src, n[0])[0]
                marks = [rf"\cdot {t}" if under_bar(A.src, n[0]) else {"+": "-", "-": "+"}[t[0]] + t[1:] if t[:1] in ("+", "-") else None]
            op = None if None in marks else "".join(marks)
            if op is None:
                self.warn(f"which operation moves '{', '.join(n)}'? pass op=, for example op=r':m'")
        return self.morph(to, "move_across", op=op, lead=self._lift(n, T.MOVE), arcs=n, colored=n, run_time=kw.pop("run_time", 1.7), **kw)

    @staticmethod
    def _is_term(src, name):
        """True when the part is a whole term of a sum, so that it leaves by subtraction and not by division."""
        m = re.search(rf"@{name.partition('.')[0]}\{{", src)
        from .tex import _close
        before, after = src[:m.start()].rstrip()[-1:], src[_close(src, m.end()) + 1:].lstrip()[:1]
        if tag_text(src, name)[0][:1] in ("+", "-"):
            return True
        return before in ("", "=", "+", "-", "(", "{") and after in ("", "=", "+", "-", ")", "}") and (before, after) != ("{", "}")

    def cancel(self, names, to, op=None, cond=None, **kw):
        """צמצום: red strokes through the parts; they stay struck in the line above, and the next line closes the gap."""
        n, A = _tags(names), self.eq
        mid = A.relation()
        xs = [o.get_x() for x in n for o in A.occurrences(x)]
        if op is None and mid is not None and min(xs) < mid < max(xs):       # the same thing leaves both sides
            t = tag_text(A.src, n[0])[0]
            if self._is_term(A.src, n[0]):
                op = ("+" + t[1:]) if t[:1] == "-" else "-" + t.lstrip("+")
            else:
                op = ":" + t
                if cond is None and not re.fullmatch(r"[\d.\s]+", t) and t not in self._known:
                    cond = rf"{t}\neq 0"

        def lead(A):
            occ = [o for x in n for o in A.occurrences(x)]
            lines = VGroup(*[Line(o.get_corner(DOWN + LEFT) + [-0.08, -0.06, 0], o.get_corner(UP + RIGHT) + [0.08, 0.06, 0],
                                  color=T.CANCEL, stroke_width=5) for o in occ])
            with self.middle("cancel: strike"):
                self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.3), *[o.animate.set_color(T.CANCEL) for o in occ], run_time=0.7)
            self.pause(0.35)
            return lines
        return self.morph(to, "cancel", op=op, cond=cond, lead=lead, gone=n, **kw)

    def factor_out(self, name, to, op=None, **kw):
        """הוצאת גורם משותף: every copy of the factor lights up, they fly together and merge into one."""
        n = _tags(name)
        op = op if op is not None else "מכנה משותף" if under_bar(self.eq.src, n[0]) else "גורם משותף"
        return self.morph(to, "factor_out", op=op, lead=self._lift(n, T.FOCUS), arcs=n, colored=n, color=T.FOCUS,
                          run_time=kw.pop("run_time", 1.8), **kw)

    def distribute(self, name, onto, to, op=None, **kw):
        """פתיחת סוגריים: arrows from the factor to each term, then copies of it land next to them."""
        n = _tags(name)

        def lead(A):
            src = A[n[0]]
            src.set_color(T.FOCUS)
            arrows = VGroup()
            for x in _tags(onto):
                a, b = src.get_top() + UP * 0.1, A[x].get_top() + UP * 0.1
                right = b[0] > a[0]
                arrows.add(CurvedArrow(a, b, angle=-1.5 if right else 1.5, color=T.FOCUS, stroke_width=4, tip_length=0.18))
            self._clear_above(arrows)
            with self.middle("distribute: arrows"):
                self.play(LaggedStart(*[Create(x) for x in arrows], lag_ratio=0.5), run_time=0.4 + 0.4 * len(arrows))
            self.pause(0.25)
            self.play(FadeOut(arrows), run_time=0.25)
        return self.morph(to, "distribute", op=op if op is not None else "פותחים סוגריים", lead=lead, arcs=n, colored=n, color=T.FOCUS,
                          run_time=kw.pop("run_time", 1.7), **kw)

    def combine(self, names, into, to, **kw):
        """איחוד: several parts slide into one another and become the result."""
        n = _tags(names)
        return self.morph(to, "combine", lead=self._lift(n, T.MOVE, 1.06), merge={into: n}, colored=[into], color=T.NEW, **kw)

    def split(self, name, into, to, **kw):
        """פירוק: one part opens into several."""
        return self.morph(to, "split", lead=self._lift([name], T.MOVE, 1.06), split={name: _tags(into)},
                          colored=_tags(into), color=T.NEW, **kw)

    def both_sides(self, name, to, op=None, **kw):
        """פעולה על שני האגפים: the mark is written at the end of the line, and a copy of it flies into each side."""
        n = _tags(name)
        for x in n:
            if self.eq.has(x):
                raise ValueError(f"part '{x}' is already in the current line; give the added part a new name")
        if op is None:
            t = (tag_text(to, n[0]) or [""])[0]
            op = self._both_sides_mark(n[0], to) or rf"\cdot {t}"
        return self.morph(to, kw.pop("kind", "both_sides"), op=op, drop={x: DOWN * 0.9 for x in n}, born=n, colored=n, **kw)

    def expand_fraction(self, name, to, op=None, **kw):
        """הרחבת שבר: the same factor flies into the numerator and the denominator together."""
        t = (tag_text(to, _tags(name)[0]) or [""])[0]
        return self.both_sides(name, to, op=op if op is not None else rf"\cdot\tfrac{{{t}}}{{{t}}}", kind="expand_fraction", **kw)

    def substitute(self, name, to, op=None, **kw):
        """הצבה: the part is replaced on the spot. If the card shows the new value, it flies in from there."""
        n = _tags(name)
        return self.morph(to, "substitute", op=op if op is not None else "הצבה", lead=self._lift(n, T.MOVE),
                          colored=n + _tags(kw.pop("new", [])), color=T.NEW, **kw)

    def result(self):
        """Frames the final line in green and ticks off the goal."""
        self._flush("eq")
        side = min(self.eq.get_left()[0] - T.X0, T.X1 - self.eq.get_right()[0]) + 0.15       # not past the edge of the screen
        box = SurroundingRectangle(self.eq, buff=(min(0.26, side), 0.26), corner_radius=0.16, color=T.NEW, stroke_width=4, fill_color=T.NEW, fill_opacity=0.12).set_z_index(-1)
        if self.words is not None and self.words.get_top()[1] > box.get_bottom()[1] - 0.05:
            self.hush()
        self.reached()
        self.play(Create(box), self.eq.animate.set_color(T.NEW), run_time=0.8)
        self.notes.add(box)
        self.pause(1.4)
        self.done("result", self.eq.latex.strip())

    # ---- pointing --------------------------------------------------------------------------------
    def focus(self, names, color=T.FOCUS, hold=1.0):
        """Lights the named parts and dims the rest of the line."""
        self._flush("eq")
        keep = {i for n in _tags(names) for o in self.eq.indices(n) for i in o}
        self.play(*[g.animate.set_color(color) if i in keep else g.animate.set_opacity(0.3)
                    for i, g in enumerate(self.eq)], run_time=0.4)
        self.pause(hold)
        self.done("focus")

    def unfocus(self):
        self.play(*[g.animate.set_color(self.eq.base[i]).set_opacity(1) for i, g in enumerate(self.eq)], run_time=0.35)

    def label(self, name, text=None, tex=None, side="down", color=T.MOVE, index=0):
        """A brace with a short name on one part. Cleared by the next step."""
        d = DOWN if side == "down" else UP
        part = self.eq.occurrences(name)[index]
        br = Brace(part, d, buff=0.12, color=color)
        tag = self._he(text, size=30, color=color, width=5) if text else Eq(tex, size=46, color=color)
        tag.next_to(br, d, buff=0.12)
        z = self.zones["main"]
        tag.shift(RIGHT * (max(z.x0 - tag.get_left()[0], 0) + min(z.x1 - tag.get_right()[0], 0)))
        g = VGroup(br, tag)
        if side == "down":
            if self.words is not None and self._new is None:
                self.hush()
            self._flush(top=g.get_bottom()[1] - 0.3, about=self.eq.get_y())
        else:
            self._flush("eq")
            self._clear_above(g)
        self.play(FadeIn(g, shift=-0.15 * d), part.animate.set_color(color), run_time=0.5)
        self.notes.add(g)
        self.pause(0.8)
        self.done("label")
        return g

    def clear_notes(self):
        if len(self.notes):
            tinted = [(g, self.eq.base[i]) for i, g in enumerate(self.eq) if g.get_fill_color() != self.eq.base[i]] if self.eq is not None else []
            self.play(FadeOut(self.notes), *[g.animate.set_color(c) for g, c in tinted], run_time=0.3)
            self.notes = VGroup()

    def _frame(self):
        """What belongs to the screen and not to the stage."""
        return [self._name, self._bar, self._aim]

    def clear(self, *keep):
        """Empties the stage. The title and the goal stay."""
        self._flush()
        self._read()
        self._drop_words()
        self._left = self._on_stage()
        gone = self._leaving([*self._frame(), *keep])
        if gone:
            self.play(*gone, run_time=0.4)
        self.eq = self.card = self.card_eq = self._card_look = self.mat = self.log = None
        self.rows, self.notes, self.plots, self.extras, self._card_pinned = [], VGroup(), [], [], False

    def section(self, title, keep=(), layout=None, graph=True, line=True):
        """The next part of the video on the same stage: the title changes, the graph (axes, curves, body, level) stays, the current line
        rises to the top of the page, and only the finished lines, marks and words leave. line=False: the line leaves too.
        A goal that was not reached yet stays on top; a ticked one leaves.
        keep: other objects that should stay. Use it whenever the next part goes on from something on screen. Do not call it inside a loop."""
        self._flush()
        self._read()
        self._sweep(force=True)
        keep = list(keep) if isinstance(keep, (list, tuple)) else [keep]
        old, self.zones = self.zones, LAYOUTS[layout] if layout else self.zones
        self.layout = layout or self.layout
        aim = self._aim if self._aim is not None and not getattr(self._aim, "met", False) else None
        stay = [self._name, self._bar, aim, *[k for k in keep if isinstance(k, Mobject)]]
        plots = getattr(self, "plots", [])
        if not graph or repr(old.get("graph")) != repr(self.zones.get("graph")):
            plots = []
        for p in plots:
            stay += p.base()
        eq = self.eq if line or "eq" in keep else None
        mat, log = (self.mat, self.log) if line and self.mat is not None and self.zones is old else (None, None)
        self._left = self._on_stage()
        for k, stays in (("line", eq), ("matrix", eq or mat), ("curve", plots)):
            if stays:
                self._left.pop(k, None)
        anims = self._leaving([*stay, eq, mat, log])
        if eq is not None:
            self.rows, self.notes = [], VGroup()
            for a in anims:
                a.rate_func = _early
            anims += self._new_page(eq)[0]
        self._part += 1
        self.sections.append((title, round(self.clock, 2)))
        self._header(title)
        if anims:
            with self.middle("section: page empties"):
                self.play(*anims, run_time=1.0 if eq is not None else 0.45)
        ids = {id(k) for k in stay if k is not None}
        for p in plots:
            p.remove(*[m for m in p.submobjects if id(m) not in ids])
        self.plots, self.extras, self.rows, self.notes, self.eq = plots, [], [], VGroup(), eq
        self.words = self.card = self.card_eq = self._card_look = None
        self._aim = aim
        self.mat, self.log = mat, log
        self._card_pinned = False
        self._known = set()

    # ---- ready-made screens ------------------------------------------------------------------------
    def opening(self, topic, question):
        """First screen: the topic, and the question this video answers."""
        w = T.X1 - T.X0
        a = He(topic, size=74, weight="BOLD", width=w, max_lines=2)
        x0, x1 = a.get_left()[0], a.get_right()[0]
        for g in a.family_members_with_points():
            g.set_color(interpolate_color(T.FOCUS, T.ALT, (x1 - g.get_x()) / (x1 - x0)))
        b = self._sentence(question, 44, w - 0.4, 3, color=T.SOFT)
        rule = Line(RIGHT * 1.1, LEFT * 1.1, color=T.MOVE, stroke_width=6)
        VGroup(a, rule, b).arrange(DOWN, buff=0.5).move_to(UP * (0.2 if T.WIDE else 1.4))
        self.play(LaggedStart(*[FadeIn(q, shift=RIGHT * 0.3) for q in a.words()], lag_ratio=0.2), run_time=0.7)
        self.play(Create(rule), FadeIn(b, shift=UP * 0.2), run_time=0.6)
        self.wait((reading_time(topic) * 0.3 + reading_time(question) * 0.9) * self.pace)
        self.done("opening")

    def _panel_zone(self):
        """Empties the stage and returns the free area. Waiting words go on top of it, next to the panel."""
        w, self._new = self._new, None
        self.clear()
        self._left = {}                                      # a panel is new content; what was before it may come back after it
        for k in ("line", "matrix", "curve"):
            self._first.setdefault(k, None)
        z = self.zones["main"] if self.layout == "full" else T.PAGE
        top = z.y1
        if w is not None:
            self._new = w
            self._flush(top=top, about=top - 2)
            top = w.get_bottom()[1] - 0.45
        zone = T.Zone(z.x0, z.x1, z.y0, top)
        zone.said = w is not None
        return zone

    @staticmethod
    def _heart(zone, height):
        """Where the middle of a panel goes: close under the words if there are any, else a little above the middle."""
        return zone.y1 - height / 2 - min(0.15 if zone.said else 1.8, max(0.0, (zone.h - height) / 2))

    def bullets(self, items, head=None, numbered=True, kind="bullets"):
        """A right-to-left list that appears item by item. An item is text or (text, tex)."""
        z = self._panel_zone()
        rows, top, right = VGroup(), None, z.x1 - 0.85
        if head:
            top = He(head, size=46, weight="BOLD", color=T.INK, width=z.w, max_lines=1)
        for i, it in enumerate(items):
            text, tex = it if isinstance(it, (tuple, list)) else (it, None)
            c = T.CYCLE[i % len(T.CYCLE)]
            mark = VGroup(Circle(radius=0.29, stroke_width=0, fill_color=c, fill_opacity=1))
            if numbered:
                mark.add(Eq(str(i + 1), size=38, color=T.BG).move_to(mark[0]))
            else:
                mark[0].scale(0.4)
            body = self._he(text, size=38, width=right - z.x0 if not (tex and T.WIDE) else 6.6, align="right")
            body.shift(RIGHT * (right - body.get_right()[0]))
            row = VGroup(body)
            if tex:
                e = Eq(tex, size=54, colors=self.colors)
                room = right - z.x0 if not T.WIDE else 4.7
                if e.width > room:
                    e.scale(max(room / e.width, 0.6))
                if T.WIDE:
                    e.next_to(body, LEFT, buff=0.45)
                else:
                    e.next_to(body, DOWN, buff=0.3).shift(RIGHT * ((z.x0 + right) / 2 - e.get_x()))
                row.add(e)
            row.add(mark.next_to(body.lines[0], RIGHT, buff=0.27))
            rows.add(row)
        gap = 0.62 if not T.WIDE else 0.42
        total = sum(r.height for r in rows) + gap * (len(rows) - 1) + (1.15 if top else 0)
        if total > z.h:
            raise LayoutError(f"the list needs height {total:.1f} of {z.h:.1f}; use fewer or shorter items")
        y = self._heart(z, total) + total / 2
        if top is not None:
            top.move_to([z.x1 - top.width / 2, y - top.height / 2, 0])
            y -= 1.15
            self.play(FadeIn(top, shift=RIGHT * 0.2), run_time=0.4)
        for r in rows:
            r.shift(UP * (y - r.get_top()[1]))
            y -= r.height + gap
        for r, it in zip(rows, items):
            self.play(FadeIn(r, shift=RIGHT * 0.3), run_time=0.45)
            self.wait(reading_time(it if isinstance(it, str) else it[0]) * 0.8 * self.pace)
        self.track("list", rows)
        self.pause(0.6)
        self.done(kind)
        return rows

    def symbols(self, tex, legend, sym=None):
        """Takes a formula apart: one row per symbol, lighting the symbol while its meaning is read.
        legend: [("part name", "latex of the symbol", "מה זה אומר"), ...]"""
        old, z = self.zones, self.zones["main"]
        e = self.show(tex, sym)
        # Symbols hug the right edge; the words start left of the widest one, so nothing collides.
        edge, gap = z.x1 - 0.1, 0.4
        syms = [Eq(s, size=52, color=T.CYCLE[i % len(T.CYCLE)]) for i, (_, s, _) in enumerate(legend)]
        for m in syms:
            m.scale(min(1, z.w * 0.42 / m.width))
        start = edge - max(m.width for m in syms) - gap
        rows = VGroup()
        for m, (_, _, text) in zip(syms, legend):
            b = self._he(text, size=34, width=start - z.x0, align="right")
            m.move_to([edge - m.width / 2, 0, 0])
            b.shift([start - b.get_right()[0], -b.get_center()[1], 0])
            rows.add(VGroup(b, m))
        rows.arrange(DOWN, buff=0.5, center=False)
        for r in rows:
            r[1].shift(RIGHT * (edge - r[1].get_right()[0]))
            r[0].shift(RIGHT * (start - r[0].get_right()[0]))
        top = (self.words or e).get_bottom()[1] - 0.8
        room = top - z.y0
        if rows.height > room:
            if rows.height > room * 1.35:
                raise LayoutError(f"{len(legend)} symbols do not fit; explain them in two screens")
            rows.scale(room / rows.height, about_edge=UP + RIGHT)
        rows.shift(UP * (top - rows.get_top()[1]))
        for i, ((name, _, text), r) in enumerate(zip(legend, rows)):
            c = T.CYCLE[i % len(T.CYCLE)]
            src = e[name].copy().set_color(c)
            with self.middle(f"symbol {name}"):
                self.play(e[name].animate.set_color(c), FadeTransform(src, r[1]), FadeIn(r[0], shift=RIGHT * 0.2), run_time=0.8)
            self.remove(src)
            self.add(r)
            self.track(f"meaning of {name}", r[0])
            self.track(f"symbol {name}", r[1])
            self.wait(reading_time(text) * 0.8 * self.pace)
        self.zones = old
        self.done("symbols", e.latex.strip())
        return rows
