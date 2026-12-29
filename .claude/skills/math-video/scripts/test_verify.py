"""Self-test of the step checker. Run with the environment's python after changing verify.py."""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathvideo.verify import compare  # noqa: E402

CASES = [
("ok",r"@a{2x}@c{+3}=7",r"2x=7@c{-3}"),("failed",r"2x+3=7",r"2x=7+3"),("ok",r"2x=4",r"x=\frac{4}{2}"),
("ok",r"\frac{x^2-1}{x-1}",r"\frac{(x-1)(x+1)}{x-1}"),("ok",r"\frac{(x-1)(x+1)}{x-1}","x+1"),("failed",r"(x+1)^2","x^2+1"),
("ok",r"ax^2+bx+c=0",r"x^2+\frac{b}{a}x+\frac{c}{a}=0"),("ok",r"\left(x+\frac{b}{2a}\right)^2=\frac{b^2-4ac}{4a^2}",r"x=\frac{-b\pm\sqrt{b^2-4ac}}{2a}"),
("failed",r"ax^2+bx+c=0",r"x=\frac{b\pm\sqrt{b^2-4ac}}{2a}"),("failed",r"x^2=3x",r"x=3"),("ok",r"x(x+2)",r"x^2+2x"),
("ok",r"\lim_{h\to 0}\frac{(x+h)^2-x^2}{h}",r"\lim_{h\to 0}(2x+h)"),("ok",r"\lim_{h\to 0}(2x+h)","2x"),
("failed",r"\sqrt{x+2}=x",r"x+2=x^2"),("ok",r"-2x<4",r"x>-2"),("failed",r"-2x<4",r"x<-2"),("ok",r"f(x)=x^2+1",r"f(x)=1+x^2"),
("ok",r"\int_0^1 x^2\,dx",r"\frac{1}{3}"),("ok",r"\sin^2 x+\cos^2 x","1"),("ok",r"e^{2x}=5",r"2x=\ln 5"),("ok",r"\frac{u}{v}+1",r"\frac{u+v}{v}"),
("failed",r"y=x^2+1",r"y=x^2+2"),("ok",r"\sin x=\frac{1}{2}",r"2\sin x=1"),("ok",r"\frac{f(x+h)g(x)-f(x)g(x)}{h}",r"\frac{f(x+h)-f(x)}{h}\,g(x)"),
("ok",r"a^2+b^2=c^2",r"a^2=c^2-b^2"),("ok",r"\log_2 8","3"),
("ok",r"\frac{h(2x+h)}{h}","2x+h"),("ok",r"x^2=9",r"x=\pm 3"),("failed",r"\frac{a}{b}+\frac{c}{d}",r"\frac{a+c}{b+d}")]
bad = 0
for want, a, b in CASES:
    got = compare(a, b)
    if got[0] != want:
        bad += 1
        print("expected", want, "got", got, ":", a, "->", b)
if compare(r"\sqrt{x+2}=x", r"x+2=x^2", one_way=True)[0] != "ok":
    bad += 1
    print("one-way step was rejected")
for want, a, b, pos in [("ok", r"v^2=\frac{2GM}{R}", r"v=\sqrt{\frac{2GM}{R}}", "v"), ("failed", r"v^2=\frac{2GM}{R}", r"v=\sqrt{\frac{2GM}{R}}", ""),
                        ("ok", r"\sqrt{a^2}", "a", "a"), ("failed", r"\sqrt{a^2}", "a", "")]:
    if compare(a, b, positive=pos)[0] != want:
        bad += 1
        print("positive letters:", a, "->", b, "with", pos or "none", "gave", compare(a, b, positive=pos))
n = len(CASES) + 5
print(f"{n - bad}/{n} passed")
sys.exit(bool(bad))
