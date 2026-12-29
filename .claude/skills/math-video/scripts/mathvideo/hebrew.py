"""He: a right-to-left Hebrew paragraph that may hold short $math$ tokens.

Every word is typeset on its own and placed right to left on a shared baseline, so signs and
brackets can never be scrambled by the bidi algorithm.
"""
import re
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from manim import VGroup, VMobject, RIGHT
from .theme import FONT_FILE, INK, NAMES, LayoutError
from .tex import inline_math, strip_tags

HEB = re.compile(r"[\u0590-\u05FF]")
_RISK = re.compile(r"[=+*/^<>{}|\\≤≥≠→∞√∑∫∈\[\]]|\d[.,]\d|(?<![\w\u0590-\u05FF])[-−]\d|\d\s*%|[A-Za-z0-9]\(|\([A-Za-z0-9]")
MAX_INLINE = 9


_COLOURED = re.compile(r"\{(\w+)\|([^{}|]*)\}")


def plain(text):
    """The sentence without colour marks: '{K|קינטית}' -> 'קינטית'."""
    return _COLOURED.sub(r"\2", text)


def _words(text):
    """Splits into words, each a list of (piece, colour key or None). Spaces inside $...$ do not split."""
    runs, at = [], 0
    for m in _COLOURED.finditer(text):
        runs += [(text[at:m.start()], None), (m.group(2), m.group(1))]
        at = m.end()
    runs.append((text[at:], None))
    words, open_ = [], False
    for run, key in runs:
        for tok in re.findall(r"\s+|\$[^$]*\$|[^\s$]+", run):
            if tok.isspace():
                open_ = False
                continue
            if not open_:
                words.append([])
                open_ = True
            words[-1].append((tok, key))
    return words


def lint(text):
    """Problems that make a Hebrew line hard to read. Empty list = fine."""
    out, text = [], plain(text)
    m = _RISK.search(re.sub(r"\$[^$]*\$", " ", text))
    if m:
        out.append(f"raw math '{m.group(0)}' in the Hebrew line; wrap it as $...$ : {text}")
    for tok in re.findall(r"\$([^$]*)\$", text):
        vis = re.sub(r"\\[A-Za-z]+", "#", strip_tags(tok))
        vis = re.sub(r"[{}\s_^]", "", vis)
        if len(vis) > MAX_INLINE:
            out.append(f"'${tok}$' is too long to sit inside a Hebrew line; show it as a formula instead: {text}")
    return out


# Letters are drawn straight from the font file. Manim's own Text returns nothing for some Hebrew words.
_FONT = TTFont(FONT_FILE)
_CMAP, _UPM = _FONT.getBestCmap(), _FONT["head"].unitsPerEm
_WEIGHTS = {"NORMAL": 400, "MEDIUM": 500, "BOLD": 700}
_SETS = {w: _FONT.getGlyphSet(location={"wght": v}) for w, v in _WEIGHTS.items()}
_MIRROR = str.maketrans("()[]", ")(][")


class _Pen(BasePen):
    def __init__(self, glyphs, mob, k, x):
        super().__init__(glyphs)
        self.m, self.k, self.x = mob, k, x

    def p(self, q): return np.array([q[0] * self.k + self.x, q[1] * self.k, 0.0])

    def _moveTo(self, a): self.m.start_new_path(self.p(a))

    def _lineTo(self, a): self.m.add_line_to(self.p(a))

    def _curveToOne(self, a, b, c): self.m.add_cubic_bezier_curve_to(self.p(a), self.p(b), self.p(c))

    def _closePath(self):
        if not self.m.is_closed():
            self.m.close_path()


def _text_piece(s, size, color, weight):
    """One word as a VGroup of letters, baseline at y=0. Hebrew runs right to left, numbers and Latin left to right."""
    runs = re.findall(r"[A-Za-z0-9]+(?:[.,:'’-][A-Za-z0-9]+)*|[^A-Za-z0-9]", s)
    order = [c for r in reversed(runs) for c in (r if r[0].isascii() and r[0].isalnum() else r.translate(_MIRROR))]
    glyphs, k, x, out = _SETS[weight], size / 48 * 0.52 / _UPM, 0.0, VGroup()
    for ch in order:
        name = _CMAP.get(ord(ch))
        if name is None:
            raise LayoutError(f"the font has no letter for '{ch}' (U+{ord(ch):04X}) in: {s}. Write it without niqqud, or inside $...$")
        g = VMobject(fill_color=color, fill_opacity=1, stroke_width=0)
        glyphs[name].draw(_Pen(glyphs, g, k, x))
        if len(g.points):
            out.add(g)
        x += glyphs[name].width * k
    return out


class He(VGroup):
    """He("נציב את $x$", size=34, width=12). Lines wrap at `width`; .lines holds one VGroup per line.
    {key|words} colours words; palette says which colour each key is."""

    def __init__(self, text, size=34, color=INK, weight="NORMAL", width=12.5, align="center",
                 max_lines=None, leading=1.75, palette=None):
        super().__init__()
        self.text = plain(text)
        palette = {**NAMES, **(palette or {})}
        em = size / 48 * 0.52
        space = em * 0.52
        words = []
        for raw in _words(text):
            pieces, x = VGroup(), 0.0
            for part, key in raw:
                if key is not None and key not in palette:
                    raise LayoutError(f"'{{{key}|...}}': no such colour; use {', '.join(palette)}")
                tint = palette[key] if key is not None else color
                if part.startswith("$"):
                    mob, base = inline_math(part[1:-1], size * 1.12, tint)
                else:
                    mob, base = _text_piece(part, size, tint, weight), 0.0
                if not len(mob):
                    continue
                gap = em * 0.1 if len(pieces) else 0
                mob.shift([x - gap - mob.get_right()[0], -base, 0])
                x = mob.get_left()[0]
                pieces.add(mob)
            if len(pieces):
                words.append((pieces, -x))
        lines, cur, used = [], [], 0.0
        for w, wid in words:
            need = wid + (space if cur else 0)
            if cur and used + need > width:
                lines.append(cur)
                cur, used, need = [], 0.0, wid
            cur.append((w, wid))
            used += need
        if cur:
            lines.append(cur)
        if max_lines and len(lines) > max_lines:
            raise LayoutError(f"text needs {len(lines)} lines but only {max_lines} fit; shorten it or split it "
                              f"into two sentences: {text}")
        self.lines = []
        for n, ln in enumerate(lines):
            g, x = VGroup(), 0.0
            for w, wid in ln:
                w.shift([x, -n * em * leading, 0])
                x -= wid + space
                g.add(w)
            total = -(x + space)
            if align == "center":
                g.shift(RIGHT * total / 2)
            self.lines.append(g)
            self.add(g)

    def words(self):
        return [w for ln in self.lines for w in ln]


def reading_time(text):
    """Seconds a student needs to read a line without rushing."""
    n = len(re.sub(r"\$[^$]*\$", " x ", plain(text)).split())
    return max(1.5, 0.7 + 0.36 * n)
