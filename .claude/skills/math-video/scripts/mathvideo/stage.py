"""Lesson: the scene every video is made of. See references/api.md for the vocabulary."""
import contextlib
import json
import os
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np
from manim import (Scene, Mobject, VMobject, smooth, FadeTransform, VGroup, RoundedRectangle, Rectangle, Line, Dot, Brace, CurvedArrow, SurroundingRectangle,
                   FadeIn, FadeOut, Create, LaggedStart, Transform, UP, DOWN, LEFT, RIGHT, ORIGIN, config)
from . import theme as T
from .theme import LAYOUTS, CAPTION, HEADER, LayoutError, MathError
from .tex import Eq
from .hebrew import He, lint, reading_time
from .morph import plan
from . import verify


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


class Lesson(Scene):
    title = ""            # short Hebrew title, top right
    layout = "derive"     # derive | wide | split | matrix | full
    pace = 1.0            # 1.2 = slower reading and longer pauses
    colors = {}           # {"part name": colour} kept for the whole scene
    var = None            # unknown to solve for when checking equations ("x")

    # ---- setup / bookkeeping -----------------------------------------------------------------
    def setup(self):
        self.camera.background_color = T.BG
        self.zones = LAYOUTS[self.layout]
        self.eq = self.card = self.caption = self.card_eq = self._card_look = None
        self.trail, self.notes, self.steps, self.warnings = [], VGroup(), [], []
        self.clock, self.shots, self._fades = 0.0, [], []
        self._read_until, self._new_words, self._stale = 0.0, False, False
        self._sketch = os.environ.get("MV_MODE") == "check"
        self._shot_dir = Path(os.environ.get("MV_SHOTS", "."))
        self._part, self._parts = int(os.environ.get("MV_INDEX", 0)), int(os.environ.get("MV_COUNT", 0))
        self.sections = [(self.title, 0.0)]
        self._name = None
        self._dots = VGroup()
        if self._parts > 1:                # the dots continue from the previous scene, and the next one lights up
            seen = max(self._part - 1, 0)
            self._dots.add(*[Dot(radius=0.06, color=T.FOCUS if i <= seen else T.EDGE) for i in range(self._parts)])
            self._dots.arrange(LEFT, buff=0.14).move_to([HEADER.x0 + self._dots.width / 2, HEADER.center[1], 0])
            self.add(self._dots)
        self._header(self.title)

    def _header(self, title):
        """Changes the title and lights the dot of this part. Runs in the background, over whatever comes next."""
        if self._name is not None:
            self._leave(self._name)
            self._name = None
        if title:
            t = He(title, size=T.TITLE_SIZE, color=T.DIM, weight="MEDIUM", width=10, max_lines=1)
            t.move_to([HEADER.x1 - 0.22 - t.width / 2, HEADER.center[1], 0])
            bar = Rectangle(width=0.07, height=0.38, stroke_width=0, fill_color=T.FOCUS, fill_opacity=1)
            bar.move_to([HEADER.x1 - 0.035, HEADER.center[1], 0])
            self._name = VGroup(t, bar)
            self._enter(self._name, seconds=0.4)
        if 0 < self._part < len(self._dots):
            d = self._dots[self._part]
            self._fades.append(_Fade(d, [(d, d.copy(), d.copy().set_color(T.FOCUS))], 0.4))

    def tear_down(self):
        """The last caption is read to its end; then the stage empties softly, so that no scene starts with a cut."""
        self._read()
        self._sweep(force=True)
        if self._part + 1 < self._parts:
            anims = self._leaving([self._dots])
            if anims:
                self.play(*anims, run_time=0.4)
        out = os.environ.get("MV_REPORT")
        if out:
            Path(out).write_text(json.dumps(dict(scene=type(self).__name__, title=self.title, duration=self.clock, sections=self.sections,
                                                 steps=self.steps, warnings=self.warnings, shots=self.shots),
                                            ensure_ascii=False, indent=1))
        super().tear_down()

    # ---- text that moves by itself -----------------------------------------------------------
    def _enter(self, mob, parts=None, shift=ORIGIN, seconds=0.4, lag=0.0):
        rows = [(p, p.copy().shift(-np.array(shift)).set_opacity(0), p.copy()) for p in (parts or [mob])]
        self._fades.append(_Fade(mob, rows, seconds, lag))
        self.add(mob)

    def _leave(self, mob, shift=ORIGIN, seconds=0.25):
        for f in [f for f in self._fades if f.mob is mob]:
            f.step(f.total)
            mob.clear_updaters()
            self._fades.remove(f)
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

    def _own_words(self):
        """Something is about to happen: after section(), the caption on screen must not be that of the part before."""
        if self._stale:
            self.warn(f'the part "{self.sections[-1][0]}" starts under the caption of the part before it: say() something first')
            self._stale = False

    def _gate(self):
        """The first step under a new caption starts with it. A further step waits until the caption was read."""
        self._own_words()
        if not self._new_words:
            self._read()
        self._new_words = False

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
                               note=note, caption=self.caption.text if self.caption else ""))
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
                              f"It would shrink to {k:.0%} and be unreadable on a phone. Split the line, name a long "
                              f"sub-expression with one letter, or use layout='wide'.")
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

    def _blocks(self):
        """(name, object) for everything that is on screen now and must not be covered."""
        blocks = [("caption", self._cap_box if self.caption is not None else None), ("card", self.card), ("equation", self.eq), ("notes", self.notes)]
        blocks += [("trail", t) for t in self.trail] + [("matrix", getattr(self, "mat", None)), ("log", getattr(self, "log", None))]
        blocks += [("graph", p) for p in getattr(self, "plots", [])] + list(getattr(self, "extras", []))
        on = {id(f) for r in self.mobjects for f in r.get_family()}
        return [(n, m) for n, m in blocks if m is not None and m.width > 0 and any(id(f) in on for f in m.get_family())]

    def audit(self):
        """Warns about overlaps and things off screen."""
        live = self._blocks()
        for i, (n, m) in enumerate(live):
            x0, x1, y0, y1 = self._extent(m)
            if x0 < -7.05 or x1 > 7.05 or y0 < -3.98 or y1 > 3.98:
                self.warn(f"{n} leaves the screen: x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f}")
            for n2, m2 in live[i + 1:]:
                if n == n2 == "trail" or ("notes" in (n, n2) and not {n, n2} & {"caption", "trail"}):
                    continue
                a0, a1, b0, b1 = self._extent(m2)
                dx, dy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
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
        return He(text, **kw)

    def say(self, text, hold=None):
        """The bottom line: what happens now, in Hebrew. It writes itself while the next animation already runs.
        It stays at least `hold` seconds (by default, long enough to read) before another caption replaces it."""
        cap = self._he(text, size=T.CAPTION_SIZE, width=CAPTION.w - 0.9, max_lines=2)
        if cap.height > 0.8:                       # two lines: make them about equally long, no single word left over
            for k in (0.55, 0.62, 0.7, 0.8, 0.9):
                with contextlib.suppress(LayoutError):
                    cap = He(text, size=T.CAPTION_SIZE, width=(CAPTION.w - 0.9) * k, max_lines=2)
                    break
        cap.text = text
        self._read()
        if self.caption is None:
            self._cap_box = RoundedRectangle(width=CAPTION.w, height=CAPTION.h, corner_radius=0.16, stroke_width=0,
                                             fill_color=T.PANEL, fill_opacity=1).move_to(CAPTION.center)
            self._enter(self._cap_box, seconds=0.25)
        else:
            self._leave(self.caption, shift=UP * 0.15)
        if self.card is not None and not getattr(self, "_card_pinned", False):
            self._leave(self.card)
            self.card = self.card_eq = self._card_look = None
        cap.move_to(CAPTION.center)
        self.caption = cap
        n = len(cap.words())
        self._enter(cap, cap.words(), RIGHT * 0.12, min(1.0, 0.3 + 0.06 * n), lag=0.12)
        self._read_until = self.clock + (hold if hold is not None else (reading_time(text) * 1.1 + 0.3) * self.pace)
        self._new_words, self._stale = True, False
        return cap

    def hush(self):
        """Removes the caption bar, to give a drawing the whole screen."""
        if self.caption is not None:
            self._read()
            self._sweep(force=True)
            self.play(FadeOut(self.caption), FadeOut(self._cap_box), run_time=0.3)
            self.caption = None

    def why(self, text, tex=None, pin=False, head="למה מותר?"):
        """The side card: which rule allows the step. It appears together with the step.
        tex may name parts that fly from the card into the equation."""
        z = self.zones.get("side")
        if z is None:
            raise LayoutError(f"layout '{self.layout}' has no place for a card")
        flat = z.w > 2.2 * z.h
        inner = z.w - 0.5
        title = He(head, size=24, color=T.FOCUS, weight="BOLD", width=inner, max_lines=1)
        body = self._he(text, size=T.CARD_SIZE, width=(inner * 0.52 if flat and tex else inner), align="right")
        eq = None
        if tex:
            eq = Eq(tex, size=46, colors=self.colors)
            room = inner * 0.44 if flat else inner
            if eq.width > room:
                if room / eq.width < 0.5:
                    raise LayoutError(f"the card formula is too wide ({eq.width:.1f} for {room:.1f}): {tex}")
                eq.scale(room / eq.width)
        words = VGroup(title, body).arrange(DOWN, buff=0.27, aligned_edge=RIGHT)
        if eq is None:
            inside = words
        elif flat:
            inside = VGroup(eq, words).arrange(RIGHT, buff=0.5)
        else:
            inside = VGroup(words, eq).arrange(DOWN, buff=0.32)
        height = inside.height + 0.45
        if height > z.h + 0.02:
            raise LayoutError(f"the card needs height {height:.1f} but has {z.h:.1f}; shorten the text: {text}")
        panel = RoundedRectangle(width=z.w, height=height, corner_radius=0.16, stroke_color=T.EDGE, stroke_width=1.5,
                                 fill_color=T.PANEL, fill_opacity=1)
        y = z.y1 - height / 2 if self.layout == "matrix" else min(z.center[1], z.y1 - height / 2)
        if self.layout == "derive":
            y = min(0.35, z.y1 - height / 2)
        panel.move_to([z.center[0], y, 0])
        inside.move_to(panel.get_center())
        words.align_to(panel, RIGHT).shift(LEFT * 0.25)
        card = VGroup(panel, words, *([eq] if eq else []))
        if self.card is not None or not self._new_words:      # after a step, the caption is read first
            self._read()
        if self.card is not None:
            self._leave(self.card)
        self.card, self.card_eq, self._card_pinned = card, eq, pin
        self._card_look = eq.copy() if eq else None        # as it will look when it has landed
        self._enter(card, shift=LEFT * 0.25, seconds=0.5)
        self._read_until = max(self._read_until, self.clock) + reading_time(text) * 0.7 * self.pace + (0.8 if tex else 0)
        self._new_words = True
        return card

    def unpin(self):
        self._card_pinned = False

    # ---- the equation --------------------------------------------------------------------------
    def make(self, tex, sym=None, size=T.EQ_SIZE):
        e = Eq(tex, size=size, sym=sym, colors=self.colors)
        return self.fit(e, "main", f"'{e.latex.strip()}'")

    def show(self, tex, sym=None, keep_trail=False, glide=None):
        """Puts a new formula on stage. It is a starting point, so it is not compared to anything.
        If it looks much like the one before it, only the difference changes (glide=False: always write it anew)."""
        self._gate()
        e, old = self.make(tex, sym), self.eq
        gone = ([] if keep_trail else self.trail) + ([self.notes] if len(self.notes) else [])
        if not keep_trail:
            self.trail = []
        self.notes = VGroup()
        alike = old is not None and SequenceMatcher(None, old.classes, e.classes, autojunk=False).ratio() >= 0.6
        if alike if glide is None else (glide and old is not None):
            anim, movers = plan(old, e).animate(1.4)
            self.remove(old)
            with self.middle("show ..."):
                self.play(anim, *[FadeOut(m) for m in gone])
            self.remove(movers, *movers)
            self.add(e)
        else:
            gone += [old] if old is not None else []
            if gone:
                self.play(*[FadeOut(m) for m in gone], run_time=0.4)
            self.play(LaggedStart(*[FadeIn(g, shift=UP * 0.12) for g in e], lag_ratio=0.06),
                      run_time=min(2.0, 0.6 + 0.05 * len(e)))
        self.eq = e
        self.pause(0.8)
        self.done("show", e.latex.strip())
        return e

    def _park(self):
        """Moves a small dim copy of the current line up into the trail."""
        z = self.zones.get("trail")
        if z is None or self.eq is None:
            return []
        c = VGroup(*[g.copy() for g in self.eq])
        k = min(0.6, z.w / self.eq.width, 0.98 / self.eq.height)
        end = c.copy().scale(k).set_color(T.DIM)
        rows, gap = [*self.trail, end], 0.2
        while len(rows) > 1 and sum(r.height for r in rows) + gap * (len(rows) - 1) > z.h - 0.05:
            rows.pop(0)
        anims = [FadeOut(t) for t in self.trail if t not in rows]
        y = z.y0 + 0.02
        for r in reversed(rows):
            at = [z.center[0], y + r.height / 2, 0]
            anims.append(r.animate.move_to(at)) if r is not end else end.move_to(at)
            y += r.height + gap
        self.add(c)
        self.trail = [r for r in rows if r is not end] + [c]
        return anims + [Transform(c, end)]

    def _check(self, A, B, check, why_not):
        if check is False:
            if not why_not:
                raise MathError(f"check=False needs because='...' saying how you know this step holds: {B.latex}")
            return "by hand", why_not
        a, b = verify.form(A.sym) or A.latex, verify.form(B.sym) or B.latex
        st, note = verify.compare(a, b, var=self.var, one_way=(check == "implies"))
        if st == "failed":
            raise MathError(f"{type(self).__name__}, step {len(self.steps) + 1}: this step is wrong.\n   {A.latex.strip()}\n"
                            f"-> {B.latex.strip()}\n   {note}\nFix the line. If it is right but one-directional use "
                            f"check='implies'; if the parser misread it pass sym=<sympy expression>.")
        lost = verify.domain_change(a, b)
        if lost:
            note = (note + "; " if note else "") + "needs " + ", ".join(f"{d} != 0" for d in lost) + " - say it on screen"
        return st, note

    def morph(self, to, kind="morph", sym=None, check="auto", because="", run_time=1.8, keep=True, lead=None, tail=True, **how):
        """The general step: the current line becomes `to`; parts with equal names travel."""
        if self.eq is None:
            raise ValueError("call show() before the first step")
        self._gate()
        A, B = self.eq, self.make(to, sym)
        status, note = self._check(A, B, check, because)
        clear = [FadeOut(self.notes)] if len(self.notes) else []
        self.notes = VGroup()
        park = self._park() if keep else []
        if clear or park:
            self.play(*clear, *park, run_time=0.7)
        if lead:
            lead(A)
        color = how.pop("color", T.MOVE)
        for n in how.pop("colored", ()):
            if B.has(n):
                B[n].set_color(color)
        P = plan(A, B, extra=self._card_look, **how)
        self.remove(A)
        anim, movers = P.animate(run_time)
        with self.middle(f"{kind} ..."):
            self.play(anim)
        self.remove(movers, *movers)
        self.add(B)
        self.eq = B
        if tail:
            self._settle(B)
        self.done(kind, B.latex.strip(), status, note)
        return B

    def _settle(self, B, hold=0.9):
        self.pause(hold)
        if any(g.get_fill_color() != B.base[i] for i, g in enumerate(B)):
            self.play(*[g.animate.set_color(B.base[i]) for i, g in enumerate(B)], run_time=0.4)

    def _lift(self, names, color, scale=1.12):
        def lead(A):
            occ = [o for n in names for o in A.occurrences(n)]
            self.play(*[o.animate.set_color(color).scale(scale) for o in occ], run_time=0.45)
            self.pause(0.25)
        return lead

    # ---- named steps ---------------------------------------------------------------------------
    def move_across(self, names, to, **kw):
        """העברת אגף: the part lifts, flies over the = sign and lands with its new sign."""
        n = _tags(names)
        return self.morph(to, "move_across", lead=self._lift(n, T.MOVE), arcs=n, colored=n, run_time=kw.pop("run_time", 2.0), **kw)

    def cancel(self, names, to, **kw):
        """צמצום: red strokes through the parts, then they vanish and the gap closes."""
        n = _tags(names)

        def lead(A):
            occ = [o for x in n for o in A.occurrences(x)]
            self.play(*[o.animate.set_color(T.CANCEL) for o in occ], run_time=0.4)
            lines = VGroup(*[Line(o.get_corner(DOWN + LEFT) + [-0.08, -0.06, 0], o.get_corner(UP + RIGHT) + [0.08, 0.06, 0],
                                  color=T.CANCEL, stroke_width=5) for o in occ])
            with self.middle("cancel: strike"):
                self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.35), run_time=0.8)
            self.pause(0.5)
            self.play(FadeOut(lines), *[o.animate.set_opacity(0).scale(0.3) for o in occ], run_time=0.5)
        return self.morph(to, "cancel", lead=lead, gone=n, **kw)

    def factor_out(self, name, to, **kw):
        """הוצאת גורם משותף: every copy of the factor lights up, they fly together and merge into one."""
        n = _tags(name)
        return self.morph(to, "factor_out", lead=self._lift(n, T.FOCUS), arcs=n, colored=n, color=T.FOCUS,
                          run_time=kw.pop("run_time", 2.2), **kw)

    def distribute(self, name, onto, to, **kw):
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
            with self.middle("distribute: arrows"):
                self.play(LaggedStart(*[Create(x) for x in arrows], lag_ratio=0.5), run_time=0.5 + 0.5 * len(arrows))
            self.pause(0.4)
            self.play(FadeOut(arrows), run_time=0.3)
        return self.morph(to, "distribute", lead=lead, arcs=n, colored=n, color=T.FOCUS, run_time=kw.pop("run_time", 2.0), **kw)

    def combine(self, names, into, to, **kw):
        """איחוד: several parts slide into one another and become the result."""
        n = _tags(names)
        return self.morph(to, "combine", lead=self._lift(n, T.MOVE, 1.06), merge={into: n}, colored=[into], color=T.NEW, **kw)

    def split(self, name, into, to, **kw):
        """פירוק: one part opens into several."""
        return self.morph(to, "split", lead=self._lift([name], T.MOVE, 1.06), split={name: _tags(into)},
                          colored=_tags(into), color=T.NEW, **kw)

    def both_sides(self, name, to, **kw):
        """פעולה על שני האגפים: the same new part drops into both sides at the same moment."""
        n = _tags(name)
        for x in n:
            if self.eq.has(x):
                raise ValueError(f"part '{x}' is already in the current line; give the added part a new name")
        return self.morph(to, kw.pop("kind", "both_sides"), drop={x: DOWN * 0.9 for x in n}, colored=n, **kw)

    def expand_fraction(self, name, to, **kw):
        """הרחבת שבר: the same factor drops into the numerator and the denominator together."""
        return self.both_sides(name, to, kind="expand_fraction", **kw)

    def substitute(self, name, to, **kw):
        """הצבה: the part is replaced on the spot. If the card shows the new value, it flies in from there."""
        n = _tags(name)
        return self.morph(to, "substitute", lead=self._lift(n, T.MOVE), colored=n + _tags(kw.pop("new", [])), color=T.NEW, **kw)

    def result(self, text=None):
        """Frames the final line in green."""
        box = SurroundingRectangle(self.eq, buff=0.28, corner_radius=0.14, color=T.NEW, stroke_width=4)
        self.play(Create(box), self.eq.animate.set_color(T.NEW), run_time=0.9)
        self.notes.add(box)
        self.pause(1.6)
        self.done("result", self.eq.latex.strip())

    # ---- pointing --------------------------------------------------------------------------------
    def focus(self, names, color=T.FOCUS, hold=1.0):
        """Lights the named parts and dims the rest of the line."""
        keep = {i for n in _tags(names) for o in self.eq.indices(n) for i in o}
        self.play(*[g.animate.set_color(color) if i in keep else g.animate.set_opacity(0.3)
                    for i, g in enumerate(self.eq)], run_time=0.5)
        self.pause(hold)
        self.done("focus")

    def unfocus(self):
        self.play(*[g.animate.set_color(self.eq.base[i]).set_opacity(1) for i, g in enumerate(self.eq)], run_time=0.4)

    def label(self, name, text=None, tex=None, side="down", color=T.MOVE, index=0):
        """A brace with a short name on one part. Cleared by the next step."""
        d = DOWN if side == "down" else UP
        part = self.eq.occurrences(name)[index]
        br = Brace(part, d, buff=0.12, color=color)
        tag = self._he(text, size=28, color=color, width=5) if text else Eq(tex, size=44, color=color)
        tag.next_to(br, d, buff=0.12)
        low, high = (CAPTION.y1 + 0.08 if self.caption is not None else -3.9), 3.2
        over = max(low - tag.get_bottom()[1], tag.get_top()[1] - high)
        if over > 0:
            k = 1 - over / tag.height
            if k < 0.6:
                raise LayoutError(f"no room for this label on side='{side}'; try the other side or a shorter label")
            tag.scale(k).next_to(br, d, buff=0.1)
        g = VGroup(br, tag)
        self.play(FadeIn(g, shift=-0.15 * d), part.animate.set_color(color), run_time=0.6)
        self.notes.add(g)
        self.pause(1.0)
        self.done("label")
        return g

    def clear_notes(self):
        if len(self.notes):
            tinted = [(g, self.eq.base[i]) for i, g in enumerate(self.eq) if g.get_fill_color() != self.eq.base[i]] if self.eq is not None else []
            self.play(FadeOut(self.notes), *[g.animate.set_color(c) for g, c in tinted], run_time=0.3)
            self.notes = VGroup()

    def _frame(self):
        """What belongs to the screen and not to the stage: title, dots, caption."""
        return [self._name, self._dots, self.caption, getattr(self, "_cap_box", None)]

    def clear(self, *keep):
        """Empties the stage. The header and the caption bar stay."""
        gone = self._leaving([*self._frame(), *keep])
        if gone:
            self.play(*gone, run_time=0.5)
        self.eq = self.card = self.card_eq = self._card_look = self.mat = self.log = None
        self.trail, self.notes, self.plots, self.extras = [], VGroup(), [], []

    def section(self, title, keep=(), layout=None, graph=True):
        """The next part of the video on the same stage: the title changes, the graph (axes, curves, body, level) stays,
        and only marks, formulas and cards leave. keep: "eq" for the current formula, or objects that should stay too.
        Use it whenever the next part shows something that is already on screen. Do not call it inside a loop."""
        self._read()
        self._sweep(force=True)
        keep = list(keep) if isinstance(keep, (list, tuple)) else [keep]
        old, self.zones = self.zones, LAYOUTS[layout] if layout else self.zones
        self.layout = layout or self.layout
        stay = [*self._frame(), *[k for k in keep if isinstance(k, Mobject)]]
        plots = getattr(self, "plots", [])
        if not graph or repr(old.get("graph")) != repr(self.zones.get("graph")):
            plots = []
        for p in plots:
            stay += p.base()
        eq = self.eq if "eq" in keep else None
        anims = self._leaving([*stay, eq])
        if eq is not None:
            to = self.fit(eq.copy(), "main", "the formula")
            if np.linalg.norm(to.get_center() - eq.get_center()) > 0.01 or abs(to.width - eq.width) > 0.01:
                anims.append(eq.animate.scale(to.width / eq.width).move_to(to))
        self._part += 1
        self._stale = self.caption is not None
        self.sections.append((title, round(self.clock, 2)))
        self._header(title)
        if anims:
            self.play(*anims, run_time=0.5)
        ids = {id(k) for k in stay if k is not None}
        for p in plots:
            p.remove(*[m for m in p.submobjects if id(m) not in ids])
        self.plots, self.extras, self.trail, self.notes, self.eq = plots, [], [], VGroup(), eq
        self.card = self.card_eq = self._card_look = self.mat = self.log = None

    # ---- ready-made screens ------------------------------------------------------------------------
    def opening(self, topic, question):
        """First screen: the topic, and the question this video answers."""
        a = He(topic, size=66, weight="BOLD", width=12, max_lines=2)
        b = self._he(question, size=38, color=T.DIM, width=11, max_lines=3)
        rule = Line(LEFT * 1.1, RIGHT * 1.1, color=T.FOCUS, stroke_width=6)
        VGroup(a, rule, b).arrange(DOWN, buff=0.45).move_to(ORIGIN + UP * 0.2)
        self.play(LaggedStart(*[FadeIn(w, shift=RIGHT * 0.3) for w in a.words()], lag_ratio=0.2), run_time=1.0)
        self.play(Create(rule), run_time=0.4)
        self.play(FadeIn(b, shift=UP * 0.2), run_time=0.6)
        self.wait((reading_time(topic) * 0.5 + reading_time(question)) * self.pace)
        self.done("opening")

    def bullets(self, items, head=None, numbered=True, kind="bullets"):
        """A right-to-left list that appears item by item. An item is text or (text, tex)."""
        rows, top = VGroup(), None
        if head:
            top = He(head, size=42, weight="BOLD", color=T.INK, width=12, max_lines=1)
        for i, it in enumerate(items):
            text, tex = it if isinstance(it, (tuple, list)) else (it, None)
            mark = VGroup(Dot(radius=0.27, color=T.CYCLE[i % len(T.CYCLE)]))
            if numbered:
                mark.add(Eq(str(i + 1), size=36, color=T.BG).move_to(mark[0]))
            else:
                mark[0].scale(0.4)
            body = self._he(text, size=36, width=11.6 if not tex else 6.6, align="right")
            row = VGroup(body)
            if tex:
                e = Eq(tex, size=48, colors=self.colors)
                if e.width > 4.7:
                    e.scale(max(4.7 / e.width, 0.6))
                row.add(e.next_to(body, LEFT, buff=0.45))
            mark.next_to(body.lines[0], RIGHT, buff=0.3)
            row.add(mark)
            rows.add(row)
        total = sum(r.height for r in rows) + 0.42 * (len(rows) - 1) + (1.0 if top else 0)
        if total > 6.9:
            raise LayoutError(f"the list needs height {total:.1f} of 6.9; use fewer or shorter items")
        y = total / 2 - 0.15
        if top is not None:
            top.move_to([6.6 - top.width / 2, y - top.height / 2, 0])
            y -= 1.0
            self.play(FadeIn(top, shift=RIGHT * 0.2), run_time=0.5)
        for r in rows:
            r.shift([6.6 - r[-1].get_right()[0], y - r.get_top()[1], 0])
            y -= r.height + 0.42
        for r, it in zip(rows, items):
            self.play(FadeIn(r, shift=RIGHT * 0.3), run_time=0.5)
            self.wait(reading_time(it if isinstance(it, str) else it[0]) * 0.85 * self.pace)
        if rows.get_left()[0] < -7.0:
            self.warn("a list row is too wide")
        self.pause(0.8)
        self.done(kind)
        return rows

    def symbols(self, tex, legend, sym=None):
        """Takes a formula apart: one row per symbol, lighting the symbol while its meaning is read.
        legend: [("part name", "latex of the symbol", "מה זה אומר"), ...]"""
        old = self.zones
        self.zones = dict(old, main=T.Zone(-6.8, 6.8, 1.3, 3.1))
        e = self.show(tex, sym)
        # Symbols hug the right edge; the words start left of the widest one, so nothing collides.
        edge, gap = 6.5, 0.45
        syms = [Eq(s, size=50, color=T.CYCLE[i % len(T.CYCLE)]) for i, (_, s, _) in enumerate(legend)]
        for m in syms:
            if m.width > 4.6:
                m.scale(4.6 / m.width)
        start = edge - max(m.width for m in syms) - gap
        rows = VGroup()
        for m, (_, _, text) in zip(syms, legend):
            b = self._he(text, size=32, width=start + 6.6, align="right")
            m.move_to([edge - m.width / 2, 0, 0])
            b.shift([start - b.get_right()[0], -b.get_center()[1], 0])
            rows.add(VGroup(b, m))
        rows.arrange(DOWN, buff=0.34, center=False)
        for r in rows:
            r[1].shift(RIGHT * (edge - r[1].get_right()[0]))
            r[0].shift(RIGHT * (start - r[0].get_right()[0]))
        bottom = CAPTION.y1 + 0.1 if self.caption is not None else -3.8
        room = 1.0 - bottom
        if rows.height > room:
            if rows.height > room * 1.35:
                raise LayoutError(f"{len(legend)} symbols do not fit; explain them in two screens")
            rows.scale(room / rows.height, about_edge=UP + RIGHT)
        rows.move_to([rows.get_center()[0], (1.0 + bottom) / 2, 0])
        for i, ((name, _, text), r) in enumerate(zip(legend, rows)):
            c = T.CYCLE[i % len(T.CYCLE)]
            src = e[name].copy().set_color(c)
            with self.middle(f"symbol {name}"):
                self.play(e[name].animate.set_color(c), FadeTransform(src, r[1]), FadeIn(r[0], shift=RIGHT * 0.2), run_time=0.9)
            self.remove(src)
            self.add(r)
            self.track(f"meaning of {name}", r[0])
            self.track(f"symbol {name}", r[1])
            self.wait(reading_time(text) * 0.85 * self.pace)
        self.zones = old
        self.done("symbols", e.latex.strip())
        return rows
