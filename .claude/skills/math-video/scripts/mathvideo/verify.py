"""Checks that each line on screen really follows from the previous one.

compare(a, b) returns (status, note) with status in:
  "ok"          same value / same solutions
  "unverified"  could not be checked by machine (abstract statement, unparsed LaTeX)
  "failed"      a concrete counterexample was found; note says which
Numeric sampling is evidence, not proof, but it does catch wrong signs, lost factors and typos.
"""
import random
import re
import signal
import sympy as sp
from sympy.core.function import AppliedUndef
from sympy.core.relational import Relational, Equality
from .tex import strip_tags

FUNCS = {"f", "g", "h", "F", "G", "H", "u", "v", "phi", "psi", "varphi"}
_CMDS = [(r"\\(left|right|bigl|bigr|Bigl|Bigr|big|Big|displaystyle|textstyle|limits|quad|qquad)\b", " "),
         (r"\\[,;:!]", " "), (r"\\dfrac|\\tfrac|\\cfrac", r"\\frac"), (r"\\(?:boxed)\b", " "),
         (r"_\{1,2\}|_\{1\s*,\s*2\}", " ")]


class _Slow(Exception):
    pass


class _limit:
    def __init__(self, s): self.s = s

    def __enter__(self):
        def boom(*_): raise _Slow()
        self.old = signal.signal(signal.SIGALRM, boom)
        signal.setitimer(signal.ITIMER_REAL, self.s)

    def __exit__(self, *_):
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, self.old)


def _fix(e, funcs):
    """parse_latex reads x(x+2) as a function call and e as a letter; repair both.
    A letter that also stands alone, like h in h(2x+h), is a number and not a function."""
    funcs = set(funcs) - {str(q) for q in e.atoms(sp.Symbol)}
    e = e.subs(sp.Symbol("e"), sp.E).subs(sp.Symbol("pi"), sp.pi)
    for _ in range(6):
        calls = [a for a in e.atoms(AppliedUndef) if a.func.__name__ not in funcs]
        if not calls:
            return e
        a = calls[0]
        e = e.xreplace({a: sp.Symbol(a.func.__name__) * sp.Mul(*a.args)})
    return e


def parse(tex, funcs=FUNCS):
    """LaTeX -> list of alternatives (two for \\pm), or None."""
    s = strip_tags(tex)
    for a, b in _CMDS:
        s = re.sub(a, b, s)
    s = s.strip().rstrip(".,;")
    if re.search(r"\\(begin|text|mathrm|Rightarrow|Leftrightarrow|implies|iff|forall|exists|dots|cdots|ldots|to\b(?!.*\\lim))", s) \
            and not re.search(r"\\lim", s):
        return None
    alts = [s.replace(r"\pm", "+").replace(r"\mp", "-"), s.replace(r"\pm", "-").replace(r"\mp", "+")] \
        if r"\pm" in s else [s]
    out = []
    try:
        from sympy.parsing.latex import parse_latex
        for a in alts:
            with _limit(6):
                e = parse_latex(a, strict=True)
            if e is None or isinstance(e, (list, tuple)):
                return None
            out.append(_fix(e, funcs))
    except (_Slow, Exception):
        return None
    return out


def _concrete(e):
    """Replace unknown functions by fixed ordinary ones, and carry out limits, derivatives, integrals."""
    t = sp.Symbol("_t")
    pool = [sp.sin(sp.Rational(13, 10) * t) + t**2 / 3 + 2, sp.exp(t / 3) + t / 2,
            t**3 / 5 - t + 3, sp.cos(t) + t / 4 + 1]
    names = sorted({a.func.__name__ for a in e.atoms(AppliedUndef)})
    for a_name in names:
        body = pool[sum(map(ord, a_name)) % len(pool)]
        e = e.replace(lambda q: isinstance(q, AppliedUndef) and q.func.__name__ == a_name and len(q.args) == 1,
                      lambda q: body.subs(t, q.args[0]))
    with _limit(8):
        return e.doit()


def _num(e, env):
    try:
        v = complex(e.subs(env).evalf(20))
    except Exception:
        return None
    if v != v or abs(v) > 1e12 or abs(v.imag) > 1e-9 * (1 + abs(v)):
        return None
    return v.real


_POSITIVE = set()


def _envs(syms, n, seed=7, positive=False):
    r = random.Random(seed)
    for _ in range(n):
        yield {s: sp.Rational(r.randint(3 if positive or str(s) in _POSITIVE else -350, 350), 97) for s in syms}


def _close(a, b): return abs(a - b) <= 1e-7 * (1 + abs(a) + abs(b))


def _same_value(a, b):
    syms = sorted(a.free_symbols | b.free_symbols, key=str)
    hits = 0
    for positive in (False, True):
        for env in _envs(syms, 24 if syms else 1, positive=positive):
            va, vb = _num(a, env), _num(b, env)
            if va is None or vb is None:
                continue
            if not _close(va, vb):
                return "failed", "at " + (", ".join(f"{k}={sp.nsimplify(v)}" for k, v in env.items()) or "no variables") \
                    + f": {va:.6g} is not {vb:.6g}"
            hits += 1
            if hits >= 12:
                return "ok", ""
    return ("ok", "") if hits >= (3 if syms else 1) else ("unverified", "no numeric point could be evaluated")


def _roots(alts, var, env):
    found = []
    for e in alts:
        f = sp.together((e.lhs - e.rhs).subs(env))
        num, den = sp.fraction(f)
        got = None
        try:
            with _limit(4):
                p = sp.Poly(num, var)
                got = [sp.re(z) for z in p.nroots(n=18) if abs(sp.im(z)) < 1e-8] if p.degree() > 0 else []
                if p.degree() <= 0 and p.as_expr() == 0:
                    return None
        except (_Slow, Exception):
            got = None
        if got is None:                                    # transcendental: scan for sign changes
            fn, got, last = sp.lambdify(var, f, "mpmath"), [], None
            for k in range(-800, 801):
                x = k / 40 + 0.00313
                try:
                    y = complex(fn(x))
                    y = y.real if abs(y.imag) < 1e-9 else None
                except Exception:
                    y = None
                if y is not None and last is not None and y * last[1] < 0 and abs(y) < 50 and abs(last[1]) < 50:
                    a, b, ya = last[0], x, last[1]
                    for _ in range(60):
                        m = (a + b) / 2
                        ym = float(fn(m))
                        a, b, ya = (m, b, ym) if ym * ya > 0 else (a, m, ya)
                    got.append((a + b) / 2)
                last = (x, y) if y is not None else None
        for z in got:
            d = _num(den, {var: z})
            if d is not None and abs(d) > 1e-9:
                found.append(float(z))
    return found


def _holds(alts, var, x, env):
    for e in alts:
        a, b = _num(e.lhs.subs(env), {var: x}), _num(e.rhs.subs(env), {var: x})
        if a is not None and b is not None and abs(a - b) <= 1e-5 * (1 + abs(a) + abs(b)):
            return True
    return False


def _same_equation(A, B, var, one_way):
    syms = set().union(*[e.free_symbols for e in A + B])
    # Same left side: this is a chain  L = r1 = r2 = ...
    if len(A) == len(B) == 1 and A[0].lhs == B[0].lhs:
        st, note = _same_value(A[0].rhs, B[0].rhs)
        if st != "failed" or not (A[0].lhs.free_symbols or A[0].lhs.is_number):
            return st, note
    # An identity must stay an identity
    if len(A) == len(B) == 1:
        ia, ib = _same_value(A[0].lhs, A[0].rhs)[0], _same_value(B[0].lhs, B[0].rhs)
        if ia == "ok":
            return ib if ib[0] != "failed" else ("failed", "the previous line holds always, this one does not: " + ib[1])
    if var is None:
        common = set.intersection(*[e.free_symbols for e in A + B]) or syms
        if not common:
            return "unverified", "no variable to solve for"
        order = "x y z t s r w u v n k m lambda theta".split()
        var = min(common, key=lambda s: (order.index(str(s)) if str(s) in order else 99, str(s)))
    rest = sorted(syms - {var}, key=str)
    seen = 0
    for positive in (False, True):
        for env in _envs(rest, 10 if rest else 1, positive=positive):
            ra, rb = _roots(A, var, env), _roots(B, var, env)
            if ra is None or rb is None:
                continue
            if str(var) in _POSITIVE:
                ra, rb = [x for x in ra if x > 0], [x for x in rb if x > 0]
            at = f"{var}=%.5g" + (" when " + ", ".join(f"{k}={v}" for k, v in env.items()) if env else "")
            for x in ra:
                if not _holds(B, var, x, env):
                    return "failed", "a solution was lost: " + at % x
            if not one_way:
                for x in rb:
                    if not _holds(A, var, x, env):
                        return "failed", "a false solution appeared: " + at % x
            seen += bool(ra or rb)
    return ("ok", "") if seen else ("unverified", "no real solutions to compare")


def _same_inequality(A, B):
    syms = sorted(set().union(*[e.free_symbols for e in A + B]), key=str)
    hits = 0
    for env in _envs(syms, 160):
        try:
            a = any(bool(e.subs(env)) for e in A)
            b = any(bool(e.subs(env)) for e in B)
        except Exception:
            continue
        if a != b:
            return "failed", "truth differs at " + ", ".join(f"{k}={v}" for k, v in env.items())
        hits += 1
    return ("ok", "") if hits > 20 else ("unverified", "could not evaluate")


def form(x):
    """The sym= argument: SymPy text, expression, or a list of alternatives. Every letter is a plain symbol, also E, I, N, S."""
    if x is None:
        return None
    if isinstance(x, (list, tuple)):
        return [form(e)[0] for e in x]
    if not isinstance(x, str):
        return [x]
    known = {"sin", "cos", "tan", "exp", "log", "ln", "sqrt", "pi", "Abs", "Eq", "Rational", "oo", "atan", "asin", "acos", "Integral", "Derivative"}
    names = {}
    for n in set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", x)) - known:
        base, _, sub = n.partition("_")
        names[n] = sp.Symbol(f"{base}_{{{sub}}}" if sub else base)
    return [sp.sympify(x, locals=names)]


def _alts(x, funcs):
    if x is None:
        return None
    if isinstance(x, str):
        return parse(x, funcs)
    return list(x) if isinstance(x, (list, tuple)) else [x]


def compare(a, b, var=None, one_way=False, funcs=FUNCS, positive=()):
    """a, b: LaTeX strings, sympy objects, or lists of alternatives. one_way: b may gain solutions.
    positive: names of letters that are known to be > 0, so v^2 = a may become v = sqrt(a)."""
    global _POSITIVE
    _POSITIVE = {str(p) for p in positive}
    A, B = _alts(a, funcs), _alts(b, funcs)
    if not A or not B:
        return "unverified", "the formula could not be read automatically"
    var = sp.Symbol(var) if isinstance(var, str) else var
    try:
        with _limit(25):
            A, B = [_concrete(sp.sympify(e)) for e in A], [_concrete(sp.sympify(e)) for e in B]
    except (_Slow, Exception):
        return "unverified", "too heavy to evaluate"
    yes, no = (lambda e: e is sp.true or e is True), (lambda e: e is sp.false or e is False)
    if any(yes(e) or no(e) for e in A + B):
        if all(yes(e) for e in A + B):
            return "ok", ""
        if any(no(e) for e in B) and not any(no(e) for e in A):
            return "failed", "this line is false as written"
        return "unverified", "a line collapsed to true/false"
    rel = [isinstance(e, Relational) for e in A + B]
    try:
        with _limit(30):
            if not any(rel):
                return _same_value(A[0], B[0]) if len(A) == len(B) == 1 else ("unverified", "several alternatives")
            if not all(rel):
                return "unverified", "one line is an equation and the other is an expression"
            if all(isinstance(e, Equality) for e in A + B):
                return _same_equation(A, B, var, one_way)
            return _same_inequality(A, B)
    except _Slow:
        return "unverified", "too heavy to evaluate"
    except Exception as ex:
        return "unverified", f"{type(ex).__name__}: {ex}"


def is_true(tex, funcs=FUNCS):
    """Status of a stand-alone identity such as a rule on a card."""
    A = _alts(tex, funcs)
    if not A or not isinstance(A[0], Equality):
        return "unverified", "not a plain identity"
    return compare(A[0].lhs, A[0].rhs, funcs=funcs)


def _denominators(alts):
    out = set()
    for e in alts:
        for q in sp.preorder_traversal(e):
            if isinstance(q, sp.Pow) and q.exp.is_number and q.exp.is_negative and q.base.free_symbols:
                with _limit(3):
                    for f, _ in sp.factor_list(sp.numer(sp.together(q.base.doit())))[1]:
                        out.add(f)
    return out


def domain_change(a, b, funcs=FUNCS):
    """Factors that were in a denominator on one line only: x - 1 means the step needs x != 1."""
    try:
        A, B = _alts(a, funcs), _alts(b, funcs)
        if not A or not B or any(isinstance(q, (sp.Limit, sp.Integral)) for e in A + B for q in sp.preorder_traversal(e)):
            return []
        return sorted(_denominators(A) ^ _denominators(B), key=str)
    except (_Slow, Exception):
        return []
