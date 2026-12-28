"""הוכחת נוסחת השורשים: מהמשוואה הכללית ועד הנוסחה, בלי לדלג על שום צעד."""
from mathvideo import *


class Opening(Lesson):
    layout = "full"

    def construct(self):
        self.opening("נוסחת השורשים", "מאיפה היא מגיעה, ולמה היא נכונה תמיד?")


class Plan(Lesson):
    title = "התוכנית"
    layout = "full"

    def construct(self):
        self.bullets([
            "הבעיה: הנעלם מופיע פעמיים, בריבוע וגם בלי ריבוע.",
            "הרעיון: נבנה ריבוע שלם, כדי שהנעלם יופיע פעם אחת.",
            "הסוף: נוציא שורש ונבודד את הנעלם.",
        ], head="איך ניגשים לזה")


class Prepare(Lesson):
    title = "מכינים את המשוואה"
    var = "x"

    def construct(self):
        self.show(r"@a{a}x^2 @b{+bx} @c{+c} = @z{0}")
        self.say("נעביר את האיבר החופשי לאגף ימין. הסימן שלו מתהפך.")
        self.why("מחסרים אותו מספר משני האגפים", r"p+c=0 \Rightarrow p=-c")
        self.move_across("c", r"@a{a}x^2 @b{+bx} = @c{-c}")
        self.say("נחלק את שני האגפים ב-$a$, כדי שהריבוע יעמוד לבד.")
        self.why("מותר לחלק, כי במשוואה ריבועית המקדם הזה אינו אפס", r"a \neq 0")
        self.both_sides("d", r"\frac{@a{a}x^2 @b{+bx}}{@d{a}} = \frac{@c{-c}}{@d{a}}")
        self.say("נפריד את השבר לשני שברים.")
        self.morph(r"\frac{@a{a}x^2}{@d{a}} + \frac{@b{bx}}{@d{a}} = \frac{@c{-c}}{@d{a}}", kind="split")
        self.say("בשבר הראשון $a$ מצטמצם.")
        self.cancel(["a", "d.0"], r"x^2 + \frac{@b{b}}{@d{a}}@b{x} = @c{-}\frac{@c{c}}{@d{a}}")


class Square(Lesson):
    title = "השלמה לריבוע"
    var = "x"

    def construct(self):
        self.show(r"@s{x^2} + @m{\frac{b}{a}x} = -\frac{c}{a}")
        self.say("כמה חסר לאגף שמאל כדי להיות ריבוע שלם?")
        self.why("נשווה לנוסחת הכפל המקוצר", r"(x+k)^2 = x^2+2kx+k^2", head="עם מה משווים?")
        self.label("m", tex=r"2kx \;\Rightarrow\; k=\frac{b}{2a}")
        self.say("חסר הריבוע של $k$. נוסיף אותו לשני האגפים.")
        self.both_sides(["k", "r"], r"@s{x^2} + @m{\frac{b}{a}x} @k{+\frac{b^2}{4a^2}} = @r{\frac{b^2}{4a^2}} -\frac{@c{c}}{@h{a}}")
        self.say("שלושת האיברים באגף שמאל מתקפלים לריבוע אחד.")
        self.why("נוסחת הכפל המקוצר, בכיוון ההפוך", r"x^2+2kx+k^2 = (x+k)^2")
        self.combine(["s", "m", "k"], "q", r"@q{\left(x+\frac{b}{2a}\right)^2} = @r{\frac{b^2}{4a^2}} -\frac{@c{c}}{@h{a}}")
        self.say("באגף ימין צריך מכנה משותף. נרחיב את השבר השני.")
        self.why("כפל המונה והמכנה באותו מספר לא משנה את השבר", r"\frac{4a}{4a}=1")
        self.expand_fraction("w", r"@q{\left(x+\frac{b}{2a}\right)^2} = @r{\frac{b^2}{4a^2}} -\frac{@w{4a}\cdot @c{c}}{@w{4a}\cdot @h{a}}")
        self.morph(r"@q{\left(x+\frac{b}{2a}\right)^2} = \frac{@r{b^2}}{@d{4a^2}} -\frac{@w{4a}@c{c}}{@d{4a^2}}", kind="tidy")
        self.say("המכנים שווים, ולכן זה שבר אחד.")
        self.factor_out("d", r"@q{\left(x+\frac{b}{2a}\right)^2} = \frac{@r{b^2}-@w{4a}@c{c}}{@d{4a^2}}")


class Root(Lesson):
    title = "מוציאים שורש"
    var = "x"

    def construct(self):
        self.show(r"\left(x+\frac{b}{2a}\right)^2 = \frac{@n{b^2-4ac}}{@d{4a^2}}")
        self.say("עכשיו הנעלם מופיע פעם אחת, ולכן אפשר להוציא שורש.")
        self.why("כשאגף ימין אינו שלילי, השורש חיובי או שלילי", r"u^2=v \Rightarrow u=\pm\sqrt{v}")
        self.morph(r"x @s{+\frac{b}{2a}} = @p{\pm}\sqrt{\frac{@n{b^2-4ac}}{@d{4a^2}}}", kind="root")
        self.say("נוציא את המכנה מהשורש.")
        self.why("הסימן של $a$ נבלע בתוך הפלוס מינוס", r"\pm\sqrt{4a^2}=\pm 2a")
        self.morph(r"x @s{+\frac{b}{2a}} = @p{\pm}\frac{\sqrt{@n{b^2-4ac}}}{@d{2a}}", kind="root of quotient")
        self.say("נשאר להעביר את השבר לאגף ימין.")
        self.move_across("s", r"x = @s{-\frac{@b{b}}{@e{2a}}} @p{\pm}\frac{\sqrt{@n{b^2-4ac}}}{@e{2a}}")
        self.say("אותו מכנה, ולכן זה שבר אחד.")
        self.factor_out("e", r"x = \frac{-@b{b}@p{\pm}\sqrt{@n{b^2-4ac}}}{@e{2a}}")
        self.say("הוכחנו את הנוסחה. נשאר לבדוק מתי מותר להוציא את השורש.")
        self.result()


class Cases(Lesson):
    title = "כמה פתרונות יש"
    layout = "full"

    def construct(self):
        self.say("הסימן של הביטוי שמתחת לשורש קובע את מספר הפתרונות.")
        self.branches(r"$\Delta = b^2-4ac$", [
            (r"\Delta>0", "שני פתרונות שונים", r"x_{1,2}=\frac{-b\pm\sqrt{\Delta}}{2a}"),
            (r"\Delta=0", "פתרון אחד, כי השורש שווה לאפס", r"x=-\frac{b}{2a}"),
            (r"\Delta<0", "אין פתרון ממשי, כי ריבוע לא יכול להיות שלילי", None),
        ])


class Recap(Lesson):
    title = "סיכום"
    layout = "full"

    def construct(self):
        self.bullets([
            "מעבירים את האיבר החופשי ומחלקים במקדם המוביל.",
            "משלימים לריבוע: מוסיפים לשני האגפים את הריבוע החסר.",
            "מוציאים שורש, ולא שוכחים פלוס מינוס.",
        ], head="מה עשינו")
