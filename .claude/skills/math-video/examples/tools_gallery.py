"""גלריית הכלים: כל כלי הצגה פעם אחת. שימושי גם כבדיקה אחרי שינוי במנוע."""
from mathvideo import *


class Marks(Lesson):
    title = "סימוני פעולה"
    colors = {"k": ALT}

    def construct(self):
        self.goal("לבודד את $x$")                                   # למה כל המהלך קורה
        self.show(r"@a{3}(@p{x}@q{-2}) = @k{k}")
        self.distribute("a", ["p", "q"], r"3x@n{-6} = @k{k}")       # הסימון נכתב לבד
        self.move_across("n", r"3x = @k{k}@n{+6}")
        self.both_sides("d", r"\frac{3x}{@d{3}} = \frac{@k{k}+6}{@d{3}}")
        self.morph(r"x = \frac{@k{k}+6}{3}", kind="reduce")
        self.result()


class Frames(Lesson):
    title = "מסגרות וסימונים"

    def construct(self):
        self.show(r"@a{3x^2} @b{-5x} @c{+2} = @z{0}")
        self.say("מסגרת מלבנית, רגילה או מקווקוות.")
        self.box("a")
        self.box("b", color=ALT, dashed=True)
        self.clear_notes()
        self.say("עיגול, קו תחתון ומרקר.")
        self.circle("a")
        self.underline("b", double=True)
        self.marker("c")
        self.clear_notes()
        self.say("מספור, מחיקה וסימון נכון.")
        self.badge("a", 1)
        self.badge("b", 2)
        self.cross_out("c")
        self.approve()


class Pointers(Lesson):
    title = "חצים והערות"

    def construct(self):
        self.show(r"@a{3x^2} @b{-5x} @c{+2} = @z{0}")
        self.say("בועת הערה מוצאת לבד מקום פנוי.")
        self.callout("b", "האיבר ממעלה ראשונה")
        self.clear_notes()
        self.say("חץ מחבר בין שני חלקים.")
        self.arrow("a", "z", text="עוברים לאפס")
        self.clear_notes()
        self.say("סוגר מסולסל נותן שם לחלק.")
        self.label("a", "האיבר הריבועי")


class Attention(Lesson):
    title = "מיקוד המבט"

    def construct(self):
        self.show(r"f(x) = @e{e^{@p{-x^2/2}}}")
        self.say("זרקור מחשיך את כל השאר.")
        self.spotlight("e")
        self.say("זום מגדיל חלק קטן, כמו מעריך.")
        self.zoom("p", text="המעריך תמיד שלילי או אפס")
        self.pulse("e")
        self.think("מה הערך הגדול ביותר של הפונקציה?", seconds=4)


class MatrixMarks(Lesson):
    title = "סימונים על מטריצה"
    layout = "matrix"

    def construct(self):
        self.matrix([[1, 2, 0], [3, 1, 4], [0, 5, 6]])
        self.say("אפשר לסמן שורה, עמודה או איבר בודד.")
        self.box("R2")
        self.marker("C3", color=FOCUS)
        self.circle("1,1")


class Trap(Lesson):
    title = "מלכודת"
    layout = "full"

    def construct(self):
        self.trap(r"\sqrt{x^2} = x", r"\sqrt{x^2} = |x|", "שורש אף פעם לא שלילי, גם כשהנעלם שלילי.")


class Cases(Lesson):
    title = "פיצול למקרים"
    layout = "full"

    def construct(self):
        self.branches("כמה פתרונות יש למשוואה הריבועית?", [
            (r"\Delta>0", "שני פתרונות שונים", r"x_1\neq x_2"),
            (r"\Delta=0", "פתרון אחד כפול", r"x=-\frac{b}{2a}"),
            (r"\Delta<0", "אין פתרון ממשי", None),
        ])


class Table(Lesson):
    title = "טבלה"
    layout = "full"

    def construct(self):
        self.say("מתקרבים לאפס ורואים לאן הערכים הולכים.")
        self.table(["$x$", r"$\frac{\sin x}{x}$"], [["$0.5$", "$0.9589$"], ["$0.1$", "$0.9983$"], ["$0.01$", "$0.99998$"]], mark=(3, 2))


class Line1(Lesson):
    title = "ישר המספרים"
    layout = "full"

    def construct(self):
        self.say("ירוק: הביטוי חיובי. עיגול ריק: הנקודה לא שייכת.")
        self.number_line(-4, 5, points=[(-1, "open", "-1"), (3, "open", "3")], signs=["+", "-", "+"], shade=[(None, -1), (3, None)])


class Compare(Lesson):
    title = "השוואה"
    layout = "full"

    def construct(self):
        self.compare(("אי רציפות סליקה", ["הגבול קיים וסופי", r"$\lim_{x\to a}f(x)=L$", "אפשר לתקן בנקודה אחת"]),
                     ("אי רציפות מסוג קפיצה", ["הגבולות מהצדדים שונים", r"$L^+\neq L^-$", "אי אפשר לתקן"]))
