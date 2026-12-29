"""Eq: a LaTeX formula whose parts carry names, so that each part can move on its own.

Write   @name{...}   around any part, also inside fractions, roots, exponents and matrices:
    Eq(r"@l{2x} @c{+3} = @r{7}")
The same name in the next formula means "this is the same thing" and the part travels there.
"""
import re
import numpy as np
from manim import VGroup, VMobject, TexTemplate
from manim.mobject.text.tex_mobject import SingleStringMathTex
from .theme import EQ_SIZE, INK

TEMPLATE = TexTemplate(
    documentclass=r"\documentclass[preview]{standalone}",
    preamble="\n".join([
        r"\usepackage{amsmath,amssymb,mathtools}",
        r"\newcommand{\mvo}[1]{\special{dvisvgm:raw <g id='#1'>}}",
        r"\newcommand{\mvc}{\special{dvisvgm:raw </g>}}",
    ]))
_TAG = re.compile(r"@([A-Za-z][A-Za-z0-9_]*)\{")
_BIGOPS = re.compile(r"\s*\\(sum|int|iint|oint|lim|prod|bigcup|bigcap|max|min|sup|inf)\b\s*(\\limits)?\s*$")


def _close(s, i):
    """Index of the brace that closes the one opened just before s[i]."""
    depth = 1
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        depth += (c == "{") - (c == "}")
        if depth == 0:
            return i
        i += 1
    raise ValueError(f"unbalanced braces in: {s}")


def _walk(s, emit):
    out, i = [], 0
    while True:
        m = _TAG.search(s, i)
        if not m:
            out.append(s[i:])
            return "".join(out)
        before = s[i:m.start()]
        out.append(before)
        end = _close(s, m.end())
        inner = s[m.end():end]
        rest = s[end + 1:].lstrip()
        script_after = rest[:1] in ("^", "_")
        if script_after and _BIGOPS.match(inner):
            raise ValueError(f"tag the operator together with its limits, not '{inner.strip()}' alone: {s}")
        prev = "".join(out).rstrip()[-1:]
        body = emit(m.group(1), _walk(inner, emit))
        out.append("{" + body + "}" if prev in ("^", "_") or script_after else " " + body)
        i = end + 1


def strip_tags(tex):
    """The formula as plain LaTeX."""
    return _walk(tex, lambda name, body: body + " ")


def tag_text(tex, name):
    """What stands inside each @name{...}, as plain LaTeX."""
    return [strip_tags(tex[m.end():_close(tex, m.end())]).strip() for m in _TAG.finditer(tex) if m.group(1) == name.partition(".")[0]]


def under_bar(tex, name):
    """True when a part with this name stands in the denominator of a fraction."""
    spots = [m.start() for m in _TAG.finditer(tex) if m.group(1) == name.partition(".")[0]]
    for m in re.finditer(r"\\[dt]?frac\s*\{", tex):
        top = _close(tex, m.end())
        low = tex.find("{", top)
        if low >= 0 and any(low <= q <= _close(tex, low + 1) for q in spots):
            return True
    return False


def _expand(tex):
    ids = {}

    def emit(name, body):
        uid = f"mv{sum(map(len, ids.values()))}"
        ids.setdefault(name, []).append(uid)
        return rf"\mvo{{{uid}}}{body}\mvc "
    # _walk resolves inner tags first, so number occurrences by position afterwards
    return _walk(tex, emit), ids


# ---- glyph identity ------------------------------------------------------------------------
_REGISTRY = []
_SIGNS = set()


def _normal(points):
    lo, hi = points.min(0), points.max(0)
    ext = max((hi - lo)[:2].max(), 1e-9)
    return (points - (lo + hi) / 2)[:, :2] / ext


def glyph_class(g):
    """A number shared by glyphs of the same shape, whatever their size. 'rule' = fraction bar."""
    p = g.points
    n = _normal(p)
    w, h = np.ptp(p[:, 0]), np.ptp(p[:, 1])
    if len(p) <= 20 and h < 0.12 * w and np.allclose(np.abs(n[:, 1]), np.abs(n[:, 1]).max(), atol=0.02):
        return "rule"
    for k, q in enumerate(_REGISTRY):
        if len(q) == len(n) and np.abs(q - n).max() < 0.1:
            return k
    _REGISTRY.append(n)
    return len(_REGISTRY) - 1


def bare(tex):
    """A formula without spacing and grouping, to see whether two are the same."""
    return re.sub(r"\\left|\\right|\\[,;:!]|[\s{}]", "", tex)


def entries(tex):
    """The entries of the matrix in a formula, row by row, or None."""
    m = re.search(r"\\begin\{(?:array\}\{[^{}]*\}|[pbv]?matrix\})(.*?)\\end", tex, re.S)
    return "|".join(bare(c) for c in re.split(r"&|\\\\", m.group(1)) if c.strip()) if m else None


SEEN = []          # every formula built in this scene, for the list of symbols in the report
_PLAIN = set("""frac tfrac dfrac cdot times left right big Big bigl bigr quad qquad text phantom displaystyle begin end aligned array
    pmatrix bmatrix vmatrix matrix cases underbrace overbrace mathrm operatorname limits ldots dots cdots colon ne neq hspace hline""".split())


def symbols_of(formulas):
    """The letters and operators in these formulas, in order of appearance."""
    out = {}
    for t in formulas:
        t = re.sub(r"\\(text|phantom|mathrm|operatorname|hspace)\s*\{[^{}]*\}|\\begin\{\w+\}(\{[^{}]*\})?|\\end\{\w+\}|\\[,;:!|\\ ]", " ", t)
        for m in re.finditer(r"\\([A-Za-z]+)(?:_\{[^{}]*\}|_\w)?|[A-Za-z]'*(?:_\{[^{}]*\}|_\w)?", t):
            if m.group(1) not in _PLAIN:
                out.setdefault(m.group(0) if not m.group(1) or m.group(1) not in ("lim", "sum", "int", "prod") else "\\" + m.group(1))
    return list(out)


class Eq(VGroup):
    """A formula. eq["name"] is a VGroup with every occurrence of that part."""

    def __init__(self, tex, size=EQ_SIZE, color=INK, sym=None, colors=None):
        super().__init__()
        body, ids = _expand(tex)
        raw = SingleStringMathTex(body, tex_template=TEMPLATE, font_size=size, color=color)
        glyphs = [g for g in raw.family_members_with_points()]
        where = {id(g): i for i, g in enumerate(glyphs)}
        self.add(*glyphs)
        self.src, self.sym = tex, sym
        self.latex = strip_tags(tex)
        SEEN.append(self.latex)
        self.classes = [glyph_class(g) for g in glyphs]
        self.tags = {}
        for name, uids in ids.items():
            occ = []
            for u in uids:
                grp = raw.id_to_vgroup_dict.get(u)
                idx = [where[id(g)] for g in grp.family_members_with_points() if id(g) in where] if grp else []
                if idx:
                    occ.append(sorted(idx))
            if occ:
                self.tags[name] = sorted(occ)
        self.base = {}
        for name, c in (colors or {}).items():
            if name in self.tags:
                self[name].set_color(c)
        self.remember_colors()

    def remember_colors(self):
        self.base = {i: g.get_fill_color() for i, g in enumerate(self.submobjects)}

    def restore_colors(self):
        for i, g in enumerate(self.submobjects):
            g.set_color(self.base[i])
        return self

    def relation(self):
        """x of the sign that ties the two sides together (=, <, ...), or None."""
        if not _SIGNS:
            _SIGNS.update(glyph_class(g) for g in SingleStringMathTex(r"= \approx \le \ge < >", tex_template=TEMPLATE).family_members_with_points())
        found = [g for g, c in zip(self.submobjects, self.classes) if c in _SIGNS]
        wide = max((g.width for g in found), default=0)
        return next((g.get_x() for g in found if g.width > 0.8 * wide), None)

    def has(self, name): return name in self.tags

    def indices(self, name):
        """Glyph numbers per occurrence. "d.0" means only the first occurrence of part d."""
        base, _, k = name.partition(".")
        if base not in self.tags or (k and int(k) >= len(self.tags[base])):
            raise KeyError(f"no part named '{name}' in {self.src}; parts: {sorted(self.tags)}")
        return [self.tags[base][int(k)]] if k else self.tags[base]

    def occurrences(self, name):
        return [VGroup(*[self.submobjects[i] for i in occ]) for occ in self.indices(name)]

    def __getitem__(self, key):
        if isinstance(key, str):
            return VGroup(*[self.submobjects[i] for occ in self.indices(key) for i in occ])
        return super().__getitem__(key)


def inline_math(tex, size, color):
    """Short formula for use inside a Hebrew line. Returns (mobject, baseline_y)."""
    raw = SingleStringMathTex(rf"\mvo{{ref}}\rule{{1pt}}{{1ex}}\mvc " + strip_tags(tex),
                              tex_template=TEMPLATE, font_size=size, color=color)
    ref = raw.id_to_vgroup_dict["ref"].family_members_with_points()[0]
    y = ref.get_bottom()[1]
    return VGroup(*[g for g in raw.family_members_with_points() if g is not ref]), y
