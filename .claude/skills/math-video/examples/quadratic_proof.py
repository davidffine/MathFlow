"""הוכחת נוסחת השורשים: מהמשוואה הכללית ועד הנוסחה, בלי לדלג על שום צעד."""
from mathvideo import *


class Opening(Lesson):
    layout = "full"

    def construct(self):
        self.opening("נוסחת השורשים", "מאיפה היא מגיעה, ולמה היא נכונה תמיד?")


class Prepare(Lesson):
    title = "מכינים את המשוואה"
    var = "x"

    def construct(self):
        self.goal("ש־$x$ יופיע פעם אחת")
        self.say("הוא מופיע פעמיים. נבנה ריבוע שלם, ואז יישאר אחד.")
        self.show(r"@a{a}x^2 @b{+bx} @c{+c} = @z{0}")
        self.move_across("c", r"@a{a}x^2 @b{+bx} = @c{-c}")
        self.both_sides("d", r"\frac{@a{a}x^2 @b{+bx}}{@d{a}} = \frac{@c{-c}}{@d{a}}")
        self.morph(r"\frac{@a{a}x^2}{@d{a}} + \frac{@b{bx}}{@d{a}} = \frac{@c{-c}}{@d{a}}", kind="split", op="מפרידים שבר")
        self.cancel(["a", "d.0"], r"x^2 + \frac{@b{b}}{@d{a}}@b{x} = @c{-}\frac{@c{c}}{@d{a}}")


class Square(Lesson):
    title = "השלמה לריבוע"
    var = "x"

    def construct(self):
        self.goal("ש־$x$ יופיע פעם אחת")
        self.show(r"@s{x^2} + @m{\frac{b}{a}x} = -\frac{c}{a}")
        self.say("כמה חסר לריבוע שלם? משווים לנוסחת הכפל.")
        self.why(tex=r"(x+k)^2 = x^2+2kx+k^2")
        self.label("m", tex=r"2kx \;\Rightarrow\; k=\frac{b}{2a}")
        self.both_sides(["k", "r"], r"@s{x^2} + @m{\frac{b}{a}x} @k{+\frac{b^2}{4a^2}} = @r{\frac{b^2}{4a^2}} -\frac{@c{c}}{@h{a}}", op=r"+k^2")
        self.combine(["s", "m", "k"], "q", r"@q{\left(x+\frac{b}{2a}\right)^2} = @r{\frac{b^2}{4a^2}} -\frac{@c{c}}{@h{a}}", op="ריבוע שלם")
        self.expand_fraction("w", r"@q{\left(x+\frac{b}{2a}\right)^2} = @r{\frac{b^2}{4a^2}} -\frac{@w{4a}\cdot @c{c}}{@w{4a}\cdot @h{a}}")
        self.morph(r"@q{\left(x+\frac{b}{2a}\right)^2} = \frac{@r{b^2}}{@d{4a^2}} -\frac{@w{4a}@c{c}}{@d{4a^2}}", kind="tidy")
        self.factor_out("d", r"@q{\left(x+\frac{b}{2a}\right)^2} = \frac{@r{b^2}-@w{4a}@c{c}}{@d{4a^2}}")
        self.reached()


class Root(Lesson):
    title = "מוציאים שורש"
    var = "x"

    def construct(self):
        self.goal("לבודד את $x$")
        self.show(r"\left(x+\frac{b}{2a}\right)^2 = \frac{@n{b^2-4ac}}{@d{4a^2}}")
        self.say("לריבוע יש שני שורשים: חיובי ושלילי.")
        self.morph(r"x @s{+\frac{b}{2a}} = @p{\pm}\sqrt{\frac{@n{b^2-4ac}}{@d{4a^2}}}", kind="root", op=r"\sqrt{\phantom{x}}", cond=r"b^2-4ac\ge 0")
        self.say("הסימן של $a$ נבלע בתוך הפלוס מינוס.")
        self.morph(r"x @s{+\frac{b}{2a}} = @p{\pm}\frac{\sqrt{@n{b^2-4ac}}}{@d{2a}}", kind="root of quotient")
        self.move_across("s", r"x = @s{-\frac{@b{b}}{@e{2a}}} @p{\pm}\frac{\sqrt{@n{b^2-4ac}}}{@e{2a}}")
        self.factor_out("e", r"x = \frac{-@b{b}@p{\pm}\sqrt{@n{b^2-4ac}}}{@e{2a}}")
        self.result()


class Cases(Lesson):
    title = "כמה פתרונות יש"
    layout = "full"

    def construct(self):
        self.say("מה שמתחת לשורש קובע כמה פתרונות יש.")
        self.branches(r"$\Delta = b^2-4ac$", [
            (r"\Delta>0", "שני פתרונות שונים", r"x_{1,2}=\frac{-b\pm\sqrt{\Delta}}{2a}"),
            (r"\Delta=0", "פתרון אחד, כי השורש אפס", r"x=-\frac{b}{2a}"),
            (r"\Delta<0", "אין פתרון ממשי, כי ריבוע אינו שלילי", None),
        ])
