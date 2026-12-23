import { useEffect, useMemo, useRef, useState } from "react";
import katex from "katex";
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Check,
  CheckCircle2,
  Columns2,
  CopyPlus,
  FileOutput,
  FlaskConical,
  Lock,
  Maximize2,
  MessageSquareText,
  Minimize2,
  Plus,
  Rows3,
  Sigma,
  Sparkles,
  Trash2,
} from "lucide-react";
import type {
  StepBlock,
  StepBlockRole,
  StepLayout,
} from "../persistence/PersistenceService";
import { checkStepEquivalence } from "../lab/mathLab";
import {
  STEP_MATH_SNIPPETS,
  formatHumanMathForPreview,
  insertAtCursor,
  type StepMathSnippet,
} from "../lab/smartInput";
import { ensureElementVisible } from "../editor/keepCursorVisible";
import { AlgebraActionSheet } from "./AlgebraActionSheet";
import type { AlgebraStepResult } from "../lab/algebraActions";
import { uid } from "../math/model";

const ROLE_META: Record<StepBlockRole, { label: string; placeholder: string }> =
  {
    given: { label: "נתון / שאלה", placeholder: "למשל: x^2 - 5x + 6 = 0" },
    step: { label: "שלב פתרון", placeholder: "למשל: (x - 2)(x - 3) = 0" },
    note: { label: "טיוטה / עזר", placeholder: "חישוב צדדי, הערה או נוסחת עזר" },
    answer: { label: "תשובה סופית", placeholder: "למשל: x_1 = 2, x_2 = 3" },
  };

const REASON_CHIPS = [
  "העברת אגפים",
  "כינוס איברים",
  "פתיחת סוגריים",
  "כפל במכנה משותף",
  "חילוק",
  "פירוק לגורמים",
  "גזירה",
  "הצבה",
];

const STARTERS: {
  id: string;
  title: string;
  kicker: string;
  preview: string;
  accent: "cobalt" | "emerald" | "amber";
  blocks: Omit<StepBlock, "id">[];
}[] = [
  {
    id: "quad",
    title: "פתרון משוואה ריבועית",
    kicker: "אלגברה · פירוק לגורמים",
    preview: "2x^2 - 8x + 6 = 0",
    accent: "cobalt",
    blocks: [
      { role: "given", latex: "2x^2 - 8x + 6 = 0", reason: "נתון התרגיל" },
      { role: "step", latex: "x^2 - 4x + 3 = 0", reason: "חילוק ב־2" },
      { role: "step", latex: "(x - 1)(x - 3) = 0", reason: "פירוק לגורמים" },
      { role: "answer", latex: "x_1 = 1,\\; x_2 = 3", reason: "פתרון סופי" },
    ],
  },
  {
    id: "linear",
    title: "פתרון משוואה לינארית",
    kicker: "פתיחת סוגריים · בידוד",
    preview: "2(x + 3) = 14",
    accent: "emerald",
    blocks: [
      { role: "given", latex: "2(x + 3) = 14", reason: "נתון" },
      { role: "step", latex: "2x + 6 = 14", reason: "פתיחת סוגריים" },
      { role: "step", latex: "2x = 8", reason: "העברת אגפים" },
      { role: "answer", latex: "x = 4", reason: "חילוק ב־2" },
    ],
  },
  {
    id: "physics",
    title: "כוחות ופיזיקה",
    kicker: "נוסחאות · הצבה · יחידות",
    preview: "F = m \\cdot a",
    accent: "amber",
    blocks: [
      { role: "given", latex: "F = m \\cdot a", reason: "חוק שני של ניוטון" },
      { role: "note", latex: "m = 4\\,\\text{kg},\\; a = 3\\,\\text{m/s}^2", reason: "נתונים ביחידות SI" },
      { role: "step", latex: "F = 4 \\cdot 3", reason: "הצבה" },
      { role: "answer", latex: "F = 12\\,\\text{N}", reason: "תשובה עם יחידות" },
    ],
  },
];

function StarterArt({ id }: { id: string }) {
  if (id === "quad") {
    return (
      <svg className="starter-art" viewBox="0 0 120 48" fill="none" aria-hidden="true">
        <path d="M8 40H112M60 4V44" stroke="currentColor" strokeOpacity="0.16" strokeWidth="1" />
        <path
          d="M16 10 Q60 66 104 10"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
        />
        <circle cx="38" cy="40" r="3.2" fill="currentColor" />
        <circle cx="82" cy="40" r="3.2" fill="currentColor" />
      </svg>
    );
  }
  if (id === "linear") {
    return (
      <svg className="starter-art" viewBox="0 0 120 48" fill="none" aria-hidden="true">
        <path d="M8 38H112M28 6V44" stroke="currentColor" strokeOpacity="0.16" strokeWidth="1" />
        <path d="M12 42L108 8" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
        <circle cx="28" cy="36" r="3" fill="currentColor" />
        <circle cx="79" cy="18" r="3" fill="currentColor" />
      </svg>
    );
  }
  return (
    <svg className="starter-art" viewBox="0 0 120 48" fill="none" aria-hidden="true">
      <rect x="18" y="16" width="28" height="24" rx="5" stroke="currentColor" strokeOpacity="0.45" strokeWidth="2" />
      <path d="M46 28H98M98 28L88 20M98 28L88 36" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10 42H110" stroke="currentColor" strokeOpacity="0.16" strokeWidth="1.2" />
    </svg>
  );
}

function renderLatexHtml(raw: string): string {
  const formatted = formatHumanMathForPreview(raw);
  if (!formatted) return "";
  try {
    return katex.renderToString(formatted, {
      displayMode: true,
      throwOnError: false,
      strict: "ignore",
      trust: false,
      output: "html",
    });
  } catch {
    return formatted;
  }
}

interface StepBoardProps {
  steps: StepBlock[];
  layout: StepLayout;
  onChangeSteps: (next: StepBlock[]) => void;
  onChangeLayout: (layout: StepLayout) => void;
  onSendToLab: (latex: string) => void;
  onExportToNotebook: (steps: StepBlock[]) => void;
}

export function StepBoard({
  steps,
  layout,
  onChangeSteps,
  onChangeLayout,
  onSendToLab,
  onExportToNotebook,
}: StepBoardProps) {
  const [focusedId, setFocusedId] = useState<string | null>(null);
  const [focusedField, setFocusedField] = useState<"latex" | "reason">("latex");
  const [algebraTargetId, setAlgebraTargetId] = useState<string | null>(null);
  const [algebraHistory, setAlgebraHistory] = useState<{ prevId: string; createdId: string }[]>([]);
  const inputRefs = useRef(new Map<string, HTMLInputElement | HTMLTextAreaElement>());
  const reasonRefs = useRef(new Map<string, HTMLInputElement>());
  const pendingFocus = useRef<{ id: string; cursor?: number; field?: "latex" | "reason" } | null>(null);

  useEffect(() => {
    const req = pendingFocus.current;
    if (!req) return;
    pendingFocus.current = null;
    requestAnimationFrame(() => {
      const el =
        req.field === "reason"
          ? reasonRefs.current.get(req.id)
          : inputRefs.current.get(req.id);
      if (!el) return;
      el.focus();
      const pos = req.cursor ?? el.value.length;
      if (typeof el.setSelectionRange === "function") {
        el.setSelectionRange(pos, pos);
      }
      ensureElementVisible(el, { force: true, padding: 20 });
    });
  }, [steps]);

  const equivalenceById = useMemo(() => {
    const map = new Map<string, ReturnType<typeof checkStepEquivalence>>();
    let prevEquation: string | null = null;
    for (const block of steps) {
      if (block.role === "note") continue;
      if (prevEquation !== null && block.latex.trim()) {
        map.set(block.id, checkStepEquivalence(prevEquation, block.latex));
      }
      if (block.latex.trim()) prevEquation = block.latex;
    }
    return map;
  }, [steps]);

  const activeIndex = useMemo(() => {
    if (!steps.length) return -1;
    const found = steps.findIndex((b) => b.id === focusedId);
    return found >= 0 ? found : steps.length - 1;
  }, [steps, focusedId]);
  const activeBlock = activeIndex >= 0 ? steps[activeIndex] : null;

  function focusBlock(id: string, cursor?: number, field: "latex" | "reason" = "latex") {
    setFocusedId(id);
    setFocusedField(field);
    const el =
      field === "reason" ? reasonRefs.current.get(id) : inputRefs.current.get(id);
    if (!el) return;
    el.focus();
    const pos = cursor ?? el.value.length;
    if (typeof el.setSelectionRange === "function") {
      el.setSelectionRange(pos, pos);
    }
    requestAnimationFrame(() =>
      ensureElementVisible(el, { force: true, padding: 20 }),
    );
  }

  function addBlock(role: StepBlockRole, cloneFrom?: string) {
    const lastEq =
      cloneFrom ??
      [...steps]
        .reverse()
        .find((b) => b.role !== "note" && b.latex.trim())?.latex ??
      "";
    const id = uid();
    const block: StepBlock = {
      id,
      role,
      latex: role === "step" ? lastEq : "",
      reason: "",
      width: "full",
    };
    pendingFocus.current = { id, field: "latex" };
    setFocusedId(id);
    setFocusedField("latex");
    onChangeSteps([...steps, block]);
  }

  function updateBlock(id: string, patch: Partial<StepBlock>) {
    onChangeSteps(steps.map((b) => (b.id === id ? { ...b, ...patch } : b)));
  }

  function duplicateAfter(index: number, roleOverride?: StepBlockRole) {
    const src = steps[index];
    if (!src) return;
    const id = uid();
    const copy: StepBlock = {
      ...src,
      id,
      role: roleOverride ?? (src.role === "given" ? "step" : src.role),
      reason: "",
    };
    const next = [...steps];
    next.splice(index + 1, 0, copy);
    pendingFocus.current = { id, field: "latex" };
    setFocusedId(id);
    setFocusedField("latex");
    onChangeSteps(next);
  }

  function moveBlock(index: number, delta: -1 | 1) {
    const target = index + delta;
    if (target < 0 || target >= steps.length) return;
    const next = [...steps];
    const [item] = next.splice(index, 1);
    next.splice(target, 0, item);
    pendingFocus.current = { id: item.id, field: "latex" };
    onChangeSteps(next);
  }

  function removeBlock(id: string, focusNeighbor = false) {
    const idx = steps.findIndex((b) => b.id === id);
    const next = steps.filter((b) => b.id !== id);
    if (focusNeighbor && next.length > 0) {
      const target = next[Math.max(0, idx - 1)];
      if (target) {
        pendingFocus.current = { id: target.id, field: "latex" };
        setFocusedId(target.id);
        setFocusedField("latex");
      }
    }
    onChangeSteps(next);
  }

  function applyStarter(blocks: Omit<StepBlock, "id">[]) {
    const created = blocks.map((b) => ({ ...b, id: uid() }));
    const firstStep = created.find((b) => b.role === "step") ?? created[0];
    if (firstStep) {
      pendingFocus.current = { id: firstStep.id, field: "latex" };
      setFocusedId(firstStep.id);
      setFocusedField("latex");
    }
    onChangeSteps(created);
  }

  function insertSnippetIntoBlock(block: StepBlock, snippet: StepMathSnippet) {
    const el = inputRefs.current.get(block.id);
    const start = el?.selectionStart ?? block.latex.length;
    const end = el?.selectionEnd ?? block.latex.length;
    const { value, cursor } = insertAtCursor(
      block.latex,
      start,
      end,
      snippet.insert,
      snippet.cursorOffset,
    );
    pendingFocus.current = { id: block.id, cursor, field: "latex" };
    setFocusedId(block.id);
    setFocusedField("latex");
    updateBlock(block.id, { latex: value });
  }

  function toggleAnswerRole(block: StepBlock) {
    if (block.role === "note") return;
    updateBlock(block.id, {
      role: block.role === "answer" ? "step" : "answer",
    });
    focusBlock(block.id, undefined, focusedField === "reason" ? "reason" : "latex");
  }

  function toggleFieldFocus(block: StepBlock) {
    if (block.role === "note") {
      focusBlock(block.id, undefined, "latex");
      return;
    }
    if (focusedId === block.id && focusedField === "reason") {
      focusBlock(block.id, undefined, "latex");
    } else {
      focusBlock(block.id, undefined, "reason");
    }
  }

  function renderCard(block: StepBlock, index: number) {
    const meta = ROLE_META[block.role];
    const eqStatus = equivalenceById.get(block.id);
    const rendered = block.role !== "note" ? renderLatexHtml(block.latex) : "";
    const isHalf = block.width === "half";
    const isFocused = focusedId === block.id || (focusedId === null && index === activeIndex);

    return (
      <article
        key={block.id}
        className={`step-card role-${block.role}${isHalf ? " is-half" : ""}${isFocused ? " is-focused" : ""}${eqStatus?.status === "equivalent" ? " is-eq-ok" : ""}`}
        data-testid={`step-card-${block.role}`}
      >
        <span className="step-logic-node" aria-hidden="true" />
        <div className="step-card-head">
          <div className="step-role-switch">
            {block.role === "answer" && (
              <span className="answer-lock-badge" aria-hidden="true">
                <Lock size={13} />
              </span>
            )}
            <select
              aria-label="סוג שלב"
              value={block.role}
              onChange={(e) =>
                updateBlock(block.id, { role: e.target.value as StepBlockRole })
              }
            >
              <option value="given">נתון / שאלה</option>
              <option value="step">שלב פתרון</option>
              <option value="note">טיוטה / עזר</option>
              <option value="answer">תשובה סופית</option>
            </select>
            {eqStatus && eqStatus.status === "equivalent" && (
              <span className="eq-status eq-ok">
                <CheckCircle2 size={14} />
                {eqStatus.message}
              </span>
            )}
            {eqStatus && eqStatus.status === "check" && (
              <span className="eq-status eq-warn">
                <AlertTriangle size={14} />
                {eqStatus.message}
              </span>
            )}
          </div>
          <div className="step-card-tools">
            {block.role !== "note" && (
              <>
                <button
                  type="button"
                  className="step-alg-tool-btn"
                  title="פעולות אלגבריות (בידוד, העברת אגפים, פירוק, משוואות)"
                  aria-label="פעולות אלגבריות"
                  data-testid={`step-algebra-${index}`}
                  tabIndex={-1}
                  onClick={() => {
                    setAlgebraHistory([]);
                    setAlgebraTargetId(block.id);
                  }}
                >
                  <Sparkles size={15} />
                  <span className="step-alg-tool-label">פעולות אלגבריות</span>
                </button>
                {block.latex.trim() && (
                  <button
                    type="button"
                    title="שלח למעבדה / גרף חי"
                    aria-label="שלח למעבדה"
                    tabIndex={-1}
                    onClick={() => onSendToLab(block.latex)}
                  >
                    <FlaskConical size={15} />
                  </button>
                )}
              </>
            )}
            <button
              type="button"
              title={isHalf ? "הרחב לרוחב מלא" : "חצי רוחב"}
              aria-label={isHalf ? "רוחב מלא" : "חצי רוחב"}
              tabIndex={-1}
              onClick={() =>
                updateBlock(block.id, { width: isHalf ? "full" : "half" })
              }
            >
              {isHalf ? <Maximize2 size={14} /> : <Minimize2 size={14} />}
            </button>
            <button
              type="button"
              title="שכפל לשלב הבא"
              aria-label="שכפל שלב"
              tabIndex={-1}
              onClick={() => duplicateAfter(index)}
            >
              <CopyPlus size={15} />
            </button>
            <button
              type="button"
              disabled={index === 0}
              title="הזז למעלה"
              aria-label="הזז למעלה"
              tabIndex={-1}
              onClick={() => moveBlock(index, -1)}
            >
              <ArrowUp size={15} />
            </button>
            <button
              type="button"
              disabled={index === steps.length - 1}
              title="הזז למטה"
              aria-label="הזז למטה"
              tabIndex={-1}
              onClick={() => moveBlock(index, 1)}
            >
              <ArrowDown size={15} />
            </button>
            <button
              type="button"
              title="מחק שלב"
              aria-label="מחק שלב"
              tabIndex={-1}
              onClick={() => removeBlock(block.id, true)}
            >
              <Trash2 size={15} />
            </button>
          </div>
        </div>

        <div className="step-card-body">
          {block.role === "note" ? (
            <textarea
              ref={(el) => {
                if (el) inputRefs.current.set(block.id, el);
                else inputRefs.current.delete(block.id);
              }}
              className="step-note-input"
              value={block.latex}
              placeholder={meta.placeholder}
              rows={2}
              onFocus={() => {
                setFocusedId(block.id);
                setFocusedField("latex");
              }}
              onChange={(e) => updateBlock(block.id, { latex: e.target.value })}
              onKeyDown={(e) => {
                if (e.key === "Backspace" && !block.latex && steps.length > 1) {
                  e.preventDefault();
                  removeBlock(block.id, true);
                } else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                  e.preventDefault();
                  duplicateAfter(index, "step");
                }
              }}
            />
          ) : (
            <>
              <div className="step-math-row">
                <input
                  ref={(el) => {
                    if (el) inputRefs.current.set(block.id, el);
                    else inputRefs.current.delete(block.id);
                  }}
                  type="text"
                  dir="ltr"
                  className="step-latex-input"
                  value={block.latex}
                  placeholder={meta.placeholder}
                  aria-label="נוסחה או משוואה"
                  onFocus={() => {
                    setFocusedId(block.id);
                    setFocusedField("latex");
                  }}
                  onChange={(e) =>
                    updateBlock(block.id, { latex: e.target.value })
                  }
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                      e.preventDefault();
                      toggleAnswerRole(block);
                    } else if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      duplicateAfter(index);
                    } else if (
                      e.key === "Backspace" &&
                      !block.latex &&
                      steps.length > 1
                    ) {
                      e.preventDefault();
                      removeBlock(block.id, true);
                    } else if (e.key === "ArrowDown" && index < steps.length - 1) {
                      e.preventDefault();
                      focusBlock(steps[index + 1].id);
                    } else if (e.key === "ArrowUp" && index > 0) {
                      e.preventDefault();
                      focusBlock(steps[index - 1].id);
                    } else if (e.key === "Tab" && !e.shiftKey) {
                      const rEl = reasonRefs.current.get(block.id);
                      if (rEl) {
                        e.preventDefault();
                        focusBlock(block.id, undefined, "reason");
                      }
                    }
                  }}
                />
                <input
                  ref={(el) => {
                    if (el) reasonRefs.current.set(block.id, el);
                    else reasonRefs.current.delete(block.id);
                  }}
                  type="text"
                  className="step-reason-input"
                  value={block.reason}
                  placeholder="נימוק / פעולה (למשל: העברת אגפים)"
                  aria-label="נימוק לשלב"
                  onFocus={() => {
                    setFocusedId(block.id);
                    setFocusedField("reason");
                  }}
                  onChange={(e) =>
                    updateBlock(block.id, { reason: e.target.value })
                  }
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                      e.preventDefault();
                      toggleAnswerRole(block);
                    } else if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      duplicateAfter(index);
                    } else if (
                      e.key === "Tab" &&
                      !e.shiftKey &&
                      index < steps.length - 1
                    ) {
                      e.preventDefault();
                      focusBlock(steps[index + 1].id);
                    } else if (e.key === "Tab" && e.shiftKey) {
                      e.preventDefault();
                      focusBlock(block.id, undefined, "latex");
                    }
                  }}
                />
              </div>

              {focusedId === block.id && (
                <div
                  className="step-snippet-rail"
                  role="group"
                  aria-label="קיצורי סימנים לשלב"
                  dir="ltr"
                >
                  {STEP_MATH_SNIPPETS.map((snippet) => (
                    <button
                      key={snippet.id}
                      type="button"
                      title={snippet.title}
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={() => insertSnippetIntoBlock(block, snippet)}
                    >
                      {snippet.label}
                    </button>
                  ))}
                </div>
              )}

              {rendered && (
                <div
                  className="step-katex-preview"
                  dir="ltr"
                  dangerouslySetInnerHTML={{ __html: rendered }}
                />
              )}
              {block.role === "step" && (
                <div className="step-reason-chips">
                  {REASON_CHIPS.map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      tabIndex={-1}
                      className={block.reason === chip ? "active" : ""}
                      onClick={() => {
                        updateBlock(block.id, {
                          reason: block.reason === chip ? "" : chip,
                        });
                        focusBlock(block.id);
                      }}
                    >
                      {chip}
                    </button>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </article>
    );
  }

  const sideItems = steps
    .map((block, index) => ({ block, index }))
    .filter(({ block }) => block.role === "given" || block.role === "note");
  const flowItems = steps
    .map((block, index) => ({ block, index }))
    .filter(({ block }) => block.role === "step" || block.role === "answer");

  return (
    <section
      className={`step-board${steps.length > 0 ? " has-thumb-dock" : ""}`}
      data-testid="step-board"
      aria-label="לוח שלבי פתרון"
    >
      <header className="step-board-bar">
        <div className="step-board-title">
          <h2>לוח שלבים חי</h2>
          <p className="desktop-only-hint">
            כתבו ברצף: Enter להמשך, Tab לנימוק, Ctrl+Enter לתשובה סופית. קיצורים כמו sqrt, &lt;= ו-!= מומרים אוטומטית.
          </p>
          <p className="mobile-only-hint">
            כתבו ברצף עם הסרגל התחתון — סימנים, מעבר בין שלבים, נימוק, סימון תשובה והמשך בלחיצה אחת.
          </p>
        </div>
        <div className="step-board-controls">
          <div className="layout-switch" role="group" aria-label="פריסת לוח השלבים">
            <button
              type="button"
              className={layout === "stack" ? "active" : ""}
              onClick={() => onChangeLayout("stack")}
              title="כל השלבים ברצף לפי הסדר"
            >
              <Rows3 size={15} />
              <span>לפי סדר</span>
            </button>
            <button
              type="button"
              className={layout === "split" ? "active" : ""}
              onClick={() => onChangeLayout("split")}
              title="מפריד בין נתונים/טיוטות לבין מהלך הפתרון"
            >
              <Columns2 size={15} />
              <span>מופרד</span>
            </button>
          </div>
          {steps.length > 0 && (
            <button
              type="button"
              className="primary-btn"
              data-testid="export-steps-btn"
              onClick={() => onExportToNotebook(steps)}
            >
              <FileOutput size={16} />
              <span>שלב במחברת A4</span>
            </button>
          )}
        </div>
      </header>

      {steps.length === 0 ? (
        <div className="step-empty">
          <div className="step-empty-hero">
            <h3>התחילו שרשרת פתרון נקייה</h3>
            <p>
              בחרו דוגמה חיה כדי לראות בדיקת שקילות ופעולות אלגבריות בלחיצה אחת, או פתחו דף חדש משלכם.
            </p>
          </div>
          <div className="step-starters">
            {STARTERS.map((st) => (
              <button
                key={st.id}
                type="button"
                className={`starter-card accent-${st.accent}`}
                data-testid={`step-starter-${st.id}`}
                onClick={() => applyStarter(st.blocks)}
              >
                <StarterArt id={st.id} />
                <div
                  className="starter-math"
                  dir="ltr"
                  dangerouslySetInnerHTML={{ __html: renderLatexHtml(st.preview) }}
                />
                <strong>{st.title}</strong>
                <span className="starter-meta">
                  {st.kicker} · {st.blocks.length} שלבים
                </span>
              </button>
            ))}
          </div>
          <div className="step-add-row centered">
            <button type="button" className="primary-btn" onClick={() => addBlock("given")}>
              <Plus size={16} />
              <span>התחל מנתון</span>
            </button>
            <button type="button" className="secondary-btn" onClick={() => addBlock("step")}>
              <Plus size={16} />
              <span>שלב פתרון</span>
            </button>
          </div>
        </div>
      ) : (
        <>
          {layout === "split" ? (
            <>
            <p className="split-mode-note">
              מצב מופרד: הנתונים והטיוטות מקובצים יחד, ומהלך הפתרון והתשובה בנפרד (במסך רחב מוצגים זה לצד זה).
            </p>
            <div className="step-split-grid">
              <div className="step-column">
                <h3 className="step-col-head">נתונים וטיוטות ({sideItems.length})</h3>
                <div className="step-cards-list">
                  {sideItems.length === 0 ? (
                    <button
                      type="button"
                      className="col-empty-btn"
                      onClick={() => addBlock("given")}
                    >
                      <Plus size={15} /> הוספת נתון או טיוטה
                    </button>
                  ) : (
                    sideItems.map(({ block, index }) => renderCard(block, index))
                  )}
                </div>
              </div>
              <div className="step-column">
                <h3 className="step-col-head">מהלך הפתרון ({flowItems.length})</h3>
                <div className="step-cards-list">
                  {flowItems.length === 0 ? (
                    <button
                      type="button"
                      className="col-empty-btn"
                      onClick={() => addBlock("step")}
                    >
                      <Plus size={15} /> הוספת שלב פתרון
                    </button>
                  ) : (
                    flowItems.map(({ block, index }) => renderCard(block, index))
                  )}
                </div>
              </div>
            </div>
            </>
          ) : (
            <div className="step-stack-grid">
              {steps.map((block, index) => renderCard(block, index))}
            </div>
          )}

          <div className="step-add-row">
            <button
              type="button"
              className="primary-btn"
              data-testid="add-step-btn"
              onClick={() => addBlock("step")}
            >
              <Plus size={16} />
              <span>שלב הבא (שכפל אחרון)</span>
            </button>
            <button
              type="button"
              className="secondary-btn"
              onClick={() => addBlock("given")}
            >
              <Plus size={15} />
              <span>נתון</span>
            </button>
            <button
              type="button"
              className="secondary-btn"
              onClick={() => addBlock("note")}
            >
              <Plus size={15} />
              <span>טיוטה</span>
            </button>
            <button
              type="button"
              className="secondary-btn"
              onClick={() => addBlock("answer")}
            >
              <Plus size={15} />
              <span>תשובה סופית</span>
            </button>
          </div>
          <p className="step-flow-hints">
            <kbd>Enter</kbd> שלב הבא · <kbd>Tab</kbd> נימוק ·{" "}
            <kbd>Ctrl+Enter</kbd> תשובה סופית · <kbd>↑↓</kbd> מעבר בין שלבים ·{" "}
            <kbd>Backspace</kbd> בשלב ריק למחיקה
          </p>

          {activeBlock && (
            <div
              className="step-thumb-dock"
              data-testid="step-thumb-dock"
              role="toolbar"
              aria-label="סרגל עבודה מהיר לאגודל"
            >
              {activeBlock.role !== "note" && (
                <div
                  className="thumb-snippet-row"
                  role="group"
                  aria-label="סימנים מהירים"
                  dir="ltr"
                >
                  {STEP_MATH_SNIPPETS.map((snippet) => (
                    <button
                      key={snippet.id}
                      type="button"
                      title={snippet.title}
                      onPointerDown={(e) => e.preventDefault()}
                      onClick={() => insertSnippetIntoBlock(activeBlock, snippet)}
                    >
                      {snippet.label}
                    </button>
                  ))}
                </div>
              )}
              <div className="thumb-action-row">
                <button
                  type="button"
                  className="thumb-icon-btn"
                  aria-label="שלב קודם"
                  disabled={activeIndex <= 0}
                  onPointerDown={(e) => e.preventDefault()}
                  onClick={() => {
                    if (activeIndex > 0) focusBlock(steps[activeIndex - 1].id);
                  }}
                >
                  <ArrowUp size={18} />
                </button>
                <button
                  type="button"
                  className="thumb-icon-btn"
                  aria-label="שלב הבא"
                  disabled={activeIndex >= steps.length - 1}
                  onPointerDown={(e) => e.preventDefault()}
                  onClick={() => {
                    if (activeIndex < steps.length - 1)
                      focusBlock(steps[activeIndex + 1].id);
                  }}
                >
                  <ArrowDown size={18} />
                </button>
                {activeBlock.role !== "note" && (
                  <>
                    <button
                      type="button"
                      className="thumb-alg-btn"
                      data-testid="thumb-algebra-btn"
                      aria-label="פעולות אלגבריות"
                      title="בידוד, העברת אגפים, פירוק, משוואות"
                      onPointerDown={(e) => e.preventDefault()}
                      onClick={() => {
                        setAlgebraHistory([]);
                        setAlgebraTargetId(activeBlock.id);
                      }}
                    >
                      <Sparkles size={17} />
                    </button>
                    <button
                      type="button"
                      className={`thumb-text-btn${focusedField === "reason" ? " active" : ""}`}
                      data-testid="thumb-toggle-field"
                      aria-label={focusedField === "reason" ? "עבור לנוסחה" : "עבור לנימוק"}
                      onPointerDown={(e) => e.preventDefault()}
                      onClick={() => toggleFieldFocus(activeBlock)}
                    >
                      {focusedField === "reason" ? (
                        <>
                          <Sigma size={15} />
                          <span>נוסחה</span>
                        </>
                      ) : (
                        <>
                          <MessageSquareText size={15} />
                          <span>נימוק</span>
                        </>
                      )}
                    </button>
                    <button
                      type="button"
                      className={`thumb-text-btn${activeBlock.role === "answer" ? " is-answer" : ""}`}
                      data-testid="thumb-toggle-answer"
                      aria-label="סמן כתשובה סופית"
                      onPointerDown={(e) => e.preventDefault()}
                      onClick={() => toggleAnswerRole(activeBlock)}
                    >
                      <Check size={15} />
                      <span>תשובה</span>
                    </button>
                  </>
                )}
                <button
                  type="button"
                  className="thumb-primary-btn"
                  data-testid="thumb-next-step"
                  aria-label="הוסף שלב הבא"
                  onPointerDown={(e) => e.preventDefault()}
                  onClick={() => duplicateAfter(activeIndex)}
                >
                  <Plus size={16} />
                  <span>הבא</span>
                </button>
              </div>
            </div>
          )}
        </>
      )}

      <AlgebraActionSheet
        open={algebraTargetId !== null}
        equation={steps.find((b) => b.id === algebraTargetId)?.latex || ""}
        canUndo={algebraHistory.length > 0}
        chainCount={algebraHistory.length}
        onClose={() => {
          const target = algebraTargetId;
          setAlgebraTargetId(null);
          setAlgebraHistory([]);
          if (target) {
            requestAnimationFrame(() => focusBlock(target, undefined, "latex"));
          }
        }}
        onCommitEdit={(nextEq) => {
          if (!algebraTargetId) return;
          updateBlock(algebraTargetId, { latex: nextEq });
        }}
        onMarkFinal={() => {
          if (!algebraTargetId) return;
          updateBlock(algebraTargetId, { role: "answer" });
        }}
        onUndo={() => {
          const last = algebraHistory[algebraHistory.length - 1];
          if (!last) return;
          setAlgebraHistory((prev) => prev.slice(0, -1));
          setAlgebraTargetId(last.prevId);
          setFocusedId(last.prevId);
          onChangeSteps(steps.filter((b) => b.id !== last.createdId));
        }}
        onApply={(res: AlgebraStepResult) => {
          const idx = steps.findIndex((b) => b.id === algebraTargetId);
          if (idx === -1 || !algebraTargetId) return;
          const prevId = algebraTargetId;
          const id = uid();
          const newStep: StepBlock = {
            id,
            role: "step",
            latex: res.latex,
            reason: res.reason,
            width: "full",
          };
          const next = [...steps];
          next.splice(idx + 1, 0, newStep);
          setAlgebraHistory((prev) => [...prev, { prevId, createdId: id }]);
          setAlgebraTargetId(id);
          setFocusedId(id);
          setFocusedField("latex");
          onChangeSteps(next);
        }}
      />
    </section>
  );
}
