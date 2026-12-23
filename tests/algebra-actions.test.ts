import { describe, expect, it } from "vitest";
import {
  applyBothSides,
  clearDenominators,
  crossMultiply,
  distributeParens,
  evaluateArithmetic,
  extractVariables,
  factorExpression,
  getSmartSuggestions,
  invertBothSides,
  isolateVariable,
  listEquationTerms,
  moveAllToLeft,
  moveTermAcrossSides,
  negateBothSides,
  simplifyLikeTerms,
  solveEquation,
  splitRelation,
  substituteVariables,
  swapSides,
} from "../src/lab/algebraActions";

describe("algebraActions comprehensive engine", () => {
  it("lists and moves top-level terms across equations and inequalities", () => {
    const terms = listEquationTerms("2x + 6 = 14");
    expect(terms.map((t) => `${t.side}:${t.label}`)).toEqual([
      "left:2x",
      "left:6",
      "right:14",
    ]);

    expect(moveTermAcrossSides("2x + 6 = 14", "left", 1)).toEqual({
      latex: "2x = 14 - 6",
      reason: "העברת אגפים",
    });

    expect(swapSides("y = 2x + 1")).toEqual({
      latex: "2x + 1 = y",
      reason: "החלפת אגפים",
    });

    expect(swapSides("2x < 10")).toEqual({
      latex: "10 > 2x",
      reason: "החלפת אגפים והיפוך סימן",
    });

    expect(moveAllToLeft("x^2 + 2x = 8")).toEqual({
      latex: "x^2 + 2x - 8 = 0",
      reason: "העברת אגפים",
    });
    expect(moveAllToLeft("x^2 - 4 = 0")).toBeNull();

    expect(splitRelation("-2x + 6 <= 14")).toEqual({
      left: "-2x + 6",
      op: "\\le",
      right: "14",
    });
  });

  it("distributes single factors, right-side factors, FOIL, and binomial squares", () => {
    expect(distributeParens("2(x + 3) = 14")?.latex).toBe("2x + 6 = 14");
    expect(distributeParens("(x + 3) * 2 = 14")?.latex).toBe("2x + 6 = 14");
    expect(distributeParens("-(x - 4) = 2")?.latex).toBe("-x + 4 = 2");
    expect(distributeParens("(x + 2)(x + 3) = 0")?.latex).toBe("x^2 + 5x + 6 = 0");
    expect(distributeParens("(x - 3)(x + 3)")?.latex).toBe("x^2 - 9");
    expect(distributeParens("(x + 3)^2")?.latex).toBe("x^2 + 6x + 9");
    expect(distributeParens("(2x - 1)^2")?.latex).toBe("4x^2 - 4x + 1");
    expect(distributeParens("2(x + 1)(x - 3) = 0")?.latex).toBe("2x^2 - 4x - 6 = 0");
  });

  it("combines like terms without false positives on formatted LaTeX", () => {
    expect(simplifyLikeTerms("2x + 3x + 6 - 2 = 14")).toEqual({
      latex: "5x + 4 = 14",
      reason: "כינוס איברים",
    });
    expect(simplifyLikeTerms("2x = 14 - 6")).toEqual({
      latex: "2x = 8",
      reason: "כינוס איברים",
    });
    expect(simplifyLikeTerms("F = m \\cdot a")).toBeNull();
  });

  it("factors common factors, difference of squares, perfect squares, and trinomials", () => {
    expect(factorExpression("2x^2 + 6x")?.latex).toBe("2x(x + 3)");
    expect(factorExpression("6x - 9")?.latex).toBe("3(2x - 3)");
    expect(factorExpression("x^2 - 9 = 0")?.latex).toBe("(x - 3)(x + 3) = 0");
    expect(factorExpression("4x^2 - 25")?.latex).toBe("(2x - 5)(2x + 5)");
    expect(factorExpression("x^2 + 6x + 9")?.latex).toBe("(x + 3)^2");
    expect(factorExpression("x^2 - 5x + 6 = 0")?.latex).toBe("(x - 2)(x - 3) = 0");
    expect(factorExpression("2x^2 - 8x + 6 = 0")?.latex).toBe("2(x - 1)(x - 3) = 0");
    expect(factorExpression("2x^2 + 5x + 2")?.latex).toBe("(x + 2)(2x + 1)");
  });

  it("solves factored, linear, and quadratic equations exactly", () => {
    expect(solveEquation("(x - 1)(x - 3) = 0")?.latex).toBe("x_1 = 1,\\; x_2 = 3");
    expect(solveEquation("x(x + 4) = 0")?.latex).toBe("x_1 = -4,\\; x_2 = 0");
    expect(solveEquation("x^2 - 5x + 6 = 0")?.latex).toBe("x_1 = 2,\\; x_2 = 3");
    expect(solveEquation("x^2 - 4x + 1 = 0")?.latex).toBe("x_{1,2} = 2 \\pm \\sqrt{3}");
    expect(solveEquation("x^2 + 1 = 0")?.latex).toContain("\\varnothing");
    expect(solveEquation("x^2 - 4x + 4 = 0")?.latex).toBe("x = 2");
    expect(solveEquation("2x = 5")?.latex).toBe("x = \\frac{5}{2}");
    expect(solveEquation("x = 4")).toBeNull();
  });

  it("handles fractions, LCM denominator clearing, cross multiplication, negate, and invert", () => {
    expect(clearDenominators("\\frac{x}{2} + \\frac{x}{3} = 5")).toEqual({
      latex: "3x + 2x = 30",
      reason: "כפל במכנה משותף (6)",
    });
    expect(clearDenominators("\\frac{x - 1}{4} = \\frac{x + 2}{6}")?.latex).toBe(
      "3(x - 1) = 2(x + 2)",
    );
    expect(crossMultiply("\\frac{x + 1}{3} = \\frac{2x - 1}{5}")?.latex).toBe(
      "5(x + 1) = 3(2x - 1)",
    );
    expect(crossMultiply("\\frac{a}{b} = \\frac{c}{d}")?.latex).toBe(
      "a \\cdot d = c \\cdot b",
    );
    expect(negateBothSides("-x + 2 < 5")?.latex).toBe("x - 2 > -5");
    expect(invertBothSides("\\frac{a}{b} = \\frac{c}{d}")?.latex).toBe(
      "\\frac{b}{a} = \\frac{d}{c}",
    );
  });

  it("applies operations to both sides and flips inequalities on negative mul/div", () => {
    expect(applyBothSides("2x^2 - 8x + 6 = 0", "div", "2")).toEqual({
      latex: "x^2 - 4x + 3 = 0",
      reason: "חילוק שני האגפים ב־2",
    });
    expect(applyBothSides("-2x <= 8", "div", "-2")).toEqual({
      latex: "x \\ge -4",
      reason: "חילוק שני האגפים ב־-2 והיפוך סימן אי־שוויון",
    });
    expect(applyBothSides("x > 3", "mul", "-1")?.latex).toBe("-x < -3");
    expect(applyBothSides("x = 5", "sq")?.latex).toBe("x^2 = 5^2");
    expect(applyBothSides("x^2 = 9", "sqrt")?.latex).toBe(
      "\\sqrt{x^2} = \\pm \\sqrt{9}",
    );
  });

  it("evaluates numeric arithmetic and substitutes variables safely", () => {
    expect(evaluateArithmetic("14 - 6")?.latex).toBe("8");
    expect(evaluateArithmetic("F = 4 \\cdot 3")?.latex).toBe("F = 12");
    expect(evaluateArithmetic("\\frac{6}{4}")?.latex).toBe("\\frac{3}{2}");
    expect(evaluateArithmetic("(-3)^2")?.latex).toBe("9");
    expect(substituteVariables("F = m \\cdot a", "m = 4, a = 3")?.latex).toBe(
      "F = 4 \\cdot 3",
    );
    expect(substituteVariables("x^2 + 2x", "x = -3")?.latex).toBe(
      "(-3)^2 + 2 \\cdot (-3)",
    );
    expect(substituteVariables("sin(x) + x", "x = 2")?.latex).toBe("sin(2) + 2");
  });

  it("isolates algebra, inequality, and physics formulas cleanly", () => {
    expect(extractVariables("v = v_0 + a * t")).toEqual(["v", "v_0", "a", "t"]);
    expect(extractVariables("sin(x) + 2y = 5")).toEqual(["x", "y"]);

    expect(isolateVariable("2x + 6 = 14", "x")?.latex).toBe("x = 4");
    expect(isolateVariable("2(x + 3) = 14", "x")?.latex).toBe("x = 4");
    expect(isolateVariable("-2x + 6 <= 14", "x")?.latex).toBe("x \\ge -4");
    expect(isolateVariable("F = m * a", "m")?.latex).toBe("m = \\frac{F}{a}");
    expect(isolateVariable("v = v_0 + a * t", "t")?.latex).toBe(
      "t = \\frac{v - v_0}{a}",
    );
    expect(isolateVariable("v = d / t", "d")?.latex).toBe("d = v \\cdot t");
    expect(isolateVariable("v = d / t", "t")?.latex).toBe("t = \\frac{d}{v}");
    expect(isolateVariable("E = \\frac{1}{2} m v^2", "m")?.latex).toBe(
      "m = \\frac{2E}{v^2}",
    );
    expect(isolateVariable("E = \\frac{1}{2} m v^2", "v")?.latex).toBe(
      "v = \\pm \\sqrt{\\frac{2E}{m}}",
    );
    expect(isolateVariable("v^2 = v_0^2 + 2as", "a")?.latex).toBe(
      "a = \\frac{v^2 - v_0^2}{2s}",
    );
    expect(isolateVariable("A = \\pi r^2", "r")?.latex).toBe(
      "r = \\pm \\sqrt{\\frac{A}{\\pi}}",
    );
    expect(isolateVariable("x^2 = 9", "x")?.latex).toBe("x = \\pm 3");
    expect(isolateVariable("\\frac{x + 2}{3} = 5", "x")?.latex).toBe("x = 13");
  });

  it("produces context-aware smart suggestions", () => {
    const sug = getSmartSuggestions("2(x + 3) = 14");
    expect(sug.some((s) => s.id === "dist")).toBe(true);
    const quad = getSmartSuggestions("x^2 - 5x + 6 = 0");
    expect(quad.some((s) => s.id === "factor")).toBe(true);
    expect(quad.some((s) => s.id === "solve")).toBe(true);
    const lin = getSmartSuggestions("2x + 6 = 14");
    expect(lin.some((s) => s.id === "factor")).toBe(false);
    expect(getSmartSuggestions("x = 4").some((s) => s.id === "solve")).toBe(false);
  });
});
