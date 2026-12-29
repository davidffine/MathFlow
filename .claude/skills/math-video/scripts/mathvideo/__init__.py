"""Everything a lesson file needs:  from mathvideo import *"""
from manim import *            # raw Manim stays available for special drawings
from .theme import (MOVE, CANCEL, NEW, FOCUS, ALT, INK, SOFT, DIM, PANEL, EDGE, BG, CYCLE, POT, KIN, TOT, FORCE, WIDE, Zone, LAYOUTS, STAGE,
                    LayoutError, MathError)
from .tex import Eq
from .hebrew import He, reading_time
from .stage import Lesson as _Base
from .matrix import MatrixSteps, Mat
from .plot import Plot, Plane
from .physics import Energy
from .tools import ShowTools


class Lesson(MatrixSteps, ShowTools, _Base):
    """One scene of a video. Subclass it, set title/layout, write construct()."""

    def plot(self, **kw): return Plot(self, **kw)

    def plane(self, **kw): return Plane(self, **kw)

    def energy(self, U, **kw): return Energy(self, U, **kw)
