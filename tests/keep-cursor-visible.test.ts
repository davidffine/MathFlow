import { describe, expect, it } from "vitest";
import {
  computeHorizontalScrollDelta,
  computeScrollDelta,
} from "../src/editor/keepCursorVisible";

describe("keepCursorVisible scroll calculations", () => {
  it("returns 0 when the cursor is already comfortably inside the safe band", () => {
    expect(computeScrollDelta({ top: 200, bottom: 230 }, 100, 600, 24)).toBe(0);
  });

  it("scrolls up when the cursor is hidden behind a sticky header", () => {
    const dy = computeScrollDelta({ top: 80, bottom: 110 }, 100, 600, 24);
    expect(dy).toBeLessThan(0);
    expect(80 - dy).toBe(124); // lands at safeTop + padding
  });

  it("scrolls down when the cursor is hidden behind a bottom keyboard or thumb dock", () => {
    const dy = computeScrollDelta({ top: 560, bottom: 610 }, 100, 600, 24);
    expect(dy).toBeGreaterThan(0);
    expect(610 - dy).toBe(576); // lands at safeBottom - padding
  });

  it("prioritizes the top of a tall element exceeding the visible band", () => {
    const dy = computeScrollDelta({ top: 50, bottom: 900 }, 100, 400, 24);
    expect(dy).toBeLessThan(0);
    expect(50 - dy).toBe(124);
  });

  it("computes horizontal scroll deltas for wide equations inside scrollable containers", () => {
    expect(computeHorizontalScrollDelta({ left: 120, right: 150 }, 0, 300, 20)).toBe(0);
    expect(computeHorizontalScrollDelta({ left: 310, right: 340 }, 0, 300, 20)).toBe(60);
    expect(computeHorizontalScrollDelta({ left: -15, right: 10 }, 0, 300, 20)).toBe(-35);
  });
});
