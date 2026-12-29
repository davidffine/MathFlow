"""Colours, sizes and the screen zones. One meaning per colour, one place per kind of thing."""
import os
from pathlib import Path
from manim import ManimColor

FONT_FILE = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "Heebo.ttf"

# The screen, in the units that everything else is measured in. Tall is a phone held upright.
WIDE = os.environ.get("MV_FORMAT", "tall") == "wide"
W, H = (128 / 9, 8.0) if WIDE else (9.0, 16.0)

BG = ManimColor("#000000")
PANEL = ManimColor("#11151F")
EDGE = ManimColor("#2E3850")
INK = ManimColor("#FFFFFF")
SOFT = ManimColor("#D5DCEA")    # words
DIM = ManimColor("#8E99B3")     # axes, small print
PAST = ManimColor("#7A849C")    # lines that are done

# Meaning -> colour. Keep these meanings in every scene.
MOVE = ManimColor("#FFE14D")    # what is moving right now, and the mark of the operation
CANCEL = ManimColor("#FF5D5D")  # what is being cancelled / a mistake
NEW = ManimColor("#3EE08A")     # a freshly computed result
FOCUS = ManimColor("#57AEFF")   # look here / common factor / source / a condition
ALT = ManimColor("#C98BFF")     # a second object next to FOCUS
# Physics: the same quantity has the same colour in the graph, the drawing and the formula.
POT = ManimColor("#FF9A52")     # potential energy U
KIN = ManimColor("#35E6D8")     # kinetic energy, speed
TOT = ALT                        # total energy E
FORCE = MOVE                     # force

CYCLE = [FOCUS, MOVE, ALT, NEW, POT, KIN]
NAMES = dict(yellow=MOVE, red=CANCEL, green=NEW, blue=FOCUS, purple=ALT, orange=POT, turquoise=KIN)

EQ_SIZE = 66          # main equation
EQ_MIN_SCALE = 0.55   # below this a phone viewer cannot read it: split the line instead
WORDS_SIZE = 35
MARK_SIZE = 46        # "/ -3" at the end of a line
CARD_SIZE = 29
TITLE_SIZE = 40
MAX_WORDS = 11        # a longer sentence is read instead of the motion


class Zone:
    """start: centre of the first line written here. floor: the lowest centre of a line before the page scrolls."""

    def __init__(self, x0, x1, y0, y1, start=None, floor=None):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.start = start if start is not None else (y0 + y1) / 2
        self.floor = floor if floor is not None else y0 + 0.8

    @property
    def w(self): return self.x1 - self.x0

    @property
    def h(self): return self.y1 - self.y0

    @property
    def center(self): return [(self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2, 0]

    def up(self, height, gap=0.35):
        """Centre for a block of this height: a little above the middle, where the eye rests."""
        return self.y1 - height / 2 - max(0.0, min((self.h - height) * gap, self.h - height))

    def __repr__(self): return f"x[{self.x0},{self.x1}] y[{self.y0},{self.y1}]"


# main  = the page: lines are written downwards, and it scrolls when it is full
# graph = axes / geometry          words = the strip under the graph, for sentences about it
if WIDE:
    X0, X1 = -6.8, 6.8
    BAR_Y, TITLE_Y = 3.82, 3.42
    GOAL = Zone(X0, X1, 2.5, 3.05)
    PAGE = Zone(X0, X1, -3.8, 2.35, start=1.5, floor=-1.5)
    LAYOUTS = {
        "derive": dict(main=PAGE),
        "split": dict(main=Zone(0.5, X1, -3.8, 2.35, start=1.5, floor=-1.4), graph=Zone(X0, 0.1, -2.6, 2.35),
                      words=Zone(X0, 0.1, -3.85, -2.75)),
        "matrix": dict(main=Zone(X0, 2.6, -3.8, 2.35), words=Zone(3.0, X1, 0.25, 2.3), log=Zone(3.0, X1, -3.7, 0.0)),
        "full": dict(main=PAGE, graph=PAGE),
    }
else:
    X0, X1 = -4.15, 4.15
    BAR_Y, TITLE_Y = 7.6, 6.95
    GOAL = Zone(X0, X1, 5.7, 6.4)
    PAGE = Zone(X0, X1, -7.1, 5.45, start=3.6, floor=-2.4)
    LAYOUTS = {
        "derive": dict(main=PAGE),
        "split": dict(main=Zone(X0, X1, -7.1, -1.3, start=-2.25, floor=-4.0), graph=Zone(X0, X1, 0.3, 5.45),
                      words=Zone(X0, X1, -1.1, 0.1)),
        "matrix": dict(main=PAGE, words=Zone(X0, X1, -0.6, 0.6), log=Zone(X0, X1, -7.0, -3.2)),
        "full": dict(main=PAGE, graph=PAGE),
    }
LAYOUTS["wide"] = LAYOUTS["derive"]
STAGE = PAGE


class LayoutError(Exception):
    """Something does not fit its place. The message says what to change."""


class MathError(Exception):
    """A step shown on screen is not mathematically valid."""
