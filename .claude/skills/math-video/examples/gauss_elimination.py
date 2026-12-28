"""פתרון מערכת משוואות בשיטת גאוס: מהמשוואות למטריצה ובחזרה."""
from mathvideo import *


class Opening(Lesson):
    layout = "full"

    def construct(self):
        self.opening("דירוג מטריצה", "איך פותרים שלוש משוואות בלי ללכת לאיבוד?")


class ToMatrix(Lesson):
    title = "מהמשוואות למטריצה"
    layout = "wide"

    def construct(self):
        self.say("הנעלמים תמיד באותו סדר, ולכן מספיק לשמור את המקדמים.")
        self.show(r"\left\{\begin{aligned}@a{1}x+@b{2}y@c{-1}z&=@p{4}\\ @d{2}x+@e{1}y+@f{1}z&=@q{5}\\ @g{3}x@h{-1}y+@i{2}z&=@r{3}\end{aligned}\right.")
        self.morph(r"\left[\begin{array}{ccc|c}@a{1}&@b{2}&@c{-1}&@p{4}\\ @d{2}&@e{1}&@f{1}&@q{5}\\ @g{3}&@h{-1}&@i{2}&@r{3}\end{array}\right]",
                   kind="to matrix", check=False, because="רק שינוי כתיב: אותם מקדמים באותו סדר")


class Rows(Lesson):
    title = "פעולות שורה"
    layout = "matrix"

    def construct(self):
        self.matrix([[1, 2, -1, 4], [2, 1, 1, 5], [3, -1, 2, 3]], bar=1)
        self.say("המטרה: אפסים מתחת לאיבר המוביל בעמודה הראשונה.")
        self.why("הוספת כפולה של משוואה למשוואה אחרת לא משנה את הפתרונות")
        self.circle("1,1")
        self.row_add(2, 1, -2)
        self.say("אותו רעיון בשורה השלישית.")
        self.row_add(3, 1, -3)
        self.eliminate()
        self.say("בכל שורה נשאר נעלם אחד, והפתרון כתוב בעמודה האחרונה.")
        self.box("C4", color=NEW)


class Solution(Lesson):
    title = "בודקים את הפתרון"
    layout = "wide"

    def construct(self):
        self.say("נציב במשוואה הראשונה את הערכים שקיבלנו.")
        self.why("כל שורה במטריצה היא משוואה", r"x=@u{1},\quad y=@v{2},\quad z=@w{1}", head="הפתרון")
        self.show(r"@x{x}+2@y{y}-@z{z}")
        self.substitute(["x", "y", "z"], r"@u{1}@p{+2\cdot @v{2}}@m{-@w{1}}", check=False, because="הצבת הפתרון שחושב בדירוג")
        self.say("קיבלנו בדיוק את אגף ימין של המשוואה הראשונה.")
        self.combine(["u", "p", "m"], "s", r"@s{4}")
        self.approve()
