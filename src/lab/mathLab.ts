import { compileFunction } from "../graph/expression";

export type EquivalenceStatus = "equivalent" | "check" | "none";

export interface EquivalenceResult {
  status: EquivalenceStatus;
  message: string;
}

export interface ExpressionAnalysis {
  valid: boolean;
  error?: string;
  normalized: string;
  valueAtX: number | null;
  derivativeAtX: number | null;
  roots: number[];
  points: { x: number; y: number }[];
  yMin: number;
  yMax: number;
}

const SAMPLE_XS = [-2.7, -1.35, -0.45, 0.72, 1.85, 2.63, 3.77];

/**
 * Converts common LaTeX math snippets into plain infix expressions that
 * compileFunction() can evaluate safely without eval().
 */
export function latexToPlainExpr(raw: string): string {
  let s = raw.trim();
  if (!s) return "";
  s = s
    .replace(/\\left|\\right/g, "")
    .replace(/\\cdot|\\times/g, "*")
    .replace(/\\div/g, "/")
    .replace(/\\pi/g, "pi")
    .replace(/\\ln/g, "ln")
    .replace(/\\log/g, "log")
    .replace(/\\sin/g, "sin")
    .replace(/\\cos/g, "cos")
    .replace(/\\tan/g, "tan")
    .replace(/\\,/g, "")
    .replace(/\\!/g, "")
    .replace(/−|–/g, "-")
    .replace(/×|·/g, "*")
    .replace(/÷/g, "/")
    .replace(/²/g, "^2")
    .replace(/³/g, "^3");

  // Resolve simple non-nested and moderately nested \frac{a}{b} and \sqrt{a}.
  for (let i = 0; i < 6; i++) {
    const prev = s;
    s = s.replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, "(($1)/($2))");
    s = s.replace(/\\sqrt\{([^{}]*)\}/g, "sqrt($1)");
    if (s === prev) break;
  }

  // Replace remaining braced powers/subscripts cleanly.
  s = s.replace(/\^\{([^{}]*)\}/g, "^($1)");
  s = s.replace(/[{}]/g, (m) => (m === "{" ? "(" : ")"));
  s = s.replace(/^(?:f\s*\(\s*x\s*\)|y)\s*=\s*/i, (m) => m);
  return s.trim();
}

function splitEquation(expr: string): [string, string] | null {
  const parts = expr.split("=");
  if (parts.length !== 2) return null;
  const left = parts[0].trim();
  const right = parts[1].trim();
  if (!left || !right) return null;
  return [left, right];
}

function compileResidual(raw: string): {
  isEquation: boolean;
  evalAt: (x: number) => number;
} | null {
  const plain = latexToPlainExpr(raw);
  if (!plain) return null;
  const eq = splitEquation(plain);
  try {
    if (eq) {
      const fL = compileFunction(eq[0]);
      const fR = compileFunction(eq[1]);
      return {
        isEquation: true,
        evalAt: (x: number) => fL.evaluate(x) - fR.evaluate(x),
      };
    }
    const f = compileFunction(plain);
    return {
      isEquation: false,
      evalAt: (x: number) => f.evaluate(x),
    };
  } catch {
    return null;
  }
}

function approxEqual(a: number, b: number): boolean {
  const diff = Math.abs(a - b);
  const scale = Math.max(1, Math.abs(a), Math.abs(b));
  return diff <= 1e-4 * scale;
}

/**
 * Checks numerically whether two consecutive math steps are equivalent.
 * - For expressions: f(x) ≈ g(x) across sample points.
 * - For equations: (L1-R1) ≈ k * (L2-R2) for a non-zero constant k
 *   (covers moving terms, expanding, factoring, multiplying/dividing sides).
 */
export function checkStepEquivalence(
  previous: string,
  current: string,
): EquivalenceResult {
  const a = compileResidual(previous);
  const b = compileResidual(current);
  if (!a || !b) {
    return { status: "none", message: "" };
  }
  if (a.isEquation !== b.isEquation) {
    return { status: "none", message: "" };
  }

  if (!a.isEquation) {
    let validSamples = 0;
    for (const x of SAMPLE_XS) {
      const va = a.evalAt(x);
      const vb = b.evalAt(x);
      if (!Number.isFinite(va) || !Number.isFinite(vb)) continue;
      validSamples++;
      if (!approxEqual(va, vb)) {
        return { status: "check", message: "בדקו את המעבר" };
      }
    }
    return validSamples >= 3
      ? { status: "equivalent", message: "שקול לשלב הקודם" }
      : { status: "none", message: "" };
  }

  // Equation equivalence: check constant ratio k = va / vb across samples.
  let ratio: number | null = null;
  let validSamples = 0;
  for (const x of SAMPLE_XS) {
    const va = a.evalAt(x);
    const vb = b.evalAt(x);
    if (!Number.isFinite(va) || !Number.isFinite(vb)) continue;
    validSamples++;
    const aZero = Math.abs(va) < 1e-6;
    const bZero = Math.abs(vb) < 1e-6;
    if (aZero && bZero) continue;
    if (aZero !== bZero) {
      return { status: "check", message: "בדקו סימן או פעולה" };
    }
    const r = va / vb;
    if (ratio === null) {
      ratio = r;
    } else if (!approxEqual(ratio, r)) {
      return { status: "check", message: "בדקו סימן או פעולה" };
    }
  }
  return validSamples >= 3
    ? { status: "equivalent", message: "שקול לשלב הקודם" }
    : { status: "none", message: "" };
}

function findRoots(evalAt: (x: number) => number): number[] {
  const roots: number[] = [];
  const lo = -10;
  const hi = 10;
  const steps = 400;
  const dx = (hi - lo) / steps;
  let prevX = lo;
  let prevY = evalAt(prevX);

  const pushRoot = (r: number) => {
    const rounded = Math.abs(r) < 1e-6 ? 0 : Number(r.toFixed(4));
    if (!roots.some((existing) => Math.abs(existing - rounded) < 0.02)) {
      roots.push(rounded);
    }
  };

  for (let i = 1; i <= steps; i++) {
    const x = lo + i * dx;
    const y = evalAt(x);
    if (Number.isFinite(prevY) && Number.isFinite(y)) {
      if (Math.abs(y) < 1e-7) {
        pushRoot(x);
      } else if (prevY * y < 0) {
        let a = prevX;
        let b = x;
        let fa = prevY;
        for (let iter = 0; iter < 24; iter++) {
          const mid = (a + b) / 2;
          const fm = evalAt(mid);
          if (!Number.isFinite(fm)) break;
          if (Math.abs(fm) < 1e-8) {
            a = mid;
            b = mid;
            break;
          }
          if (fa * fm < 0) {
            b = mid;
          } else {
            a = mid;
            fa = fm;
          }
        }
        const root = (a + b) / 2;
        if (Math.abs(evalAt(root)) < 0.05) pushRoot(root);
      }
    }
    prevX = x;
    prevY = y;
    if (roots.length >= 6) break;
  }
  return roots;
}

export function analyzeExpression(
  raw: string,
  xVal = 0,
  xMin = -6,
  xMax = 6,
): ExpressionAnalysis {
  const plain = latexToPlainExpr(raw);
  if (!plain) {
    return {
      valid: false,
      normalized: "",
      valueAtX: null,
      derivativeAtX: null,
      roots: [],
      points: [],
      yMin: -5,
      yMax: 5,
    };
  }
  try {
    const eq = splitEquation(plain);
    let evalAt: (x: number) => number;
    if (eq && /^(?:y|f\s*\(\s*x\s*\))$/i.test(eq[0])) {
      evalAt = compileFunction(eq[1]).evaluate;
    } else if (eq) {
      const fL = compileFunction(eq[0]).evaluate;
      const fR = compileFunction(eq[1]).evaluate;
      evalAt = (x: number) => fL(x) - fR(x);
    } else {
      evalAt = compileFunction(plain).evaluate;
    }

    const v = evalAt(xVal);
    const h = 1e-4;
    const d1 = evalAt(xVal + h);
    const d0 = evalAt(xVal - h);
    const deriv =
      Number.isFinite(d1) && Number.isFinite(d0) ? (d1 - d0) / (2 * h) : null;

    const points: { x: number; y: number }[] = [];
    const sampleCount = 100;
    const ys: number[] = [];
    for (let i = 0; i <= sampleCount; i++) {
      const x = xMin + (i / sampleCount) * (xMax - xMin);
      const y = evalAt(x);
      if (Number.isFinite(y) && Math.abs(y) < 1e4) {
        points.push({ x, y });
        ys.push(y);
      } else {
        points.push({ x, y: NaN });
      }
    }

    let yMin = ys.length ? Math.min(...ys) : -5;
    let yMax = ys.length ? Math.max(...ys) : 5;
    if (Math.abs(yMax - yMin) < 1e-3) {
      yMin -= 2;
      yMax += 2;
    } else {
      const pad = (yMax - yMin) * 0.14;
      yMin -= pad;
      yMax += pad;
    }
    // Clamp extreme asymptotes so mini-plot stays readable.
    yMin = Math.max(yMin, -25);
    yMax = Math.min(yMax, 25);

    return {
      valid: true,
      normalized: plain,
      valueAtX: Number.isFinite(v) ? v : null,
      derivativeAtX: deriv !== null && Number.isFinite(deriv) ? deriv : null,
      roots: findRoots(evalAt),
      points,
      yMin,
      yMax,
    };
  } catch (err) {
    return {
      valid: false,
      error: err instanceof Error ? err.message : "הביטוי אינו תקין",
      normalized: plain,
      valueAtX: null,
      derivativeAtX: null,
      roots: [],
      points: [],
      yMin: -5,
      yMax: 5,
    };
  }
}

export function formatNumber(n: number | null): string {
  if (n === null || !Number.isFinite(n)) return "—";
  if (Math.abs(n) < 1e-7) return "0";
  if (Math.abs(n - Math.round(n)) < 1e-6) return String(Math.round(n));
  return Number(n.toFixed(4)).toString();
}
