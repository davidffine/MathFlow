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
        self.say("עגלה מחוברת לקפיץ ונעה בלי חיכוך. בנקודה $x=0$ הקפיץ רפוי.")
        D = self.energy("x**2", x=(-1.7, 1.45), y=(0, 1.95), strip="cart", xt=[(0, "0")])
        D.body(0, show="U")
        self.show(r"@U{U(x)} = \frac{1}{2}kx^2")
        self.say("כשמותחים או מכווצים את הקפיץ, נאגרת בו אנרגיה פוטנציאלית.")
        D.slide(1.2, -1.2, seconds=2.4)
        self.say("גובה הפס הכתום בכל מקום הוא גובה הגרף.")
        D.draw()
        D.slide(0.9)

        self.section("האנרגיה הכוללת")
        self.say("האנרגיה הכוללת היא סכום הקינטית והפוטנציאלית.")
        self.show(r"@E{E} = \frac{1}{2}m@v{v}^2 + \frac{1}{2}k@x{x}^2")
        self.say("נמשוך את העגלה למרחק $A$ ונשחרר ממנוחה.")
        D.tick(x=[(-1, "-A"), (1, "A")])
        D.slide(1, seconds=1.6)
        self.say("ברגע השחרור המהירות אפס, והמרחק הוא $A$. נציב.")
        self.why("ברגע השחרור", r"v=@w{0},\qquad x=@a{A}", head="הנתונים")
        self.substitute(["v", "x"], r"@E{E} = @z{\frac{1}{2}m\cdot @w{0}^2} + \frac{1}{2}k@a{A}^2", check=False, because="הצבת תנאי ההתחלה v=0, x=A")
        self.say("האיבר הראשון כפול אפס, ולכן הוא נעלם.")
        self.cancel("z", r"@E{E} = \frac{1}{2}k@a{A}^2")
        self.say("אין חיכוך, ולכן האנרגיה הכוללת קבועה: קו אופקי.")
        D.level(1)
        D.body(1, show="UKv", E=1)
        self.say("עכשיו משחררים. הכתום הופך לטורקיז ובחזרה, והגובה הכולל לא משתנה.")
        D.run(1, turns=2, seconds=8)

        self.section("מהגרף אל המהירות")
        self.say("בכל נקודה שני הפסים יחד מגיעים אל הקו.")
        D.body(0.6, show="UK")
        self.show(r"@K{E_k} @U{+U(x)} = @E{E}")
        self.say("האנרגיה הקינטית היא מה שנשאר אחרי הפוטנציאלית.")
        self.move_across("U", r"@K{E_k} = @E{E} @U{-U(x)}")
        self.say("נכתוב אותה באמצעות המהירות.")
        self.why("ההגדרה של אנרגיה קינטית", r"E_k=@k{\frac{1}{2}mv^2}", head="תזכורת")
        self.substitute("K", r"@k{\frac{1}{@t{2}}@m{m}v^2} = @E{E}@U{-U(x)}", check=False, because="E_k הוגדר כ-mv^2/2")
        self.say("נכפול את שני האגפים ב־$2$. המכנה מתבטל משמאל, והכפל מופיע מימין.")
        self.morph(r"@m{m}v^2 = @t{2}\left[@E{E}@U{-U(x)}\right]", kind="times 2")
        self.say("נחלק את שני האגפים במסה, והיא יורדת למכנה.")
        self.why("המסה חיובית, ולכן מותר לחלק בה", r"m>0")
        self.morph(r"v^2 = \frac{@t{2}\left[@E{E}@U{-U(x)}\right]}{@m{m}}", kind="divide by m")
        self.say("נוציא שורש. מתקבל גודל המהירות, בלי הכיוון.")
        self.why("שורש של ריבוע הוא הערך המוחלט", r"\sqrt{v^2}=|v|")
        self.morph(r"|v| = \sqrt{\frac{@t{2}\left[@E{E}@U{-U(x)}\right]}{@m{m}}}", kind="root")
        self.say("ככל שההפרש בין הקו לגרף גדול יותר, המהירות גדולה יותר.")
        self.result()

        self.section("קוראים את הגרף")
        self.say("בוחרים נקודה, ומודדים את הפער בין הקו לגרף. זו האנרגיה הקינטית.")
        D.body(-0.75, show="K")
        self.show(r"@K{E_k} = @E{E}@U{-U(x)}")
        D.slide(-0.4, 0.55, seconds=1.8)
        self.say("במרכז הפער הגדול ביותר, ולכן שם המהירות מרבית.")
        D.slide(0)
        self.pause(1)
        self.say("בקצוות הגרף פוגש את הקו. העגלה נעצרת לרגע ומשנה כיוון.")
        D.slide(1)
        t = D.turning([None, ""])
        D.slide(-1)
        t2 = D.turning(["", None])
        self.say("מעבר לקצוות הגרף מעל הקו, והפער יוצא שלילי.")
        D.fill()
        self.why("ריבוע המהירות אינו שלילי, ולכן העגלה לא מגיעה לשם", r"\frac{1}{2}mv^2\ge 0", head="תחום אסור")
        self.pause(1.5)
        self.say("כל התנועה כלואה בין שתי נקודות המפנה.")
        D.body(1, show="Kv")
        D.run(1, turns=2, seconds=7)


class Recap(Lesson):
    title = "סיכום"
    layout = "full"

    def construct(self):
        self.bullets([
            "מציירים את האנרגיה הפוטנציאלית, ומעליה קו אופקי של האנרגיה הכוללת.",
            "הפער ביניהם הוא האנרגיה הקינטית. במקום שהוא גדול, הגוף מהיר.",
            "במקום שהם נפגשים הגוף נעצר לרגע. אלה נקודות המפנה.",
            "במקום שהגרף מעל הקו, הגוף לא יכול להימצא.",
        ], head="איך קוראים דיאגרמת אנרגיה")
