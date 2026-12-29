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
from .theme import LayoutError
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

    def _note(self, mob, kind, *anims, run_time=0.5, hold=0.6):
        """Draws a mark. Waiting words go under the line, clear of the mark."""
        if self.eq is not None and mob.get_top()[1] <= self.zones["main"].y1 and self.zones["main"].y0 <= mob.get_bottom()[1]:
            low = min(self.eq.get_bottom()[1], mob.get_bottom()[1])
            if self.words is not None and self._new is None and mob.get_bottom()[1] < self.words.get_top()[1] and mob.get_top()[1] > self.words.get_bottom()[1]:
                self.hush()
            if self.zones.get("words") is None or low < self.zones["main"].y1:
                self._flush(top=low - 0.45, about=self.eq.get_y())
            self._clear_above(mob)
        with self.middle(f"{kind} ..."):
            self.play(*(anims or [FadeIn(mob)]), run_time=run_time)
        self.notes.add(mob)
        self.pause(hold)
        self.done(kind)
        return mob

    def _free_spot(self, mob, around, gap=0.35, sides="UDRL"):
        """Places mob next to `around` on the first side where it covers nothing: straight beside it, then slid along, then further away."""
        busy = self._blocks()
        for far, slide, s in [(f, k, s) for f in (1, 1.8, 2.8) for k in (0, 0.4, -0.4) for s in sides]:
            d = dict(U=UP, D=DOWN, R=RIGHT, L=LEFT)[s]
            mob.next_to(around, d, buff=gap * far)
            mob.shift(slide * (mob.width * RIGHT if s in "UD" else (mob.height + 0.6) * UP))
            if s in "UD":
                mob.shift(RIGHT * (max(T.X0 - mob.get_left()[0], 0) + min(T.X1 - mob.get_right()[0], 0)))
            x0, x1, y0, y1 = mob.get_left()[0], mob.get_right()[0], mob.get_bottom()[1], mob.get_top()[1]
            if x0 < T.X0 - 0.05 or x1 > T.X1 + 0.05 or y0 < T.PAGE.y0 or y1 > (T.PAGE.y1 + 0.1 if self._aim is not None else T.GOAL.y1):
                continue
            if not any(self._touches(n, b, (x0, x1, y0, y1)) for n, b in busy):
                return d
        raise LayoutError("no free place for this note; shorten it, drop the card, or keep=False on earlier steps")

    # ---- frames ------------------------------------------------------------------------------------
    def box(self, target, color=T.FOCUS, dashed=False, buff=0.14, hold=0.7):
        """מסגרת מלבנית עם מילוי שקוף."""
        g = VGroup()
        for m in self._targets(target):
            r = SurroundingRectangle(m, buff=buff, corner_radius=0.12, color=color, stroke_width=4, fill_color=color, fill_opacity=0 if dashed else 0.2)
            g.add(DashedVMobject(r, num_dashes=max(16, int(8 * (r.width + r.height)))) if dashed else r)
        g.set_z_index(-1)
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
        if g.get_right()[0] > T.X1 + 0.2:
            g.next_to(m, DOWN, buff=0.3)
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
        body = self._he(text, size=30, width=width, align="center")
        self._flush("eq" if isinstance(target, str) and self.eq is not None else None)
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
    def _words_over(self, on):
        """Keeps the words readable above a dark cover."""
        self._flush()
        if self.words is not None:
            self.words.set_z_index(10 if on else 0)

    def _shade(self, opacity):
        return Rectangle(width=T.W + 0.3, height=T.H + 0.3, stroke_width=0, fill_color="#000000", fill_opacity=opacity)

    def spotlight(self, target, buff=0.3, hold=1.6):
        """מחשיך את כל המסך חוץ מהחלק. Lifts by itself."""
        m = self.pick(target)
        hole = RoundedRectangle(width=m.width + 2 * buff, height=m.height + 2 * buff, corner_radius=0.2).move_to(m)
        shade = Cutout(Rectangle(width=T.W + 0.3, height=T.H + 0.3), hole, fill_color="#000000", fill_opacity=0.75, stroke_width=0).set_z_index(8)
        rim = hole.copy().set_stroke(T.MOVE, 3).set_z_index(9)
        self._words_over(True)
        self.play(FadeIn(shade), Create(rim), run_time=0.5)
        self.pause(hold)
        self.done("spotlight")
        self.play(FadeOut(shade), FadeOut(rim), run_time=0.4)
        self._words_over(False)

    def zoom(self, target, scale=2.6, text=None, hold=1.8):
        """מגדיל חלק קטן למרכז המסך ומחזיר אותו. For exponents, indices and small limits."""
        m = self.pick(target)
        shade = self._shade(0.9).set_z_index(8)
        big = m.copy().set_z_index(9)
        k = min(scale, (T.X1 - T.X0) * 0.75 / max(m.width, 0.1), 3 / max(m.height, 0.1))
        note = self._sentence(text, 36, T.X1 - T.X0 - 0.4).set_z_index(9) if text else None
        self._words_over(True)
        self.play(FadeIn(shade), big.animate.scale(k).move_to([0, 0.8, 0]).set_color(T.MOVE), run_time=0.8)
        if note:
            note.next_to(big, DOWN, buff=0.5)
            self.play(FadeIn(note), run_time=0.4)
        self.pause(hold if not text else max(hold, reading_time(text)))
        self.done("zoom")
        self.play(FadeOut(shade), *([FadeOut(note)] if note else []), Transform(big, m.copy()), run_time=0.8)
        self.remove(big)
        self._words_over(False)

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
    def _cell(self, content, size, color=T.INK, width=6.0):
        """'$...$' is a formula, anything else is Hebrew text."""
        if content.startswith("$") and content.endswith("$") and content.count("$") == 2:
            e = Eq(content[1:-1], size=size * 1.35, color=color)
            return e.scale(min(1, width / e.width))
        return self._he(content, size=size, color=color, width=width)

    def trap(self, wrong, right, why, head="מלכודת נפוצה"):
        """הטעות מול הנכון: wrong ו-right הן נוסחאות, why הוא משפט."""
        z = self._panel_zone()
        top = He(head, size=44, weight="BOLD", color=T.MOVE, width=z.w, max_lines=1)
        cards, w = VGroup(), z.w - 0.3 if not T.WIDE else 6.3
        for tex, col, mark in ((wrong, T.CANCEL, ex(0.6)), (right, T.NEW, tick(0.6))):
            e = Eq(tex, size=66)
            e.scale(min(1, (w - 1.9) / e.width, 1.8 / e.height))
            p = RoundedRectangle(width=w, height=2.3, corner_radius=0.2, color=col, stroke_width=3.5, fill_color=col, fill_opacity=0.12)
            cards.add(VGroup(p, e.move_to(p).shift(RIGHT * (0 if T.WIDE else 0.3)), mark.move_to(p.get_corner(UL) + [0.6, -0.55, 0] if T.WIDE else [p.get_left()[0] + 0.7, p.get_y(), 0])))
        cards.arrange(LEFT if T.WIDE else DOWN, buff=0.45)
        text = self._sentence(why, 36, z.w - 0.2, 3, color=T.SOFT)
        whole = VGroup(top, cards, text).arrange(DOWN, buff=0.45)
        whole.move_to([z.center[0], self._heart(z, whole.height), 0])
        bad, good = cards
        self.play(FadeIn(top), FadeIn(bad[:2]), run_time=0.5)
        self.pause(0.9)
        self.play(Create(bad[2]), run_time=0.35)
        self.shake(bad)
        self.play(FadeIn(good[:2], shift=UP * 0.3), run_time=0.5)
        self.play(Create(good[2]), FadeIn(text), run_time=0.4)
        self.track("trap", whole)
        self.wait(reading_time(why) * self.pace)
        self.done("trap", f"{wrong}  |  {right}")

    def think(self, text, seconds=5, head="עצרו ונסו לבד"):
        """שאלה לצופה, עם שעון שמתרוקן לפני שהתשובה מופיעה. The stage stays visible, dimmed, behind the question."""
        self._flush()
        self._read()
        shade = self._shade(0.78).set_z_index(11)
        w = min(9.6, T.X1 - T.X0 - 1.0)
        top = He(head, size=44, weight="BOLD", color=T.MOVE, width=w)
        body = self._sentence(text, 40, w, 4)
        ring = Arc(radius=0.55, start_angle=PI / 2, angle=TAU, color=T.EDGE, stroke_width=11)
        g = VGroup(top, body, ring).arrange(DOWN, buff=0.45).move_to([0, 0.1 if T.WIDE else 1.0, 0])
        run = Arc(radius=0.55, start_angle=PI / 2, angle=TAU, color=T.MOVE, stroke_width=11).move_to(ring)
        panel = RoundedRectangle(width=min(max(g.width, 6) + 1.2, T.X1 - T.X0), height=g.height + 0.9, corner_radius=0.22, color=T.MOVE, stroke_width=3,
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
        cw = min(cw, max(natural, 2.2 if T.WIDE else cw * 0.8))
        hs = [max(m.height for m in r) + (0.42 if T.WIDE else 0.62) for r in grid]
        if sum(hs) > z.h:
            raise LayoutError(f"the table needs height {sum(hs):.1f} of {z.h:.1f}; split it in two")
        y, lines = self._heart(z, sum(hs)) + sum(hs) / 2, VGroup()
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
        """פיצול למקרים. cases: [(condition_tex, 'text', result_tex or None), ...], from the top (in wide: from the right)."""
        z = self._panel_zone()
        n = len(cases)
        if n > 3:
            raise LayoutError("at most 3 cases on one screen")
        gap = 0.35
        w = (z.w - gap * (n - 1)) / n if T.WIDE else z.w - 0.7
        q = self._cell(question, 42, T.INK, z.w - 1.2)
        qb = RoundedRectangle(width=q.width + 0.8, height=q.height + 0.5, corner_radius=0.18, color=T.MOVE, stroke_width=3, fill_color=T.PANEL,
                              fill_opacity=1)
        q.move_to(qb)
        inner = VGroup()
        for i, (cond, text, tex) in enumerate(cases):
            a = Eq(cond, size=54, color=T.CYCLE[i])
            a.scale(min(1, (w - 0.5) / a.width))
            parts = VGroup(a, self._he(text, size=32, width=w - 0.5, color=T.SOFT))
            if tex:
                e = Eq(tex, size=52)
                parts.add(e.scale(min(1, (w - 0.5) / e.width)))
            inner.add(parts.arrange(DOWN, buff=0.27))
        hs = [max(c.height for c in inner) + 0.5] * n if T.WIDE else [c.height + 0.5 for c in inner]
        total = qb.height + (0.9 + hs[0] if T.WIDE else 0.5 + sum(hs) + gap * (n - 1))
        if total > z.h:
            raise LayoutError("the cases are too tall; shorten the texts")
        top = self._heart(z, total) + total / 2
        VGroup(qb, q).move_to([z.center[0], top - qb.height / 2, 0])
        cards, y = VGroup(), top - qb.height - (0.9 if T.WIDE else 0.5)
        for i, (c, h) in enumerate(zip(inner, hs)):
            p = RoundedRectangle(width=w, height=h, corner_radius=0.18, color=T.CYCLE[i], stroke_width=3, fill_color=T.CYCLE[i], fill_opacity=0.1)
            p.move_to([z.x1 - w / 2 - i * (w + gap) if T.WIDE else z.x0 + w / 2, y - h / 2, 0])
            y -= 0 if T.WIDE else h + gap
            cards.add(VGroup(p, c.move_to(p)))
        self.play(FadeIn(qb), FadeIn(q), run_time=0.5)
        self.wait(reading_time(question) * 0.7 * self.pace)
        spine = z.x1 - 0.25
        for c, (_, text, _t) in zip(cards, cases):
            col = c[0].get_stroke_color()
            if T.WIDE:
                a = VGroup(Arrow(qb.get_bottom(), c[0].get_top(), color=col, buff=0.08, stroke_width=5, tip_length=0.22))
            else:                                                   # a rail on the right, with a branch to every case
                a = VGroup(Line([spine, qb.get_y() if qb.get_right()[0] < spine else qb.get_bottom()[1], 0], [spine, c[0].get_y(), 0], color=T.EDGE, stroke_width=5),
                           Arrow([spine, c[0].get_y(), 0], c[0].get_right(), color=col, buff=0, stroke_width=5, tip_length=0.2, max_tip_length_to_length_ratio=0.6))
                if qb.get_right()[0] < spine:
                    a.add(Line(qb.get_right(), [spine, qb.get_y(), 0], color=T.EDGE, stroke_width=5))
                a[0].set_z_index(-2)
            with self.middle("branch"):
                self.play(*[Create(m) for m in a], FadeIn(c, shift=DOWN * 0.2), run_time=0.6)
            self.wait((reading_time(text) + 0.6) * self.pace)
        self.track("branches", VGroup(qb, cards))
        self.done("branches", question)
        return cards

    def number_line(self, lo, hi, points=(), shade=(), signs=None, unit_ticks=True):
        """ישר המספרים. points: [(x, 'open'|'closed', label_tex)], shade: [(a, b)] with None for infinity,
        signs: one '+' or '-' per region between the points."""
        z = self._panel_zone()
        y = self._heart(z, 2.4)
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
        w = z.w / 2 - (0.25 if T.WIDE else 0.1)
        sides = VGroup()
        for i, (head, items) in enumerate((right, left)):
            c = (T.FOCUS, T.ALT)[i]
            col = VGroup(He(head, size=36, weight="BOLD", color=c, width=w - 0.4, max_lines=1 if T.WIDE else 2, align="center"), *[self._cell(t, 31, width=w - (0.7 if T.WIDE else 0.4)) for t in items])
            col.arrange(DOWN, buff=0.36 if T.WIDE else 0.5)
            sides.add(col)
        h = max(s.height for s in sides) + 0.6
        if h > z.h:
            raise LayoutError(f"the comparison needs height {h:.1f} of {z.h:.1f}; use fewer items")
        frames = VGroup()
        for i, s in enumerate(sides):
            p = RoundedRectangle(width=w, height=h, corner_radius=0.18, color=(T.FOCUS, T.ALT)[i], stroke_width=2.5, fill_color=(T.FOCUS, T.ALT)[i], fill_opacity=0.1)
            p.move_to([(1 - 2 * i) * (w / 2 + (0.25 if T.WIDE else 0.1)), self._heart(z, h), 0])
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
