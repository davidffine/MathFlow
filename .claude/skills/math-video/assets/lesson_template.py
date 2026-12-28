"""תבנית לסרטון. שיעור שלם וקצר: הנגזרת של x בריבוע לפי ההגדרה.
מעתיקים את הקובץ, מחליפים את התוכן ומשאירים רק את הסצנות שהחומר צריך."""
from mathvideo import *


class Opening(Lesson):                      # 1. הנושא והשאלה שהסרטון עונה עליה
    layout = "full"

    def construct(self):
        self.opening("נגזרת לפי ההגדרה", "כמה תלול הגרף בנקודה אחת?")


class Picture(Lesson):                      # 2. קודם רואים את הרעיון
    title = "מה אנחנו מחפשים"
    layout = "split"

    def construct(self):
        P = self.plot(x=(-0.6, 3.4), y=(-1, 8))
        P.curve("x**2", label="y=x^2", label_x=2.3)
        self.say("שיפוע של ישר מחשבים משתי נקודות. כאן יש לנו רק אחת.")
        self.show(r"\frac{@t{f(x+h)-f(x)}}{@b{h}}")
        self.say("לכן לוקחים נקודה שנייה, במרחק $h$, ומקרבים אותה.")
        P.secant_to_tangent("x**2", 1.0, h=1.6)
        self.say("הישר החותך הפך למשיק. השיפוע שלו הוא הנגזרת.")


class Meaning(Lesson):                      # 3. מפרקים את הסימונים
    title = "מה אומר כל סימן"
    layout = "full"

    def construct(self):
        self.symbols(r"f'(x) = @l{\lim_{h\to 0}} \frac{@t{f(x+h)-f(x)}}{@b{h}}", [
            ("t", r"f(x+h)-f(x)", "בכמה השתנה הגובה"),
            ("b", r"h", "בכמה זזנו הצידה"),
            ("l", r"h\to 0", "מקרבים את הנקודות זו לזו, בלי שיתלכדו"),
        ])


class Plan(Lesson):                         # 4. התוכנית לפני החישוב
    title = "התוכנית"
    layout = "full"

    def construct(self):
        self.bullets([
            "אי אפשר להציב אפס מיד: המונה והמכנה מתאפסים יחד.",
            "לכן נפשט את המונה עד שהגורם הבעייתי יצטמצם.",
            "רק אחר כך נציב אפס.",
        ], head="איך ניגשים לזה")


class Derive(Lesson):                       # 5. הפיתוח: אומרים, מנמקים, מזיזים
    title = "החישוב"
    layout = "wide"
    colors = {"h": ALT, "d": ALT}

    def construct(self):
        self.show(r"\lim_{h\to 0}\frac{@a{(x+h)^2}-x^2}{@d{h}}")
        self.say("נפתח את הסוגריים.")
        self.why("נוסחת הכפל המקוצר", r"(p+q)^2=p^2+2pq+q^2")
        self.split("a", ["p", "q", "r"], r"\lim_{h\to 0}\frac{@p{x^2}@q{+2xh}@r{+h^2}@m{-x^2}}{@d{h}}")
        self.say("שני הריבועים מבטלים זה את זה.")
        self.cancel(["p", "m"], r"\lim_{h\to 0}\frac{2xh+@s{h^2}}{@d{h}}")
        self.say("חזקה שנייה היא $h$ כפול $h$.")
        self.split("s", ["h", "k"], r"\lim_{h\to 0}\frac{2x@h{h}+@h{h}@k{\cdot h}}{@d{h}}")
        self.say("בכל איבר במונה יש $h$. נוציא אותו מחוץ לסוגריים.")
        self.factor_out("h", r"\lim_{h\to 0}\frac{@h{h}(2x+h)}{@d{h}}")
        self.say("עכשיו אפשר לצמצם.")
        self.why("בגבול הנקודות מתקרבות אבל לא מתלכדות", r"h\neq 0")
        self.cancel(["h", "d"], r"\lim_{h\to 0}(2x+@e{h})")
        self.say("הבעיה נעלמה, ומותר להציב אפס.")
        self.why("פולינום הוא פונקציה רציפה, ולכן הגבול שווה לערך")
        self.substitute("e", r"2x@z{+@e{0}}")
        self.cancel("z", r"2x")
        self.result()


class Trap(Lesson):                         # 6. איפה טועים
    title = "מלכודת"
    layout = "full"

    def construct(self):
        self.trap(r"\frac{0}{0}=1", r"\lim_{h\to 0}\frac{2xh+h^2}{h}=2x", "אפס חלקי אפס אינו מספר. זה סימן שצריך לפשט לפני שמציבים.")


class Recap(Lesson):                        # 7. מה לקחת מכאן
    title = "סיכום"
    layout = "full"

    def construct(self):
        self.bullets([
            "כותבים את ההגדרה ומפתחים את המונה.",
            "מוציאים גורם משותף ומצמצמים.",
            "מציבים אפס רק בסוף.",
        ], head="השיטה")
