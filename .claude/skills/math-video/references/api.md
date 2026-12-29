# mathvideo reference

Contents: [Scene](#scene) · [Goal and words](#goal-and-words) · [Equation steps](#equation-steps) · [Matrices](#matrices) · [Graphs](#graphs) · [Energy diagrams](#energy-diagrams) · [Plane maps](#plane-maps) · [Presentation tools](#presentation-tools) · [Panels](#panels) · [Free drawing](#free-drawing) · [When the check complains](#when-the-check-complains)

`to` is always the full next line in LaTeX, as a raw string `r"..."`, with parts named `@name{...}`.

## Scene

```python
from mathvideo import *

class Isolate(Lesson):          # classes appear in the video in file order; names starting with _ are skipped
    title = "בידוד הנעלם"       # on top, and the chapter name
    layout = "derive"           # derive | split | matrix | full
    var = "x"                   # the unknown, used to compare solutions
    positive = ("m", "R")       # letters that are > 0, for the check only
    colors = {"h": ALT}         # fixed colour for a named part, and for {h|words} in a sentence
    pace = 1.0                  # 1.2 = slower
    big = 1.0                   # 1.25 = larger equations, when every line of the scene is short
    fresh = False               # True: this scene repeats, on purpose, what the one before it ended with
    def construct(self): ...
```

`self.pause(sec)` waits. `self.snap("name")` adds a frame to the contact sheet. A scene (class) starts on an empty stage; the one before it fades out. So a class is a change of content; whatever goes on from something on screen stays in the same class, with `goal` and `section`. `self.clear()` empties the stage and is almost never needed.

`self.section(title, keep=(), layout=None, graph=True, line=True)` starts the next part **on the same stage**: the title changes; the finished lines, marks and words leave; the current line rises to the top of the page and goes on from there; the graph with its axes, curves, level line and body stays, and so do a matrix (in the same layout) and a goal that was not reached yet. With another `layout` the graph leaves and the line moves to its new place. `line=False` lets the formula leave too; `keep=[line, mark]` keeps objects that a tool returned (`top = P.hline(...)`). It counts as a segment of the bar on top, like a class. Never call it inside a loop.

Format: `mathvideo.sh check|render lesson.py [Scene ...] [-f wide] [-q draft] [-j N] [-o name.mp4]`. The default is 9:16. The same file works in both formats, but check it in the one you deliver: the library measures each of them separately. `WIDE` is true in a wide run.

## Goal and words

- `goal(text)` - the purpose of the next steps, up to about six words. It is read in the middle of the stage, rises to its line under the title and stays. A new `goal` replaces it: in the middle of a derivation the finished lines leave, the current line rises to the top, and the work goes on from it (`history=True` leaves the finished lines where they are). `result()` turns its ring into a green tick; `reached()` does that without framing a line.
- `say(text, at=None, hold=None)` - one short sentence. It does not appear at once: the next step, graph motion or mark brings it along, and it is written while that runs, next to it. In a derivation it stands under the new line, in `split` under the graph when the graph moves, above a matrix. `at=` puts it beside a part name, an object or a point (`at=D.at(1, 0.5)`), with a thin line. `hold=` sets the least time it stays. `hush()` removes it.
- Colour markup: `{name|words}` takes the colour that the part `name` has in `colors`; `{yellow|...}`, `{red|...}`, `{green|...}`, `{blue|...}`, `{purple|...}`, `{orange|...}` also work.
- `why(text=None, tex=None, pin=False, head=None)` - a small card for a rule, under the words. Parts named in `tex` can fly into the equation when the next line has a part with that name and the current line does not. `pin=True` keeps the card at the bottom until `unpin()`.
- `opening(topic, question)` - first screen (`layout="full"`).
- `bullets([item, ...], head=None, numbered=True)` - an item is text or `(text, tex)`. For material that is a list; not as a summary of what was just seen.
- `symbols(tex, [(name, latex, "meaning"), ...])` - takes a formula apart, part by part. Needs `layout="full"`.

## Equation steps

- `show(tex)` - a new page with a starting line; clears the previous derivation. If it looks much like the line before it, or one stands inside the other, only the difference changes; `glide=False` writes it anew, `glide=True` forces the change in place. `below=True` writes it under what is there.
- `retag(tex)` - the line that is on screen now, written with other part names for the steps to come. Nothing moves. `show` of the same formula does the same.
- `morph(to, kind="name for the report", op=, cond=)` - general step.
- `move_across(names, to)`, `cancel(names, to)`, `factor_out(name, to)`, `both_sides(names, to)`, `expand_fraction(name, to)`, `substitute(name, to)`
- `distribute(name, onto, to)` - `onto`: the parts that receive the factor.
- `combine(names, into, to)` - `into`: the part of `to` that they become.
- `split(name, into, to)` - `into`: list of parts of `to`.
- `result()` - frames the current line in green and ticks off the goal.

All accept:

- `op=` - the mark at the end of the line. LaTeX without dollars (`op=r"\cdot 2"`, `op=":m"`, `op=r"\sqrt{\phantom{x}}"`; the slash before it is added, except when it is not an operation, as in `op="r=R"` or `op=r"h\to 0"`) or two or three Hebrew words. Named steps write it by themselves; `morph` and `split` do not. `op=""` leaves it out.
- `cond=` - the condition under the mark: `cond=r"m\ne 0"`, or Hebrew. Dividing by a letter or cancelling one writes it automatically, once per scene. `cond=False` silences it; do that only when the condition was already given in the material and shown.
- `check="auto" | "implies" | False`, `because="reason"` (required with `False`), `sym=` SymPy form of the new line (a list = alternatives, as for ±).
- `keep=False` - the line changes in place and leaves no copy above it. For small tidying.
- `run_time=`.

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
self.why(tex=r"u = @v{x^2+1}")
self.substitute("u", r"\sqrt{@v{x^2+1}}")        # current line: \sqrt{@u{u}}
```

Arithmetic is `combine`, not `morph`: name everything that is computed, `@a{\sqrt{2\cdot 10}}`, and let it become `@s{4.47}`. In a `morph` the digit 1 of one number would fly into the digit 1 of another, as if they were the same thing.

A substitution is compared like any other step, so when `u` is replaced by its value pass `check=False, because="u הוגדר כך"` or give both lines a `sym=`.

## Matrices

Rows and columns count from 1. Entries are exact: use integers, `"1/2"`, or SymPy. All results are computed, never typed.

- `matrix(M, bar=1)` - shows it; `bar=1` draws the augmented line before the last column. Use `layout="matrix"`. If the current line holds the same numbers, they fly from it into the matrix, so a system of equations or a matrix in a formula turns into the one you work on.
- `row_add(target, source, k)` - R_t → R_t + k·R_s. `row_scale(row, k)`. `row_swap(a, b)`.
- `eliminate(reduced=True, narrate=True)` - runs the whole elimination. For each stage it sets a goal, and before each operation it rings the entry that should become 0 in red and the pivot in blue. Say once why row operations are allowed; the rest is seen.
- `aim(row, col, pivot=(r, c))` - those two rings, before an operation of your own.
- `transpose()`, `det2()` (after `matrix`).
- `expand_det(row=1)` - cofactor expansion, 3x3, `layout="full"`.
- `matmul(A, B, slow=2)` - `layout="full"`. Row and column light up, the sum is written under them, its value lands in the result below. The first `slow` entries run slowly. Fits up to about 3x3.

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

`energy(U, x, y, xt=, yt=, names=("x","U"), domain=None, strip=None, m=1.0, again=False)`: `xt`, `yt` are ticks `[(value, latex)]`. `strip` draws the real object above the graph: `"cart"` (on a spring), `"molecule"`, `"planet"` (the unit of the axis is its radius), or your own `f(D, x, v)`. `again=True` brings back, already drawn, a diagram that was last seen some scenes ago. If it is on screen now, use `section` and it never leaves.

| call | effect |
|---|---|
| `D.body(x, show="UK")` | bars `U` `K`, force `F`, tangent `T`, velocity `v` (on the strip). It never slides through a hill that is above the energy line: it disappears and appears on the other side. `hide_body()` |
| `D.run(x0, v0, dir=, turns=, until=, seconds=, friction=)` | motion by the laws; the speed on screen is the true one, scaled. `friction>0` sinks the level |
| `D.slide(x1, x2, seconds=)` | moves the body by hand, to read values. Say that this is not its motion |
| `D.level(E)`, `D.set_level(E)`, `D.drop_level()` | the energy line; `below=True` puts its name under it |
| `D.turning(labels)`, `D.crossings(E)`, `D.mark(x, tex)` | turning points (they leave by themselves when the level moves), their values, any point of the curve |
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
| `marker(t)` | highlighter | the part the sentence is about |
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

They take over the stage (`layout="full"`); a sentence said before them stands above. A cell or item is Hebrew text, or a formula written `"$...$"`.

- `trap(wrong_tex, right_tex, "why")` - common mistake against the right version.
- `think("question", seconds=5)` - stop-and-try panel with a clock, over the dimmed stage. What was on stage is still there afterwards. Works in every layout.
- `table(head, rows, mark=(row, col))` - right to left, row by row. `mark` counts rows from 1 below the head.
- `branches("question or $formula$", [(condition_tex, "text", result_tex or None), ...])` - up to 3 cases, first on top (wide: on the right).
- `number_line(lo, hi, points=[(x, "open"|"closed", label)], signs=["+","-","+"], shade=[(None, -1), (3, None)])`
- `compare((head, [items]), (head, [items]))` - right side first.

To see all of them run `examples/tools_gallery.py`.

## Free drawing

All of Manim is available, for geometry, circuits, sets and so on. Keep three rules:

- Hebrew only through `He("טקסט", size=30, width=5)`; formulas through `Eq(tex)`. Manim's own `Text` loses Hebrew words.
- Place with `self.fit(mob, "graph")` (or `"main"`), so that it stays in its zone and is not too small.
- `self.track("name", mob)` includes it in the overlap check. Wrap the key animation in `with self.middle("name"):` to see its half-way frame in the sheet.

## When the check complains

- *It would shrink to 48%* - the line is too long for a phone. Split it in two steps, or name a sub-expression with one letter.
- *text needs 3 lines*, *14 words in one sentence* - cut what the mark or the motion already says; keep the reason.
- *the line, its words and its card do not fit* - drop the card or the sentence, or set the next `goal`, which empties the page and keeps the line.
- *which operation moves ...?* - the mark could not be read from the part. Give `op=`.
- *it is not on screen* - a factor was cancelled or divided by and the viewer was not told. Give `cond=`.
- *overlaps* - something was left on stage; `clear_notes()`, or another `side`.
- *was on screen a moment ago, was cleared, and is now built again*, *opens with the same line that ... ended with* - the viewer sees a needless refresh. Make it one class, and use `goal`, `section` or a step instead of `clear`, `show` or a new class.
- *no part named* - the name is missing in the **current** line. The message lists the existing names.
- *a solution was lost / a false solution appeared* - usually dividing by something that can be zero, or squaring.
- *failed* although the line is right - a letter was read as a function or the reverse. `f g h F G H u v` before a bracket count as functions unless the letter also stands alone in the line. Pass `sym=`. Inside `sym=` the names `Eq`, `Integral`, `Derivative`, `sqrt`, `Abs`, `oo` are available, so an integral or a derivative can be checked too: `sym="Integral(1/x**2, (x, R, oo))"`.
