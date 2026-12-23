export interface CursorInsertResult {
  value: string;
  cursor: number;
}

export interface StepMathSnippet {
  id: string;
  label: string;
  insert: string;
  /** Offset from the start of the inserted snippet where the caret should land. */
  cursorOffset?: number;
  title: string;
}

export const STEP_MATH_SNIPPETS: StepMathSnippet[] = [
  { id: "frac", label: "a/b", insert: "\\frac{}{}", cursorOffset: 6, title: "שבר" },
  { id: "sqrt", label: "√", insert: "sqrt()", cursorOffset: 5, title: "שורש" },
  { id: "sq", label: "x²", insert: "^2", title: "ריבוע" },
  { id: "pow", label: "xⁿ", insert: "^{}", cursorOffset: 2, title: "חזקה" },
  { id: "pm", label: "±", insert: " \\pm ", title: "פלוס-מינוס" },
  { id: "cdot", label: "·", insert: " \\cdot ", title: "כפל" },
  { id: "le", label: "≤", insert: " \\le ", title: "קטן או שווה" },
  { id: "ge", label: "≥", insert: " \\ge ", title: "גדול או שווה" },
  { id: "ne", label: "≠", insert: " \\ne ", title: "שונה" },
  { id: "pi", label: "π", insert: "\\pi", title: "פאי" },
  { id: "arrow", label: "⇒", insert: " \\Rightarrow ", title: "גורר" },
  { id: "x1", label: "x₁", insert: "x_1", title: "x1" },
  { id: "x2", label: "x₂", insert: "x_2", title: "x2" },
];

export const LAB_MATH_SNIPPETS: StepMathSnippet[] = [
  { id: "sq", label: "x²", insert: "^2", title: "ריבוע" },
  { id: "sqrt", label: "√", insert: "sqrt()", cursorOffset: 5, title: "שורש" },
  { id: "abs", label: "|x|", insert: "abs()", cursorOffset: 4, title: "ערך מוחלט" },
  { id: "sin", label: "sin", insert: "sin()", cursorOffset: 4, title: "סינוס" },
  { id: "cos", label: "cos", insert: "cos()", cursorOffset: 4, title: "קוסינוס" },
  { id: "ln", label: "ln", insert: "ln()", cursorOffset: 3, title: "לוגריתם טבעי" },
  { id: "pi", label: "π", insert: "pi", title: "פאי" },
];

/**
 * Inserts a math snippet at the current input selection without losing flow.
 * If text is selected and the snippet has an empty pair like `()` or `{}`,
 * the selected text is wrapped cleanly inside it.
 */
export function insertAtCursor(
  value: string,
  selectionStart: number,
  selectionEnd: number,
  snippet: string,
  cursorOffset?: number,
): CursorInsertResult {
  const start = Math.max(0, Math.min(value.length, selectionStart));
  const end = Math.max(start, Math.min(value.length, selectionEnd));
  const selected = value.slice(start, end);
  const before = value.slice(0, start);
  const after = value.slice(end);

  if (selected && cursorOffset !== undefined && cursorOffset < snippet.length) {
    const left = snippet.slice(0, cursorOffset);
    const right = snippet.slice(cursorOffset);
    const nextValue = `${before}${left}${selected}${right}${after}`;
    return {
      value: nextValue,
      cursor: start + left.length + selected.length,
    };
  }

  const nextValue = `${before}${snippet}${after}`;
  const cursor =
    cursorOffset !== undefined ? start + cursorOffset : start + snippet.length;
  return { value: nextValue, cursor };
}

function replaceFuncCallWithLatex(
  input: string,
  funcName: string,
  openTex: string,
  closeTex: string,
): string {
  const token = `${funcName}(`;
  let out = "";
  let i = 0;
  while (i < input.length) {
    const idx = input.indexOf(token, i);
    if (idx === -1) {
      out += input.slice(i);
      break;
    }
    // Avoid matching `\sqrt(` or `asqrt(`.
    const prev = idx > 0 ? input[idx - 1] : "";
    if (prev === "\\" || /[a-zA-Z]/.test(prev)) {
      out += input.slice(i, idx + token.length);
      i = idx + token.length;
      continue;
    }
    // Find matching closing paren.
    let depth = 1;
    let j = idx + token.length;
    while (j < input.length && depth > 0) {
      if (input[j] === "(") depth++;
      else if (input[j] === ")") depth--;
      j++;
    }
    if (depth !== 0) {
      // Unclosed while typing: still preview cleanly.
      out += input.slice(i, idx) + openTex + input.slice(idx + token.length) + closeTex;
      return out;
    }
    const inner = input.slice(idx + token.length, j - 1);
    const formattedInner = replaceFuncCallWithLatex(
      inner,
      funcName,
      openTex,
      closeTex,
    );
    out += input.slice(i, idx) + openTex + formattedInner + closeTex;
    i = j;
  }
  return out;
}

/**
 * Converts fast, human-friendly math shorthand into polished KaTeX for preview
 * while preserving the user's raw editable input (so numeric evaluation still works).
 * Leaves `\text{...}` segments untouched.
 */
export function formatHumanMathForPreview(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return "";

  const parts = trimmed.split(/(\\text\{[^{}]*\})/g);
  return parts
    .map((part) => {
      if (part.startsWith("\\text{")) return part;
      let s = part;
      // Convert balanced sqrt(...) -> \sqrt{...}
      s = replaceFuncCallWithLatex(s, "sqrt", "\\sqrt{", "}");
      // Fast comparison & arrow shorthands
      s = s
        .replace(/\s*<=>\s*/g, " \\Leftrightarrow ")
        .replace(/\s*=>\s*/g, " \\Rightarrow ")
        .replace(/\s*->\s*/g, " \\to ")
        .replace(/\s*!=\s*/g, " \\ne ")
        .replace(/\s*<=\s*/g, " \\le ")
        .replace(/\s*>=\s*/g, " \\ge ")
        .replace(/\s*\+-\s*/g, " \\pm ");
      // Fast constants & Greek names when not already escaped
      s = s
        .replace(/(?<![\\a-zA-Z])infinity(?![a-zA-Z])/g, "\\infty")
        .replace(/(?<![\\a-zA-Z])inf(?![a-zA-Z])/g, "\\infty")
        .replace(/(?<![\\a-zA-Z])pi(?![a-zA-Z])/g, "\\pi")
        .replace(/(?<![\\a-zA-Z])alpha(?![a-zA-Z])/g, "\\alpha")
        .replace(/(?<![\\a-zA-Z])beta(?![a-zA-Z])/g, "\\beta")
        .replace(/(?<![\\a-zA-Z])theta(?![a-zA-Z])/g, "\\theta")
        .replace(/(?<![\\a-zA-Z])Delta(?![a-zA-Z])/g, "\\Delta");
      // Multiply sign
      s = s.replace(/\s*\*\s*/g, " \\cdot ");
      // Simple inline fractions like 1/2, x/3, (x+1)/2 (skip when followed by another slash or already escaped)
      s = s.replace(
        /(?<![\\a-zA-Z0-9_])(-?[0-9]+|[a-zA-Z](?:_[0-9a-zA-Z]+)?)\s*\/\s*(-?[0-9]+|[a-zA-Z](?:_[0-9a-zA-Z]+)?)(?![a-zA-Z0-9_/])/g,
        "\\frac{$1}{$2}",
      );
      return s;
    })
    .join("");
}

export type SlashCommandId =
  | "math-inline"
  | "math-display"
  | "fraction"
  | "root"
  | "steps"
  | "sketch"
  | "lab"
  | "graph"
  | "exercise"
  | "templates";

export interface SlashCommandItem {
  id: SlashCommandId;
  label: string;
  hint: string;
  keywords: string[];
}

export const SLASH_COMMANDS: SlashCommandItem[] = [
  {
    id: "math-inline",
    label: "נוסחה בשורה",
    hint: "Ctrl+M",
    keywords: ["math", "formula", "inline", "נוסחה", "מתמטיקה"],
  },
  {
    id: "math-display",
    label: "משוואה ממורכזת",
    hint: "$$",
    keywords: ["display", "equation", "משוואה", "שורה"],
  },
  {
    id: "fraction",
    label: "שבר",
    hint: "a/b",
    keywords: ["frac", "fraction", "שבר"],
  },
  {
    id: "root",
    label: "שורש",
    hint: "√",
    keywords: ["sqrt", "root", "שורש"],
  },
  {
    id: "steps",
    label: "לוח שלבים חי",
    hint: "Alt+2",
    keywords: ["steps", "board", "שלבים", "פתרון", "לוח"],
  },
  {
    id: "sketch",
    label: "שרטוט חופשי",
    hint: "Alt+3",
    keywords: ["sketch", "draw", "שרטוט", "צירים", "ציור"],
  },
  {
    id: "lab",
    label: "מעבדה חיה",
    hint: "Alt+L",
    keywords: ["lab", "calc", "מעבדה", "בדיקה", "חישוב"],
  },
  {
    id: "graph",
    label: "גרף פונקציה",
    hint: "f(x)",
    keywords: ["graph", "plot", "גרף", "פונקציה"],
  },
  {
    id: "exercise",
    label: "הוספת תרגיל",
    hint: "OCR",
    keywords: ["exercise", "ocr", "תרגיל", "סריקה"],
  },
  {
    id: "templates",
    label: "תבניות ודף",
    hint: "סטודיו",
    keywords: ["template", "paper", "תבנית", "תבניות", "דף", "משבצות"],
  },
];

export function filterSlashCommands(query: string): SlashCommandItem[] {
  const q = query.trim().toLowerCase();
  if (!q) return SLASH_COMMANDS;
  return SLASH_COMMANDS.filter(
    (cmd) =>
      cmd.label.toLowerCase().includes(q) ||
      cmd.hint.toLowerCase().includes(q) ||
      cmd.keywords.some((k) => k.toLowerCase().includes(q)),
  );
}
