import { compileFunction } from "../graph/expression";
import { latexToPlainExpr } from "./mathLab";
import {
  expandBinomialPoly,
  factorPolySide,
  formatExactFraction,
  gcd,
  lcm,
  solveUnivariateEquation,
} from "./algebraAdvanced";

export interface AlgebraStepResult {
  latex: string;
  reason: string;
}

export interface EquationTerm {
  raw: string;
  /** Display label without redundant leading '+' */
  label: string;
  side: "left" | "right";
  index: number;
}

export type RelationOp = "=" | "<" | ">" | "\\le" | "\\ge";

export interface SplitRelationResult {
  left: string;
  op: RelationOp;
  right: string;
}

export type BothSidesOp = "add" | "sub" | "mul" | "div" | "sq" | "sqrt";

export interface SmartSuggestion {
  id: string;
  label: string;
  result: AlgebraStepResult;
}

const KNOWN_FUNCS = new Set([
  "sin",
  "cos",
  "tan",
  "asin",
  "acos",
  "atan",
  "sqrt",
  "cbrt",
  "abs",
  "ln",
  "log",
  "exp",
  "frac",
  "cdot",
  "times",
  "div",
  "pm",
  "mp",
  "pi",
  "text",
  "left",
  "right",
  "Rightarrow",
  "Leftrightarrow",
  "le",
  "leq",
  "ge",
  "geq",
  "ne",
  "neq",
  "to",
  "varnothing",
  "Delta",
]);

function stripOuterParens(s: string): string {
  const t = s.trim();
  if (!t.startsWith("(") || !t.endsWith(")")) return t;
  let depth = 0;
  for (let i = 0; i < t.length; i++) {
    if (t[i] === "(") depth++;
    else if (t[i] === ")") depth--;
    if (depth === 0 && i < t.length - 1) return t;
  }
  return depth === 0 ? t.slice(1, -1).trim() : t;
}

function normalizeOperators(raw: string): string {
  return raw
    .trim()
    .replace(/\\cdot/g, "*")
    .replace(/\\times/g, "*")
    .replace(/·|×/g, "*")
    .replace(/−|–/g, "-")
    .replace(/²/g, "^2")
    .replace(/³/g, "^3")
    .replace(/\\left|\\right/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function formatNum(n: number): string {
  if (Math.abs(n) < 1e-10) return "0";
  const rounded = Math.round(n);
  if (Math.abs(n - rounded) < 1e-9) return String(rounded);
  return Number(n.toFixed(4)).toString();
}

export function flipRelationOp(op: RelationOp): RelationOp {
  switch (op) {
    case "<":
      return ">";
    case ">":
      return "<";
    case "\\le":
      return "\\ge";
    case "\\ge":
      return "\\le";
    default:
      return "=";
  }
}

function formatRelation(left: string, op: RelationOp, right: string): string {
  return `${left} ${op} ${right}`;
}

/**
 * Splits a top-level equation or inequality (`=`, `<`, `>`, `<=`, `>=`, `\le`, `\ge`, `\leq`, `\geq`).
 */
export function splitRelation(raw: string): SplitRelationResult | null {
  const s = raw.trim();
  if (!s) return null;
  let depthP = 0;
  let depthB = 0;
  let match: { index: number; len: number; op: RelationOp } | null = null;

  const patterns: { token: string; op: RelationOp }[] = [
    { token: "\\leq", op: "\\le" },
    { token: "\\geq", op: "\\ge" },
    { token: "\\le", op: "\\le" },
    { token: "\\ge", op: "\\ge" },
    { token: "≤", op: "\\le" },
    { token: "≥", op: "\\ge" },
    { token: "<=", op: "\\le" },
    { token: ">=", op: "\\ge" },
    { token: "<", op: "<" },
    { token: ">", op: ">" },
    { token: "=", op: "=" },
  ];

  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (ch === "(") {
      depthP++;
      continue;
    }
    if (ch === ")") {
      depthP = Math.max(0, depthP - 1);
      continue;
    }
    if (ch === "{") {
      depthB++;
      continue;
    }
    if (ch === "}") {
      depthB = Math.max(0, depthB - 1);
      continue;
    }
    if (depthP !== 0 || depthB !== 0) continue;

    for (const pat of patterns) {
      if (!s.startsWith(pat.token, i)) continue;
      // Avoid matching \left, \leq when checking \le, =>, !=, <=>
      if (pat.token === "\\le" && /[a-zA-Z]/.test(s[i + pat.token.length] || "")) {
        continue;
      }
      if (pat.token === "\\ge" && /[a-zA-Z]/.test(s[i + pat.token.length] || "")) {
        continue;
      }
      if (pat.token === "=" && (s[i - 1] === "!" || s[i + 1] === ">")) {
        continue;
      }
      if (pat.token === "<" && s[i + 1] === "=") continue;
      if (pat.token === ">" && (s[i + 1] === "=" || s[i - 1] === "=")) continue;
      if (match !== null) return null; // more than one top-level relation
      match = { index: i, len: pat.token.length, op: pat.op };
      i += pat.token.length - 1;
      break;
    }
  }

  if (!match) return null;
  const left = s.slice(0, match.index).trim();
  const right = s.slice(match.index + match.len).trim();
  if (!left || !right) return null;
  return { left, op: match.op, right };
}

export function splitTopLevelEquation(raw: string): [string, string] | null {
  const rel = splitRelation(raw);
  if (!rel || rel.op !== "=") return null;
  return [rel.left, rel.right];
}

/**
 * Splits one side of an expression into signed top-level additive terms.
 * Example: "2x^2 - 8x + 6" -> ["2x^2", "-8x", "+6"].
 */
export function splitTopLevelTerms(side: string): string[] {
  const s = side.trim();
  if (!s) return [];
  const terms: string[] = [];
  let depthP = 0;
  let depthB = 0;
  let start = 0;

  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (ch === "(") depthP++;
    else if (ch === ")") depthP = Math.max(0, depthP - 1);
    else if (ch === "{") depthB++;
    else if (ch === "}") depthB = Math.max(0, depthB - 1);
    else if ((ch === "+" || ch === "-") && depthP === 0 && depthB === 0 && i > start) {
      const prevNonSpace = s.slice(0, i).trimEnd().slice(-1);
      if (prevNonSpace && !["*", "/", "^", "+"].includes(prevNonSpace)) {
        const piece = s.slice(start, i).trim();
        if (piece) terms.push(piece);
        start = i;
      }
    }
  }
  const tail = s.slice(start).trim();
  if (tail) terms.push(tail);
  return terms.map((t) => t.replace(/^\+\s+/, "+").replace(/^-\s+/, "-"));
}

function flipTermSign(term: string): string {
  const t = term.trim();
  if (t.startsWith("+")) return `- ${t.slice(1).trim()}`;
  if (t.startsWith("-")) return `+ ${t.slice(1).trim()}`;
  return `- ${t}`;
}

function joinSignedTerms(terms: string[]): string {
  if (terms.length === 0) return "0";
  let out = "";
  for (let i = 0; i < terms.length; i++) {
    const t = terms[i].trim();
    if (i === 0) {
      if (t.startsWith("+")) out += t.slice(1).trim();
      else if (t.startsWith("-")) out += `-${t.slice(1).trim()}`;
      else out += t;
    } else {
      if (t.startsWith("+")) out += ` + ${t.slice(1).trim()}`;
      else if (t.startsWith("-")) out += ` - ${t.slice(1).trim()}`;
      else out += ` + ${t}`;
    }
  }
  return out || "0";
}

export function listEquationTerms(raw: string): EquationTerm[] {
  const rel = splitRelation(raw);
  if (!rel) return [];
  const left = splitTopLevelTerms(rel.left);
  const right = splitTopLevelTerms(rel.right);
  const out: EquationTerm[] = [];
  left.forEach((term, index) => {
    const clean = term.replace(/^\+\s*/, "");
    if (clean !== "0") out.push({ raw: term, label: clean, side: "left", index });
  });
  right.forEach((term, index) => {
    const clean = term.replace(/^\+\s*/, "");
    if (clean !== "0") out.push({ raw: term, label: clean, side: "right", index });
  });
  return out;
}

export function swapSides(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;
  const nextOp = flipRelationOp(rel.op);
  return {
    latex: formatRelation(rel.right, nextOp, rel.left),
    reason: rel.op === "=" ? "החלפת אגפים" : "החלפת אגפים והיפוך סימן",
  };
}

export function moveTermAcrossSides(
  raw: string,
  side: "left" | "right",
  termIndex: number,
): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;
  const leftTerms = splitTopLevelTerms(rel.left);
  const rightTerms = splitTopLevelTerms(rel.right);

  if (side === "left") {
    if (termIndex < 0 || termIndex >= leftTerms.length) return null;
    const moved = leftTerms.splice(termIndex, 1)[0];
    const filteredRight = rightTerms.filter((t) => t.replace(/^\+\s*/, "") !== "0");
    filteredRight.push(flipTermSign(moved));
    return {
      latex: formatRelation(joinSignedTerms(leftTerms), rel.op, joinSignedTerms(filteredRight)),
      reason: "העברת אגפים",
    };
  }
  if (termIndex < 0 || termIndex >= rightTerms.length) return null;
  const moved = rightTerms.splice(termIndex, 1)[0];
  const filteredLeft = leftTerms.filter((t) => t.replace(/^\+\s*/, "") !== "0");
  filteredLeft.push(flipTermSign(moved));
  return {
    latex: formatRelation(joinSignedTerms(filteredLeft), rel.op, joinSignedTerms(rightTerms)),
    reason: "העברת אגפים",
  };
}

export function moveAllToLeft(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;
  const rightTerms = splitTopLevelTerms(rel.right).filter(
    (t) => t.replace(/^\+\s*/, "") !== "0",
  );
  if (rightTerms.length === 0) return null;
  const leftTerms = splitTopLevelTerms(rel.left).filter(
    (t) => t.replace(/^\+\s*/, "") !== "0",
  );
  const moved = rightTerms.map(flipTermSign);
  return {
    latex: formatRelation(joinSignedTerms([...leftTerms, ...moved]), rel.op, "0"),
    reason: "העברת אגפים",
  };
}

/**
 * Parses a monomial like "-3x^2", "2x", "+6", "m*a", "-v_0" into numeric coeff + rest.
 */
function parseNumericCoeff(term: string): { coeff: number; body: string } | null {
  const t = normalizeOperators(term).replace(/\s+/g, "");
  if (!t) return null;
  const m = t.match(/^([+-]?(?:\d+(?:\.\d+)?)?)(?:\*)?(.*)$/);
  if (!m) return null;
  let numStr = m[1];
  const body = m[2] || "";
  if (numStr === "" || numStr === "+") numStr = "1";
  else if (numStr === "-") numStr = "-1";
  const coeff = Number(numStr);
  if (!Number.isFinite(coeff)) return null;
  if (body.includes("(") || body.includes(")") || body.includes("/")) return null;
  if (body.includes("+") || body.includes("-")) return null;
  if (/^\d/.test(body)) return null;
  if (body.startsWith("\\frac") || body.startsWith("\\sqrt")) return null;
  return { coeff, body };
}

function formatMonomial(coeff: number, body: string): string {
  if (Math.abs(coeff) < 1e-10) return "0";
  const absC = Math.abs(coeff);
  const sign = coeff < 0 ? "-" : "+";
  if (!body) return `${sign} ${formatNum(absC)}`;
  if (Math.abs(absC - 1) < 1e-9) return `${sign} ${body}`;
  return `${sign} ${formatNum(absC)}${body.startsWith("\\") ? ` ${body}` : body}`;
}

function simplifySideLikeTerms(side: string): string {
  const terms = splitTopLevelTerms(side);
  if (terms.length === 0) return "0";
  const order: string[] = [];
  const buckets = new Map<string, number>();
  const passthrough: string[] = [];

  for (const term of terms) {
    const parsed = parseNumericCoeff(term);
    if (!parsed) {
      passthrough.push(term);
      continue;
    }
    const key = parsed.body;
    if (!buckets.has(key)) {
      buckets.set(key, 0);
      order.push(key);
    }
    buckets.set(key, (buckets.get(key) || 0) + parsed.coeff);
  }

  order.sort((a, b) => {
    if (!a && b) return 1;
    if (a && !b) return -1;
    const powA = Number(a.match(/\^(\d+)/)?.[1] ?? (a ? 1 : 0));
    const powB = Number(b.match(/\^(\d+)/)?.[1] ?? (b ? 1 : 0));
    if (powB !== powA) return powB - powA;
    const cA = buckets.get(a) || 0;
    const cB = buckets.get(b) || 0;
    if (cA > 0 && cB < 0) return -1;
    if (cA < 0 && cB > 0) return 1;
    return 0;
  });

  const combined: string[] = [];
  for (const key of order) {
    const c = buckets.get(key) || 0;
    if (Math.abs(c) < 1e-10) continue;
    combined.push(formatMonomial(c, key));
  }
  const all = [...combined, ...passthrough];
  return joinSignedTerms(all);
}

export function simplifyLikeTerms(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  const canon = (s: string) => normalizeOperators(s).replace(/\s+/g, "");
  if (!rel) {
    const next = simplifySideLikeTerms(raw);
    if (!next || canon(next) === canon(raw)) return null;
    return { latex: next, reason: "כינוס איברים" };
  }
  const nextL = simplifySideLikeTerms(rel.left);
  const nextR = simplifySideLikeTerms(rel.right);
  if (canon(nextL) === canon(rel.left) && canon(nextR) === canon(rel.right)) {
    return null;
  }
  return { latex: formatRelation(nextL, rel.op, nextR), reason: "כינוס איברים" };
}

function distributeOneSide(side: string): string {
  const terms = splitTopLevelTerms(side);
  const out: string[] = [];

  for (const term of terms) {
    // 1. Try FOIL / binomial product / binomial square: (x+2)(x+3), (x-3)^2, 2(x+1)(x-4)
    const binom = expandBinomialPoly(term, splitTopLevelTerms);
    if (binom) {
      out.push(...splitTopLevelTerms(binom));
      continue;
    }

    const t = normalizeOperators(term);
    // 2. Match optional leading factor + "(" + inner + ")" OR "(" + inner + ")" * trailing factor
    const mLeft = t.match(
      /^([+-]?\s*(?:\d+(?:\.\d+)?|[a-zA-Z](?:_[0-9a-zA-Z]+)?)?)\s*\*?\s*\(([^()]+)\)$/,
    );
    const mRight = !mLeft
      ? t.match(/^([+-]?)\s*\(([^()]+)\)\s*\*?\s*(\d+(?:\.\d+)?|[a-zA-Z](?:_[0-9a-zA-Z]+)?)$/)
      : null;

    if (!mLeft && !mRight) {
      out.push(term);
      continue;
    }

    const rawFactor = mLeft
      ? mLeft[1].replace(/\s+/g, "")
      : `${mRight![1]}${mRight![3]}`.replace(/\s+/g, "");
    const innerStr = mLeft ? mLeft[2] : mRight![2];
    const innerTerms = splitTopLevelTerms(innerStr);
    if (innerTerms.length < 2) {
      out.push(term);
      continue;
    }
    let fNum: number | null = null;
    let fSym = "";
    if (!rawFactor || rawFactor === "+") fNum = 1;
    else if (rawFactor === "-") fNum = -1;
    else if (/^[+-]?\d+(?:\.\d+)?$/.test(rawFactor)) fNum = Number(rawFactor);
    else if (rawFactor.startsWith("-")) fSym = rawFactor.slice(1);
    else fSym = rawFactor.replace(/^\+/, "");

    const factorSign = rawFactor.startsWith("-") ? -1 : 1;
    for (const it of innerTerms) {
      const parsed = parseNumericCoeff(it);
      if (fNum !== null && parsed) {
        out.push(formatMonomial(fNum * parsed.coeff, parsed.body));
      } else if (fSym && parsed) {
        const coeff = factorSign * parsed.coeff;
        const body = parsed.body ? `${fSym}${parsed.body}` : fSym;
        out.push(formatMonomial(coeff, body));
      } else {
        out.push(it);
      }
    }
  }
  return joinSignedTerms(out);
}

export function distributeParens(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  const canon = (s: string) => normalizeOperators(s).replace(/\s+/g, "");
  if (!rel) {
    const next = distributeOneSide(raw);
    if (canon(next) === canon(raw)) return null;
    return { latex: next, reason: "פתיחת סוגריים" };
  }
  const nextL = distributeOneSide(rel.left);
  const nextR = distributeOneSide(rel.right);
  if (canon(nextL) === canon(rel.left) && canon(nextR) === canon(rel.right)) {
    return null;
  }
  return { latex: formatRelation(nextL, rel.op, nextR), reason: "פתיחת סוגריים" };
}

export function factorExpression(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) {
    const factored = factorPolySide(raw, splitTopLevelTerms);
    if (!factored || factored === raw.trim()) return null;
    return { latex: factored, reason: "פירוק לגורמים" };
  }
  const fL = factorPolySide(rel.left, splitTopLevelTerms);
  const fR = factorPolySide(rel.right, splitTopLevelTerms);
  if (!fL && !fR) return null;
  return {
    latex: formatRelation(fL ?? rel.left, rel.op, fR ?? rel.right),
    reason: "פירוק לגורמים",
  };
}

export function solveEquation(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel || rel.op !== "=") return null;
  return solveUnivariateEquation(rel.left, rel.right, splitTopLevelTerms);
}

function divideSideCleanly(side: string, divisorNum: number): string | null {
  if (!Number.isFinite(divisorNum) || Math.abs(divisorNum) < 1e-10) return null;
  const terms = splitTopLevelTerms(side);
  if (terms.length === 0) return "0";
  const out: string[] = [];
  for (const term of terms) {
    const parsed = parseNumericCoeff(term);
    if (!parsed) return null;
    const nextC = parsed.coeff / divisorNum;
    if (Math.abs(nextC - Math.round(nextC)) > 1e-8) return null;
    out.push(formatMonomial(nextC, parsed.body));
  }
  return joinSignedTerms(out);
}

function multiplySideCleanly(side: string, factorNum: number): string | null {
  if (!Number.isFinite(factorNum)) return null;
  const terms = splitTopLevelTerms(side);
  if (terms.length === 0) return "0";
  const out: string[] = [];
  for (const term of terms) {
    const parsed = parseNumericCoeff(term);
    if (!parsed) return null;
    out.push(formatMonomial(parsed.coeff * factorNum, parsed.body));
  }
  return joinSignedTerms(out);
}

function wrapIfNeeded(side: string): string {
  const terms = splitTopLevelTerms(side);
  return terms.length > 1 ? `(${side})` : side;
}

function matchFraction(term: string): { sign: number; num: string; den: string } | null {
  const t = term.trim();
  let sign = 1;
  let body = t;
  if (body.startsWith("+")) body = body.slice(1).trim();
  else if (body.startsWith("-")) {
    sign = -1;
    body = body.slice(1).trim();
  }
  const latexFrac = body.match(/^\\frac\{([^{}]+)\}\{([^{}]+)\}$/);
  if (latexFrac) {
    return { sign, num: latexFrac[1].trim(), den: latexFrac[2].trim() };
  }
  const plainFrac = body.match(/^([^()/]+|\([^()]+\))\s*\/\s*([^()/]+|\([^()]+\))$/);
  if (plainFrac) {
    return {
      sign,
      num: stripOuterParens(plainFrac[1]),
      den: stripOuterParens(plainFrac[2]),
    };
  }
  return null;
}

/**
 * Cross-multiplies a proportion: A/B = C/D -> A*D = B*C (also handles A/B = C).
 */
export function crossMultiply(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel || rel.op !== "=") return null;
  const fL = matchFraction(rel.left);
  const fR = matchFraction(rel.right);
  if (!fL && !fR) return null;

  const fmtSide = (sign: number, num: string, den: string): string => {
    const s = sign < 0 ? "-" : "";
    const nNum = /^-?\d+$/.test(num) ? Number(num) : null;
    const nDen = /^-?\d+$/.test(den) ? Number(den) : null;
    if (nNum !== null && nDen !== null) {
      return formatNum(sign * nNum * nDen);
    }
    if (nDen === 1) return `${s}${num}`;
    if (nNum === 1) return `${s}${den}`;
    if (nDen !== null && splitTopLevelTerms(num).length > 1) {
      return `${s}${nDen}(${num})`;
    }
    if (nNum !== null && splitTopLevelTerms(den).length > 1) {
      return `${s}${nNum}(${den})`;
    }
    if (nDen !== null) return `${s}${nDen}${num.match(/^[a-zA-Z]/) ? num : ` \\cdot ${wrapIfNeeded(num)}`}`;
    return `${s}${wrapIfNeeded(num)} \\cdot ${wrapIfNeeded(den)}`;
  };

  if (fL && fR) {
    const nextL = fmtSide(fL.sign, fL.num, fR.den);
    const nextR = fmtSide(fR.sign, fR.num, fL.den);
    return { latex: `${nextL} = ${nextR}`, reason: "כפל בהצלבה" };
  }
  if (fL && !fR) {
    const nextL = fL.sign < 0 ? `-${wrapIfNeeded(fL.num)}` : fL.num;
    const nextR = fmtSide(1, rel.right, fL.den);
    return { latex: `${nextL} = ${nextR}`, reason: "כפל בהצלבה" };
  }
  if (!fL && fR) {
    const nextL = fmtSide(1, rel.left, fR.den);
    const nextR = fR.sign < 0 ? `-${wrapIfNeeded(fR.num)}` : fR.num;
    return { latex: `${nextL} = ${nextR}`, reason: "כפל בהצלבה" };
  }
  return null;
}

/**
 * Finds LCM of all integer denominators in an equation/inequality and clears them cleanly.
 * Example: "\frac{x}{2} + \frac{x}{3} = 5" -> "3x + 2x = 30".
 */
export function clearDenominators(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;

  const allTerms = [...splitTopLevelTerms(rel.left), ...splitTopLevelTerms(rel.right)];
  const dens: number[] = [];
  for (const t of allTerms) {
    const f = matchFraction(t);
    if (!f) continue;
    if (/^\d+$/.test(f.den)) {
      const d = Number(f.den);
      if (d > 1) dens.push(d);
    } else {
      return null; // symbolic denominators handled by crossMultiply or manual mul
    }
  }
  if (dens.length === 0) return null;
  const common = dens.reduce((acc, d) => lcm(acc, d), 1);
  if (common <= 1 || common > 1000) return null;

  const mulTerm = (term: string): string => {
    const f = matchFraction(term);
    if (f && /^\d+$/.test(f.den)) {
      const d = Number(f.den);
      const factor = common / d;
      const signPrefix = f.sign < 0 ? "-" : "+";
      if (factor === 1) return `${signPrefix} ${f.num}`;
      const numParsed = parseNumericCoeff(f.num);
      if (numParsed) {
        return formatMonomial(f.sign * numParsed.coeff * factor, numParsed.body);
      }
      return `${signPrefix} ${factor}(${stripOuterParens(f.num)})`;
    }
    const parsed = parseNumericCoeff(term);
    if (parsed) {
      return formatMonomial(parsed.coeff * common, parsed.body);
    }
    const sign = term.trim().startsWith("-") ? "-" : "+";
    const body = term.trim().replace(/^[+-]\s*/, "");
    return `${sign} ${common}(${body})`;
  };

  const nextL = joinSignedTerms(splitTopLevelTerms(rel.left).map(mulTerm));
  const nextR = joinSignedTerms(splitTopLevelTerms(rel.right).map(mulTerm));
  return {
    latex: formatRelation(nextL, rel.op, nextR),
    reason: `כפל במכנה משותף (${common})`,
  };
}

export function negateBothSides(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;
  const flipSide = (side: string) => {
    const m = multiplySideCleanly(side, -1);
    if (m !== null) return m;
    const terms = splitTopLevelTerms(side);
    return joinSignedTerms(terms.map(flipTermSign));
  };
  const nextOp = flipRelationOp(rel.op);
  return {
    latex: formatRelation(flipSide(rel.left), nextOp, flipSide(rel.right)),
    reason:
      rel.op === "="
        ? "כפל שני האגפים ב־(-1)"
        : "כפל ב־(-1) והיפוך סימן אי־שוויון",
  };
}

export function invertBothSides(raw: string): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel || rel.op !== "=") return null;
  const invSide = (side: string): string => {
    const f = matchFraction(side);
    if (f) {
      const s = f.sign < 0 ? "-" : "";
      if (f.num === "1") return `${s}${f.den}`;
      return `${s}\\frac{${f.den}}{${f.num}}`;
    }
    if (side.trim() === "1") return "1";
    return `\\frac{1}{${stripOuterParens(side)}}`;
  };
  return {
    latex: `${invSide(rel.left)} = ${invSide(rel.right)}`,
    reason: "היפוך שני האגפים",
  };
}

export function applyBothSides(
  raw: string,
  op: BothSidesOp,
  operandRaw = "",
): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  if (!rel) return null;
  const { left: L, right: R } = rel;
  const operand = operandRaw.trim();

  if (op === "sq") {
    return {
      latex: formatRelation(`${wrapIfNeeded(L)}^2`, rel.op, `${wrapIfNeeded(R)}^2`),
      reason: "העלאה בריבוע של שני האגפים",
    };
  }
  if (op === "sqrt") {
    if (rel.op !== "=") {
      return {
        latex: formatRelation(
          `\\sqrt{${stripOuterParens(L)}}`,
          rel.op,
          `\\sqrt{${stripOuterParens(R)}}`,
        ),
        reason: "הוצאת שורש משני האגפים",
      };
    }
    return {
      latex: `\\sqrt{${stripOuterParens(L)}} = \\pm \\sqrt{${stripOuterParens(R)}}`,
      reason: "הוצאת שורש משני האגפים",
    };
  }
  if (!operand) return null;

  if (op === "add") {
    const nextL = simplifySideLikeTerms(`${L} + ${operand}`);
    const nextR = simplifySideLikeTerms(`${R} + ${operand}`);
    return {
      latex: formatRelation(nextL, rel.op, nextR),
      reason: `הוספת ${operand} לשני האגפים`,
    };
  }
  if (op === "sub") {
    const nextL = simplifySideLikeTerms(`${L} - ${operand}`);
    const nextR = simplifySideLikeTerms(`${R} - ${operand}`);
    return {
      latex: formatRelation(nextL, rel.op, nextR),
      reason: `חיסור ${operand} משני האגפים`,
    };
  }

  const numVal = /^[+-]?\d+(?:\.\d+)?$/.test(operand) ? Number(operand) : null;
  const isNeg = numVal !== null && numVal < 0;
  const nextOp = isNeg ? flipRelationOp(rel.op) : rel.op;
  const flipNote = isNeg && rel.op !== "=" ? " והיפוך סימן אי־שוויון" : "";

  if (op === "mul") {
    if (numVal !== null) {
      const mL = multiplySideCleanly(L, numVal);
      const mR = multiplySideCleanly(R, numVal);
      if (mL !== null && mR !== null) {
        return {
          latex: formatRelation(mL, nextOp, mR),
          reason: `כפל שני האגפים ב־${operand}${flipNote}`,
        };
      }
    }
    return {
      latex: formatRelation(
        `${operand} \\cdot ${wrapIfNeeded(L)}`,
        nextOp,
        `${operand} \\cdot ${wrapIfNeeded(R)}`,
      ),
      reason: `כפל שני האגפים ב־${operand}${flipNote}`,
    };
  }
  if (op === "div") {
    if (numVal !== null && Math.abs(numVal) > 1e-10) {
      const dL = divideSideCleanly(L, numVal);
      const dR = divideSideCleanly(R, numVal);
      if (dL !== null && dR !== null) {
        return {
          latex: formatRelation(dL, nextOp, dR),
          reason: `חילוק שני האגפים ב־${operand}${flipNote}`,
        };
      }
    }
    return {
      latex: formatRelation(
        `\\frac{${stripOuterParens(L)}}{${operand}}`,
        nextOp,
        `\\frac{${stripOuterParens(R)}}{${operand}}`,
      ),
      reason: `חילוק שני האגפים ב־${operand}${flipNote}`,
    };
  }
  return null;
}

/**
 * Safely evaluates pure numeric arithmetic on an expression or each side of an equation.
 * Examples: "14 - 6" -> "8", "F = 4 \\cdot 3" -> "F = 12", "\\frac{6}{4}" -> "\\frac{3}{2}".
 */
export function evaluateArithmetic(raw: string): AlgebraStepResult | null {
  const evalSide = (side: string): string | null => {
    const s = side.trim();
    if (!s) return null;
    // Skip if contains any non-function variable letter
    const vars = extractVariables(s);
    if (vars.length > 0) return null;
    // Exact integer fraction simplification if simple \frac{a}{b}
    const f = matchFraction(s);
    if (f && /^-?\d+$/.test(f.num) && /^-?\d+$/.test(f.den)) {
      const n = f.sign * Number(f.num);
      const d = Number(f.den);
      if (d === 0) return null;
      const g = gcd(n, d);
      const reduced = formatExactFraction(n, d);
      if (g > 1 || d === 1 || reduced !== s) {
        return reduced;
      }
      return null;
    }
    const plain = latexToPlainExpr(s);
    if (!plain) return null;
    try {
      const compiled = compileFunction(plain);
      const val = compiled.evaluate(0);
      if (!Number.isFinite(val)) return null;
      const fmt = formatNum(val);
      // Avoid no-op if already identical number
      if (fmt === s.replace(/\s+/g, "")) return null;
      return fmt;
    } catch {
      return null;
    }
  };

  const rel = splitRelation(raw);
  if (!rel) {
    const v = evalSide(raw);
    return v !== null ? { latex: v, reason: "חישוב" } : null;
  }
  const vL = evalSide(rel.left);
  const vR = evalSide(rel.right);
  if (vL === null && vR === null) return null;
  return {
    latex: formatRelation(vL ?? rel.left, rel.op, vR ?? rel.right),
    reason: "חישוב",
  };
}

/**
 * Substitutes one or more assignments like "x = 3" or "m = 4, a = 3" safely
 * without touching LaTeX command names or math functions.
 */
export function substituteVariables(
  raw: string,
  assignmentsRaw: string,
): AlgebraStepResult | null {
  const source = raw.trim();
  if (!source || !assignmentsRaw.trim()) return null;

  const pairs = assignmentsRaw
    .split(/[,;\n]+/)
    .map((chunk) => chunk.trim())
    .filter(Boolean)
    .map((chunk) => {
      const eq = chunk.split("=");
      if (eq.length !== 2) return null;
      const name = eq[0].trim();
      const val = eq[1].trim();
      if (!/^[a-zA-Z](?:_[0-9a-zA-Z]+)?$/.test(name) || !val) return null;
      return { name, val };
    })
    .filter((p): p is { name: string; val: string } => p !== null);

  if (pairs.length === 0) return null;

  let next = source;
  let changed = false;

  for (const { name, val } of pairs) {
    const needsParens =
      val.startsWith("-") || /[+-]/.test(val.replace(/^\s*-/, "")) || splitTopLevelTerms(val).length > 1;
    const esc = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re = new RegExp(`(?<![\\\\a-zA-Z])${esc}(?![a-zA-Z0-9_])`, "g");

    // Split out \cmd{...} words like \sin, \frac, \text{...}
    const segments = next.split(/(\\text\{[^{}]*\}|\\[a-zA-Z]+)/g);
    const updated = segments
      .map((seg) => {
        if (seg.startsWith("\\")) return seg;
        return seg.replace(re, (m, offset, full) => {
          const prev = full[offset - 1] || "";
          const after = full[offset + m.length] || "";
          // Don't replace inside multi-letter function word
          if (/[a-zA-Z]/.test(prev) && !/^[a-zA-Z]$/.test(prev)) return m;
          changed = true;
          const wrap =
            (needsParens && (after === "^" || prev === "^" || /[a-zA-Z0-9]/.test(prev))) ||
            (val.startsWith("-") && after === "^");
          const core = wrap ? `(${val})` : val;
          // Insert explicit \cdot between adjacent numeric coeff and substituted numeric value (e.g. 2x -> 2 \cdot 3)
          if (/\d/.test(prev) && /^[-+\d]/.test(val)) {
            return ` \\cdot ${core}`;
          }
          if (/[a-zA-Z]/.test(prev) && /^\d/.test(val)) {
            return ` \\cdot ${core}`;
          }
          if (/^[\d]/.test(after) && /\d$/.test(val)) {
            return `${core} \\cdot `;
          }
          return core;
        });
      })
      .join("");
    next = updated;
  }

  if (!changed) return null;
  const label = pairs.map((p) => `${p.name}=${p.val}`).join(", ");
  return { latex: next, reason: `הצבה (${label})` };
}

/**
 * Extracts single-letter or subscripted variables (like x, y, F, m, a, v_0)
 * from an equation while ignoring LaTeX command names and math functions.
 */
export function extractVariables(raw: string): string[] {
  const cleaned = raw
    .replace(/\\text\{[^{}]*\}/g, " ")
    .replace(/\\[a-zA-Z]+/g, " ");
  const stripped = cleaned.replace(
    /\b(?:sin|cos|tan|asin|acos|atan|sqrt|cbrt|abs|ln|log|exp|pi)\b/gi,
    " ",
  );
  const tokens = stripped.match(/[a-zA-Z](?:_[0-9a-zA-Z]+)?/g) || [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const tok of tokens) {
    const base = tok.split("_")[0].toLowerCase();
    if (KNOWN_FUNCS.has(tok.toLowerCase()) || KNOWN_FUNCS.has(base)) continue;
    if (!seen.has(tok)) {
      seen.add(tok);
      out.push(tok);
    }
  }
  return out;
}

function splitTopLevelFactors(side: string): string[] {
  const s = normalizeOperators(side).replace(/\s+/g, "");
  // Handle simple coefficient + frac like "(1/2)*m*v^2" or "\frac{1}{2}mv^2"
  const fracLead = s.match(/^\\frac\{([^{}]+)\}\{([^{}]+)\}(.+)$/);
  if (fracLead) {
    return [`\\frac{${fracLead[1]}}{${fracLead[2]}}`, ...splitTopLevelFactors(fracLead[3])];
  }
  if (s.includes("*")) {
    return s.split("*").filter(Boolean);
  }
  // Handle implicit product like "2as", "ma", "IR", "vt", "v_0t", "mv^2", "\pir^2"
  const pieces = s.match(/(?:\\pi|\d+(?:\.\d+)?|[a-zA-Z](?:_[0-9a-zA-Z]+)?(?:\^\d+)?)/g);
  if (pieces && pieces.join("") === s && pieces.length > 1) {
    return pieces;
  }
  return [s];
}

function factorContainsVar(factor: string, v: string): boolean {
  const esc = v.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  if (new RegExp(`(?<![\\\\a-zA-Z])${esc}(?![a-zA-Z0-9_])`).test(factor)) {
    return true;
  }
  // Check implicit products inside each additive term (e.g. "2as", "mv^2", "v_0t", "\pir^2")
  const terms = splitTopLevelTerms(factor);
  for (const t of terms) {
    const clean = t.replace(/^[+-]\s*/, "");
    const pieces = splitTopLevelFactors(clean);
    if (pieces.length > 1) {
      for (const p of pieces) {
        const base = p.replace(/\^\d+$/, "").replace(/^-/, "");
        if (base === v) return true;
      }
    }
  }
  return false;
}

/**
 * Isolates a target variable (שינוי נושא נוסחה / בידוד נעלם) for common
 * algebraic, inequality, and physics formulas:
 *  - Linear: 2x + 6 = 14 -> x = 4;  2(x + 3) = 14 -> x = 4
 *  - Inequality: -2x + 6 <= 14 -> x >= -4
 *  - Product: F = m * a (m) -> m = \frac{F}{a}
 *  - Quotient: v = d / t (d) -> d = v \cdot t; (t) -> t = \frac{d}{v}
 *  - Kinetic energy: E = \frac{1}{2} m v^2 (m) -> m = \frac{2E}{v^2}; (v) -> v = \pm \sqrt{\frac{2E}{m}}
 *  - Kinematics: v^2 = v_0^2 + 2as (a) -> a = \frac{v^2 - v_0^2}{2s}
 *  - Pure square: x^2 = 9 -> x = \pm 3
 */
export function isolateVariable(
  raw: string,
  targetVar: string,
): AlgebraStepResult | null {
  const rel = splitRelation(raw);
  const v = targetVar.trim();
  if (!rel || !v) return null;

  // Step 0: auto-distribute parentheses if present on either side
  let L = normalizeOperators(rel.left);
  let R = normalizeOperators(rel.right);
  let op = rel.op;
  const dist = distributeParens(raw);
  if (dist) {
    const dRel = splitRelation(dist.latex);
    if (dRel) {
      L = normalizeOperators(dRel.left);
      R = normalizeOperators(dRel.right);
      op = dRel.op;
    }
  }

  const inL = factorContainsVar(L, v);
  const inR = factorContainsVar(R, v);
  if (!inL && !inR) return null;
  if (!inL && inR) {
    [L, R] = [R, L];
    op = flipRelationOp(op);
  }

  // Already isolated cleanly
  if (L === v && !factorContainsVar(R, v)) {
    return { latex: formatRelation(v, op, R), reason: `בידוד ${v}` };
  }

  // Special case: clear leading numeric fraction \frac{1}{2} or \frac{p}{q} when single term contains v
  const fracLead = L.match(/^\\frac\{\s*(\d+)\s*\}\{\s*(\d+)\s*\}\s*\*?\s*(.+)$/);
  if (fracLead && !factorContainsVar(R, v)) {
    const p = Number(fracLead[1]);
    const q = Number(fracLead[2]);
    const rest = fracLead[3].trim();
    if (p > 0 && q > 0 && splitTopLevelTerms(rest).length === 1) {
      const scaledR = p === 1 ? `${q}${R}` : `\\frac{${q}${R}}{${p}}`;
      const nested = isolateVariable(formatRelation(rest, op, scaledR), v);
      if (nested) return nested;
    }
  }

  // Case 1: Pure power v^2 = R
  if (L === `${v}^2` && !factorContainsVar(R, v) && op === "=") {
    const numR = /^[+-]?\d+(?:\.\d+)?$/.test(R) ? Number(R) : null;
    if (numR !== null && numR >= 0) {
      const root = Math.sqrt(numR);
      if (Math.abs(root - Math.round(root)) < 1e-9) {
        const rStr = String(Math.round(root));
        return {
          latex: numR === 0 ? `${v} = 0` : `${v} = \\pm ${rStr}`,
          reason: `בידוד ${v}`,
        };
      }
    }
    return {
      latex: `${v} = \\pm \\sqrt{${stripOuterParens(R)}}`,
      reason: `בידוד ${v}`,
    };
  }

  // Case 2: Simple single-term quotient on LHS: A / B = R
  const leftTerms = splitTopLevelTerms(L);
  const rightTerms = splitTopLevelTerms(R);
  if (leftTerms.length === 1 && !factorContainsVar(R, v)) {
    const fracMatch =
      L.match(/^\\frac\{([^{}]+)\}\{([^{}]+)\}$/) ||
      L.match(/^([^()/]+|\([^()]+\))\s*\/\s*([^()/]+|\([^()]+\))$/);
    if (fracMatch) {
      const num = stripOuterParens(fracMatch[1]);
      const den = stripOuterParens(fracMatch[2]);
      if (num === v && !factorContainsVar(den, v)) {
        return {
          latex: formatRelation(v, op, `${wrapIfNeeded(R)} \\cdot ${wrapIfNeeded(den)}`),
          reason: `בידוד ${v}`,
        };
      }
      if (factorContainsVar(num, v) && !factorContainsVar(den, v) && /^\d+$/.test(den)) {
        const dNum = Number(den);
        const scaledR = multiplySideCleanly(R, dNum) ?? `${den} \\cdot ${wrapIfNeeded(R)}`;
        const nextNum = formatRelation(num, op, scaledR);
        const nested = isolateVariable(nextNum, v);
        if (nested) return nested;
        return { latex: nextNum, reason: `בידוד ${v}` };
      }
      if (den === v && !factorContainsVar(num, v) && op === "=") {
        return {
          latex: `${v} = \\frac{${num}}{${stripOuterParens(R)}}`,
          reason: `בידוד ${v}`,
        };
      }
    }
  }

  // Case 3: Move all v-terms to LHS and non-v-terms to RHS, then simplify & divide coeff/factors
  const targetTerms: string[] = [];
  const otherTerms: string[] = [];
  for (const t of leftTerms) {
    if (factorContainsVar(t, v)) targetTerms.push(t);
    else if (t.replace(/^\+\s*/, "") !== "0") otherTerms.push(flipTermSign(t));
  }
  for (const t of rightTerms) {
    if (factorContainsVar(t, v)) targetTerms.push(flipTermSign(t));
    else if (t.replace(/^\+\s*/, "") !== "0") otherTerms.push(t);
  }

  const simpL = simplifySideLikeTerms(joinSignedTerms(targetTerms));
  const simpR = simplifySideLikeTerms(joinSignedTerms(otherTerms));

  if (simpL === v) {
    return { latex: formatRelation(v, op, simpR), reason: `בידוד ${v}` };
  }
  if (simpL === `-${v}`) {
    const negR = multiplySideCleanly(simpR, -1);
    const nextOp = flipRelationOp(op);
    return {
      latex: formatRelation(v, nextOp, negR !== null ? negR : `-(${simpR})`),
      reason: op === "=" ? `בידוד ${v}` : `בידוד ${v} והיפוך סימן`,
    };
  }
  if (simpL === `${v}^2` && !factorContainsVar(simpR, v) && op === "=") {
    return isolateVariable(`${v}^2 = ${simpR}`, v);
  }

  // Numeric coefficient like "2x = 8" or "-2x <= 8"
  const parsedL = parseNumericCoeff(simpL);
  if (parsedL && parsedL.body === v && Math.abs(parsedL.coeff) > 1e-10) {
    const nextOp = parsedL.coeff < 0 ? flipRelationOp(op) : op;
    const divClean = divideSideCleanly(simpR, parsedL.coeff);
    if (divClean !== null) {
      return {
        latex: formatRelation(v, nextOp, divClean),
        reason:
          parsedL.coeff < 0 && op !== "=" ? `בידוד ${v} והיפוך סימן` : `בידוד ${v}`,
      };
    }
    return {
      latex: formatRelation(
        v,
        nextOp,
        `\\frac{${stripOuterParens(simpR)}}{${formatNum(parsedL.coeff)}}`,
      ),
      reason:
        parsedL.coeff < 0 && op !== "=" ? `בידוד ${v} והיפוך סימן` : `בידוד ${v}`,
    };
  }

  // Multiplicative single term on LHS containing v or v^2: e.g. "m*a = F", "2as = v^2 - v_0^2", "\pi r^2 = A"
  const factors = splitTopLevelFactors(simpL);
  if (splitTopLevelTerms(simpL).length === 1 && factors.length > 1) {
    const vIdx = factors.findIndex(
      (f) => f === v || f === `-${v}` || f === `${v}^2` || f === `-${v}^2`,
    );
    if (vIdx !== -1) {
      const targetTok = factors[vIdx];
      const isSq = targetTok.endsWith("^2");
      const isNeg = targetTok.startsWith("-");
      const restFactors = factors.filter((_, i) => i !== vIdx);
      const denom = restFactors.join(" \\cdot ").replace(/\s*\\cdot\s*(?=[a-zA-Z])/g, (m, off, s) => {
        // Keep compact like 2s if numeric followed by single letter
        const prevCh = s[off - 1] || "";
        return /\d/.test(prevCh) ? "" : m;
      });
      const numer = isNeg ? `-(${simpR})` : stripOuterParens(simpR);
      const fracExpr = `\\frac{${numer}}{${denom}}`;
      if (isSq && op === "=") {
        return {
          latex: `${v} = \\pm \\sqrt{${fracExpr}}`,
          reason: `בידוד ${v}`,
        };
      }
      return {
        latex: formatRelation(v, op, fracExpr),
        reason: `בידוד ${v}`,
      };
    }
  }

  return null;
}

/**
 * Generates up to 3 high-signal, context-aware next step suggestions
 * so students can chain through an entire exercise with minimal hunting.
 */
export function getSmartSuggestions(raw: string): SmartSuggestion[] {
  const s = raw.trim();
  if (!s) return [];
  const out: SmartSuggestion[] = [];
  const seen = new Set<string>();
  const push = (id: string, label: string, result: AlgebraStepResult | null) => {
    if (!result) return;
    const key = result.latex.replace(/\s+/g, "");
    if (seen.has(key) || key === s.replace(/\s+/g, "")) return;
    seen.add(key);
    out.push({ id, label, result });
  };

  push("clear-den", "כפל במכנה משותף", clearDenominators(s));
  push("cross", "כפל בהצלבה", crossMultiply(s));
  push("dist", "פתח סוגריים", distributeParens(s));
  push("simp", "כנס איברים", simplifyLikeTerms(s));
  push("eval", "חשב תוצאה", evaluateArithmetic(s));
  // Only suggest factoring proactively for degree >= 2 or standalone expressions
  // (avoids undoing distribution on linear equations like 2x + 6 = 14 -> 2(x + 3) = 14).
  const isEquation = splitRelation(s) !== null;
  if (!isEquation || /\^2|\^3|²|³/.test(s)) {
    push("factor", "פרק לגורמים", factorExpression(s));
  }
  push("solve", "פתור משוואה", solveEquation(s));

  return out.slice(0, 4);
}
