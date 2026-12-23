import type { JSONContent } from "@tiptap/react";
import {
  latex,
  sequence,
  uid,
  type MathNode,
  type Sequence,
  type TokenRole,
} from "../math/model";
import { roleOf } from "../navigation/SmartNextEngine";
import type {
  PageDensity,
  PaperStyle,
} from "../persistence/PersistenceService";

export const COURSE_PRESETS = [
  "חדו״א",
  "אלגברה לינארית",
  "פיזיקה",
  "הסתברות",
  "מתמטיקה בדידה",
  "תרגול כללי",
] as const;

export const PAPER_OPTIONS: {
  id: PaperStyle;
  label: string;
  hint: string;
}[] = [
  { id: "blank", label: "חלק", hint: "דף נקי להגשה" },
  { id: "grid", label: "משבצות", hint: "יישור טורים ושרטוט" },
  { id: "lined", label: "שורות", hint: "הוכחות והסברים" },
  { id: "dots", label: "נקודות", hint: "פריסה חופשית" },
];

export const DENSITY_OPTIONS: {
  id: PageDensity;
  label: string;
  hint: string;
}[] = [
  { id: "comfortable", label: "נוח", hint: "מרווח נשימה רגיל" },
  { id: "compact", label: "דחוס", hint: "יותר פתרון בעמוד" },
  { id: "wide", label: "רחב", hint: "שוליים צרים לנוסחאות ארוכות" },
];

export type MarkerColor = "none" | "yellow" | "blue" | "green" | "rose";

export const MARKER_OPTIONS: {
  id: MarkerColor;
  label: string;
  swatch: string;
}[] = [
  { id: "yellow", label: "צהוב", swatch: "#fef08a" },
  { id: "blue", label: "כחול", swatch: "#dbeafe" },
  { id: "green", label: "ירוק", swatch: "#dcfce7" },
  { id: "rose", label: "ורוד", swatch: "#ffe4e6" },
];

export type DisplayAlign = "left" | "center" | "right";

function tok(value: string, role?: TokenRole): MathNode {
  return { id: uid(), kind: "token", latex: value, role: role || roleOf(value) };
}

function frac(num: MathNode[], den: MathNode[]): MathNode {
  return {
    id: uid(),
    kind: "fraction",
    numerator: sequence(num),
    denominator: sequence(den),
  };
}

function sqrt(items: MathNode[]): MathNode {
  return { id: uid(), kind: "root", body: sequence(items) };
}

function grp(
  items: MathNode[],
  delimiter: "paren" | "abs" | "square" = "paren",
): MathNode {
  return { id: uid(), kind: "group", body: sequence(items), delimiter };
}

function script(base: MathNode, sup: MathNode[] = [], sub: MathNode[] = []): MathNode {
  return {
    id: uid(),
    kind: "script",
    base,
    sup: sequence(sup),
    sub: sequence(sub),
  };
}

export function makeMathNodeFromItems(
  items: MathNode[],
  display = true,
  align: DisplayAlign = "center",
): JSONContent {
  const tree = sequence(items);
  return {
    type: "mathExpression",
    attrs: {
      id: uid(),
      latex: latex(tree),
      tree,
      display,
      align,
    },
  };
}

export function makeMathNodeFromLatex(
  raw: string,
  display = true,
  align: DisplayAlign = "center",
): JSONContent {
  const tree = sequence([tok(raw, "operand")]);
  return {
    type: "mathExpression",
    attrs: {
      id: uid(),
      latex: raw,
      tree,
      display,
      align,
    },
  };
}

function paragraph(
  content?: JSONContent[],
  textAlign: "right" | "center" | "left" | "start" = "start",
): JSONContent {
  return {
    type: "paragraph",
    attrs: { textAlign },
    ...(content && content.length ? { content } : {}),
  };
}

function headingLine(
  label: string,
  marker?: Exclude<MarkerColor, "none">,
): JSONContent {
  return paragraph([
    {
      type: "text",
      text: label,
      marks: marker
        ? [{ type: "bold" }, { type: "highlight", attrs: { color: marker } }]
        : [{ type: "bold" }],
    },
  ]);
}

export interface ExerciseTemplate {
  id: string;
  title: string;
  course: string;
  paperStyle: PaperStyle;
  description: string;
  build: () => JSONContent;
}

export const EXERCISE_TEMPLATES: ExerciseTemplate[] = [
  {
    id: "qa",
    title: "שאלה ופתרון",
    course: "תרגול כללי",
    paperStyle: "lined",
    description: "מבנה נקי של נתון, שלבי פתרון ותשובה סופית.",
    build: () => ({
      type: "doc",
      content: [
        headingLine("שאלה:", "blue"),
        paragraph([{ type: "text", text: "נסחו כאן את השאלה או הדביקו צילום." }]),
        headingLine("נתונים:", "yellow"),
        paragraph(),
        headingLine("פתרון:", "green"),
        paragraph(),
        paragraph([
          {
            type: "text",
            text: "תשובה סופית: ",
            marks: [{ type: "bold" }],
          },
        ]),
      ],
    }),
  },
  {
    id: "calculus",
    title: "חקירת פונקציה",
    course: "חדו״א",
    paperStyle: "grid",
    description: "תחום הגדרה, חיתוך, נגזרת, קיצון ואסימפטוטות.",
    build: () => ({
      type: "doc",
      content: [
        headingLine("הפונקציה:", "blue"),
        paragraph([
          makeMathNodeFromItems(
            [tok("f"), grp([tok("x")]), tok("=", "relation")],
            true,
            "center",
          ),
        ]),
        headingLine("1. תחום הגדרה:"),
        paragraph(),
        headingLine("2. נקודות חיתוך עם הצירים:"),
        paragraph([{ type: "text", text: "ציר y (x = 0): " }]),
        paragraph([{ type: "text", text: "ציר x (f(x) = 0): " }]),
        headingLine("3. נגזרת ראשונה ונקודות קיצון:", "yellow"),
        paragraph([
          makeMathNodeFromItems(
            [script(tok("f"), [tok("'")]), grp([tok("x")]), tok("=", "relation"), tok("0")],
            true,
            "left",
          ),
        ]),
        headingLine("4. אסימפטוטות ותחומי עלייה/ירידה:"),
        paragraph(),
      ],
    }),
  },
  {
    id: "proof",
    title: "הוכחה מתמטית",
    course: "מתמטיקה בדידה",
    paperStyle: "lined",
    description: "טענה, הנחת מוצא, מהלך הוכחה וסיום מ.ש.ל.",
    build: () => ({
      type: "doc",
      content: [
        headingLine("טענה:", "blue"),
        paragraph(),
        headingLine("הנחה / בסיס:", "yellow"),
        paragraph(),
        headingLine("הוכחה:", "green"),
        paragraph(),
        paragraph(
          [{ type: "text", text: "מ.ש.ל. ∎", marks: [{ type: "bold" }] }],
          "left",
        ),
      ],
    }),
  },
  {
    id: "physics",
    title: "פתרון בפיזיקה",
    course: "פיזיקה",
    paperStyle: "grid",
    description: "נתונים ביחידות SI, משוואות, הצבה ובדיקת יחידות.",
    build: () => ({
      type: "doc",
      content: [
        headingLine("נתונים (ביחידות SI):", "yellow"),
        paragraph(),
        headingLine("נעלם מבוקש:", "blue"),
        paragraph(),
        headingLine("נוסחאות והצבה:", "green"),
        paragraph([
          makeMathNodeFromItems(
            [tok("F"), tok("=", "relation"), tok("m"), tok("\\cdot", "operator"), tok("a")],
            true,
            "center",
          ),
        ]),
        paragraph(),
        headingLine("תשובה עם יחידות:"),
        paragraph(),
      ],
    }),
  },
  {
    id: "linalg",
    title: "אלגברה לינארית ומטריצות",
    course: "אלגברה לינארית",
    paperStyle: "dots",
    description: "מערכת משוואות, מטריצה מוגברת וערכים עצמיים.",
    build: () => ({
      type: "doc",
      content: [
        headingLine("מטריצה / מערכת:", "blue"),
        paragraph([
          makeMathNodeFromLatex(
            "A = \\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}",
            true,
            "center",
          ),
        ]),
        headingLine("פולינום אופייני / דירוג:", "yellow"),
        paragraph([
          makeMathNodeFromItems(
            [
              tok("\\det"),
              grp([tok("A"), tok("-", "operator"), tok("\\lambda"), tok("I")]),
              tok("=", "relation"),
              tok("0"),
            ],
            true,
            "center",
          ),
        ]),
        headingLine("פתרון:"),
        paragraph(),
      ],
    }),
  },
];

export interface QuickSnippet {
  id: string;
  label: string;
  preview: string;
  latex: string;
  display: boolean;
  category: string;
  buildItems?: () => MathNode[];
}

export const QUICK_SNIPPETS: QuickSnippet[] = [
  {
    id: "quadratic",
    label: "נוסחת השורשים",
    preview: "x₁,₂",
    latex: "x_{1,2} = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}",
    display: true,
    category: "אלגברה",
    buildItems: () => [
      script(tok("x"), [], [tok("1"), tok(","), tok("2")]),
      tok("=", "relation"),
      frac(
        [
          tok("-", "operator"),
          tok("b"),
          tok("\\pm", "operator"),
          sqrt([
            script(tok("b"), [tok("2")]),
            tok("-", "operator"),
            tok("4"),
            tok("a"),
            tok("c"),
          ]),
        ],
        [tok("2"), tok("a")],
      ),
    ],
  },
  {
    id: "derivative",
    label: "נגזרת",
    preview: "d/dx",
    latex: "\\frac{d}{dx}\\left(f(x)\\right)",
    display: false,
    category: "חדו״א",
    buildItems: () => [
      frac([tok("d")], [tok("d"), tok("x")]),
      grp([tok("f"), grp([tok("x")])]),
    ],
  },
  {
    id: "lim",
    label: "גבול",
    preview: "lim",
    latex: "\\lim_{x\\to\\infty} f(x)",
    display: false,
    category: "חדו״א",
  },
  {
    id: "integral",
    label: "אינטגרל מסוים",
    preview: "∫ₐᵇ",
    latex: "\\int_{a}^{b} f(x)\\,dx",
    display: true,
    category: "חדו״א",
  },
  {
    id: "sum",
    label: "סכום",
    preview: "∑",
    latex: "\\sum_{k=1}^{n} a_k",
    display: true,
    category: "סדרות",
  },
  {
    id: "matrix2",
    label: "מטריצה 2×2",
    preview: "[2×2]",
    latex: "\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}",
    display: true,
    category: "לינארית",
  },
  {
    id: "matrix3",
    label: "מטריצה 3×3",
    preview: "[3×3]",
    latex: "\\begin{pmatrix} 1 & 0 & 0 \\\\ 0 & 1 & 0 \\\\ 0 & 0 & 1 \\end{pmatrix}",
    display: true,
    category: "לינארית",
  },
  {
    id: "piecewise",
    label: "פונקציה מפוצלת",
    preview: "{ …",
    latex: "f(x) = \\begin{cases} x^2 & x \\ge 0 \\\\ -x & x < 0 \\end{cases}",
    display: true,
    category: "חדו״א",
  },
  {
    id: "system",
    label: "מערכת משוואות",
    preview: "{ ==",
    latex: "\\begin{cases} x + y = 5 \\\\ x - y = 1 \\end{cases}",
    display: true,
    category: "אלגברה",
  },
  {
    id: "binom",
    label: "בינום",
    preview: "(n k)",
    latex: "\\binom{n}{k} = \\frac{n!}{k!(n-k)!}",
    display: false,
    category: "קומבינטוריקה",
  },
];

export function cloneMathNodeFresh(item: MathNode): MathNode {
  const id = uid();
  switch (item.kind) {
    case "token":
      return { id, kind: "token", latex: item.latex, role: item.role };
    case "fraction":
      return {
        id,
        kind: "fraction",
        numerator: cloneSequenceFresh(item.numerator),
        denominator: cloneSequenceFresh(item.denominator),
      };
    case "root":
      return {
        id,
        kind: "root",
        body: cloneSequenceFresh(item.body),
      };
    case "group":
      return {
        id,
        kind: "group",
        delimiter: item.delimiter,
        body: cloneSequenceFresh(item.body),
      };
    case "box":
      return {
        id,
        kind: "box",
        body: cloneSequenceFresh(item.body),
      };
    case "script":
      return {
        id,
        kind: "script",
        base: cloneMathNodeFresh(item.base),
        sup: cloneSequenceFresh(item.sup),
        sub: cloneSequenceFresh(item.sub),
      };
  }
}

export function cloneSequenceFresh(source: Sequence): Sequence {
  return {
    id: uid(),
    items: source.items.map(cloneMathNodeFresh),
  };
}

export function duplicateLineContent(node: JSONContent): JSONContent {
  const cloneNode = (n: JSONContent): JSONContent => {
    if (n.type === "mathExpression" && n.attrs) {
      const freshTree = n.attrs.tree
        ? cloneSequenceFresh(n.attrs.tree as Sequence)
        : null;
      return {
        ...n,
        attrs: {
          ...n.attrs,
          id: uid(),
          tree: freshTree,
          latex: freshTree ? latex(freshTree) : n.attrs.latex,
        },
      };
    }
    return {
      ...n,
      ...(n.attrs ? { attrs: structuredClone(n.attrs) } : {}),
      ...(n.marks ? { marks: structuredClone(n.marks) } : {}),
      ...(n.content ? { content: n.content.map(cloneNode) } : {}),
    };
  };
  return cloneNode(node);
}

const SNIPPETS_KEY = "mathflow.custom-snippets.v1";

export function readCustomSnippets(): QuickSnippet[] {
  try {
    const raw = JSON.parse(localStorage.getItem(SNIPPETS_KEY) || "[]");
    if (!Array.isArray(raw)) return [];
    return raw.filter(
      (s): s is QuickSnippet =>
        !!s &&
        typeof s.id === "string" &&
        typeof s.label === "string" &&
        typeof s.latex === "string",
    );
  } catch {
    return [];
  }
}

export function saveCustomSnippets(items: QuickSnippet[]) {
  try {
    localStorage.setItem(SNIPPETS_KEY, JSON.stringify(items.slice(0, 30)));
  } catch {
    // Ignore storage quota issues.
  }
}
