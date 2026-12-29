# mathvideo reference

Contents: [Scene](#scene) · [Words](#words) · [Equation steps](#equation-steps) · [Matrices](#matrices) · [Graphs](#graphs) · [Energy diagrams](#energy-diagrams) · [Plane maps](#plane-maps) · [Presentation tools](#presentation-tools) · [Panels](#panels) · [Free drawing](#free-drawing) · [When the check complains](#when-the-check-complains)

`to` is always the full next line in LaTeX, as a raw string `r"..."`, with parts named `@name{...}`.

## Scene

```python
from mathvideo import *

class Isolate(Lesson):          # classes appear in the video in file order; names starting with _ are skipped
    title = "בידוד הנעלם"       # top right, and the chapter name
    layout = "derive"           # derive | wide | split | matrix | full
    var = "x"                   # the unknown, used to compare solutions
    colors = {"h": ALT}         # fixed colour for a named part
    pace = 1.0                  # 1.2 = slower
    def construct(self): ...
```

`self.pause(sec)` waits. `self.clear()` empties the stage and keeps the caption. `self.snap("name")` adds a frame to the contact sheet. A scene (class) starts on an empty stage; the one before it fades out.

`self.section(title, keep=(), layout=None, graph=True)` starts the next part **on the same stage**: the title and the progress dots change, the graph with its axes, curves, level line and body stays, and formulas, marks and cards leave. `keep="eq"` also keeps the formula on stage; `keep=[line, mark]` keeps objects that a tool returned (`top = P.hline(...)`). It counts as a chapter, like a class. Say something new right after it, and never call it inside a loop.

## Words

Words never hold up the picture: `say` and `why` return at once, and the next animation runs while the text is still being written. The words then stay until they can have been read, and only the *next* caption, or a second step under the same caption, waits for that.

- `say(text, hold=None)` - caption at the bottom; replaces the previous one and removes the card. `hold=` sets the least time it stays, in seconds. `hush()` removes the caption bar.
- `why(text, tex=None, head="למה מותר?", pin=False)` - the rule card. Parts named in `tex` can fly into the equation when the next line has a part with that name and the current line does not. `pin=True` keeps the card across captions until `unpin()`.
- `opening(topic, question)` - first screen (`layout="full"`).
- `bullets([item, ...], head=None, numbered=True)` - an item is text or `(text, tex)`. Up to about 5.
- `symbols(tex, [(name, latex, "meaning"), ...])` - takes a formula apart, part by part. Needs `layout="full"` or `"wide"`.

## Equation steps

- `show(tex)` - a new starting line; clears the previous derivation. If it looks much like the line before it, only the difference changes; `glide=False` writes it anew, `glide=True` forces the change in place.
- `morph(to, kind="name for the report")` - general step.
- `move_across(names, to)`, `cancel(names, to)`, `factor_out(name, to)`, `both_sides(names, to)`, `expand_fraction(name, to)`, `substitute(name, to)`
- `distribute(name, onto, to)` - `onto`: the parts that receive the factor.
- `combine(names, into, to)` - `into`: the part of `to` that they become.
- `split(name, into, to)` - `into`: list of parts of `to`.
- `result()` - frames the current line in green.

All accept: `check="auto" | "implies" | False`, `because="reason"` (required with `False`), `sym=` SymPy form of the new line (a list = alternatives, as for ±), `keep=False` to leave the old line out of the history, `run_time=`.

`cancel`, `both_sides` and `combine` say what happens to names; `to` must agree: cancelled names are absent, added names are new.

```python
# common factor                                                  # brackets
self.show(r"@k{3}@a{x} + @k{3}@b{y}")                             self.show(r"@k{2}(@a{x}+@b{5})")
self.factor_out("k", r"@k{3}(@a{x}+@b{y})")                       self.distribute("k", ["a","b"], r"@k{2}@a{x}+@k{2}\cdot @b{5}")

# square opens, squares cancel
self.show(r"\frac{@a{(x+h)^2}-x^2}{h}")
self.split("a", ["p","q","r"], r"\frac{@p{x^2}@q{+2xh}@r{+h^2}@m{-x^2}}{h}")
self.cancel(["p","m"], r"\frac{@q{2xh}@r{+h^2}}{h}")

# substitution: the value flies in from the card
self.why("נציב", r"u = @v{x^2+1}", head="ההצבה")
self.substitute("u", r"\sqrt{@v{x^2+1}}")        # current line: \sqrt{@u{u}}
```

A substitution is compared like any other step, so when `u` is replaced by its value pass `check=False, because="u הוגדר כך"` or give both lines a `sym=`.

## Matrices

Rows and columns count from 1. Entries are exact: use integers, `"1/2"`, or SymPy. All results are computed, never typed.

- `matrix(M, bar=1)` - shows it; `bar=1` draws the augmented line before the last column. Use `layout="matrix"`.
- `row_add(target, source, k)` - R_t → R_t + k·R_s. `row_scale(row, k)`. `row_swap(a, b)`.
- `eliminate(reduced=True, narrate=True)` - runs the whole elimination with captions. For teaching, do the first two operations by hand with your own `say` and `why`, then let it finish.
- `transpose()`, `det2()` (after `matrix`).
- `expand_det(row=1)` - cofactor expansion, 3x3, `layout="full"`.
- `matmul(A, B, slow=2)` - `layout="full"`. The first `slow` entries run slowly. Fits up to about 3x3.

`self.mat.M` is the current SymPy matrix.

## Graphs

`P = self.plot(x=(-3,3), y=(-2,4))`, in `layout="split"`. Functions are strings (`"x**2"`), SymPy expressions or Python functions. Every method draws itself.

- `P.curve(f, domain=None, color=FOCUS, label=None, label_x=None)` - breaks by itself at jumps and asymptotes.
- `P.point(x, y, hollow=False, label=None, guides=False)` - `hollow=True` for a point that does not belong to the graph. Always mark which end of a jump is open and which is closed.
- `P.vline(x, "x=1")`, `P.hline(y, "y=0")` - dashed asymptotes. `P.tangent(f, x0)`. `P.text(tex, x, y)`.
- `P.secant_to_tangent(f, x0, h=2)`, `P.area(f, a, b)`, `P.riemann(f, a, b, steps=(4,8,16,40))`.
- `ticks=[1, 2]` chooses ticks, `ticks=0` removes them, `equal=True` keeps the axes to the same scale (needed for circles and right angles).

## Energy diagrams

For a potential `U(x)`, or any motion that a potential decides: springs, molecules, gravity, a charge in a well. In `layout="split"`, with `colors = {"K": KIN, "U": POT, "E": TOT, "F": FORCE, "B": NEW}` so that the letters in the formulas match the bars.

```python
D = self.energy("x**2", x=(-1.7, 1.7), y=(0, 2), xt=[(-1, "-A"), (1, "A")], strip="cart")
D.draw()                                   # axes are up, the curve is drawn
self.say("אין חיכוך, ולכן האנרגיה הכוללת קבועה.")
D.level(1)                                 # the line E; a second call makes it glide to the new height
D.body(1, show="UK")                       # the body with its two bars; a second call slides it there
D.run(turns=2, seconds=7)                  # real motion, integrated from m x'' = -U'(x)
```

`energy(U, x, y, xt=, yt=, names=("x","U"), domain=None, strip=None, m=1.0, again=False)`: `xt`, `yt` are ticks `[(value, latex)]`. `strip` draws the real object above the graph: `"cart"` (on a spring), `"molecule"`, `"planet"` (the unit of the axis is its radius), or your own `f(D, x, v)`. `again=True` brings back, already drawn, a diagram from an earlier scene.

| call | effect |
|---|---|
| `D.body(x, show="UK")` | bars `U` `K`, force `F`, tangent `T`, velocity `v` (on the strip). It never slides through a hill that is above the energy line: it disappears and appears on the other side. `hide_body()` |
| `D.run(x0, v0, dir=, turns=, until=, seconds=, friction=)` | motion by the laws; the speed on screen is the true one, scaled. `friction>0` sinks the level |
| `D.slide(x1, x2, seconds=)` | moves the body by hand, to read values. Say that this is not its motion |
| `D.level(E)`, `D.set_level(E)`, `D.drop_level()` | the energy line; `below=True` puts its name under it |
| `D.turning(labels)`, `D.crossings(E)`, `D.mark(x, tex)` | turning points, their values, any point of the curve |
| `D.fill()` | colours where motion is possible and where it is not |
| `D.gap(x, y0, y1, label)`, `D.span(x0, x1, y, label)` | double arrows for an energy or a distance; `D.erase(...)` |
| `D.reshape(U, domain=)` | the curve bends into another potential |
| `D.view(x=, y=, domain=, xt=, yt=)` | zooms the same graph |
| `D.tick(x=[...], y=[...])`, `D.drop_strip()` | later ticks; the drawing above the graph leaves |

`examples/energy_spring.py` is a whole lesson that stays on one graph.

A drawing that changes on every frame (a `strip` of your own) must return the same number of objects in the same order each time. Hide what is not needed with `set_opacity(0)`; do not leave it out, or old copies stay on screen in the video, and the check cannot see that.

## Plane maps

`G = self.plane(unit=0.7)` in `layout="split"`. `G.vector("v", [1,0], color=NEW, label=r"e_1")`, then `G.apply([[1,1],[0,2]])`: the grid bends and vectors follow. Calls add up as composition. Choose `unit` so that the images stay on screen.

## Presentation tools

A target is a part name (`"c"`, `"c.0"`), `"eq"`, `"card"`, `"card:u"`, a matrix row/column/cell (`"R2"`, `"C3"`, `"2,3"`), any Manim object, or a list. Marks disappear at the next step or with `clear_notes()`.

| call | look | good for |
|---|---|---|
| `box(t, dashed=False)` | rectangle | "this whole thing is one object" |
| `circle(t)` | hand-drawn ellipse | a detail that is easy to miss |
| `underline(t, double=False)` | line | similar terms, a quoted condition |
| `marker(t)` | highlighter | the part the caption is about |
| `cross_out(t)` | red X | a wrong or irrelevant part (for cancelling use the step `cancel`) |
| `approve(t, ok=True)` | green tick / red X | the verdict on a line |
| `badge(t, 1)` | number in a circle | order of operations |
| `label(t, "שם", side="down")` or `tex=` | brace with a name | what this part is called or equals |
| `callout(t, "הערה")` | bubble with an arrow, placed on a free side | a short remark on one part |
| `arrow(a, b, text=None, double=False, below=False)` | curved arrow | "this comes from there", equal parts |
| `spotlight(t)` | everything else goes dark | the single key moment of a proof |
| `zoom(t, text=None)` | enlarged in the centre, then returns | exponents, indices, small limits |
| `pulse(t)`, `shake(t)` | blink / tremble | a reminder / something is wrong |
| `focus(names)`, `unfocus()` | the rest of the line fades | working on one side of an equation |

## Panels

They take over the stage (`layout="full"`; the caption stays). A cell or item is Hebrew text, or a formula written `"$...$"`.

- `trap(wrong_tex, right_tex, "why")` - common mistake against the right version.
- `think("question", seconds=5)` - stop-and-try panel with a clock, over the dimmed stage. What was on stage is still there afterwards. Works in every layout.
- `table(head, rows, mark=(row, col))` - right to left, row by row. `mark` counts rows from 1 below the head.
- `branches("question or $formula$", [(condition_tex, "text", result_tex or None), ...])` - up to 3 cases, first on the right.
- `number_line(lo, hi, points=[(x, "open"|"closed", label)], signs=["+","-","+"], shade=[(None, -1), (3, None)])`
- `compare((head, [items]), (head, [items]))` - right side first.

To see all of them run `examples/tools_gallery.py`.

## Free drawing

All of Manim is available, for geometry, circuits, sets and so on. Keep three rules:

- Hebrew only through `He("טקסט", size=30, width=5)`; formulas through `Eq(tex)`. Manim's own `Text` loses Hebrew words.
- Place with `self.fit(mob, "graph")` (or `"main"`), so that it stays in its zone and is not too small.
- `self.track("name", mob)` includes it in the overlap check. Wrap the key animation in `with self.middle("name"):` to see its half-way frame in the sheet.

## When the check complains

- *It would shrink to 48%* - the line is too long for a phone. Split it, use `layout="wide"`, or name a sub-expression with one letter.
- *text needs 3 lines* - make two captions.
- *overlaps* - something was left on stage; `clear_notes()`, `clear()`, or another `side`.
- *starts under the caption of the part before it* - `section()` was followed by a formula without a new `say()`.
- *no part named* - the name is missing in the **current** line. The message lists the existing names.
- *a solution was lost / a false solution appeared* - usually dividing by something that can be zero, or squaring.
- *failed* although the line is right - a letter was read as a function or the reverse. `f g h F G H u v` before a bracket count as functions unless the letter also stands alone in the line. Pass `sym=`. Inside `sym=` the names `Eq`, `Integral`, `Derivative`, `sqrt`, `Abs`, `oo` are available, so an integral or a derivative can be checked too: `sym="Integral(1/x**2, (x, R, oo))"`.
