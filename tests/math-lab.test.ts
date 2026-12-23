import { describe, expect, it } from "vitest";
import {
  analyzeExpression,
  checkStepEquivalence,
  latexToPlainExpr,
} from "../src/lab/mathLab";

describe("MathLab pure engine", () => {
  it("normalizes common LaTeX into safe infix expressions", () => {
    expect(latexToPlainExpr("\\frac{x+1}{2}")).toBe("((x+1)/(2))");
    expect(latexToPlainExpr("2 \\cdot \\sqrt{x} - \\pi")).toBe("2 * sqrt(x) - pi");
    expect(latexToPlainExpr("\\left(x - 1\\right)^{2}")).toBe("(x - 1)^(2)");
  });

  it("verifies equivalent algebraic expressions", () => {
    expect(checkStepEquivalence("2(x + 3)", "2x + 6").status).toBe("equivalent");
    expect(checkStepEquivalence("(x - 2)(x + 2)", "x^2 - 4").status).toBe("equivalent");
    expect(checkStepEquivalence("2(x + 3)", "2x + 5").status).toBe("check");
  });

  it("verifies equivalent equations including scaling both sides", () => {
    expect(checkStepEquivalence("2x^2 - 8x + 6 = 0", "x^2 - 4x + 3 = 0").status).toBe("equivalent");
    expect(checkStepEquivalence("x^2 - 4x + 3 = 0", "(x - 1)(x - 3) = 0").status).toBe("equivalent");
    expect(checkStepEquivalence("2(x + 3) = 14", "2x + 6 = 14").status).toBe("equivalent");
    expect(checkStepEquivalence("2x + 6 = 14", "2x = 8").status).toBe("equivalent");
    expect(checkStepEquivalence("2x = 8", "x = 4").status).toBe("equivalent");
    expect(checkStepEquivalence("2x + 6 = 14", "2x = 20").status).toBe("check");
  });

  it("returns value, derivative, roots, and plot points for valid expressions", () => {
    const res = analyzeExpression("x^2 - 4x + 3", 2);
    expect(res.valid).toBe(true);
    expect(res.valueAtX).toBeCloseTo(-1, 4);
    expect(res.derivativeAtX).toBeCloseTo(0, 2);
    expect(res.roots).toEqual([1, 3]);
    expect(res.points.length).toBeGreaterThan(50);
  });

  it("handles equations gracefully in analysis mode", () => {
    const res = analyzeExpression("2x - 6 = 0", 3);
    expect(res.valid).toBe(true);
    expect(res.valueAtX).toBeCloseTo(0, 4);
    expect(res.roots).toEqual([3]);
  });
});
