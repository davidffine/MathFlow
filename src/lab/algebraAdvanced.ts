export interface AdvStepResult {
  latex: string;
  reason: string;
}

export function gcd(a: number, b: number): number {
  let x = Math.abs(Math.round(a));
  let y = Math.abs(Math.round(b));
  while (y !== 0) {
    const t = x % y;
    x = y;
    y = t;
  }
  return x || 1;
}

export function lcm(a: number, b: number): number {
  const x = Math.abs(Math.round(a));
  const y = Math.abs(Math.round(b));
  if (x === 0 || y === 0) return 0;
  return (x / gcd(x, y)) * y;
}

export function formatExactFraction(num: number, den: number): string {
  if (Math.abs(den) < 1e-10) return "";
  if (Math.abs(num) < 1e-10) return "0";
  const isIntNum = Math.abs(num - Math.round(num)) < 1e-9;
  const isIntDen = Math.abs(den - Math.round(den)) < 1e-9;
  if (isIntNum && isIntDen) {
    let n = Math.round(num);
    let d = Math.round(den);
    if (d < 0) {
      n = -n;
      d = -d;
    }
    const g = gcd(n, d);
    n /= g;
    d /= g;
    if (d === 1) return String(n);
    return n < 0 ? `-\\frac{${-n}}{${d}}` : `\\frac{${n}}{${d}}`;
  }
  const val = num / den;
  if (Math.abs(val - Math.round(val)) < 1e-9) return String(Math.round(val));
  return Number(val.toFixed(4)).toString();
}

export function simplifySqrtInt(n: number): { outside: number; inside: number } {
  const absN = Math.round(Math.abs(n));
  if (absN === 0) return { outside: 0, inside: 1 };
  let outside = 1;
  let inside = absN;
  for (let d = 2; d * d <= inside; d++) {
    while (inside % (d * d) === 0) {
      outside *= d;
      inside /= d * d;
    }
  }
  return { outside, inside };
}

export interface PolyCoeffs {
  variable: string;
  /** coeffs[deg] = coefficient */
  coeffs: Map<number, number>;
}

/**
 * Parses a single-variable polynomial side like "2x^2 - 8x + 6", "x^2 - 9",
 * "-t^2 + 4t", "4y^3 - 8y", or a constant.
 * Returns null if more than one variable, fractions, parens, or non-polynomial tokens appear.
 */
export function parseUnivariatePoly(
  rawSide: string,
  splitTermsFn: (s: string) => string[],
): PolyCoeffs | null {
  const cleaned = rawSide
    .trim()
    .replace(/\\cdot|\\times|·|×/g, "*")
    .replace(/−|–/g, "-")
    .replace(/²/g, "^2")
    .replace(/³/g, "^3")
    .replace(/\\left|\\right/g, "");
  if (!cleaned) return null;
  if (/[()\\/]/.test(cleaned)) return null;

  const terms = splitTermsFn(cleaned);
  if (terms.length === 0) return null;

  let detectedVar: string | null = null;
  const coeffs = new Map<number, number>();

  for (const term of terms) {
    const compact = term.replace(/\s+/g, "").replace(/\*/g, "");
    if (!compact) continue;
    // Match optional sign + optional numeric coeff + optional var + optional ^int
    const m = compact.match(/^([+-]?(?:\d+(?:\.\d+)?)?)([a-zA-Z](?:_[0-9a-zA-Z]+)?)?(?:\^(\d+))?$/);
    if (!m) return null;
    const [, rawNum, varName, rawPow] = m;
    if (!rawNum && !varName) return null;
    if (!varName && rawPow) {
      // Pure integer power like 3^2
      const base = rawNum === "" || rawNum === "+" ? 1 : rawNum === "-" ? -1 : Number(rawNum);
      const val = Math.pow(base, Number(rawPow));
      if (!Number.isFinite(val)) return null;
      coeffs.set(0, (coeffs.get(0) || 0) + val);
      continue;
    }

    let c: number;
    if (rawNum === "" || rawNum === "+") c = 1;
    else if (rawNum === "-") c = -1;
    else c = Number(rawNum);
    if (!Number.isFinite(c)) return null;

    if (varName) {
      if (detectedVar && detectedVar !== varName) return null;
      detectedVar = varName;
      const deg = rawPow ? Number(rawPow) : 1;
      if (!Number.isInteger(deg) || deg < 0 || deg > 6) return null;
      coeffs.set(deg, (coeffs.get(deg) || 0) + c);
    } else {
      coeffs.set(0, (coeffs.get(0) || 0) + c);
    }
  }

  // Strip zeros
  for (const [deg, c] of [...coeffs.entries()]) {
    if (Math.abs(c) < 1e-10) coeffs.delete(deg);
  }

  return { variable: detectedVar || "x", coeffs };
}

function formatLinearFactor(a: number, v: string, b: number): string {
  const lead =
    a === 1 ? v : a === -1 ? `-${v}` : `${a}${v}`;
  if (b === 0) return lead;
  if (b > 0) return `(${lead} + ${b})`;
  return `(${lead} - ${-b})`;
}

function formatMono(c: number, v: string, deg: number): string {
  if (deg === 0) return String(c);
  const absC = Math.abs(c);
  const sign = c < 0 ? "-" : "";
  const coeffStr = absC === 1 ? "" : String(absC);
  const varStr = deg === 1 ? v : `${v}^${deg}`;
  return `${sign}${coeffStr}${varStr}`;
}

export function formatPoly(poly: PolyCoeffs): string {
  const degs = [...poly.coeffs.keys()].sort((a, b) => b - a);
  if (degs.length === 0) return "0";
  let out = "";
  degs.forEach((deg, idx) => {
    const c = poly.coeffs.get(deg) || 0;
    if (Math.abs(c) < 1e-10) return;
    const rounded = Math.abs(c - Math.round(c)) < 1e-9 ? Math.round(c) : Number(c.toFixed(4));
    const absC = Math.abs(rounded);
    const varPart = deg === 0 ? "" : deg === 1 ? poly.variable : `${poly.variable}^${deg}`;
    const mag =
      deg === 0
        ? String(absC)
        : absC === 1
          ? varPart
          : `${absC}${varPart}`;
    if (idx === 0) out += rounded < 0 ? `-${mag}` : mag;
    else out += rounded < 0 ? ` - ${mag}` : ` + ${mag}`;
  });
  return out || "0";
}

function isIntPoly(poly: PolyCoeffs): boolean {
  for (const c of poly.coeffs.values()) {
    if (Math.abs(c - Math.round(c)) > 1e-9) return false;
  }
  return true;
}

function integerDivisors(n: number): number[] {
  const absN = Math.abs(Math.round(n));
  if (absN === 0) return [1];
  const out: number[] = [];
  for (let d = 1; d * d <= absN; d++) {
    if (absN % d === 0) {
      out.push(d);
      if (d !== absN / d) out.push(absN / d);
    }
  }
  return out.sort((a, b) => a - b);
}

/**
 * Factors a single univariate integer polynomial side:
 * - Common numeric & variable factor: 2x^2 + 6x -> 2x(x + 3)
 * - Difference of squares: x^2 - 9 -> (x - 3)(x + 3), 4x^2 - 25 -> (2x - 5)(2x + 5)
 * - Perfect square trinomial: x^2 + 6x + 9 -> (x + 3)^2
 * - Quadratic trinomial: ax^2 + bx + c -> (px + q)(rx + s)
 */
export function factorPolySide(
  rawSide: string,
  splitTermsFn: (s: string) => string[],
): string | null {
  const poly = parseUnivariatePoly(rawSide, splitTermsFn);
  if (!poly || !isIntPoly(poly)) return null;
  if (poly.coeffs.size < 2) return null;

  const v = poly.variable;
  const degs = [...poly.coeffs.keys()].sort((a, b) => b - a);
  const maxDeg = degs[0];
  const minDeg = degs[degs.length - 1];
  if (maxDeg < 1) return null;

  // Step 1: Extract numeric GCD and leading negative sign if all share factor > 1
  const intCoeffs = degs.map((d) => Math.round(poly.coeffs.get(d) || 0));
  let numGcd = Math.abs(intCoeffs[0]);
  for (let i = 1; i < intCoeffs.length; i++) {
    numGcd = gcd(numGcd, Math.abs(intCoeffs[i]));
  }
  const leadNeg = intCoeffs[0] < 0;
  const outerSign = leadNeg ? -1 : 1;

  // Reduce polynomial by outerSign * numGcd * v^minDeg
  const reduced = new Map<number, number>();
  for (const d of degs) {
    const val = (Math.round(poly.coeffs.get(d) || 0) / numGcd) * outerSign;
    if (val !== 0) reduced.set(d - minDeg, val);
  }
  const rMax = maxDeg - minDeg;

  let outerPrefix = "";
  if (minDeg > 0 || numGcd > 1) {
    outerPrefix = formatMono(outerSign * numGcd, v, minDeg);
  } else if (leadNeg) {
    outerPrefix = "-";
  }

  // Try factoring the reduced quadratic (rMax === 2)
  if (rMax === 2) {
    const a = reduced.get(2) || 0;
    const b = reduced.get(1) || 0;
    const c = reduced.get(0) || 0;

    // Difference of squares: a*v^2 - |c|
    if (b === 0 && a > 0 && c < 0) {
      const sa = Math.sqrt(a);
      const sc = Math.sqrt(-c);
      if (Math.abs(sa - Math.round(sa)) < 1e-9 && Math.abs(sc - Math.round(sc)) < 1e-9) {
        const A = Math.round(sa);
        const C = Math.round(sc);
        const f1 = formatLinearFactor(A, v, -C);
        const f2 = formatLinearFactor(A, v, C);
        return `${outerPrefix}${f1}${f2}`;
      }
    }

    // General integer quadratic factorization: (p*v + q)(r*v + s)
    if (a > 0 && c !== 0) {
      const aDivs = integerDivisors(a);
      const cDivs = integerDivisors(c);
      for (const p of aDivs) {
        const r = a / p;
        for (const qAbs of cDivs) {
          for (const qSign of [1, -1]) {
            const q = qAbs * qSign;
            const s = c / q;
            if (!Number.isInteger(s)) continue;
            if (p * s + q * r === b) {
              const f1 = formatLinearFactor(p, v, q);
              const f2 = formatLinearFactor(r, v, s);
              if (f1 === f2) {
                return `${outerPrefix}${f1}^2`;
              }
              return `${outerPrefix}${f1}${f2}`;
            }
          }
        }
      }
    }
  }

  // Otherwise if we extracted a non-trivial common factor (numGcd > 1 or minDeg > 0), return it!
  if (numGcd > 1 || minDeg > 0) {
    const inner = formatPoly({ variable: v, coeffs: reduced });
    return `${outerPrefix}(${inner})`;
  }

  return null;
}

/**
 * Solves simple factored product equations like "(x - 2)(x + 3) = 0",
 * "x(x - 5) = 0", or "2(x - 1)(x + 4) = 0".
 */
function solveFactoredZeroProduct(lhs: string): AdvStepResult | null {
  const s = lhs
    .trim()
    .replace(/\\cdot|\\times|·|×/g, "")
    .replace(/−|–/g, "-")
    .replace(/\\left|\\right/g, "")
    .replace(/\s+/g, "");

  // Extract optional leading numeric constant or monomial like "2", "-", "x", "3x"
  const mOuter = s.match(/^([+-]?(?:\d+(?:\.\d+)?)?)([a-zA-Z](?:\^\d+)?)?((?:\([^()]+\)(?:\^\d+)?)+)$/);
  if (!mOuter) return null;
  const [, , outerVar, parensChunk] = mOuter;
  const factorMatches = [...parensChunk.matchAll(/\(([^()]+)\)(?:\^\d+)?/g)];
  if (factorMatches.length === 0) return null;

  let detectedVar: string | null = null;
  const roots: { num: number; den: number; val: number }[] = [];

  if (outerVar) {
    const vm = outerVar.match(/^([a-zA-Z])(?:\^\d+)?$/);
    if (!vm) return null;
    detectedVar = vm[1];
    roots.push({ num: 0, den: 1, val: 0 });
  }

  for (const fm of factorMatches) {
    const inner = fm[1];
    const lm = inner.match(/^([+-]?(?:\d+)?)([a-zA-Z])([+-]\d+)?$/);
    if (!lm) return null;
    const [, rawA, v, rawB] = lm;
    if (detectedVar && detectedVar !== v) return null;
    detectedVar = v;
    const a = rawA === "" || rawA === "+" ? 1 : rawA === "-" ? -1 : Number(rawA);
    const b = rawB ? Number(rawB) : 0;
    if (!a || !Number.isFinite(a) || !Number.isFinite(b)) return null;
    const val = -b / a;
    if (!roots.some((r) => Math.abs(r.val - val) < 1e-9)) {
      roots.push({ num: -b, den: a, val });
    }
  }

  if (!detectedVar || roots.length === 0) return null;
  roots.sort((a, b) => a.val - b.val);
  if (roots.length === 1) {
    return {
      latex: `${detectedVar} = ${formatExactFraction(roots[0].num, roots[0].den)}`,
      reason: "פתרון משוואה",
    };
  }
  const parts = roots.map(
    (r, idx) => `${detectedVar}_${idx + 1} = ${formatExactFraction(r.num, r.den)}`,
  );
  return {
    latex: parts.join(",\\; "),
    reason: "מכפלה מתאפסת (שורשי המשוואה)",
  };
}

/**
 * Solves univariate linear or quadratic equations exactly (no floating approximations):
 * - (x - 1)(x - 3) = 0 -> x_1 = 1, x_2 = 3
 * - x^2 - 5x + 6 = 0 -> x_1 = 2, x_2 = 3
 * - x^2 - 4x + 1 = 0 -> x_{1,2} = 2 \pm \sqrt{3}
 * - x^2 + 1 = 0 -> \varnothing  (אין פתרון ממשי)
 */
export function solveUnivariateEquation(
  leftRaw: string,
  rightRaw: string,
  splitTermsFn: (s: string) => string[],
): AdvStepResult | null {
  const rightTrim = rightRaw.trim();
  if (rightTrim === "0") {
    const zp = solveFactoredZeroProduct(leftRaw);
    if (zp) return zp;
  }

  const pL = parseUnivariatePoly(leftRaw, splitTermsFn);
  const pR = parseUnivariatePoly(rightRaw, splitTermsFn);
  if (!pL || !pR) return null;

  const hasLVar = [...pL.coeffs.keys()].some((d) => d > 0);
  const hasRVar = [...pR.coeffs.keys()].some((d) => d > 0);
  if (hasLVar && hasRVar && pL.variable !== pR.variable) return null;
  const v = hasLVar ? pL.variable : hasRVar ? pR.variable : "";
  if (!v) return null;

  // Compute P(v) = L - R
  const diff = new Map<number, number>();
  for (const [d, c] of pL.coeffs.entries()) diff.set(d, (diff.get(d) || 0) + c);
  for (const [d, c] of pR.coeffs.entries()) diff.set(d, (diff.get(d) || 0) - c);
  for (const [d, c] of [...diff.entries()]) {
    if (Math.abs(c) < 1e-10) diff.delete(d);
  }
  const maxDeg = Math.max(0, ...diff.keys());

  if (maxDeg === 1) {
    const a = diff.get(1) || 0;
    const b = diff.get(0) || 0;
    if (Math.abs(a) < 1e-10) return null;
    // Skip if already solved cleanly (e.g. "x = 4")
    const alreadySolved =
      leftRaw.trim() === v && !new RegExp(`(?<![a-zA-Z])${v}(?![a-zA-Z0-9_])`).test(rightRaw);
    if (alreadySolved) return null;
    return {
      latex: `${v} = ${formatExactFraction(-b, a)}`,
      reason: `פתרון עבור ${v}`,
    };
  }

  if (maxDeg === 2) {
    let a = diff.get(2) || 0;
    let b = diff.get(1) || 0;
    let c = diff.get(0) || 0;
    if (Math.abs(a) < 1e-10) return null;

    // Only use exact discriminant formula for integer/rational-ish coeffs
    const allInt =
      Math.abs(a - Math.round(a)) < 1e-9 &&
      Math.abs(b - Math.round(b)) < 1e-9 &&
      Math.abs(c - Math.round(c)) < 1e-9;

    if (!allInt) {
      const disc = b * b - 4 * a * c;
      if (disc < -1e-9) {
        return { latex: `${v} \\in \\varnothing`, reason: "אין פתרון ממשי (Δ < 0)" };
      }
      if (Math.abs(disc) < 1e-9) {
        return {
          latex: `${v} = ${formatExactFraction(-b, 2 * a)}`,
          reason: "נוסחת השורשים (Δ = 0)",
        };
      }
      const s = Math.sqrt(disc);
      const r1 = (-b - s) / (2 * a);
      const r2 = (-b + s) / (2 * a);
      const [lo, hi] = r1 <= r2 ? [r1, r2] : [r2, r1];
      return {
        latex: `${v}_1 \\approx ${Number(lo.toFixed(4))},\\; ${v}_2 \\approx ${Number(hi.toFixed(4))}`,
        reason: "נוסחת השורשים",
      };
    }

    a = Math.round(a);
    b = Math.round(b);
    c = Math.round(c);
    if (a < 0) {
      a = -a;
      b = -b;
      c = -c;
    }
    const g = gcd(gcd(a, b), c);
    a /= g;
    b /= g;
    c /= g;

    const disc = b * b - 4 * a * c;
    if (disc < 0) {
      return {
        latex: `\\Delta = ${disc} < 0 \\Rightarrow ${v} \\in \\varnothing`,
        reason: "אין פתרון ממשי",
      };
    }
    if (disc === 0) {
      return {
        latex: `${v} = ${formatExactFraction(-b, 2 * a)}`,
        reason: "נוסחת השורשים (פתרון יחיד)",
      };
    }
    const sqrtInt = Math.round(Math.sqrt(disc));
    if (sqrtInt * sqrtInt === disc) {
      const r1 = formatExactFraction(-b - sqrtInt, 2 * a);
      const r2 = formatExactFraction(-b + sqrtInt, 2 * a);
      const v1 = (-b - sqrtInt) / (2 * a);
      const v2 = (-b + sqrtInt) / (2 * a);
      const [first, second] = v1 <= v2 ? [r1, r2] : [r2, r1];
      return {
        latex: `${v}_1 = ${first},\\; ${v}_2 = ${second}`,
        reason: "נוסחת השורשים",
      };
    }

    // Exact simplified radical: (-b ± outside*sqrt(inside)) / (2a)
    const { outside, inside } = simplifySqrtInt(disc);
    const den = 2 * a;
    const com = gcd(gcd(Math.abs(b), outside), den);
    const nb = -b / com;
    const no = outside / com;
    const nd = den / com;
    const radical = no === 1 ? `\\sqrt{${inside}}` : `${no}\\sqrt{${inside}}`;

    if (nd === 1) {
      if (nb === 0) return { latex: `${v}_{1,2} = \\pm ${radical}`, reason: "נוסחת השורשים" };
      return { latex: `${v}_{1,2} = ${nb} \\pm ${radical}`, reason: "נוסחת השורשים" };
    }
    if (nb === 0) {
      return {
        latex: `${v}_{1,2} = \\pm \\frac{${radical}}{${nd}}`,
        reason: "נוסחת השורשים",
      };
    }
    return {
      latex: `${v}_{1,2} = \\frac{${nb} \\pm ${radical}}{${nd}}`,
      reason: "נוסחת השורשים",
    };
  }

  return null;
}

/**
 * Expands a single binomial product "(ax + b)(cx + d)" or square "(ax + b)^2"
 * with integer/variable/numeric terms cleanly without eval.
 */
export function expandBinomialPoly(
  rawTerm: string,
  splitTermsFn: (s: string) => string[],
): string | null {
  const cleaned = rawTerm
    .trim()
    .replace(/\\cdot|\\times|·|×/g, "*")
    .replace(/−|–/g, "-")
    .replace(/²/g, "^2")
    .replace(/\\left|\\right/g, "")
    .replace(/\s+/g, "");

  // Case A: k * (A)^2  or  (A)^2
  const sqMatch = cleaned.match(/^([+-]?(?:\d+(?:\.\d+)?)?)\*?\(([^()]+)\)\^2$/);
  if (sqMatch) {
    const [, rawK, inner] = sqMatch;
    const k = rawK === "" || rawK === "+" ? 1 : rawK === "-" ? -1 : Number(rawK);
    const p = parseUnivariatePoly(inner, splitTermsFn);
    if (!Number.isFinite(k) || !p) return null;
    const prod = multiplyPolys(p, p, k);
    return prod ? formatPoly(prod) : null;
  }

  // Case B: k * (A) * (B)  or  (A)(B)
  const prodMatch = cleaned.match(/^([+-]?(?:\d+(?:\.\d+)?)?)\*?\(([^()]+)\)\*?\(([^()]+)\)$/);
  if (prodMatch) {
    const [, rawK, leftInner, rightInner] = prodMatch;
    const k = rawK === "" || rawK === "+" ? 1 : rawK === "-" ? -1 : Number(rawK);
    const pA = parseUnivariatePoly(leftInner, splitTermsFn);
    const pB = parseUnivariatePoly(rightInner, splitTermsFn);
    if (!Number.isFinite(k) || !pA || !pB) return null;
    const hasA = [...pA.coeffs.keys()].some((d) => d > 0);
    const hasB = [...pB.coeffs.keys()].some((d) => d > 0);
    if (hasA && hasB && pA.variable !== pB.variable) return null;
    const prod = multiplyPolys(pA, pB, k);
    return prod ? formatPoly(prod) : null;
  }

  return null;
}

function multiplyPolys(a: PolyCoeffs, b: PolyCoeffs, scale = 1): PolyCoeffs | null {
  const hasA = [...a.coeffs.keys()].some((d) => d > 0);
  const variable = hasA ? a.variable : b.variable;
  const out = new Map<number, number>();
  for (const [d1, c1] of a.coeffs.entries()) {
    for (const [d2, c2] of b.coeffs.entries()) {
      const deg = d1 + d2;
      out.set(deg, (out.get(deg) || 0) + c1 * c2 * scale);
    }
  }
  for (const [d, c] of [...out.entries()]) {
    if (Math.abs(c) < 1e-10) out.delete(d);
  }
  return { variable, coeffs: out };
}
