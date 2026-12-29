"""דוגמה בפיזיקה: דיאגרמת אנרגיה של קפיץ. כל השיעור מתנהל על גרף אחד שלא נמחק, ורק החלק שמשתנה זז."""
from mathvideo import *

PHYS = {"K": KIN, "U": POT, "E": TOT}


class Opening(Lesson):
    layout = "full"

    def construct(self):
        self.opening("דיאגרמות אנרגיה", "מה אפשר לדעת על התנועה מגרף אחד?")


class Spring(Lesson):
    title = "האנרגיה בקפיץ"
    layout = "split"
    colors = PHYS

    def construct(self):
        self.say("עגלה על קפיץ, בלי חיכוך. הגובה הוא {U|האנרגיה שנאגרה}.")
        D = self.energy("x**2", x=(-1.7, 1.45), y=(0, 1.95), strip="cart", xt=[(0, "0")])
        D.body(0, show="U")
        self.show(r"@U{U(x)} = \frac{1}{2}kx^2")
        D.slide(1.2, -1.2, seconds=2.4)
        D.draw()
        D.slide(0.9)

        self.section("האנרגיה הכוללת")
        self.goal("כמה אנרגיה יש בסך הכול?")
        D.tick(x=[(-1, "-A"), (1, "A")])
        self.say("מושכים עד $A$ ומשחררים ממנוחה.")
        D.slide(1, seconds=1.6)
        self.show(r"@E{E} = @k{\frac{1}{2}m@v{v}^2} + \frac{1}{2}k@x{x}^2")
        self.why(tex=r"v=@w{0}\qquad x=@a{A}")
        self.substitute(["v", "x"], r"@E{E} = @z{\frac{1}{2}m\cdot @w{0}^2} + \frac{1}{2}k@a{A}^2", check=False, because="הצבת תנאי ההתחלה v=0, x=A")
        self.cancel("z", r"@E{E} = \frac{1}{2}k@a{A}^2")
        self.say("אין חיכוך, ולכן {E|הקו} אופקי.")
        D.level(1)
        self.result()
        self.say("{U|פוטנציאלית} הופכת ל{K|קינטית} ובחזרה. הסכום קבוע.")
        D.body(1, show="UKv", E=1)
        D.run(1, turns=2, seconds=7)

        self.section("מהגרף אל המהירות")
        self.goal("לבודד את $v$")
        D.body(0.6, show="UK")
        self.show(r"@K{E_k} @U{+U(x)} = @E{E}")
        self.move_across("U", r"@K{E_k} = @E{E} @U{-U(x)}")
        self.why(tex=r"E_k=@k{\frac{1}{2}mv^2}")
        self.substitute("K", r"@k{\frac{1}{@t{2}}@m{m}v^2} = @E{E}@U{-U(x)}", check=False, because="E_k הוגדר כ-mv^2/2")
        self.morph(r"@m{m}v^2 = @t{2}\left[@E{E}@U{-U(x)}\right]", kind="times 2", op=r"\cdot 2")
        self.morph(r"v^2 = \frac{@t{2}\left[@E{E}@U{-U(x)}\right]}{@m{m}}", kind="divide by m", op=":m", cond="m>0")
        self.say("השורש נותן גודל, בלי כיוון.")
        self.morph(r"|v| = \sqrt{\frac{@t{2}\left[@E{E}@U{-U(x)}\right]}{@m{m}}}", kind="root", op=r"\sqrt{\phantom{x}}")
        self.result()

        self.section("קוראים את הגרף")
        self.show(r"@K{E_k} = @E{E}@U{-U(x)}")
        self.say("הפער בין {E|הקו} ל{U|גרף} הוא {K|האנרגיה הקינטית}.")
        D.body(-0.75, show="K")
        D.slide(-0.4, 0.55, seconds=1.8)
        self.say("במרכז הפער הכי גדול, ושם הכי מהר.")
        D.slide(0)
        self.pause(0.6)
        self.say("הגרף פוגש את הקו: עצירה ושינוי כיוון.")
        D.slide(1)
        D.turning([None, ""])
        D.slide(-1)
        D.turning(["", None])
        self.say("מעבר לזה הפער שלילי. ריבוע אינו שלילי, ולכן אסור.")
        D.fill()
        self.pause(1)
        self.say("כל התנועה כלואה בין שתי הנקודות.")
        D.body(1, show="Kv")
        D.run(1, turns=2, seconds=6)
