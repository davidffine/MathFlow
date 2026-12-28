---
name: math-video
description: Turns study material into an animated Hebrew explainer video (MP4) in which every step of the math is seen moving - terms fly across the equals sign and flip sign, factors merge out of brackets, fractions cancel, matrix rows combine number by number, graphs, tangents and bodies in an energy diagram move. Use it whenever the user sends material to learn (notes, slides, a PDF, a photo of a page, a theorem, a proof, an exercise, a topic name) and wants to watch it rather than read it, or says things like "תעשה לי סרטון", "סרטון הסבר", "אנימציה של ההוכחה", "תראה לי איך המשוואה הופכת", "תנפיש את הדירוג", "math video", "animate this proof", "3blue1brown style". Also use it to change or extend a video made earlier with it. Not for interactive web pages, written summaries or checking homework.
---

# Math video

The viewer replaces reading with watching. So the test for every second of the video is: **does the motion itself show why the next line follows?** A formula that simply appears is a page of notes with a fade-in.

You write one Python file, `lesson.py`, using the `mathvideo` library in `scripts/`. The library owns layout, Hebrew, timing, colours, motion and checking. Videos are silent: the captions carry the explanation. Each writes itself while its motion runs, and stays long enough to read. You own the teaching: what comes first, how the steps are cut, and which part of a formula becomes which.

## Workflow

1. **Set up** (once per machine, 1-2 minutes, no effect if done): `bash <skill>/scripts/setup.sh`. Run it in the background while you do steps 2-3.
2. **Read all the material.** Look at pages as images: formulas and handwriting do not survive text extraction. List every definition, theorem, proof, example and condition in it. If the source has an error or a gap, work out the right version and tell the user; do not animate a mistake.
3. **Cut it into videos and scenes.** One video answers one question in 2-5 minutes. A chapter becomes several videos; say which, and start with the first. Choose the scene order from "Scene templates". For a proof, write out the full chain of lines before any code.
4. **Write `lesson.py`** in a working folder outside the user's project (unless they ask for it there). Start from `assets/lesson_template.py`, which shows every kind of scene. Read `references/api.md` before writing: it has the exact call for each step, tool, matrix operation and graph.
5. **Check**: `bash <skill>/scripts/mathvideo.sh check lesson.py`. Takes seconds and makes no video. It verifies the math of every step, the fit of every line, and writes contact sheets.
6. **Look at every contact sheet** with the Read tool. The check cannot see everything. Look for: a part that flies to the wrong place, a part that fades out in mid-step because it was not named, a term crossing the equals sign when it was not moved there, text on top of a drawing, a caption that talks about another step, a graph that is wiped and drawn again, a screen that asks the eye to be in two places.
7. **Render**: `bash <skill>/scripts/mathvideo.sh render lesson.py -o <name>.mp4` (1080p; run it in the background). Unchanged scenes are reused, so a fix costs only its own scene. `-q draft` gives a fast small version.
8. **Deliver** the MP4 with the file-sending tool. In 2-4 lines, in the user's language: what the video covers, what was left out, any error found in the source, and any step that was verified by hand and not by the machine.

## Naming parts: this is what makes the motion right

Wrap a part of a formula in `@name{...}`. The same name in the next line means "this is the same object", and it travels there.

```python
self.show(r"2x @c{+3} = @r{7}")
self.move_across("c", r"2x = @r{7} @c{-3}")      # +3 lifts, passes over the =, lands as -3
self.combine(["r", "c"], "s", r"2x = @s{4}")     # 7 and -3 slide together and become 4
```

- Names work anywhere: inside fractions, roots, exponents, matrices. They may be nested.
- Include the sign in the part that carries it: `@c{+3}`, not `+@c{3}`. The sign flip is the lesson.
- The number of copies has meaning. Two copies becoming one is *factoring out*; one becoming two is *distributing*. If a term is added to both sides and then absorbed only on the left, give the two sides different names, or the right copy will fly into the left.
- `"d.0"` is the first occurrence of `d` only. Useful for cancelling one of two equal denominators.
- Unnamed symbols that did not change glide by themselves. Name what moves, changes or matters; leave the rest.
- Tag an operator with its limits: `@s{\sum_{i=1}^{n}}`, never `@s{\sum}_{i=1}^n`.

## Choosing the step

Use the most specific call. Each one has its own visual grammar, so after two videos the viewer recognises the operation before reading.

| What happens in the math | Call | What is seen |
|---|---|---|
| העברת אגף | `move_across` | the term flies over the `=` and flips sign |
| אותה פעולה על שני האגפים | `both_sides` | the same part drops into both sides at once |
| צמצום / ביטול | `cancel` | red strokes, the parts vanish, the gap closes |
| הוצאת גורם משותף, מכנה משותף | `factor_out` | copies light up, fly together, merge |
| פתיחת סוגריים | `distribute` | arrows to each term, then copies land |
| כינוס איברים, חישוב | `combine` | parts slide into one result |
| פירוק איבר, פתיחת ריבוע | `split` | one part opens into several |
| הרחבת שבר | `expand_fraction` | a factor drops into top and bottom |
| הצבה | `substitute` | the part is replaced; the value can fly in from the card |
| כל דבר אחר | `morph` | named parts travel, the rest cross-fades |
| פעולות שורה, כפל, דטרמיננטה, שחלוף | `row_add` `row_scale` `row_swap` `eliminate` `matmul` `det2` `expand_det` `transpose` | every number is computed on screen |

One call does **one** operation. "Multiply out and collect" is two calls. If you want to write "קל לראות" or "ברור ש", a step is missing.

## Rhythm of a step: say, why, move

```python
self.say("נעביר את האיבר החופשי לאגף ימין. הסימן שלו מתהפך.")   # starts writing itself, and returns at once
self.why("מחסרים אותו מספר משני האגפים", r"p+c=0 \Rightarrow p=-c")   # the rule comes in beside it
self.move_across("c", r"ax^2+bx = @c{-c}")                              # moves while the words are being written
```

- **Words and motion start together.** The caption writes itself at its own speed and the motion it describes runs at the same time. A viewer who waits for a sentence to finish before anything moves feels a delay. The library does this; do not put `pause` between a caption and its motion.
- The words then stay long enough to be read. The next caption waits for that, and so does a second step under the same caption.
- Because they run together, **a caption must describe the motion that is running now**, not the previous one and not the one after it. When the operation changes, write a new short caption. Two different operations under one caption leave the second one unexplained.
- Give `why` whenever a rule, theorem or condition is used. Skip it for repeats of a rule already shown. When it is not a permission but a reminder or a comparison, change the heading: `head="תזכורת"`.
- Captions are short Hebrew sentences, at most two lines. Math inside them is only a short token in dollars, `$x$` or `$x_0$`; anything longer belongs on stage or on the card. The check rejects raw math in Hebrew text.
- No Hebrew inside formulas, no niqqud.

## Scene templates

Pick by material. Each scene is a class. A class, or a `section` inside it, is a chapter in the video.

- **הוכחה או פיתוח נוסחה**: `opening` with the question → `bullets`: what blocks the naive way and the idea that gets around it → the statement with `symbols` → the derivation, cut into scenes of 4-7 steps with one goal each → where each condition was used, and what breaks without it (`trap` or a counterexample) → `bullets` recap.
- **הגדרה או מושג**: a picture or a concrete case that needs the concept (`plot`, `plane`, `table`) → the formula → `symbols`, unpacking each sign → a case that satisfies it, and one that fails and why.
- **שיטת פתרון או אלגוריתם**: how a question of this type is recognised → the plan → one full example, step by step → `think` before the decisive step of a second example → the common `trap`.
- **תרגיל בודד**: what is asked → the plan → the solution → a check by substitution, or against a graph.
- **פיזיקה: כוח, אנרגיה, תנועה**: the real object and its graph on one screen (`energy` with `strip`) → what is constant and why → the body moves and the bars change with it → the formula, read off the graph → limits of the model. The motion is integrated from the potential, so it is not a drawing of a guess. Units on every number.
- **פיצול למקרים (פרמטר, אי רציפות)**: `branches` for the map → one scene per case → back to the full answer. Say why the split exists.

Alternate: after two or three derivation scenes, a picture. When a graph and a formula describe the same thing, put them together in `layout="split"` and move them one after the other.

## Do not rebuild what is already on screen

A new class wipes the stage. If the next part shows the same graph, the same matrix or the same formula with a small change, wiping it and drawing it again makes the viewer look for what is different. Only the difference should move.

- Same graph, next question: `self.section("title")` and not a new class. The graph stays, its marks and formulas leave. `keep="eq"` keeps the formula too.
- A derivation that belongs to a graph on screen: do it beside the graph, in `split`, when its lines fit there. Leave for `wide` only when the check says that they shrink too much.
- A curve, an energy level or an axis range that changes: `reshape`, `level`, `view`. A nearly equal formula: `show` changes only the part that differs.
- A new class is right when the screen is really different: opening, lists, panels, another object.

Before rendering, go over the class boundaries once: if the last frame of one scene and the first frame of the next show the same drawing, merge them.

## Where things go

The place of each thing is fixed so that the viewer never searches for it. Set `layout` per scene:

| layout | use |
|---|---|
| `derive` (default) | equation in the middle-left, finished lines rise above it, the rule card on the right |
| `wide` | long lines; the card is a strip on top, no history |
| `split` | graph on the left, formula and card on the right |
| `matrix` | matrix on the left, arithmetic under it, log of row operations on the right |
| `full` | opening, lists, panels, products, determinants |

Colours have meanings: yellow = moving now, red = cancelled or wrong, green = new result, blue = look here / common factor. Do not use them for decoration. To follow one variable through a whole scene give its part a fixed colour: `colors = {"h": ALT}`. In mechanics: `KIN` turquoise, `POT` orange, `TOT` purple, `FORCE` yellow, the same in the formula and in the drawing.

Marks such as `box`, `circle`, `marker`, `callout`, `arrow`, `spotlight`, `zoom`, `label`, `approve` are ready to use on any named part (`references/api.md`, "Presentation tools"). One mark at a time: a screen with three marks points nowhere.

## The math check

Each step is compared with the line before it, by sampling values or comparing solution sets. It catches wrong signs, lost solutions and typos.

- **error** - the step is wrong and nothing is rendered. Fix the line. If the step is right in one direction only, such as squaring both sides, pass `check="implies"` and tell the viewer that solutions must be tested at the end.
- **unverified** - the formula could not be parsed (abstract statement, `\Rightarrow`, sequences). First try `sym=`, a SymPy expression that says the same thing. Otherwise derive the step a second time by another route, then pass `check=False, because="..."` with that reason, and mention it when delivering.
- **condition** ("needs x - 1 != 0") - a factor left or entered a denominator. The condition must be said on screen.

Sampling is strong evidence, not proof. The check also does not see text: a wrong claim in a caption, a misused theorem, a missing hypothesis. Read every caption once more as a strict lecturer would. Compute with Python every number that appears in a caption, a table or a card.
