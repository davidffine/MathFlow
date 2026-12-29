"""Matrix steps in which every number is seen being computed. Values come from SymPy, never by hand."""
from difflib import SequenceMatcher
import sympy as sp
from manim import (VGroup, VMobject, Line, Circle, FadeIn, FadeOut, Create, LaggedStart, Transform, ReplacementTransform, AnimationGroup, SurroundingRectangle,
                   UP, DOWN, LEFT, RIGHT)
from . import theme as T
from .theme import LayoutError
from .tex import Eq, bare
from .morph import fly


def lx(v): return sp.latex(sp.nsimplify(v) if isinstance(v, float) else sp.sympify(v))


def par(v):
    """A factor as it must be written after a dot: negatives and sums get brackets."""
    v = sp.sympify(v)
    return rf"\left({lx(v)}\right)" if v.could_extract_minus_sign() or v.is_Add else lx(v)


class Mat(VGroup):
    """A matrix whose entries are separate objects: m.cells[row][col], counted from 0."""

    def __init__(self, M, bar=0, size=54, delim="[", color=T.INK, empty=False, pitch=None):
        super().__init__()
        self.M = sp.Matrix(M)
        self.bar, self.size, self.delim = bar, size, delim
        r, c = self.M.shape
        self.cells = [[Eq(lx(self.M[i, j]), size=size, color=color) for j in range(c)] for i in range(r)]
        wide = [max(self.cells[i][j].width for i in range(r)) for j in range(c)]
        k = size / 54
        tall = max(e.height for row in self.cells for e in row)
        self.vp = max(0.92 * k, tall + 0.3 * k)
        gap = 0.62 * k
        if pitch:
            wide = [max(w, pitch - gap) for w in wide]
        xs, x = [], 0.0
        for j in range(c):
            if bar and j == c - bar:
                x += 0.3 * k
                self.bar_x = x - 0.3 * k + 0.02
            xs.append(x + wide[j] / 2)
            x += wide[j] + gap
        total = x - gap
        for i in range(r):
            for j in range(c):
                self.cells[i][j].move_to([xs[j], -i * self.vp, 0])
        top, bot, a, b, lip = 0.5 * self.vp, -(r - 0.5) * self.vp, -0.28 * k, total + 0.28 * k, 0.16 * k
        lip = 0 if delim == "|" else lip

        def bracket(x0, d):
            m = VMobject(stroke_color=color, stroke_width=3.6 * k)
            m.set_points_as_corners([[x0 + d, top, 0], [x0, top, 0], [x0, bot, 0], [x0 + d, bot, 0]])
            return m
        self.frame = VGroup(bracket(a, lip), bracket(b, -lip))
        if bar:
            bx = (xs[c - bar] - wide[c - bar] / 2 + xs[c - bar - 1] + wide[c - bar - 1] / 2) / 2
            self.frame.add(Line([bx, top, 0], [bx, bot, 0], stroke_width=2.2 * k, color=T.DIM))
        self.add(self.frame, *([] if empty else [e for row in self.cells for e in row]))

    def row(self, i): return VGroup(*self.cells[i])

    def col(self, j): return VGroup(*[r[j] for r in self.cells])


def next_gauss_op(M, reduced, ncols):
    """The next elimination step as ('swap',i,j) / ('scale',i,k) / ('add',target,source,k), rows from 1. None = done."""
    M = sp.Matrix(M)
    r = 0
    piv = []
    for c in range(ncols):
        rows = [i for i in range(r, M.rows) if sp.simplify(M[i, c]) != 0]
        if not rows:
            continue
        if rows[0] != r or (abs(M[r, c]) != 1 and any(M[i, c] in (1, -1) for i in rows)):
            j = next((i for i in rows if M[i, c] in (1, -1)), rows[0])
            if j != r:
                return ("swap", r + 1, j + 1)
        if reduced and M[r, c] != 1 and all(sp.sympify(M[r, k] / M[r, c]).is_integer for k in range(M.cols)):
            return ("scale", r + 1, 1 / M[r, c])
        for i in range(r + 1, M.rows):
            if sp.simplify(M[i, c]) != 0:
                return ("add", i + 1, r + 1, -M[i, c] / M[r, c])
        piv.append(c)
        r += 1
        if r == M.rows:
            break
    if reduced:
        for k in range(len(piv) - 1, -1, -1):
            c = piv[k]
            if M[k, c] != 1:
                return ("scale", k + 1, 1 / M[k, c])
            for i in range(k):
                if M[i, c] != 0:
                    return ("add", i + 1, k + 1, -M[i, c])
    return None


class MatrixSteps:
    """Mixed into Lesson. Use layout='matrix' for row operations and 'full' for products and determinants."""
    mat = None
    log = None

    def _mat_room(self): return 6.5 if T.WIDE else 5.5          # width; the rest of the line belongs to the operation

    def _mat_tall(self): return 3.9 if T.WIDE else 4.6

    def _place_mat(self, m):
        z, side = self.zones["main"], self.layout == "matrix"
        k = min(1 if T.WIDE else 1.3, (self._mat_room() if side else z.w) / m.width, self._mat_tall() / m.height)
        if k < 0.6:
            raise LayoutError(f"a {m.M.rows}x{m.M.cols} matrix with these entries is too big for the stage")
        m.scale(k)
        m.k = k
        top = z.y1 - (0.05 if T.WIDE else 1.15)          # room for a sentence above it
        return m.move_to([z.x0 + self._mat_room() / 2 + 0.1 if side else z.center[0], top - m.height / 2, 0])

    def _below(self, height, gap=0.5):
        """Centre for something written under the matrix, clear of words that stand there."""
        low = self.mat.get_bottom()[1]
        if self.words is not None and self.words.get_top()[1] < low and not (T.WIDE and self.layout == "matrix"):
            low = self.words.get_bottom()[1]
        y = low - gap - height / 2
        if y - height / 2 < self.zones["main"].y0:
            raise LayoutError("no room under the matrix; use a shorter sentence, or a smaller matrix")
        return y

    @staticmethod
    def _band(cells, color):
        """A see-through strip over a row or a column."""
        return SurroundingRectangle(cells, buff=0.13, corner_radius=0.1, color=color, stroke_width=3.5, fill_color=color, fill_opacity=0.24).set_z_index(-1)

    def matrix(self, M, bar=0, size=58):
        """Shows a matrix. bar=1 draws the augmented-matrix line before the last column.
        If the current line holds the same numbers (a system, or the matrix itself), they fly from it into their places."""
        old, self.mat = self.mat, self._place_mat(Mat(M, bar=bar, size=size))
        if old is not None:
            self.play(FadeOut(old), run_time=0.3)
        cells = [e for r in self.mat.cells for e in r]
        line, self.eq = self.eq, None
        glyphs = [(g, c) for e in cells for g, c in zip(e, e.classes)]
        pairs = [] if line is None else [(i + k, j + k) for i, j, n in SequenceMatcher(None, line.classes, [c for _, c in glyphs], autojunk=False).get_matching_blocks()
                                         for k in range(n)]
        if len(pairs) >= 0.6 * len(glyphs):
            took, got = {i for i, _ in pairs}, {j for _, j in pairs}
            goes = [FadeOut(r) for r in self.rows] + ([FadeOut(self.notes)] if len(self.notes) else [])
            self.remove(line)
            self.add(*line)
            with self.middle("matrix from the line"):
                self.play(*goes, *[ReplacementTransform(line[i], glyphs[j][0]) for i, j in pairs], *[FadeOut(g) for i, g in enumerate(line) if i not in took],
                          *[FadeIn(g) for j, (g, _) in enumerate(glyphs) if j not in got], FadeIn(self.mat.frame), run_time=1.3)
            self.remove(*line, *[g for g, _ in glyphs])
        else:
            self._enters("matrix", "|".join(bare(sp.latex(v)) for v in self.mat.M))
            goes = [FadeOut(m) for m in (line, *self.rows, *([self.notes] if len(self.notes) else [])) if m is not None]
            self.play(*goes, Create(self.mat.frame), LaggedStart(*[FadeIn(e, scale=0.6) for e in cells], lag_ratio=0.08), run_time=1.2)
        self.rows, self.notes = [], VGroup()
        self.add(self.mat)
        self.pause(0.5)
        self.done("matrix", lx(self.mat.M))
        return self.mat

    def _op_label(self, tex, row):
        e = Eq(tex, size=44, color=T.MOVE)
        x0 = self.mat.get_right()[0] + 0.35
        room = self.zones["main"].x1 - x0
        if e.width > room:
            e.scale(max(room / e.width, 0.6))
        e.move_to([x0 + e.width / 2, self.mat.cells[row][0].get_y(), 0])
        self._enter(e, shift=LEFT * 0.25, seconds=0.35)      # written while the rows light up
        return e

    def _to_log(self, label):
        z = self.zones.get("log")
        if z is None:
            self.play(FadeOut(label), run_time=0.3)
            return
        if self.log is None:
            self.log = VGroup()
        if not T.WIDE:                                       # under the arithmetic, wherever the matrix ends
            z = T.Zone(z.x0, z.x1, z.y0, self.mat.get_bottom()[1] - 2.3)
        end = label.copy().set_color(T.PAST)
        end.scale(min(0.8, (z.w - 0.2) / end.width))
        rows = [*self.log, end]
        while len(rows) > 1 and sum(max(r.height, 0.3) + 0.16 for r in rows) > z.h:
            rows.pop(0)
        y, anims = z.y1, [FadeOut(r) for r in self.log if r not in rows]
        for r in rows:
            h = max(r.height, 0.3)
            at = [z.x0 + 0.1 + r.width / 2 if T.WIDE else z.center[0], y - h / 2, 0]
            anims.append(r.animate.move_to(at)) if r is not end else end.move_to(at)
            y -= h + 0.16
        self.play(*anims, Transform(label, end), run_time=0.6)
        self.remove(label, *self.log)
        self.log = VGroup(*[r for r in rows if r is not end], label)
        self.add(self.log)

    def _bench(self, exprs, links, speed, results):
        """Writes one small calculation per column under the matrix, then collapses each into its value.
        links: per column {part name: (source formula, its part or None)}. Returns the value mobjects."""
        z = self.zones["main"]
        n = len(exprs)
        slot = z.w / n
        eqs = [Eq(t, size=50) for t in exprs]
        k = min([1.0] + [(slot - 0.35) / e.width for e in eqs] + [0.95 / e.height for e in eqs])
        y = self._below(max(e.height for e in eqs) * k)
        if k < 0.42:
            raise LayoutError("the arithmetic under the matrix is too wide; use smaller numbers or fewer columns")
        for j, e in enumerate(eqs):
            e.scale(k).move_to([z.x0 + slot * (j + 0.5), y, 0])
        groups, temp = [], VGroup()
        for e, link in zip(eqs, links):
            used, group = set(), []
            for name, (src, part) in link.items():
                if not e.has(name):
                    continue
                used.update(i for o in e.tags[name] for i in o)
                e[name].set_color((src[part] if part else src)[0].get_fill_color())
                go, movers = fly(src, e, name, part)
                temp.add(movers)
                group.append(go)
            rest = VGroup(*[g for i, g in enumerate(e) if i not in used])
            if len(rest):
                temp.add(rest)
                group.append(FadeIn(rest))
            groups.append(AnimationGroup(*group))
        with self.middle("row arithmetic"):
            self.play(LaggedStart(*groups, lag_ratio=0.3), run_time=(1.0 + 0.3 * n) * speed)
        self.remove(temp, *temp)
        self.add(*eqs)
        self.pause(0.5 * speed)
        vals = []
        for e, v in zip(eqs, results):
            vals.append(Eq(lx(v), size=48, color=T.NEW).scale(min(1, k * 1.15)).move_to(e))
        self.play(LaggedStart(*[AnimationGroup(FadeOut(e, scale=0.4), FadeIn(v, scale=1.6)) for e, v in zip(eqs, vals)], lag_ratio=0.25),
                  run_time=(0.5 + 0.15 * n) * speed)
        self.pause(0.25 * speed)
        return vals

    def _land(self, vals, row, new, bands=()):
        """The computed values fly up into their row and the matrix becomes `new`. A new zero under or above a pivot blinks."""
        old = self.mat
        N = Mat(new, bar=old.bar, size=old.size, delim=old.delim)
        N.k = min(getattr(old, "k", 1), self._mat_room() / N.width if self.layout == "matrix" else 99, self._mat_tall() / N.height)
        N.scale(N.k)
        N.move_to([old.get_x(), old.get_top()[1] - N.height / 2, 0])
        go = [Transform(old.frame, N.frame.copy())]
        for i, r in enumerate(old.cells):
            for j, e in enumerate(r):
                if i == row:
                    go.append(FadeOut(e, scale=0.5))
                    go.append(Transform(vals[j], N.cells[i][j].copy().set_color(T.NEW), path_arc=0.4))
                else:
                    go.append(Transform(e, N.cells[i][j].copy()))
        self.play(*go, *[FadeOut(b) for b in bands], run_time=0.9)
        self.remove(old, *vals, *old.submobjects)
        N.cells[row] and N.row(row).set_color(T.NEW)
        self.add(N)
        self.mat = N
        self.pause(0.35)
        self.play(*[c.animate.set_color(T.INK) for r in N.cells for c in r], run_time=0.3)

    def row_add(self, target, source, k, speed=1.0):
        """R_target -> R_target + k R_source. Rows are counted from 1."""
        self.clear_notes()
        k = sp.nsimplify(k)
        t, s = target - 1, source - 1
        M = self.mat.M
        sign = "-" if k.could_extract_minus_sign() else "+"
        a = abs(k) if k.is_number else (-k if sign == "-" else k)
        coef = "" if a == 1 else lx(a)
        label = self._op_label(rf"R_{{{target}}}{sign}@k{{{coef}}}R_{{{source}}}" if coef else rf"R_{{{target}}}{sign}R_{{{source}}}", t)
        bands = [self._band(self.mat.row(s), T.FOCUS), self._band(self.mat.row(t), T.MOVE)]
        self.play(*[FadeIn(b) for b in bands], self.mat.row(s).animate.set_color(T.FOCUS), self.mat.row(t).animate.set_color(T.MOVE), run_time=0.45)
        self.pause(0.3 * speed)
        exprs, links, res = [], [], []
        for j in range(M.cols):
            x, y = M[t, j], M[s, j]
            exprs.append(rf"@t{{{lx(x)}}}{sign}" + (rf"@k{{{coef}}}\cdot @s{{{par(y)}}}" if coef else rf"@s{{{par(y)}}}"))
            links.append({"t": (self.mat.cells[t][j], None), "s": (self.mat.cells[s][j], None), **({"k": (label, "k")} if coef else {})})
            res.append(sp.simplify(x + k * y))
        vals = self._bench(exprs, links, speed, res)
        N = M.copy()
        for j, v in enumerate(res):
            N[t, j] = v
        self._land(vals, t, N, bands)
        self._to_log(label)
        self.done("row_add", f"R{target} -> R{target} + ({k}) R{source}", "ok", "computed")

    def row_scale(self, target, k, speed=1.0):
        """R_target -> k R_target."""
        self.clear_notes()
        k = sp.nsimplify(k)
        if k == 0:
            raise ValueError("multiplying a row by 0 is not a legal row operation")
        t = target - 1
        M = self.mat.M
        label = self._op_label(rf"@k{{{par(k)}}}\cdot R_{{{target}}}", t)
        bands = [self._band(self.mat.row(t), T.MOVE)]
        self.play(FadeIn(bands[0]), self.mat.row(t).animate.set_color(T.MOVE), run_time=0.4)
        exprs = [rf"@k{{{par(k)}}}\cdot @t{{{par(M[t, j])}}}" for j in range(M.cols)]
        links = [{"t": (self.mat.cells[t][j], None), "k": (label, "k")} for j in range(M.cols)]
        res = [sp.simplify(k * M[t, j]) for j in range(M.cols)]
        vals = self._bench(exprs, links, speed, res)
        N = M.copy()
        for j, v in enumerate(res):
            N[t, j] = v
        self._land(vals, t, N, bands)
        self._to_log(label)
        self.done("row_scale", f"R{target} -> ({k}) R{target}", "ok", "computed")

    def row_swap(self, a, b):
        """R_a <-> R_b: the two rows pass each other."""
        self.clear_notes()
        i, j = a - 1, b - 1
        m = self.mat
        label = self._op_label(rf"R_{{{a}}}\leftrightarrow R_{{{b}}}", i)
        self.play(m.row(i).animate.set_color(T.MOVE), m.row(j).animate.set_color(T.FOCUS), run_time=0.4)
        self.pause(0.25)
        self._to_log(label)
        out = min(m.width + 0.3, T.X1 - m.get_left()[0])                               # row a leaves the matrix on the right and comes back in lower down

        def around(p, q, t):
            return (1 - t) * p + t * q + [out * 4 * t * (1 - t), 0, 0]
        yi, yj = m.cells[i][0].get_y(), m.cells[j][0].get_y()
        with self.middle("row swap ..."):
            self.play(Transform(m.row(i), m.row(i).copy().shift(UP * (yj - yi)), path_func=around), m.row(j).animate.shift(UP * (yi - yj)), run_time=1.5)
        m.cells[i], m.cells[j] = m.cells[j], m.cells[i]
        m.M.row_swap(i, j)
        self.pause(0.4)
        self.play(m.row(i).animate.set_color(T.INK), m.row(j).animate.set_color(T.INK), run_time=0.3)
        self.done("row_swap", f"R{a} <-> R{b}", "ok", "computed")

    def aim(self, row, col, pivot=None):
        """Why the next row operation is made: a red ring on the entry that should become 0, a blue one on the pivot that does it."""
        self.clear_notes()
        g = VGroup()
        for c, q in ((T.CANCEL, (row, col)), (T.FOCUS, pivot)):
            if q:
                m = self.mat.cells[q[0] - 1][q[1] - 1]
                g.add(Circle(radius=max(m.width, m.height) / 2 + 0.16, color=c, stroke_width=4).move_to(m))
        self.play(*[Create(q) for q in g], run_time=0.4)
        self.notes.add(g)
        self.pause(0.35)
        self.done("aim")

    def eliminate(self, reduced=True, narrate=True, limit=14):
        """Runs Gauss (reduced=False) or Gauss-Jordan to the end, one animated operation at a time.
        narrate=True sets the goal of each stage on top and rings the entry that is about to become 0."""
        n = self.mat.M.cols - self.mat.bar
        stage = None
        for step in range(limit):
            op = next_gauss_op(self.mat.M, reduced, n)
            if op is None:
                self.clear_notes()
                if narrate and stage:
                    self.reached()
                return self.mat.M
            speed = 1.0 if step < 2 else 0.6
            col = next((c for c in range(n) if op[0] == "add" and self.mat.M[op[2] - 1, c] != 0), None)
            now = "up" if op[0] == "add" and op[1] < op[2] else "down" if op[0] == "add" else stage
            if narrate and now and now != stage:
                self.goal("אפסים מתחת לאיבר המוביל" if now == "down" else "אפסים גם מעליו")
                stage = now
            if op[0] == "swap":
                self.row_swap(op[1], op[2])
            elif op[0] == "scale":
                self.row_scale(op[1], op[2], speed)
            else:
                if narrate:
                    self.aim(op[1], col + 1, (op[2], col + 1))
                self.row_add(op[1], op[2], op[3], speed)
        self.warn("elimination stopped at the step limit")
        return self.mat.M

    # ---- products, transpose, determinants ---------------------------------------------------------
    def matmul(self, A, B, slow=2, size=50):
        """A B entry by entry: a row of A meets a column of B, the sum is written out, the value lands in place."""
        A, B = sp.Matrix(A), sp.Matrix(B)
        if A.cols != B.rows:
            raise ValueError("inner sizes differ, the product does not exist")
        C = A * B
        a, b, c = Mat(A, size=size), Mat(B, size=size), Mat(C, size=size)
        eqs = Eq("=", size=60)
        z = self.zones["main"]
        self._flush(top=z.y1, about=z.y1 - 2)                     # words go above the product
        top = self.words.get_bottom()[1] - 0.4 if self.words is not None else z.y1 - 0.2
        if T.WIDE:
            line = VGroup(a, b, eqs, c).arrange(RIGHT, buff=0.35)
        else:                                                     # factors, then the arithmetic, then the result: read downwards
            line = VGroup(VGroup(a, b).arrange(RIGHT, buff=0.35), VGroup(eqs, c).arrange(RIGHT, buff=0.35))
            line.arrange(DOWN, buff=1.9)
        if z.w / line.width < 0.6 or (top - z.y0) / line.height < 0.6:
            raise LayoutError("the product does not fit; use layout='full' or smaller matrices")
        a.k = b.k = c.k = min(1 if T.WIDE else 1.35, z.w / line.width, (top - z.y0) / line.height)
        line.scale(c.k)
        line.move_to([z.center[0], top - line.height / 2, 0])
        self.play(FadeIn(a), FadeIn(b), FadeIn(eqs), Create(c.frame), run_time=1.0)
        self.track("product", line)
        self.pause(0.6)
        y = max((line.get_bottom()[1] + z.y0) / 2, z.y0 + 0.45) if T.WIDE else (a.get_bottom()[1] + c.get_top()[1]) / 2 - 0.05
        count = 0
        for i in range(C.rows):
            for j in range(C.cols):
                sp_ = 1.0 if count < slow else 0.45
                row, col = a.row(i), b.col(j)
                r1, r2 = self._band(row, T.FOCUS), self._band(col, T.MOVE)
                self.play(FadeIn(r1), FadeIn(r2), row.animate.set_color(T.FOCUS), col.animate.set_color(T.MOVE), run_time=0.6 * sp_)
                e = Eq("+".join(rf"@a{q}{{{par(A[i, q]) if q else lx(A[i, q])}}}\cdot @b{q}{{{par(B[q, j])}}}" for q in range(A.cols))
                       + rf"=@v{{{lx(C[i, j])}}}", size=52 if T.WIDE else 62)
                e.scale(min(1, z.w / e.width)).move_to([z.center[0], y, 0])
                named = {g for q in range(A.cols) for p in "ab" for o in e.tags[f"{p}{q}"] for g in o}
                val = {g for o in e.tags["v"] for g in o}
                rest = VGroup(*[g for k, g in enumerate(e) if k not in named | val])
                movers, trips = [], []
                for q in range(A.cols):
                    for src, name, colr in ((a.cells[i][q], f"a{q}", T.FOCUS), (b.cells[q][j], f"b{q}", T.MOVE)):
                        e[name].set_color(colr)
                        go, m = fly(src, e, name)
                        movers.append(m)
                        trips.append(go)
                with self.middle(f"product entry {i + 1},{j + 1}"):
                    self.play(LaggedStart(*trips, lag_ratio=0.15), FadeIn(rest), run_time=1.6 * sp_)
                self.remove(*movers)
                parts = VGroup(*[g for k, g in enumerate(e) if k in named])
                self.add(parts)
                v = e["v"].set_color(T.NEW)
                self.play(FadeIn(v, scale=1.5), run_time=0.4 * sp_)
                self.pause(0.6 * sp_)
                land = v.copy()
                self.play(Transform(land, c.cells[i][j].copy().set_color(T.NEW), path_arc=-0.5), run_time=0.8 * sp_)
                self.remove(land)
                self.add(c.cells[i][j].set_color(T.NEW))
                self.play(FadeOut(VGroup(parts, rest, v)), FadeOut(r1), FadeOut(r2), row.animate.set_color(T.INK),
                          col.animate.set_color(T.INK), c.cells[i][j].animate.set_color(T.INK), run_time=0.4 * sp_)
                count += 1
        self.mat = c
        self.extras = [q for q in self.extras if q[0] != "product"] + [("factor", a), ("factor", b)]
        self.pause(0.8)
        self.done("matmul", lx(C), "ok", "computed")
        return C

    def transpose(self):
        """Every entry flies to its mirror place; the main diagonal stays."""
        self.clear_notes()
        m = self.mat
        N = Mat(m.M.T, size=m.size)
        N.k = min(getattr(m, "k", 1), self._mat_tall() / N.height, self.zones["main"].w / N.width)
        N.scale(N.k).move_to([m.get_x(), m.get_top()[1] - N.height / 2, 0])
        d = min(m.M.shape)
        self.play(*[m.cells[i][i].animate.set_color(T.FOCUS) for i in range(d)], run_time=0.5)
        self.pause(0.6)
        with self.middle("transpose ..."):
            self.play(Transform(m.frame, N.frame.copy()),
                      *[Transform(m.cells[i][j], N.cells[j][i].copy().set_color(T.FOCUS if i == j else T.MOVE), path_arc=0 if i == j else 1.2)
                        for i in range(m.M.rows) for j in range(m.M.cols)], run_time=2.2)
        self.remove(m, *m.submobjects)
        self.add(N)
        self.mat = N
        self.pause(0.8)
        self.done("transpose", lx(N.M), "ok", "computed")

    def det2(self):
        """2x2 determinant: the two diagonals are drawn and their products become the formula."""
        self.clear_notes()
        m = self.mat
        if m.M.shape != (2, 2):
            raise ValueError("det2 needs a 2x2 matrix")
        (a, b), (c, d) = [[m.M[i, j] for j in range(2)] for i in range(2)]
        if m.delim != "|":
            bars = Mat(m.M, size=m.size, delim="|")
            bars.scale(m.frame.height / bars.frame.height).move_to(m.get_center())
            self.play(Transform(m.frame, bars.frame), *[m.cells[i][j].animate.move_to(bars.cells[i][j]) for i in range(2) for j in range(2)], run_time=0.6)
        l1 = Line(m.cells[0][0].get_center(), m.cells[1][1].get_center(), color=T.FOCUS, stroke_width=26, stroke_opacity=0.35)
        l2 = Line(m.cells[0][1].get_center(), m.cells[1][0].get_center(), color=T.CANCEL, stroke_width=26, stroke_opacity=0.35)
        val = sp.simplify(m.M.det())
        e = Eq(rf"@a{{{lx(a)}}}\cdot @d{{{par(d)}}}-@b{{{par(b)}}}\cdot @c{{{par(c)}}}", size=60)
        z = self.zones["main"]
        e.scale(min(1, z.w / e.width))
        e.move_to([z.center[0], self._below(e.height, 0.7), 0])
        spots = {"a": m.cells[0][0], "d": m.cells[1][1], "b": m.cells[0][1], "c": m.cells[1][0]}
        flat = {n: {i for o in e.tags[n] for i in o} for n in spots}
        marks = VGroup(*[g for i, g in enumerate(e) if not any(i in s for s in flat.values())])
        for line, names, col in ((l1, "ad", T.FOCUS), (l2, "bc", T.CANCEL)):
            self.play(Create(line), run_time=0.6)
            for n in names:
                e[n].set_color(col)
            trips = [fly(spots[n], e, n) for n in names]
            self.play(*[go for go, _ in trips], run_time=1.0)
            self.remove(*[q for _, q in trips])
            self.add(*[e[n] for n in names])
        self.play(FadeIn(marks), FadeOut(l1), FadeOut(l2), run_time=0.5)
        self.remove(marks, *[e[n] for n in spots])
        self.eq = e
        self.add(e)
        e.remember_colors()
        self.pause(1.0)
        self.done("det2", e.latex, "ok", "computed")
        self.morph(lx(val), "det2 value")
        return val

    def expand_det(self, row=1):
        """Cofactor expansion along a row: row and column are struck out and what is left becomes the minor."""
        self.clear_notes()
        m, r = self.mat, row - 1
        M, n = m.M, m.M.rows
        z = self.zones["main"]
        if T.WIDE and abs(m.get_top()[1] - z.y1) > 0.6:
            self.play(m.animate.move_to([m.get_x(), z.y1 - 0.1 - m.height / 2, 0]), run_time=0.5)
        self.play(m.row(r).animate.set_color(T.FOCUS), run_time=0.3)
        terms, size = VGroup(), 38
        for j in range(n):
            s = "-" if (r + j) % 2 else ("+" if j else "")
            sub = M.minor_submatrix(r, j)
            head = Eq(rf"{s}@e{{{par(M[r, j]) if j or s else lx(M[r, j])}}}\cdot", size=size + 6)
            mm = Mat(sub, size=size, delim="|")
            terms.add(VGroup(head, mm).arrange(RIGHT, buff=0.18))
        terms.arrange(RIGHT, buff=0.3)
        k = min(1, z.w / terms.width)
        if k < 0.6:
            raise LayoutError("the expansion is too wide; expand a 3x3 matrix, or use layout='full'")
        terms.scale(k).move_to([z.center[0], self._below(terms.height, 0.7), 0])
        for j in range(n):
            head, mm = terms[j]
            hr = Line(m.row(r).get_left() + LEFT * 0.15, m.row(r).get_right() + RIGHT * 0.15, color=T.CANCEL, stroke_width=5)
            vc = Line(m.col(j).get_top() + UP * 0.12, m.col(j).get_bottom() + DOWN * 0.12, color=T.CANCEL, stroke_width=5)
            keep = [(i, q) for i in range(n) for q in range(n) if i != r and q != j]
            self.play(Create(hr), Create(vc), *[m.cells[i][q].animate.set_color(T.MOVE) for i, q in keep], run_time=0.7)
            sp_ = 1.0 if j == 0 else 0.7
            head["e"].set_color(T.FOCUS)
            go, pe = fly(m.cells[r][j], head, "e")
            sign = VGroup(*[g for i, g in enumerate(head) if i not in {i for o in head.tags["e"] for i in o}])
            ms = [m.cells[i][q].copy() for i, q in keep]
            ends = [mm.cells[a][b] for a in range(n - 1) for b in range(n - 1)]
            for e in ends:
                e.set_color(T.MOVE)
            with self.middle(f"minor {j + 1}"):
                self.play(go, FadeIn(sign), Create(mm.frame), *[Transform(a, b.copy()) for a, b in zip(ms, ends)], run_time=1.5 * sp_)
            self.remove(pe, sign, *ms)
            self.add(head, mm)
            self.pause(0.5 * sp_)
            self.play(FadeOut(hr), FadeOut(vc), *[m.cells[i][q].animate.set_color(T.INK) for i, q in keep],
                      *[e.animate.set_color(T.INK) for e in ends], run_time=0.4)
        self.track("expansion", terms)
        self.done("expand_det", "", "ok", "computed")
        vals = [M[r, j] * (-1) ** (r + j) * M.minor_submatrix(r, j).det() for j in range(n)]
        nums = VGroup()
        for j, v in enumerate(vals):
            t = lx(v) if j == 0 or v.could_extract_minus_sign() else "+" + lx(v)
            nums.add(Eq(t, size=56, color=T.NEW).move_to([terms[j].get_x(), terms.get_y() if T.WIDE else terms.get_bottom()[1] - 0.75, 0]))
        with self.middle("minor values"):
            self.play(LaggedStart(*[AnimationGroup(FadeOut(t if T.WIDE else t.copy(), target_position=v, scale=0.3), FadeIn(v, scale=1.5)) for t, v in zip(terms, nums)],
                                  lag_ratio=0.4), run_time=1.8)
        if T.WIDE:
            self.extras = [q for q in self.extras if q[0] != "expansion"]
        self.pause(0.6)
        tot = Eq(lx(sp.simplify(sum(vals))), size=64 if T.WIDE else 72, color=T.NEW).move_to([z.center[0], nums.get_bottom()[1] - (0.55 if T.WIDE else 0.95), 0])
        self.play(*[FadeOut(v.copy(), target_position=tot, scale=0.5) for v in nums], FadeIn(tot, scale=0.5), run_time=0.9)
        self.track("minor values", nums)
        self.notes.add(tot)
        self.pause(1.0)
        assert sp.simplify(sum(vals) - M.det()) == 0
        self.done("det value", lx(M.det()), "ok", "computed")
        return M.det()
