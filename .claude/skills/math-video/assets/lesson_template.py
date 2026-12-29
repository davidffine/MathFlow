"""תבנית לסרטון. שיעור שלם וקצר: הנגזרת של x בריבוע לפי ההגדרה.
מעתיקים את הקובץ, מחליפים את התוכן ומשאירים רק את הסצנות שהחומר צריך."""
from mathvideo import *


class Opening(Lesson):                      # 1. הנושא והשאלה שהסרטון עונה עליה
    layout = "full"

    def construct(self):
        self.opening("נגזרת לפי ההגדרה", "כמה תלול הגרף בנקודה אחת?")


class Picture(Lesson):                      # 2. קודם רואים את הרעיון
    title = "מה מחפשים"
    layout = "split"
    colors = {"t": ALT, "b": FOCUS}          # כמו הצבעים של שתי הצלעות בגרף

    def construct(self):
        self.goal("שיפוע בנקודה אחת")
        P = self.plot(x=(-0.6, 3.4), y=(-1, 8))
        P.curve("x**2", label="y=x^2", label_x=2.3)
        self.say("לשיפוע צריך שתי נקודות: {t|הפרש גבהים} חלקי {b|מרחק}.")
        self.show(r"\frac{@t{f(x+h)-f(x)}}{@b{h}}")
        self.say("מקרבים את השנייה לראשונה, והחותך הופך למשיק.")
        P.secant_to_tangent("x**2", 1.0, h=1.6)
        self.reached()


class Derive(Lesson):                       # 3. הפיתוח: מטרה אחת, הסימונים אומרים מה עושים
    title = "החישוב"
    colors = {"h": ALT, "d": ALT}

    def construct(self):
        self.goal("להיפטר מה־$h$ שבמכנה")
        self.say("הצבה של אפס נותנת אפס חלקי אפס. קודם מפשטים.")   # למה כל המהלך הזה קורה
        self.show(r"\lim_{h\to 0}\frac{@a{(x+h)^2}-x^2}{@d{h}}")
        self.split("a", ["p", "q", "r"], r"\lim_{h\to 0}\frac{@p{x^2}@q{+2xh}@r{+h^2}@m{-x^2}}{@d{h}}", op="פותחים סוגריים")
        self.cancel(["p", "m"], r"\lim_{h\to 0}\frac{2x@h{h}+@h{h}^2}{@d{h}}")
        self.factor_out("h", r"\lim_{h\to 0}\frac{@h{h}(2x+h)}{@d{h}}")
        self.say("$h$ מתקרב לאפס, אבל אף פעם לא שווה לו.")          # למה מותר לצמצם
        self.cancel(["h", "d"], r"\lim_{h\to 0}(2x+@e{h})", cond=r"h\ne 0")
        self.substitute("e", r"2x+@e{0}", op=r"h\to 0")
        self.morph(r"2x", kind="tidy")
        self.result()


class Trap(Lesson):                         # 4. איפה טועים
    title = "מלכודת"
    layout = "full"

    def construct(self):
        self.trap(r"\frac{0}{0}=1", r"\lim_{h\to 0}\frac{2xh+h^2}{h}=2x", "אפס חלקי אפס אינו מספר. זה סימן שצריך לפשט.")
