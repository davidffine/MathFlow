"""תבנית לסרטון. שיעור שלם וקצר: הנגזרת של x בריבוע לפי ההגדרה.
מעתיקים את הקובץ, מחליפים את התוכן ומשאירים רק את הסצנות שהחומר צריך."""
from mathvideo import *


class Opening(Lesson):                      # 1. הנושא והשאלה שהסרטון עונה עליה
    layout = "full"

    def construct(self):
        self.opening("נגזרת לפי ההגדרה", "כמה תלול הגרף בנקודה אחת?")


class Slope(Lesson):                        # 2. הגוף: מחלקה אחת, במה אחת. כלום לא נמחק ונבנה מחדש
    title = "מה מחפשים"
    layout = "split"
    colors = {"t": ALT, "b": FOCUS}          # כמו הצבעים של שתי הצלעות בגרף

    def construct(self):
        # קודם רואים את הרעיון
        self.goal("שיפוע בנקודה אחת")
        P = self.plot(x=(-0.6, 3.4), y=(-1, 8))
        P.curve("x**2", label="y=x^2", label_x=2.3)
        self.say("לשיפוע צריך שתי נקודות: {t|הפרש גבהים} חלקי {b|מרחק}.")
        self.show(r"\frac{@t{f(x+h)-f(x)}}{@b{h}}")
        self.say("מקרבים את השנייה לראשונה, והחותך הופך למשיק.")
        P.secant_to_tangent("x**2", 1.0, h=1.6)
        self.morph(r"\lim_{h\to 0}\frac{@t{f(x+h)-f(x)}}{@b{h}}", kind="limit", keep=False,
                   check=False, because="זו הגדרת הנגזרת")
        self.reached()

        # הפיתוח: הכותרת מתחלפת, הגרף יורד, והנוסחה שכבר על המסך עולה וממשיכה
        self.section("החישוב", layout="derive")
        self.goal("להיפטר מה־$h$ שבמכנה")
        self.why(tex=r"f(x)=x^2")
        self.substitute("t", r"\lim_{h\to 0}\frac{@a{(x+h)^2}-x^2}{@b{h}}", check=False, because="f(x+h)=(x+h)^2, f(x)=x^2")
        self.split("a", ["p", "q", "r"], r"\lim_{h\to 0}\frac{@p{x^2}@q{+2xh}@r{+h^2}@m{-x^2}}{@b{h}}", op="פותחים סוגריים")
        self.cancel(["p", "m"], r"\lim_{h\to 0}\frac{2x@h{h}+@h{h}^2}{@b{h}}")
        self.factor_out("h", r"\lim_{h\to 0}\frac{@h{h}(2x+h)}{@b{h}}")
        self.say("$h$ מתקרב לאפס, אבל אף פעם לא שווה לו.")          # למה מותר לצמצם
        self.cancel(["h", "b"], r"\lim_{h\to 0}(2x+@e{h})", cond=r"h\ne 0")
        self.reached()

        # רק המטרה מתחלפת: השורות הגמורות יורדות מהמסך, והשורה הנוכחית עולה
        self.goal("לחשב את הגבול")
        self.substitute("e", r"2x+@e{0}", op=r"h\to 0")
        self.morph(r"2x", kind="tidy")
        self.result()


class Trap(Lesson):                         # 3. איפה טועים
    title = "מלכודת"
    layout = "full"

    def construct(self):
        self.trap(r"\frac{0}{0}=1", r"\lim_{h\to 0}\frac{2xh+h^2}{h}=2x", "אפס חלקי אפס אינו מספר. זה סימן שצריך לפשט.")
