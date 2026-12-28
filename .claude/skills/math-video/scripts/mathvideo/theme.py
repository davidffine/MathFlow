"""Colours, sizes and the fixed screen zones. One meaning per colour, one place per thing."""
from pathlib import Path
from manim import ManimColor

FONT_FILE = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "Heebo.ttf"

BG = ManimColor("#0E1422")
PANEL = ManimColor("#1A2338")
EDGE = ManimColor("#33415F")
INK = ManimColor("#F2F4F8")
DIM = ManimColor("#8C98B3")

# Meaning -> colour. Keep these meanings in every scene.
MOVE = ManimColor("#FFD166")    # what is moving right now
CANCEL = ManimColor("#FF6B6B")  # what is being cancelled / a mistake
NEW = ManimColor("#5FD38D")     # a freshly computed result
FOCUS = ManimColor("#6CB8FF")   # look here / common factor / source
ALT = ManimColor("#D19BF5")     # a second object next to FOCUS
# Physics: the same quantity has the same colour in the graph, the drawing and the formula.
POT = ManimColor("#FF9F6B")     # potential energy U
KIN = ManimColor("#7FE3E0")     # kinetic energy, speed
TOT = ALT                        # total energy E
FORCE = MOVE                     # force

CYCLE = [FOCUS, MOVE, ALT, NEW, ManimColor("#FF9F6B"), ManimColor("#7FE3E0")]

EQ_SIZE = 66          # main equation
EQ_MIN_SCALE = 0.55   # below this a phone viewer cannot read it: split the line instead
CAPTION_SIZE = 38
CARD_SIZE = 31
TITLE_SIZE = 28


class Zone:
    def __init__(self, x0, x1, y0, y1):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1

    @property
    def w(self): return self.x1 - self.x0

    @property
    def h(self): return self.y1 - self.y0

    @property
    def center(self): return [(self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2, 0]

    def __repr__(self): return f"x[{self.x0},{self.x1}] y[{self.y0},{self.y1}]"


HEADER = Zone(-6.8, 6.8, 3.35, 3.9)
CAPTION = Zone(-6.8, 6.8, -3.88, -2.55)
STAGE = Zone(-6.8, 6.8, -2.4, 3.15)

# main  = the equation being worked on      side  = the "why is this allowed" card
# trail = where finished lines are parked   graph = axes / geometry
LAYOUTS = {
    "derive": dict(main=Zone(-6.8, 2.75, -2.1, 1.1), trail=Zone(-6.8, 2.75, 1.2, 3.2),
                   side=Zone(3.1, 6.8, -2.3, 3.15), graph=None),
    "wide": dict(main=Zone(-6.8, 6.8, -2.3, 1.55), trail=None,
                 side=Zone(-6.8, 6.8, 1.75, 3.15), graph=None),
    "split": dict(main=Zone(0.45, 6.8, 0.2, 3.1), trail=None,
                  side=Zone(0.45, 6.8, -2.35, 0.05), graph=Zone(-6.8, 0.1, -2.35, 3.15)),
    "matrix": dict(main=Zone(-6.8, 2.75, -2.3, 3.1), trail=None,
                   side=Zone(3.1, 6.8, 0.1, 3.15), log=Zone(3.1, 6.8, -2.35, 0.0), graph=None),
    "full": dict(main=STAGE, trail=None, side=None, graph=STAGE),
}


class LayoutError(Exception):
    """Something does not fit its place. The message says what to change."""


class MathError(Exception):
    """A step shown on screen is not mathematically valid."""
