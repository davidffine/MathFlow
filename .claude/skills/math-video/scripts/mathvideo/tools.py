"""Ready-made presentation tools: frames, pointers, attention, and small teaching panels.

Every tool that takes a `target` accepts:
  "c"  or "c.0"        a named part of the current equation (or one occurrence of it)
  "eq" / "card"        the whole equation / the whole card            "card:u"  a part of the card formula
  "R2" / "C3" / "2,3"  a row, a column, a cell of the current matrix (counted from 1)
  any Manim object, or a list of targets
Marks stay until the next step, or until clear_notes().
"""
import re
import numpy as np
from manim import (VGroup, VMobject, Mobject, Rectangle, RoundedRectangle, SurroundingRectangle, DashedVMobject, Ellipse, Line, Circle, Arc,
                   Arrow, CurvedArrow, CurvedDoubleArrow, Cutout, FadeIn, FadeOut, Create, Transform, UP, DOWN, LEFT,
                   RIGHT, UR, UL, PI, TAU, linear, there_and_back)
from . import theme as T
from .theme import LayoutError, CAPTION
from .tex import Eq
from .hebrew import He, reading_time


def tick(size=0.5, color=T.NEW):
    return VMobject(stroke_color=color, stroke_width=9 * size / 0.5).set_points_as_corners(
        [np.array(p) * size for p in ((-0.5, 0.0, 0), (-0.15, -0.38, 0), (0.5, 0.42, 0))])


def ex(size=0.5, color=T.CANCEL):
    w, s = 9 * size / 0.5, size * 0.42
    return VGroup(Line([-s, -s, 0], [s, s, 0], color=color, stroke_width=w), Line([-s, s, 0], [s, -s, 0], color=color, stroke_width=w))


class ShowTools:
    """Mixed into Lesson."""

    # ---- finding things ------------------------------------------------------------------------
    def pick(self, target):
        if isinstance(target, Mobject):
            return target
        if isinstance(target, (list, tuple)):
            return VGroup(*[self.pick(t) for t in target])
        if target == "eq":
            return self.eq
        if target.startswith("card"):
            self._sweep()
            if self._fades:                       # the card may still be on its way in
                self.wait(max(f.left for f in self._fades))
                self._sweep(force=True)
        if target == "card":
            return self.card
        if target.startswith("card:"):
            return self.card_eq[target[5:]]
        if self.mat is not None:
            m = re.fullmatch(r"([RC])(\d+)", target)
            if m:
                k = int(m.group(2)) - 1
                return self.mat.row(k) if m.group(1) == "R" else self.mat.col(k)
            m = re.fullmatch(r"(\d+),(\d+)", target)
            if m:
                return self.mat.cells[int(m.group(1)) - 1][int(m.group(2)) - 1]
        if self.eq is None:
            raise KeyError(f"nothing on stage answers to '{target}'")
        return self.eq[target]

    def _targets(self, target):
        """One mark per occurrence, so that marking a part that appears twice gives two marks."""
        if isinstance(target, (list, tuple)):
            return [m for t in target for m in self._targets(t)]
        if isinstance(target, str) and self.eq is not None and self.eq.has(target.partition(".")[0]):
            return self.eq.occurrences(target)
        return [self.pick(target)]

    def _note(self, mob, kind, *anims, run_time=0.6, hold=0.7):
        with self.middle(f"{kind} ..."):
            self.play(*(anims or [FadeIn(mob)]), run_time=run_time)
        self.notes.add(mob)
        self.pause(hold)
        self.done(kind)
        return mob

    def _free_spot(self, mob, around, gap=0.35, sides="UDRL"):
        """Places mob next to `around` on the first side where it covers nothing."""
        busy = [m for _, m in self._blocks()]
        for s in sides:
            d = dict(U=UP, D=DOWN, R=RIGHT, L=LEFT)[s]
            mob.next_to(around, d, buff=gap)
            if s in "UD":
                mob.shift(RIGHT * (max(-6.9 - mob.get_left()[0], 0) + min(6.9 - mob.get_right()[0], 0)))
            x0, x1, y0, y1 = mob.get_left()[0], mob.get_right()[0], mob.get_bottom()[1], mob.get_top()[1]
            if x0 < -6.95 or x1 > 6.95 or y0 < -3.9 or y1 > 3.3:
                continue
            if all(min(x1, b.get_right()[0]) - max(x0, b.get_left()[0]) < 0.04 or min(y1, b.get_top()[1]) - max(y0, b.get_bottom()[1]) < 0.04
                   for b in busy):
                return d
        raise LayoutError("no free place for this note; shorten it, drop the card, or keep=False on earlier steps")

    # ---- frames ------------------------------------------------------------------------------------
    def box(self, target, color=T.FOCUS, dashed=False, buff=0.14, hold=0.7):
        """מסגרת מלבנית."""
        g = VGroup()
        for m in self._targets(target):
            r = SurroundingRectangle(m, buff=buff, corner_radius=0.1, color=color, stroke_width=4)
            g.add(DashedVMobject(r, num_dashes=max(16, int(8 * (r.width + r.height)))) if dashed else r)
        return self._note(g, "box", Create(g), hold=hold)

    def circle(self, target, color=T.MOVE, hold=0.7):
        """עיגול ביד סביב חלק."""
        g = VGroup(*[Ellipse(width=m.width * 1.25 + 0.4, height=m.height * 1.25 + 0.35, color=color, stroke_width=4).move_to(m).rotate(0.06)
                     for m in self._targets(target)])
        return self._note(g, "circle", Create(g), hold=hold)

    def underline(self, target, color=T.MOVE, double=False, hold=0.7):
        """קו תחתון, או כפול."""
        g = VGroup()
        for m in self._targets(target):
            for k in range(2 if double else 1):
                y = m.get_bottom()[1] - 0.13 - 0.1 * k
                g.add(Line([m.get_right()[0] + 0.05, y, 0], [m.get_left()[0] - 0.05, y, 0], color=color, stroke_width=5))
        return self._note(g, "underline", Create(g), hold=hold)

    def marker(self, target, color=T.MOVE, hold=0.7):
        """מרקר זוהר מאחורי החלק."""
        g = VGroup(*[Rectangle(width=m.width + 0.22, height=m.height + 0.2, stroke_width=0, fill_color=color, fill_opacity=0.32).move_to(m)
                     for m in self._targets(target)]).set_z_index(-1)
        return self._note(g, "marker", *[FadeIn(r, shift=RIGHT * 0.15) for r in g], hold=hold)

    def cross_out(self, target, hold=0.7):
        """איקס אדום על חלק שגוי או לא רלוונטי."""
        g = VGroup(*[VGroup(Line(m.get_corner(DOWN + LEFT), m.get_corner(UR)), Line(m.get_corner(UL), m.get_corner(DOWN + RIGHT)))
                     .set_stroke(T.CANCEL, 6) for m in self._targets(target)])
        return self._note(g, "cross_out", Create(g), hold=hold)

    def approve(self, target="eq", ok=True, hold=0.8):
        """וי ירוק (או איקס אדום) ליד השורה."""
        m = self.pick(target)
        g = tick() if ok else ex()
        g.next_to(m, RIGHT, buff=0.35)
        return self._note(g, "approve" if ok else "reject", Create(g), run_time=0.5, hold=hold)

    def badge(self, target, n, color=T.FOCUS, hold=0.4):
        """מספר בעיגול קטן מעל החלק, לסימון סדר."""
        m = self.pick(target)
        c = Circle(radius=0.21, stroke_width=0, fill_color=color, fill_opacity=1)
        g = VGroup(c, Eq(str(n), size=30, color=T.BG).move_to(c)).move_to(m.get_top() + UP * 0.34)
        return self._note(g, "badge", FadeIn(g, scale=1.8), run_time=0.4, hold=hold)

    # ---- pointers ----------------------------------------------------------------------------------
    def callout(self, target, text, color=T.MOVE, sides="UDRL", width=4.4, hold=None):
        """בועת הערה עם חץ אל החלק. The free side is found automatically."""
        m = self.pick(target)
        body = self._he(text, size=28, width=width, align="center")
        bubble = RoundedRectangle(width=body.width + 0.45, height=body.height + 0.35, corner_radius=0.14, color=color, stroke_width=2.5,
                                  fill_color=T.PANEL, fill_opacity=1)
        g = VGroup(bubble, body.move_to(bubble))
        around = self.eq if self.eq is not None and isinstance(target, str) and target not in ("card",) and self.mat is None else m
        frame = VGroup(Rectangle(width=max(m.width, 0.1), height=max(around.height, m.height)).move_to([m.get_x(), around.get_y(), 0]))
        d = self._free_spot(g, frame, gap=0.55, sides=sides)
        a = Arrow(bubble.get_edge_center(-d), m.get_edge_center(d) + 0.06 * d, color=color, stroke_width=5, buff=0.05, tip_length=0.2,
                  max_tip_length_to_length_ratio=0.5)
        return self._note(VGroup(g, a), "callout", FadeIn(g, scale=0.8), Create(a), m.animate.set_color(color),
                          hold=hold if hold is not None else reading_time(text) * 0.8)

    def arrow(self, a, b, text=None, color=T.FOCUS, double=False, below=False, hold=0.8):
        """חץ קשתי מחלק לחלק. double=True: שני החלקים קשורים זה לזה."""
        p, q = self.pick(a), self.pick(b)
        e, s = (DOWN, -1) if below else (UP, 1)
        x, y = p.get_edge_center(e) + 0.1 * e, q.get_edge_center(e) + 0.1 * e
        turn = (-1 if y[0] > x[0] else 1) * s * 1.4
        g = VGroup((CurvedDoubleArrow if double else CurvedArrow)(x, y, angle=turn, color=color, stroke_width=4.5, tip_length=0.2))
        if text:
            g.add(self._he(text, size=28, color=color, width=5).next_to(g[0], e, buff=0.12))
        return self._note(g, "arrow", Create(g[0]), *[FadeIn(t) for t in g[1:]], run_time=0.8, hold=hold)

    # ---- attention ---------------------------------------------------------------------------------
    def _caption_over(self, on):
        """Keeps the caption readable above a dark cover."""
        if self.caption is not None:
            self._cap_box.set_z_index(9 if on else 0)
            self.caption.set_z_index(10 if on else 0)

    def spotlight(self, target, buff=0.3, hold=1.6):
        """מחשיך את כל המסך חוץ מהחלק. Lifts by itself."""
        m = self.pick(target)
        hole = RoundedRectangle(width=m.width + 2 * buff, height=m.height + 2 * buff, corner_radius=0.2).move_to(m)
        shade = Cutout(Rectangle(width=14.6, height=8.3), hole, fill_color="#000000", fill_opacity=0.72, stroke_width=0).set_z_index(8)
        rim = hole.copy().set_stroke(T.MOVE, 3).set_z_index(9)
        self._caption_over(True)
        self.play(FadeIn(shade), Create(rim), run_time=0.5)
        self.pause(hold)
        self.done("spotlight")
        self.play(FadeOut(shade), FadeOut(rim), run_time=0.4)
        self._caption_over(False)

    def zoom(self, target, scale=2.6, text=None, hold=1.8):
        """מגדיל חלק קטן למרכז המסך ומחזיר אותו. For exponents, indices and small limits."""
        m = self.pick(target)
        shade = Rectangle(width=14.6, height=8.3, stroke_width=0, fill_color="#05080F", fill_opacity=0.94).set_z_index(8)
        big = m.copy().set_z_index(9)
        k = min(scale, 9 / max(m.width, 0.1), 3 / max(m.height, 0.1))
        note = self._he(text, size=34, width=10).set_z_index(9).move_to([0, -1.6, 0]) if text else None
        self._caption_over(True)
        self.play(FadeIn(shade), big.animate.scale(k).move_to([0, 0.5, 0]).set_color(T.MOVE), run_time=0.9)
        if note:
            self.play(FadeIn(note), run_time=0.4)
        self.pause(hold if not text else max(hold, reading_time(text)))
        self.done("zoom")
        self.play(FadeOut(shade), *([FadeOut(note)] if note else []), Transform(big, m.copy()), run_time=0.8)
        self.remove(big)
        self._caption_over(False)

    def pulse(self, target, color=T.MOVE, times=2):
        """הבהוב קצר שמושך את העין."""
        m = self.pick(target)
        for _ in range(times):
            self.play(m.animate(rate_func=there_and_back).scale(1.18).set_color(color), run_time=0.6)

    def shake(self, target="eq"):
        """רעידה: משהו כאן לא בסדר."""
        m = self.pick(target)
        for dx in (-0.12, 0.2, -0.16, 0.08):
            self.play(m.animate.shift(RIGHT * dx), run_time=0.09)

    # ---- teaching panels: they take over the stage ------------------------------------------------
    def _panel_zone(self):
        """Clears the stage and returns the free area above the caption."""
        self.clear()
        return T.Zone(-6.8, 6.8, CAPTION.y1 + 0.15 if self.caption is not None else -3.8, 3.2)

    def _cell(self, content, size, color=T.INK, width=6.0):
        """'$...$' is a formula, anything else is Hebrew text."""
        if content.startswith("$") and content.endswith("$") and content.count("$") == 2:
            e = Eq(content[1:-1], size=size * 1.35, color=color)
            return e.scale(min(1, width / e.width))
        return self._he(content, size=size, color=color, width=width)

    def trap(self, wrong, right, why, head="מלכודת נפוצה"):
        """הטעות מול הנכון: wrong ו-right הן נוסחאות, why הוא משפט."""
        z = self._panel_zone()
        top = He(head, size=40, weight="BOLD", color=T.MOVE, width=12, max_lines=1)
        cards = VGroup()
        for tex, col, mark in ((right, T.NEW, tick(0.6)), (wrong, T.CANCEL, ex(0.6))):
            e = Eq(tex, size=62)
            e.scale(min(1, 5.4 / e.width, 1.7 / e.height))
            p = RoundedRectangle(width=6.3, height=2.5, corner_radius=0.18, color=col, stroke_width=3.5, fill_color=T.PANEL, fill_opacity=1)
            cards.add(VGroup(p, e.move_to(p).shift(DOWN * 0.15), mark.move_to(p.get_corner(UR) + [-0.5, -0.42, 0])))
        VGroup(cards[0], cards[1]).arrange(LEFT, buff=0.5)
        text = self._he(why, size=34, width=12, max_lines=2)
        VGroup(top, cards, text).arrange(DOWN, buff=0.38).move_to(z.center)
        self.play(FadeIn(top), run_time=0.4)
        good, bad = cards
        self.play(FadeIn(bad[:2]), run_time=0.6)
        self.pause(1.2)
        self.play(Create(bad[2]), run_time=0.4)
        self.shake(bad)
        self.play(FadeIn(good[:2], shift=LEFT * 0.3), run_time=0.6)
        self.play(Create(good[2]), run_time=0.4)
        self.play(FadeIn(text), run_time=0.4)
        self.track("trap", VGroup(top, cards, text))
        self.wait(reading_time(why) * self.pace)
        self.done("trap", f"{wrong}  |  {right}")

    def think(self, text, seconds=5, head="עצרו ונסו לבד"):
        """שאלה לצופה, עם שעון שמתרוקן לפני שהתשובה מופיעה. The stage stays visible, dimmed, behind the question."""
        self._read()
        shade = Rectangle(width=14.6, height=8.3, stroke_width=0, fill_color="#05080F", fill_opacity=0.72).set_z_index(11)
        top = He(head, size=42, weight="BOLD", color=T.MOVE, width=10)
        body = self._he(text, size=38, width=9.6, max_lines=3)
        ring = Arc(radius=0.55, start_angle=PI / 2, angle=TAU, color=T.EDGE, stroke_width=11)
        g = VGroup(top, body, ring).arrange(DOWN, buff=0.42).move_to([0, 0.1, 0])
        run = Arc(radius=0.55, start_angle=PI / 2, angle=TAU, color=T.MOVE, stroke_width=11).move_to(ring)
        panel = RoundedRectangle(width=max(g.width, 6) + 1.2, height=g.height + 0.9, corner_radius=0.22, color=T.MOVE, stroke_width=3,
                                 fill_color=T.PANEL, fill_opacity=1).move_to(g).set_z_index(12)
        for m in (g, run):
            m.set_z_index(13)
        self.play(FadeIn(shade), FadeIn(panel), FadeIn(g), FadeIn(run), run_time=0.6)
        self.wait(reading_time(text) * 0.6)
        self.done("think")
        empty = Arc(radius=0.55, start_angle=PI / 2, angle=0.001, color=T.MOVE, stroke_width=11).move_arc_center_to(ring.get_center())
        self.play(Transform(run, empty, rate_func=linear), run_time=seconds)
        self.play(*[FadeOut(m) for m in (shade, panel, g, run)], run_time=0.5)

    def table(self, head, rows, size=34, mark=None):
        """טבלה מימין לשמאל, שורה אחרי שורה. A cell is Hebrew, or '$formula$'. mark=(row,col) is lit at the end."""
        z = self._panel_zone()
        n = len(head)
        cw = (z.w - 0.4) / n
        grid = [[self._cell(c, size, T.FOCUS if i == 0 else T.INK, cw - 0.4) for c in r] for i, r in enumerate([head, *rows])]
        natural = max(m.width for r in grid for m in r) + 0.9
        cw = min(cw, max(natural, 2.2))
        hs = [max(m.height for m in r) + 0.42 for r in grid]
        if sum(hs) > z.h:
            raise LayoutError(f"the table needs height {sum(hs):.1f} of {z.h:.1f}; split it in two")
        y, lines = z.center[1] + sum(hs) / 2, VGroup()
        for i, (r, h) in enumerate(zip(grid, hs)):
            for j, m in enumerate(r):
                m.move_to([n * cw / 2 - (j + 0.5) * cw, y - h / 2, 0])
            y -= h
            if i < len(grid) - 1:
                lines.add(Line([-n * cw / 2, y, 0], [n * cw / 2, y, 0], color=T.FOCUS if i == 0 else T.EDGE, stroke_width=3 if i == 0 else 1.5))
        for i, r in enumerate(grid):
            self.play(*[FadeIn(m, shift=RIGHT * 0.15) for m in r], *([Create(lines[i])] if i < len(lines) else []), run_time=0.5)
            self.pause(0.5 if i == 0 else 0.9)
        whole = VGroup(*[m for r in grid for m in r], lines)
        self.track("table", whole)
        if mark:
            self.box(grid[mark[0]][mark[1] - 1], color=T.NEW)
        self.pause(0.8)
        self.done("table")
        return grid

    def branches(self, question, cases):
        """פיצול למקרים. cases: [(condition_tex, 'text', result_tex or None), ...], first one on the right."""
        z = self._panel_zone()
        n = len(cases)
        if n > 3:
            raise LayoutError("at most 3 cases on one screen")
        w = (z.w - 0.35 * (n - 1)) / n
        q = self._cell(question, 38, T.INK, 11)
        qb = RoundedRectangle(width=q.width + 0.8, height=q.height + 0.5, corner_radius=0.18, color=T.MOVE, stroke_width=3, fill_color=T.PANEL,
                              fill_opacity=1)
        qb.move_to([0, z.y1 - qb.height / 2, 0])
        q.move_to(qb)
        cards = VGroup()
        for i, (cond, text, tex) in enumerate(cases):
            c = T.CYCLE[i]
            a = Eq(cond, size=50, color=c)
            a.scale(min(1, (w - 0.5) / a.width))
            parts = VGroup(a, self._he(text, size=30, width=w - 0.5))
            if tex:
                e = Eq(tex, size=50)
                parts.add(e.scale(min(1, (w - 0.5) / e.width)))
            parts.arrange(DOWN, buff=0.3)
            p = RoundedRectangle(width=w, height=0.1, corner_radius=0.01, color=c, stroke_width=3, fill_color=T.PANEL, fill_opacity=1)
            cards.add(VGroup(p, parts))
        h = max(c[1].height for c in cards) + 0.5
        if h > z.h - qb.height - 0.9:
            raise LayoutError("the cases are too tall; shorten the texts")
        for i, c in enumerate(cards):
            x = z.x1 - w / 2 - i * (w + 0.35)
            c[0].become(RoundedRectangle(width=w, height=h, corner_radius=0.18, color=T.CYCLE[i], stroke_width=3, fill_color=T.PANEL, fill_opacity=1))
            c[0].move_to([x, qb.get_bottom()[1] - 0.9 - h / 2, 0])
            c[1].move_to(c[0])
        self.play(FadeIn(qb), FadeIn(q), run_time=0.5)
        self.wait(reading_time(question) * 0.8 * self.pace)
        arrows = VGroup()
        for c, (_, text, _t) in zip(cards, cases):
            a = Arrow(qb.get_bottom(), c[0].get_top(), color=c[0].get_stroke_color(), buff=0.08, stroke_width=5, tip_length=0.22)
            arrows.add(a)
            with self.middle("branch"):
                self.play(Create(a), FadeIn(c, shift=DOWN * 0.2), run_time=0.7)
            self.wait((reading_time(text) + 0.8) * self.pace)
        self.track("branches", VGroup(qb, cards))
        self.done("branches", question)
        return cards

    def number_line(self, lo, hi, points=(), shade=(), signs=None, y=0.4, unit_ticks=True):
        """ישר המספרים. points: [(x, 'open'|'closed', label_tex)], shade: [(a, b)] with None for infinity,
        signs: one '+' or '-' per region between the points."""
        z = self._panel_zone()
        X = lambda v: z.x0 + 0.6 + (v - lo) / (hi - lo) * (z.w - 1.2)
        base = Arrow([z.x0, y, 0], [z.x1, y, 0], buff=0, color=T.INK, stroke_width=4, tip_length=0.22, max_tip_length_to_length_ratio=0.05)
        ticks = VGroup()
        used = [p[0] for p in points]
        if unit_ticks:
            for v in range(int(np.ceil(lo)), int(np.floor(hi)) + 1):
                ticks.add(Line([X(v), y - 0.08, 0], [X(v), y + 0.08, 0], color=T.DIM, stroke_width=3))
                if v not in used:
                    ticks.add(Eq(str(v), size=30, color=T.DIM).move_to([X(v), y - 0.42, 0]))
        whole = VGroup(base, ticks)
        self.play(Create(base), FadeIn(ticks), run_time=0.8)
        for x, kind, label in points:
            d = Circle(radius=0.14, color=T.MOVE, stroke_width=5).set_fill(T.BG if kind == "open" else T.MOVE, 1).move_to([X(x), y, 0]).set_z_index(3)
            t = Eq(label, size=40, color=T.MOVE)
            t.move_to([X(x), y - 0.2 - max(0.3, t.height / 2 + 0.1), 0])
            whole.add(d, t)
            self.play(FadeIn(d, scale=1.6), FadeIn(t), run_time=0.5)
            self.pause(0.4)
        if signs:
            xs = [lo, *sorted(used), hi]
            for s, a, b in zip(signs, xs, xs[1:]):
                e = Eq(s, size=70, color=T.NEW if s == "+" else T.CANCEL).move_to([(X(a) + X(b)) / 2, y + 0.75, 0])
                whole.add(e)
                self.play(FadeIn(e, scale=1.5), run_time=0.4)
                self.pause(0.3)
        for a, b in shade:
            p, q = X(lo) - 0.5 if a is None else X(a), X(hi) + 0.35 if b is None else X(b)
            r = Line([p, y, 0], [q, y, 0], color=T.NEW, stroke_width=16, stroke_opacity=0.6)
            whole.add(r)
            with self.middle("number line"):
                self.play(Create(r), run_time=0.9)
        self.track("number line", whole)
        self.pause(1.0)
        self.done("number_line")
        return X

    def compare(self, right, left):
        """שני טורים זה מול זה. Each side: (head, [items]); an item is Hebrew or '$formula$'."""
        z = self._panel_zone()
        w = z.w / 2 - 0.25
        sides = VGroup()
        for i, (head, items) in enumerate((right, left)):
            c = (T.FOCUS, T.ALT)[i]
            col = VGroup(He(head, size=36, weight="BOLD", color=c, width=w - 0.4, max_lines=1), *[self._cell(t, 31, width=w - 0.7) for t in items])
            col.arrange(DOWN, buff=0.36)
            sides.add(col)
        h = max(s.height for s in sides) + 0.6
        if h > z.h:
            raise LayoutError(f"the comparison needs height {h:.1f} of {z.h:.1f}; use fewer items")
        frames = VGroup()
        for i, s in enumerate(sides):
            p = RoundedRectangle(width=w, height=h, corner_radius=0.18, color=(T.FOCUS, T.ALT)[i], stroke_width=2.5, fill_color=T.PANEL, fill_opacity=1)
            p.move_to([(1 - 2 * i) * (w / 2 + 0.25), z.center[1], 0])
            s.move_to(p).align_to(p, UP).shift(DOWN * 0.3)
            frames.add(p)
        self.play(*[FadeIn(p) for p in frames], *[FadeIn(s[0]) for s in sides], run_time=0.6)
        for k in range(1, max(len(s) for s in sides)):
            for s, src in zip(sides, (right, left)):
                if k < len(s):
                    self.play(FadeIn(s[k], shift=UP * 0.12), run_time=0.4)
                    self.wait(reading_time(src[1][k - 1]) * 0.7 * self.pace)
        self.track("comparison", VGroup(*frames))
        self.done("compare")
        return sides
