import { describe, expect, it } from "vitest";
import {
  filterSlashCommands,
  formatHumanMathForPreview,
  insertAtCursor,
} from "../src/lab/smartInput";

describe("smart math input helpers", () => {
  it("formats fast shorthand math into clean KaTeX without touching \\text blocks", () => {
    expect(formatHumanMathForPreview("sqrt(x+1) >= 2")).toBe("\\sqrt{x+1} \\ge 2");
    expect(formatHumanMathForPreview("x != 0 => y <= 5")).toBe(
      "x \\ne 0 \\Rightarrow y \\le 5",
    );
    expect(formatHumanMathForPreview("2*x + 1/2")).toBe("2 \\cdot x + \\frac{1}{2}");
    expect(formatHumanMathForPreview("pi * r^2")).toBe("\\pi \\cdot r^2");
    expect(formatHumanMathForPreview("F = 12\\,\\text{m/s}")).toBe(
      "F = 12\\,\\text{m/s}",
    );
  });

  it("handles nested and unclosed sqrt calls safely while typing", () => {
    expect(formatHumanMathForPreview("sqrt(1 + sqrt(x))")).toBe(
      "\\sqrt{1 + \\sqrt{x}}",
    );
    expect(formatHumanMathForPreview("sqrt(x+2")).toBe("\\sqrt{x+2}");
    expect(formatHumanMathForPreview("\\sqrt{x}")).toBe("\\sqrt{x}");
  });

  it("inserts snippets at cursor and wraps selected text cleanly", () => {
    const inserted = insertAtCursor("x + 1", 2, 2, "sqrt()", 5);
    expect(inserted).toEqual({ value: "x sqrt()+ 1", cursor: 7 });

    const wrapped = insertAtCursor("x + 1", 0, 5, "sqrt()", 5);
    expect(wrapped).toEqual({ value: "sqrt(x + 1)", cursor: 10 });

    const frac = insertAtCursor("a", 0, 1, "\\frac{}{}", 6);
    expect(frac).toEqual({ value: "\\frac{a}{}", cursor: 7 });
  });

  it("filters slash commands by Hebrew label or English keyword", () => {
    expect(filterSlashCommands("").length).toBeGreaterThan(5);
    expect(filterSlashCommands("שבר").map((c) => c.id)).toContain("fraction");
    expect(filterSlashCommands("sketch").map((c) => c.id)).toContain("sketch");
    expect(filterSlashCommands("zzznomatch")).toEqual([]);
  });
});
