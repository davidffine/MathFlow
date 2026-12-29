"""Turns one Eq into another so that every part is seen travelling to its new place."""
from difflib import SequenceMatcher
import numpy as np
from manim import (AnimationGroup, Transform, FadeIn, FadeOut, VGroup, smooth, squish_rate_func)

FAR = 3.2   # an unnamed lone glyph does not fly further than this; it fades instead


def _phase(a, b): return squish_rate_func(smooth, a, b)


def hop(height):
    """A path that rises over whatever stands between start and end."""
    def path(a, b, t):
        return (1 - t) * a + t * b + np.array([0, 4 * height * t * (1 - t), 0])
    return path


def _blocks(ca, cb):
    return SequenceMatcher(None, ca, cb, autojunk=False).get_opcodes()


class Plan:
    """Collects (start, end) glyph pairs. Nothing on stage is touched until .animate()."""

    def __init__(self):
        self.moves, self.outs, self.ins = [], [], []   # moves: (start mob, end mob, hop height)

    def move(self, a, b, arc=0): self.moves.append((a, b, arc))

    def ride(self, A, B, ia, ib, arc):
        """One named part travels: equal glyphs move, changed glyphs reshape on the way."""
        ga, gb = [A[i] for i in ia], [B[i] for i in ib]
        shift = VGroup(*gb).get_center() - VGroup(*ga).get_center()
        for op, i1, i2, j1, j2 in _blocks([A.classes[i] for i in ia], [B.classes[i] for i in ib]):
            if op == "equal":
                for a, b in zip(ga[i1:i2], gb[j1:j2]):
                    self.move(a, b, arc)
                continue
            if op == "replace" and i2 - i1 == j2 - j1:      # + turns into - on the way: cross-fade in place
                for a, b in zip(ga[i1:i2], gb[j1:j2]):
                    self.move(a, a.copy().move_to(b).set_opacity(0), arc)
                    self.move(b.copy().move_to(a).set_opacity(0), b, arc)
                continue
            for a in ga[i1:i2]:
                self.move(a, a.copy().shift(shift).set_opacity(0), arc)
            for b in gb[j1:j2]:
                self.move(b.copy().shift(-shift).set_opacity(0), b, arc)

    def animate(self, run_time):
        t0, t1 = (0.12, 0.86) if (self.outs or self.ins) else (0, 1)
        anims, movers = [], VGroup()
        for a, b, arc in self.moves:
            m, end = a.copy(), b.copy()
            movers.add(m)
            anims.append(Transform(m, end, rate_func=_phase(t0, t1), **({"path_func": hop(arc)} if arc else {})))
        for a in self.outs:
            m = a.copy()
            movers.add(m)
            anims.append(FadeOut(m, scale=0.5, rate_func=_phase(0, 0.4)))
        for b, frm in self.ins:
            m = b.copy()
            movers.add(m)
            anims.append(FadeIn(m, shift=frm, scale=0.7 if not np.any(frm) else 1, rate_func=_phase(0.35 if np.any(frm) else 0.6, 1)))
        return AnimationGroup(*anims, run_time=run_time), movers


def plan(A, B, arcs=(), extra=None, merge=None, split=None, drop=None, gone=(), born=None):
    """arcs: names that fly in an arc.
    extra: another Eq (a rule card, a pinned formula) that supplies parts missing in A.
    merge: {"new": ["old1","old2"]}   split: {"old": ["new1","new2"]}   drop: {"new name": direction}
    gone: names in A that disappear even if B still has a part with that name
    born: {"new name": object} parts that fly out of an object on screen, such as the mark at the end of the line"""
    P = Plan()
    ua, ub = set(), set()
    merge, split, drop = merge or {}, split or {}, drop or {}
    for n in gone:
        for i in (i for occ in A.indices(n) for i in occ):
            ua.add(i)
            P.outs.append(A[i])

    for n, src in (born or {}).items():
        for occ in B.tags.get(n, []):
            c = VGroup(*[B[j] for j in occ]).get_center()
            for j in occ:
                ub.add(j)
                P.move(B[j].copy().shift(src.get_center() - c), B[j], 0.35)

    def arc(n, ga, gb):
        if n not in arcs:
            return 0
        return min(1.35, 0.5 * max(ga.height, gb.height) + 0.5 * max(A.height, B.height) + 0.15)

    for new, olds in merge.items():
        gb = B[new]
        for i in {i for occ in B.tags[new] for i in occ}:
            ub.add(i)
        for old in olds:
            for occ in A.indices(old):
                for i in occ:
                    if i in ua:
                        continue
                    ua.add(i)
                    a = A[i]
                    P.move(a, a.copy().scale(0.5).move_to(gb.get_center()).set_opacity(0))
        c = gb.get_center()
        for occ in B.tags[new]:
            for j in occ:
                P.ins.append((B[j], np.zeros(3)))
    for old, news in split.items():
        src = VGroup(*A[old])
        for occ in A.indices(old):
            for i in occ:
                if i not in ua:
                    ua.add(i)
                    P.outs.append(A[i])
        for new in news:
            for occ in B.tags[new]:
                grp = VGroup(*[B[j] for j in occ])
                d = src.get_center() - grp.get_center()
                for j in occ:
                    if j not in ub:
                        ub.add(j)
                        P.move(B[j].copy().shift(d).set_opacity(0), B[j])

    # named parts, innermost names first so that a nested part keeps its own identity
    names = sorted((n for n in B.tags if n not in (born or {}) and (A.has(n) or (extra is not None and extra.has(n)))),
                   key=lambda n: min(map(len, B.tags[n])))
    for n in names:
        src = A if A.has(n) else extra
        oa, ob = src.tags[n], B.tags[n]
        if src is A:
            oa = [o for o in oa if not all(i in ua for i in o)]
            if not oa:
                continue
        k = max(len(oa), len(ob))
        for t in range(k):
            ia = [i for i in oa[min(t, len(oa) - 1) if len(oa) <= len(ob) else t]]
            ib = [j for j in ob[min(t, len(ob) - 1) if len(ob) <= len(oa) else t]]
            if src is A:
                ia = [i for i in ia if i not in ua or len(ob) > len(oa)]
            ib = [j for j in ib if j not in ub or len(oa) > len(ob)]
            if not ia or not ib:
                continue
            P.ride(src, B, ia, ib, arc(n, VGroup(*[src[i] for i in ia]), VGroup(*[B[j] for j in ib])))
        for occ in ob:
            ub.update(occ)
        if src is A:
            for occ in oa:
                ua.update(occ)

    # everything unnamed: keep runs that did not change, fade what did
    ra, rb = [i for i in range(len(A)) if i not in ua], [j for j in range(len(B)) if j not in ub]
    # fraction bars pair by place and width, so that a bar never sweeps across a term
    bars_a, bars_b = [i for i in ra if A.classes[i] == "rule"], [j for j in rb if B.classes[j] == "rule"]
    ra, rb = [i for i in ra if i not in bars_a], [j for j in rb if j not in bars_b]
    cost = sorted((np.linalg.norm(A[i].get_center() - B[j].get_center()) + abs(A[i].width - B[j].width), i, j) for i in bars_a for j in bars_b)
    for c, i, j in cost:
        if c < FAR and i in bars_a and j in bars_b:
            P.move(A[i], B[j])
            bars_a.remove(i)
            bars_b.remove(j)
    P.outs += [A[i] for i in bars_a]
    P.ins += [(B[j], np.zeros(3)) for j in bars_b]
    falls = {j: d for n, d in drop.items() for o in B.tags.get(n, []) for j in o}
    for op, i1, i2, j1, j2 in _blocks([A.classes[i] for i in ra], [B.classes[j] for j in rb]):
        near = op == "equal" and (i2 - i1 > 1 or np.linalg.norm(A[ra[i1]].get_center() - B[rb[j1]].get_center()) < FAR)
        if near:
            for i, j in zip(ra[i1:i2], rb[j1:j2]):
                P.move(A[i], B[j])
            continue
        P.outs += [A[i] for i in ra[i1:i2]]
        for j in rb[j1:j2]:
            P.ins.append((B[j], np.array(falls.get(j, [0, 0, 0]), dtype=float)))
    return P


def fly(src, dst, dst_name=None, src_name=None):
    """Animation of one formula (or a named part) travelling into a part of another. Returns (animation, movers)."""
    P = Plan()
    ia = src.indices(src_name)[0] if src_name else list(range(len(src)))
    ib = dst.indices(dst_name)[0] if dst_name else list(range(len(dst)))
    P.ride(src, dst, ia, ib, 0)
    return P.animate(1)
