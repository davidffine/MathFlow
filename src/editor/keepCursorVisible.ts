export interface VerticalRect {
  top: number;
  bottom: number;
}

export interface HorizontalRect {
  left: number;
  right: number;
}

/**
 * Pure calculation for how many pixels to scroll vertically so `rect`
 * sits comfortably inside `[safeTop, safeBottom]`.
 * Returns 0 if it is already fully visible.
 */
export function computeScrollDelta(
  rect: VerticalRect,
  safeTop: number,
  safeBottom: number,
  padding = 24,
): number {
  const bandHeight = safeBottom - safeTop;
  if (bandHeight <= 0) return 0;

  const effPad = Math.min(padding, Math.max(4, bandHeight * 0.14));
  const minTop = safeTop + effPad;
  const maxBottom = safeBottom - effPad;
  const rectHeight = rect.bottom - rect.top;

  // If the target itself is taller than the visible band, prioritize its top.
  if (rectHeight >= maxBottom - minTop) {
    return rect.top < minTop
      ? rect.top - minTop
      : rect.top > safeTop + effPad * 0.5
        ? rect.top - minTop
        : 0;
  }

  if (rect.top < minTop) {
    return rect.top - minTop;
  }
  if (rect.bottom > maxBottom) {
    return rect.bottom - maxBottom;
  }
  return 0;
}

/**
 * Pure calculation for how many pixels to scroll horizontally so `rect`
 * sits comfortably inside `[safeLeft, safeRight]`.
 */
export function computeHorizontalScrollDelta(
  rect: HorizontalRect,
  safeLeft: number,
  safeRight: number,
  padding = 20,
): number {
  const bandWidth = safeRight - safeLeft;
  if (bandWidth <= 0) return 0;

  const effPad = Math.min(padding, Math.max(4, bandWidth * 0.12));
  const minLeft = safeLeft + effPad;
  const maxRight = safeRight - effPad;

  if (rect.left < minLeft) return rect.left - minLeft;
  if (rect.right > maxRight) return rect.right - maxRight;
  return 0;
}

let userScrolling = false;
let userScrollTimer: ReturnType<typeof setTimeout> | null = null;
let listenersAttached = false;

function markUserScrolling() {
  userScrolling = true;
  if (userScrollTimer) clearTimeout(userScrollTimer);
  userScrollTimer = setTimeout(() => {
    userScrolling = false;
    userScrollTimer = null;
  }, 450);
}

/**
 * Attaches passive listeners once so passive/reactive auto-scroll never fights
 * an active user drag or mouse-wheel scroll.
 */
export function installUserScrollGuard(): () => void {
  if (typeof window === "undefined" || listenersAttached) {
    return () => {};
  }
  listenersAttached = true;
  const onGesture = () => markUserScrolling();
  window.addEventListener("wheel", onGesture, { passive: true });
  window.addEventListener("touchmove", onGesture, { passive: true });
  return () => {
    window.removeEventListener("wheel", onGesture);
    window.removeEventListener("touchmove", onGesture);
    listenersAttached = false;
  };
}

export function isUserActivelyScrolling(): boolean {
  return userScrolling;
}

export function clearUserScrollGuard() {
  userScrolling = false;
  if (userScrollTimer) {
    clearTimeout(userScrollTimer);
    userScrollTimer = null;
  }
}

export function getObstructedBounds(): { safeTop: number; safeBottom: number } {
  const vv = typeof window !== "undefined" ? window.visualViewport : null;
  let safeTop = vv ? vv.offsetTop : 0;
  let safeBottom = vv ? vv.offsetTop + vv.height : window.innerHeight;

  const topSelectors = [".app-header", ".format-toolbar"];
  for (const sel of topSelectors) {
    const el = document.querySelector<HTMLElement>(sel);
    if (!el) continue;
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") continue;
    if (style.position === "sticky" || style.position === "fixed") {
      const r = el.getBoundingClientRect();
      if (r.height > 0 && r.bottom > safeTop && r.top < safeBottom * 0.5) {
        safeTop = Math.max(safeTop, r.bottom);
      }
    }
  }

  const bottomSelectors = [
    ".input-dock",
    ".step-thumb-dock",
    ".selection-actions",
  ];
  for (const sel of bottomSelectors) {
    const el = document.querySelector<HTMLElement>(sel);
    if (!el) continue;
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") continue;
    if (style.position === "fixed" || style.position === "sticky") {
      const r = el.getBoundingClientRect();
      if (r.height > 0 && r.top < safeBottom && r.bottom > safeTop + 40) {
        safeBottom = Math.min(safeBottom, r.top);
      }
    }
  }

  return { safeTop, safeBottom };
}

function scrollHorizontalAncestors(el: Element) {
  let parent = el.parentElement;
  while (parent && parent !== document.body && parent !== document.documentElement) {
    const style = getComputedStyle(parent);
    const canScrollX =
      (style.overflowX === "auto" || style.overflowX === "scroll") &&
      parent.scrollWidth > parent.clientWidth + 2;
    if (canScrollX) {
      const parentRect = parent.getBoundingClientRect();
      const targetRect = el.getBoundingClientRect();
      const dx = computeHorizontalScrollDelta(
        { left: targetRect.left, right: targetRect.right },
        parentRect.left,
        parentRect.right,
        24,
      );
      if (Math.abs(dx) > 1) {
        parent.scrollBy({ left: dx, behavior: "smooth" });
      }
    }
    parent = parent.parentElement;
  }
}

export function ensureRectVisible(
  rect: VerticalRect,
  options: { force?: boolean; padding?: number; behavior?: ScrollBehavior } = {},
) {
  if (typeof window === "undefined") return;
  if (!options.force && userScrolling) return;

  const { safeTop, safeBottom } = getObstructedBounds();
  const dy = computeScrollDelta(rect, safeTop, safeBottom, options.padding ?? 24);
  if (Math.abs(dy) > 2) {
    window.scrollBy({ top: dy, behavior: options.behavior ?? "smooth" });
  }
}

export function ensureElementVisible(
  el: Element | null | undefined,
  options: { force?: boolean; padding?: number; behavior?: ScrollBehavior } = {},
) {
  if (!el) return;
  if (!options.force && userScrolling) return;
  scrollHorizontalAncestors(el);
  const rect = el.getBoundingClientRect();
  if (rect.width === 0 && rect.height === 0) return;
  ensureRectVisible({ top: rect.top, bottom: rect.bottom }, options);
}

/**
 * Finds the current visible cursor in the active Notebook (structural math
 * caret, inline math caret, or active math node) and scrolls it into view.
 */
export function ensureActiveMathCursorVisible(
  options: { force?: boolean; behavior?: ScrollBehavior } = {},
) {
  const caret =
    document.querySelector(".active-math .flow-caret") ||
    document.querySelector(".document-math-caret") ||
    document.querySelector(".active-math");
  if (caret) {
    ensureElementVisible(caret, { ...options, padding: 28 });
    return true;
  }
  return false;
}
