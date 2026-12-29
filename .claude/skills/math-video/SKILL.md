---
name: math-video
description: Turns study material into a short animated Hebrew explainer video for a phone screen (MP4) in which every step of the math is seen moving - terms fly across the equals sign and flip sign, factors merge out of brackets, fractions cancel, matrix rows combine number by number, graphs, tangents and bodies in an energy diagram move. Use it whenever the user sends material to learn (notes, slides, a PDF, a photo of a page, a theorem, a proof, an exercise, a topic name) and wants to watch it rather than read it, or says things like "תעשה לי סרטון", "סרטון הסבר", "אנימציה של ההוכחה", "תראה לי איך המשוואה הופכת", "תנפיש את הדירוג", "math video", "animate this proof", "3blue1brown style". Also use it to change or extend a video made earlier with it. Not for interactive web pages, written summaries or checking homework.
---

# Math video

The viewer replaces reading with watching. So the test for every second of the video is: **does the motion itself show why the next line follows?** A formula that simply appears is a page of notes with a fade-in, and a sentence that describes a motion is a page of notes with a cartoon next to it.

You write one Python file, `lesson.py`, using the `mathvideo` library in `scripts/`. The library owns layout, Hebrew, timing, colours, motion and checking. You own the teaching: what comes first, how the steps are cut, which part of a formula becomes which, and the few words that remain.

Videos are silent and vertical (9:16), because they are watched on a phone. `-f wide` gives 16:9 for a computer from the same file.

## Who says what

Four channels, each with one job. When something is said in the right channel, it does not have to be said again.

| The viewer asks | Channel | How | Example |
|---|---|---|---|
| Why is all this happening? | **goal**, one line on top for the whole sequence | `goal("לבודד את $v$")`, ticked off by `result()` | לבודד את v |
| What was just done? | **mark** in yellow at the end of the line | written by the step itself, `op=` to change it | `/ :m` |
| Is that allowed? | **condition** in blue under the mark | automatic when a factor is divided or cancelled, `cond=` for others | `m ≠ 0` |
| Why this move, what does it mean? | **words**, next to the thing they are about | `say(...)`, at most 11 words, usually one in three steps | המסה יצאה: קל וכבד בורחים באותה מהירות |

- **Never put in words what a mark or a motion already shows.** "נעביר את האיבר לאגף ימין" is noise next to a term that is flying across with `/ −c` beside it. Before every `say`, ask what the viewer would *not* know without it: the reason for the whole move, the idea behind a trick, a hypothesis that is being used, what the result means. If nothing, leave it out.
- Less text must not mean less understanding. The two things that may never be dropped are the goal and the conditions. A derivation without a goal is a list of tricks; a division without `≠ 0` is a wrong proof.
- Words never stand in a fixed bar. They appear beside what moves, so that the eye does not travel. You do not place them: `say` waits for the next step and lands under the line it writes, or under the graph if the graph moves. `at=` ties them to a point or a part.
- Colour the words like the thing: `say("{U|אנרגיית הכבידה} שלילית")` when the part `@U{...}` has a fixed colour. This replaces "האיבר הכתום".
- A rule that has a formula goes on a card, `why(tex=...)`, and its parts can fly into the line.

## Workflow

1. **Set up** (once per machine, 1-2 minutes, no effect if done): `bash <skill>/scripts/setup.sh`. Where commands can run in the background, do steps 2-3 meanwhile. A new chat is usually a new machine, so expect to run it each time. It downloads from the system's package servers (such as `archive.ubuntu.com`) and from `pypi.org` and `files.pythonhosted.org`. If those are blocked, nothing here can replace them: tell the user in one line that this chat has no network access for code, which they can allow in the settings for code execution, and stop there. `<skill>` may be read-only; never write into it.
2. **Read all the material.** Look at pages as images: formulas and handwriting do not survive text extraction. List every definition, theorem, proof, example and condition in it, and every symbol, with whether the material explains it (see "Symbols"). If the source has an error or a gap, work out the right version and tell the user; do not animate a mistake.
3. **Cut it into videos and scenes.** See "One video or several". Choose the scene order from "Scene templates". For a proof, write out the full chain of lines before any code, and next to each line its goal and its condition.
4. **Write `lesson.py`** in a working folder outside the user's project (unless they ask for it there). Start from `assets/lesson_template.py`. Read `references/api.md` before writing: it has the exact call for each step, tool, matrix operation and graph.
5. **Check**: `bash <skill>/scripts/mathvideo.sh check lesson.py`. Takes seconds and makes no video. It verifies the math of every step, the fit of every line, counts the words, and writes contact sheets.
6. **Look at every contact sheet** (open the PNG files as images). The check cannot see everything. Look for: a part that flies to the wrong place, a part that fades out in mid-step because it was not named, a term crossing the equals sign when it was not moved there, digits of one number flying into another number (use `combine` for arithmetic), a sentence that repeats a mark, a step whose reason a student would ask about and nothing answers, a frame that is nearly empty between two frames that show the same thing.
7. **Render**: `bash <skill>/scripts/mathvideo.sh render lesson.py -o <name>.mp4` (1080x1920; it takes about as long as the video lasts, so run it in the background if you can). Finished scenes are kept: a fix costs only its own scene, and if a time limit cuts the command off, run the same command again and it goes on. When one long scene alone does not fit in the limit, start it with `nohup ... > render.log 2>&1 &` and look at the log later. `-q draft` gives a fast small version.
8. **Deliver** the MP4 with whatever hands files to the user here (a file-sending tool, or the outputs folder of the chat). In 2-4 lines, in the user's language: what the video covers, what was left out, any error found in the source, and any step that was verified by hand and not by the machine.

## One video or several

One video answers **one question**, in 1-2.5 minutes. So the material decides the number, not a fixed rule:

- One theorem, one proof, one exercise → one video.
- A few pages or a chapter → a numbered series, one lesson file for each question. Say the division in one line per video (question, pages) and go on without waiting for approval. Send each video when it is ready, in the order of study.
- Each item in the list from step 2 belongs to exactly one video. What was left out on purpose is named when delivering.
- Every video stands alone: it opens with its own question, and a result from an earlier one comes on a card (`why`), not as a derivation done again.
- If the user asks for a single video, put everything in one lesson file; the bar on top and the chapters do the dividing. A sentence like "תעשה לי מזה סרטון" about a long chapter is not such a request.

## Symbols

The viewer has read some of the material and not all of it, so the material itself says what needs explaining. Go over the symbols of every video by this rule:

| The symbol | What to do |
|---|---|
| is in the material, without an explanation | The viewer knows it. Use it exactly as written there, and do not explain. |
| is in the material, and the material explains it | Explain it in the video too, at its first appearance: `say("$U_0$ הוא עומק הבור.", at="u")`, or `symbols` when several come together in one formula. |
| is not in the material | First try to do without it: use the letter or the form that the material uses (its $U$, not your $V$), or write it out. If it is really needed, such as $k$ when completing a square, say what it is in one short line at the moment it appears, beside it. A sign of ordinary school algebra (√, ±, ≠, :) needs no words. |

Never change a letter of the material to a more usual one, and never use one letter for two things. The check prints `symbols on screen: ...`: go over that list once against the material before rendering. When delivering, name the symbols you added.

## Naming parts: this is what makes the motion right

Wrap a part of a formula in `@name{...}`. The same name in the next line means "this is the same object", and it travels there.

```python
self.goal("לבודד את $x$")
self.show(r"2x @c{+3} = @r{7}")
self.move_across("c", r"2x = @r{7} @c{-3}")      # mark: / -3.  +3 lifts, passes over the =, lands as -3
self.combine(["r", "c"], "s", r"2x = @s{4}")     # 7 and -3 slide together and become 4
self.both_sides("d", r"\frac{2x}{@d{2}} = \frac{4}{@d{2}}")   # mark: / :2.  a copy flies from the mark into each side
```

- Names work anywhere: inside fractions, roots, exponents, matrices. They may be nested.
- Include the sign in the part that carries it: `@c{+3}`, not `+@c{3}`. The sign flip is the lesson, and the mark is read from it.
- The number of copies has meaning. Two copies becoming one is *factoring out*; one becoming two is *distributing*. If a term is added to both sides and then absorbed only on the left, give the two sides different names, or the right copy will fly into the left.
- `"d.0"` is the first occurrence of `d` only. Useful for cancelling one of two equal denominators.
- Unnamed symbols that did not change glide by themselves. Name what moves, changes or matters; leave the rest.
- Tag an operator with its limits: `@s{\sum_{i=1}^{n}}`, never `@s{\sum}_{i=1}^n`.

## Choosing the step

Use the most specific call. Each one has its own visual grammar and its own mark, so after two videos the viewer recognises the operation before reading.

| What happens in the math | Call | What is seen | Mark |
|---|---|---|---|
| העברת אגף | `move_across` | the term flies over the `=` and flips sign | `/ −c` |
| אותה פעולה על שני האגפים | `both_sides` | copies fly out of the mark into both sides | `/ :a`, and `a ≠ 0` |
| צמצום / ביטול | `cancel` | red strokes that stay in the line above, the gap closes | `/ :m`, `m ≠ 0` if both sides lose it |
| הוצאת גורם משותף, מכנה משותף | `factor_out` | copies light up, fly together, merge | גורם משותף |
| פתיחת סוגריים | `distribute` | arrows to each term, then copies land | פותחים סוגריים |
| כינוס איברים, חישוב | `combine` | parts slide into one result | |
| פירוק איבר, פתיחת ריבוע | `split` | one part opens into several | give `op=` |
| הרחבת שבר | `expand_fraction` | a factor drops into top and bottom | `/ · k/k` |
| הצבה | `substitute` | the part is replaced; the value can fly in from the card | הצבה |
| כל דבר אחר (שורש, לוג, גזירה) | `morph(..., op=, cond=)` | named parts travel, the rest cross-fades | give `op=` |
| פעולות שורה, כפל, דטרמיננטה, שחלוף | `row_add` `row_scale` `row_swap` `eliminate` `matmul` `det2` `expand_det` `transpose` | every number is computed on screen | `R₂ − 2R₁` beside the row |

One call does **one** operation. "Multiply out and collect" is two calls. If you want to write "קל לראות" or "ברור ש", a step is missing. A mark is at most two or three Hebrew words, or a short formula.

## Rhythm

```python
self.goal("להיפטר מה־$h$ שבמכנה")                              # why the whole sequence happens
self.say("הצבה של אפס נותנת אפס חלקי אפס. קודם מפשטים.")        # the idea, once
self.show(r"\lim_{h\to 0}\frac{2x@h{h}+@h{h}^2}{@d{h}}")
self.factor_out("h", r"\lim_{h\to 0}\frac{@h{h}(2x+h)}{@d{h}}")   # the mark speaks, no words
self.say("$h$ מתקרב לאפס, אבל אף פעם לא שווה לו.")             # the reason that makes the next step legal
self.cancel(["h", "d"], r"\lim_{h\to 0}(2x+h)", cond=r"h\ne 0")
```

- Lines are written downwards like in a notebook, with the `=` signs under each other. The finished line stays, dimmed, with its mark, so the viewer can look back at what was done. The page scrolls by itself.
- A goal lasts 3-7 steps. When the purpose changes, tick it with `reached()` and call `goal` again. The next section says what happens then.
- Words and motion start together. The words stay until they can have been read, and only the next sentence waits for that. So a sentence is about the step right after it, never about one that already happened.
- One `why` card for a rule that is not obvious, once. A repeated rule needs only its mark.
- No Hebrew inside formulas, no niqqud. Math inside a sentence is a short token in dollars, `$x_0$`; the check rejects raw math in Hebrew text.

## The stage is never cleared for something that stays

An equation that vanishes and is written again looks like a new equation, and the viewer has to compare the two to find out that nothing happened. So what goes on must stay in sight, and only what is finished leaves:

| What changes | Call | What is seen |
|---|---|---|
| only the purpose ("לפשט" → "לבודד את x") | `goal(...)` | the grey finished lines leave, the current line rises to the top, the new goal is read under it and takes its place |
| the title too | `section("הכותרת")`, then `goal` | the same, and the title changes. The graph and an unfinished goal stay |
| from a graph to a derivation, or to a matrix | `section("הכותרת", layout="derive")` | the graph leaves, and the formula under it rises and goes on. `matrix(...)` picks up the numbers of a matrix that stands in the line |
| only which parts have names | `retag(same line, new @names)` | nothing |
| a value or a letter in the formula | `substitute`, `morph(..., keep=False)` | that part alone |
| everything: other topic, other objects | a new class | the stage empties |

Write the body of a lesson as **one class** with goals and sections. The usual lesson is `Opening`, one long class, and perhaps a panel at the end. Before a new class, ask what on the screen now also appears in the first seconds of the next one; if there is anything, it is not a new class. Before `show()` in the middle of a derivation, ask whether the line can be reached from the current one by a step; then it is a step.

The check refuses a line, a matrix, a graph or a goal that is cleared and built again, within a class and between classes. The way out is one of the calls above. `fresh = True` on the class is only for a repetition that is itself the point.

## Scene templates

Pick by material. The parts below are sections of one class where they share something on screen, and classes where they do not. Each class or `section` is a segment of the bar on top.

- **הוכחה או פיתוח נוסחה**: `opening` with the question → the derivation in one class, with a new goal every 3-7 steps; the first sentence says what blocks the naive way and which idea gets around it → what breaks without a condition (`trap` or a counterexample), or `branches` for the cases.
- **הגדרה או מושג**: a picture or a concrete case that needs the concept (`plot`, `plane`, `table`) → the formula → `symbols`, unpacking each sign → a case that satisfies it, and one that fails and why.
- **שיטת פתרון או אלגוריתם**: how a question of this type is recognised → one full example, step by step → `think` before the decisive step of a second example → the common `trap`.
- **תרגיל בודד**: what is asked, as the goal → the solution → a check by substitution, or against a graph.
- **פיצול למקרים (פרמטר, אי רציפות)**: `branches` for the map → one part per case. Say why the split exists.
- **פיזיקה עם אנרגיה פוטנציאלית** (קפיץ, מולקולה, כבידה, מטען בבור): one energy diagram for the whole video, with `energy(...)` and `section`. The body moves by the real equation of motion, so the graph and the motion explain each other. See "Energy diagrams" in the reference and `examples/energy_spring.py`.

After two or three goals of derivation, a picture. When a graph and a formula describe the same thing, put them together in `layout="split"` and move them one after the other. A list of bullets is reading; use `bullets` only when the material itself is a list.

## Where things go

Set `layout` per scene. The bar, the title and the goal are always on top.

| layout | use |
|---|---|
| `derive` (default) | the notebook page |
| `split` | graph above, words in the strip under it, formulas below (wide: graph on the left) |
| `matrix` | matrix with the operation beside its row, the arithmetic under it, the log of operations below |
| `full` | opening, panels, products, determinants |

Colours have meanings: yellow = moving now, red = cancelled or wrong, green = new result, blue = condition or common factor. Do not use them for decoration. To follow one variable through a whole scene give its part a fixed colour: `colors = {"h": ALT}`.

Marks such as `box`, `circle`, `marker`, `callout`, `arrow`, `spotlight`, `zoom`, `label`, `approve` are ready to use on any named part (`references/api.md`, "Presentation tools"). One at a time: a screen with three marks points nowhere.

## The math check

Each step is compared with the line before it, by sampling values or comparing solution sets. It catches wrong signs, lost solutions and typos.

- **error** - the step is wrong and nothing is rendered. Fix the line. If the step is right in one direction only, such as squaring both sides, pass `check="implies"` and tell the viewer that solutions must be tested at the end. If a letter is known to be positive, `cond="v>0"` tells both the viewer and the check, and then `v^2=a` may become `v=\sqrt{a}`.
- **unverified** - the formula could not be parsed (abstract statement, `\Rightarrow`, sequences). First try `sym=`, a SymPy expression that says the same thing. Otherwise derive the step a second time by another route, then pass `check=False, because="..."` with that reason, and mention it when delivering.
- **needs x - 1 != 0** - a factor left or entered a denominator. Simple factors are written on screen by themselves. When the report says *it is not on screen*, pass `cond=`.

Sampling is strong evidence, not proof. The check also does not see text: a wrong claim in a sentence, a misused theorem, a missing hypothesis. With few words each one carries more, so read every sentence once more as a strict lecturer would. Compute with Python every number that appears in a sentence, a table or a card.

The report ends with the words per minute and how far the words stand from what they are about. Above about 60 words per minute the viewer is reading again; cut sentences that repeat a mark. A long sentence gives a warning.
