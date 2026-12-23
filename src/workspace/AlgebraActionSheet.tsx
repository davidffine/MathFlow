import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import katex from "katex";
import {
  ArrowLeftRight,
  Calculator,
  Check,
  Combine,
  Divide,
  Equal,
  FlipVertical2,
  MoveHorizontal,
  Pencil,
  Radical,
  Replace,
  Scissors,
  Sparkles,
  Superscript,
  Undo2,
  UnfoldHorizontal,
  Wand2,
  X,
  Zap,
} from "lucide-react";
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
  type AlgebraStepResult,
  type BothSidesOp,
} from "../lab/algebraActions";
import {
  STEP_MATH_SNIPPETS,
  formatHumanMathForPreview,
  insertAtCursor,
  type StepMathSnippet,
} from "../lab/smartInput";

type AlgTab = "quick" | "sides" | "ops" | "sub";

interface AlgebraActionSheetProps {
  open: boolean;
  equation: string;
  canUndo?: boolean;
  chainCount?: number;
  onClose: () => void;
  onApply: (result: AlgebraStepResult) => void;
  onUndo?: () => void;
  onCommitEdit?: (nextEquation: string) => void;
  onMarkFinal?: () => void;
}

const OP_LABELS: Record<Exclude<BothSidesOp, "sq" | "sqrt">, string> = {
  add: "+",
  sub: "−",
  mul: "×",
  div: "÷",
};

const QUICK_OPERANDS = ["2", "3", "-1", "-2", "a", "x", "t"];

const WORKBENCH_SNIPPETS: StepMathSnippet[] = [
  ...STEP_MATH_SNIPPETS.slice(0, 6),
  { id: "parens", label: "()", insert: "()", cursorOffset: 1, title: "סוגריים" },
  { id: "eq", label: "=", insert: " = ", title: "שווה" },
  ...STEP_MATH_SNIPPETS.slice(6, 9),
  { id: "pi", label: "π", insert: "\\pi", title: "פאי" },
  { id: "v0", label: "v₀", insert: "v_0", title: "v0" },
];

function miniTex(raw: string, displayMode = false): string {
  const formatted = formatHumanMathForPreview(raw);
  if (!formatted) return "";
  try {
    return katex.renderToString(formatted, {
      displayMode,
      throwOnError: false,
      strict: "ignore",
      trust: false,
      output: "html",
    });
  } catch {
    return raw;
  }
}

function canonEq(raw: string): string {
  return raw
    .trim()
    .replace(/\\cdot|\\times|·|×/g, "*")
    .replace(/−|–/g, "-")
    .replace(/\\leq|≤|<=/g, "\\le")
    .replace(/\\geq|≥|>=/g, "\\ge")
    .replace(/\s+/g, "");
}

export function AlgebraActionSheet({
  open,
  equation,
  canUndo = false,
  chainCount = 0,
  onClose,
  onApply,
  onUndo,
  onCommitEdit,
  onMarkFinal,
}: AlgebraActionSheetProps) {
  const [tab, setTab] = useState<AlgTab>("quick");
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(equation);
  const [bothOp, setBothOp] = useState<Exclude<BothSidesOp, "sq" | "sqrt">>("div");
  const [operand, setOperand] = useState("2");
  const [subInput, setSubInput] = useState("");
  const [lastFeedback, setLastFeedback] = useState<string>("");
  const draftRef = useRef<HTMLInputElement>(null);
  const subRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setDraft(equation);
  }, [equation]);

  useEffect(() => {
    if (!open) {
      setEditing(false);
      setLastFeedback("");
      setTab("quick");
      return;
    }
    if (!equation.trim()) {
      setEditing(true);
      requestAnimationFrame(() => draftRef.current?.focus());
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (editing && equation.trim()) {
          setEditing(false);
          setDraft(equation);
        } else {
          onClose();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, editing, equation, onClose]);

  const activeEq = editing ? draft : equation;
  const rel = useMemo(() => splitRelation(activeEq), [activeEq]);
  const isRelation = rel !== null;
  const terms = useMemo(() => listEquationTerms(activeEq), [activeEq]);
  const vars = useMemo(() => extractVariables(activeEq), [activeEq]);
  const leftTerms = terms.filter((t) => t.side === "left");
  const rightTerms = terms.filter((t) => t.side === "right");

  const canDistribute = useMemo(() => distributeParens(activeEq), [activeEq]);
  const canSimplify = useMemo(() => simplifyLikeTerms(activeEq), [activeEq]);
  const canFactor = useMemo(() => factorExpression(activeEq), [activeEq]);
  const canSolve = useMemo(() => solveEquation(activeEq), [activeEq]);
  const canEval = useMemo(() => evaluateArithmetic(activeEq), [activeEq]);
  const canSwap = useMemo(() => swapSides(activeEq), [activeEq]);
  const canMoveAllLeft = useMemo(() => moveAllToLeft(activeEq), [activeEq]);
  const canClearDen = useMemo(() => clearDenominators(activeEq), [activeEq]);
  const canCross = useMemo(() => crossMultiply(activeEq), [activeEq]);
  const canInvert = useMemo(() => invertBothSides(activeEq), [activeEq]);
  const canNegate = useMemo(() => negateBothSides(activeEq), [activeEq]);
  const smartSuggestions = useMemo(() => getSmartSuggestions(activeEq), [activeEq]);

  const isolatableVars = useMemo(() => {
    const currentCanon = canonEq(activeEq);
    return vars
      .map((v) => ({ v, result: isolateVariable(activeEq, v) }))
      .filter(
        (item): item is { v: string; result: AlgebraStepResult } =>
          item.result !== null && canonEq(item.result.latex) !== currentCanon,
      );
  }, [activeEq, vars]);

  if (!open) return null;

  function commitDraftIfNeeded(): string {
    const trimmed = draft.trim();
    if (editing && trimmed && trimmed !== equation.trim()) {
      onCommitEdit?.(trimmed);
      setLastFeedback("");
      setEditing(false);
    }
    return editing ? trimmed : equation.trim();
  }

  function applyStep(result: AlgebraStepResult | null) {
    if (!result) return;
    if (editing) {
      commitDraftIfNeeded();
      setEditing(false);
    }
    onApply(result);
    setLastFeedback(result.reason);
  }

  function insertWorkbenchSnippet(snippet: StepMathSnippet) {
    const el = draftRef.current;
    const start = el?.selectionStart ?? draft.length;
    const end = el?.selectionEnd ?? draft.length;
    const { value, cursor } = insertAtCursor(
      draft,
      start,
      end,
      snippet.insert,
      snippet.cursorOffset,
    );
    setDraft(value);
    requestAnimationFrame(() => {
      el?.focus();
      el?.setSelectionRange(cursor, cursor);
    });
  }

  function appendSubVar(varName: string) {
    const base = subInput.trim();
    const sep = base && !base.endsWith(",") && !base.endsWith(";") ? ", " : "";
    const next = `${base}${sep}${varName} = `;
    setSubInput(next);
    requestAnimationFrame(() => {
      subRef.current?.focus();
      subRef.current?.setSelectionRange(next.length, next.length);
    });
  }

  const subPreview = subInput.trim()
    ? substituteVariables(activeEq, subInput)
    : null;

  return createPortal(
    <div
      className="algebra-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="algebra-sheet is-workbench"
        role="dialog"
        aria-modal="true"
        aria-label="מעבדת פעולות אלגבריות"
        data-testid="algebra-action-sheet"
      >
        <header className="algebra-sheet-head">
          <div className="alg-head-title">
            <Sparkles size={17} />
            <h3>פעולות אלגבריות</h3>
            {chainCount > 0 && (
              <span className="alg-chain-count" data-testid="alg-chain-count">
                {chainCount === 1 ? "שלב 1 נוסף" : `${chainCount} שלבים נוספו`}
              </span>
            )}
          </div>
          <div className="alg-head-actions">
            {canUndo && onUndo && (
              <button
                type="button"
                className="alg-undo-btn"
                data-testid="alg-undo-btn"
                aria-label="בטל פעולה אחרונה"
                title="בטל פעולה אחרונה"
                onClick={() => {
                  onUndo();
                  setLastFeedback("בוטל");
                }}
              >
                <Undo2 size={15} />
                <span>בטל</span>
              </button>
            )}
            <button
              type="button"
              className="drawer-close"
              aria-label="סגירה"
              onClick={onClose}
            >
              <X size={18} />
            </button>
          </div>
        </header>

        <div className={`algebra-preview-wrap${editing ? " is-editing" : ""}`}>
          {editing ? (
            <div className="alg-editor-box">
              <div className="alg-editor-row">
                <input
                  ref={draftRef}
                  type="text"
                  dir="ltr"
                  className="alg-draft-input"
                  data-testid="alg-draft-input"
                  value={draft}
                  placeholder="למשל: 2(x + 3) = 14 או x^2 - 5x + 6 = 0"
                  aria-label="עריכת המשוואה או הביטוי"
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      commitDraftIfNeeded();
                    }
                  }}
                />
                <button
                  type="button"
                  className="primary-btn alg-save-draft-btn"
                  data-testid="alg-save-draft"
                  onClick={() => {
                    commitDraftIfNeeded();
                    setEditing(false);
                  }}
                >
                  אשר
                </button>
              </div>
              <div className="alg-symbol-rail" dir="ltr">
                {WORKBENCH_SNIPPETS.map((sn) => (
                  <button
                    key={sn.id}
                    type="button"
                    title={sn.title}
                    onPointerDown={(e) => e.preventDefault()}
                    onClick={() => insertWorkbenchSnippet(sn)}
                  >
                    {sn.label}
                  </button>
                ))}
              </div>
              {draft.trim() && (
                <div
                  className="alg-live-mini-preview"
                  dir="ltr"
                  dangerouslySetInnerHTML={{ __html: miniTex(draft) }}
                />
              )}
            </div>
          ) : (
            <button
              type="button"
              className="algebra-preview-btn"
              data-testid="alg-edit-toggle"
              title="לחץ לעריכת המשוואה"
              onClick={() => {
                setDraft(equation);
                setEditing(true);
                requestAnimationFrame(() => {
                  draftRef.current?.focus();
                  draftRef.current?.setSelectionRange(
                    equation.length,
                    equation.length,
                  );
                });
              }}
            >
              {activeEq.trim() ? (
                <span
                  dir="ltr"
                  dangerouslySetInnerHTML={{ __html: miniTex(activeEq) }}
                />
              ) : (
                <span className="alg-empty-prompt">לחצו כדי להקליד משוואה או ביטוי</span>
              )}
              <Pencil size={14} className="alg-edit-icon" />
            </button>
          )}
        </div>

        {lastFeedback && !editing && (
          <div className="alg-feedback-bar" data-testid="alg-feedback-bar">
            <Check size={13} />
            <span>בוצע: {lastFeedback}</span>
          </div>
        )}

        {smartSuggestions.length > 0 && (
          <div className="alg-smart-bar" role="region" aria-label="הצעות חכמות לשלב הבא">
            <small>
              <Zap size={12} /> מומלץ עכשיו
            </small>
            <div className="alg-smart-chips">
              {smartSuggestions.map((sg) => (
                <button
                  key={sg.id}
                  type="button"
                  data-testid={`alg-smart-${sg.id}`}
                  onClick={() => applyStep(sg.result)}
                >
                  {sg.label}
                </button>
              ))}
            </div>
          </div>
        )}

        <nav className="alg-tabs" role="tablist" aria-label="קטגוריות פעולות">
          <button
            type="button"
            role="tab"
            aria-selected={tab === "quick"}
            className={tab === "quick" ? "active" : ""}
            data-testid="alg-tab-quick"
            onClick={() => setTab("quick")}
          >
            מהיר
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "sides"}
            className={tab === "sides" ? "active" : ""}
            data-testid="alg-tab-sides"
            onClick={() => setTab("sides")}
          >
            אגפים
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "ops"}
            className={tab === "ops" ? "active" : ""}
            data-testid="alg-tab-ops"
            onClick={() => setTab("ops")}
          >
            שברים / פעולות
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "sub"}
            className={tab === "sub" ? "active" : ""}
            data-testid="alg-tab-sub"
            onClick={() => setTab("sub")}
          >
            הצבה
          </button>
        </nav>

        <div className="algebra-scroll">
          {tab === "quick" && (
            <>
              <section className="algebra-section">
                <div className="algebra-grid-actions">
                  <button
                    type="button"
                    disabled={!canDistribute}
                    data-testid="alg-distribute"
                    onClick={() => applyStep(canDistribute)}
                  >
                    <UnfoldHorizontal size={15} />
                    <span>פתח סוגריים</span>
                  </button>
                  <button
                    type="button"
                    disabled={!canSimplify}
                    data-testid="alg-simplify"
                    onClick={() => applyStep(canSimplify)}
                  >
                    <Combine size={15} />
                    <span>כנס איברים</span>
                  </button>
                  <button
                    type="button"
                    disabled={!canFactor}
                    data-testid="alg-factor"
                    onClick={() => applyStep(canFactor)}
                  >
                    <Scissors size={15} />
                    <span>פרק לגורמים</span>
                  </button>
                  <button
                    type="button"
                    disabled={!canSolve}
                    data-testid="alg-solve"
                    onClick={() => applyStep(canSolve)}
                  >
                    <Wand2 size={15} />
                    <span>פתור משוואה</span>
                  </button>
                  <button
                    type="button"
                    disabled={!canEval}
                    data-testid="alg-eval"
                    onClick={() => applyStep(canEval)}
                  >
                    <Calculator size={15} />
                    <span>חשב תוצאה</span>
                  </button>
                  <button
                    type="button"
                    disabled={!canMoveAllLeft}
                    data-testid="alg-move-all-left"
                    onClick={() => applyStep(canMoveAllLeft)}
                  >
                    <Equal size={15} />
                    <span>העבר הכל (= 0)</span>
                  </button>
                </div>
              </section>

              {isRelation && isolatableVars.length > 0 && (
                <section className="algebra-section">
                  <h4>בידוד נעלם / שינוי נושא נוסחה</h4>
                  <div className="algebra-chip-row" dir="ltr">
                    {isolatableVars.map(({ v, result }) => (
                      <button
                        key={v}
                        type="button"
                        className="alg-var-btn"
                        data-testid={`alg-isolate-${v}`}
                        onClick={() => applyStep(result)}
                      >
                        <span
                          dangerouslySetInnerHTML={{ __html: miniTex(`${v} =`) }}
                        />
                      </button>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}

          {tab === "sides" && (
            <>
              {isRelation ? (
                <>
                  {(leftTerms.length > 0 || rightTerms.length > 0) && (
                    <section className="algebra-section">
                      <h4>
                        <MoveHorizontal size={14} /> לחץ על איבר להעברה לאגף השני
                      </h4>
                      <div className="algebra-sides">
                        <div className="algebra-side-block">
                          <small>משמאל לימין</small>
                          <div className="algebra-chip-row" dir="ltr">
                            {leftTerms.map((t) => (
                              <button
                                key={`l-${t.index}`}
                                type="button"
                                className="alg-term-btn"
                                data-testid={`alg-move-left-${t.index}`}
                                onClick={() =>
                                  applyStep(
                                    moveTermAcrossSides(activeEq, "left", t.index),
                                  )
                                }
                              >
                                <span
                                  dangerouslySetInnerHTML={{
                                    __html: miniTex(t.label),
                                  }}
                                />
                              </button>
                            ))}
                          </div>
                        </div>
                        <div className="algebra-side-block">
                          <small>מימין לשמאל</small>
                          <div className="algebra-chip-row" dir="ltr">
                            {rightTerms.map((t) => (
                              <button
                                key={`r-${t.index}`}
                                type="button"
                                className="alg-term-btn"
                                data-testid={`alg-move-right-${t.index}`}
                                onClick={() =>
                                  applyStep(
                                    moveTermAcrossSides(activeEq, "right", t.index),
                                  )
                                }
                              >
                                <span
                                  dangerouslySetInnerHTML={{
                                    __html: miniTex(t.label),
                                  }}
                                />
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    </section>
                  )}

                  <section className="algebra-section">
                    <h4>פעולות על האגפים</h4>
                    <div className="algebra-grid-actions">
                      <button
                        type="button"
                        data-testid="alg-swap"
                        onClick={() => applyStep(canSwap)}
                      >
                        <ArrowLeftRight size={15} />
                        <span>החלף אגפים</span>
                      </button>
                      <button
                        type="button"
                        disabled={!canMoveAllLeft}
                        data-testid="alg-move-all-left-2"
                        onClick={() => applyStep(canMoveAllLeft)}
                      >
                        <Equal size={15} />
                        <span>העבר הכל (= 0)</span>
                      </button>
                      <button
                        type="button"
                        disabled={!canNegate}
                        data-testid="alg-negate"
                        onClick={() => applyStep(canNegate)}
                      >
                        <FlipVertical2 size={15} />
                        <span>כפל ב־(−1)</span>
                      </button>
                      <button
                        type="button"
                        disabled={!canInvert}
                        data-testid="alg-invert"
                        onClick={() => applyStep(canInvert)}
                      >
                        <Divide size={15} />
                        <span>היפוך אגפים</span>
                      </button>
                    </div>
                  </section>
                </>
              ) : (
                <p className="alg-empty-hint">
                  כדי להעביר אגפים כתבו משוואה או אי־שוויון (עם =, &lt;, &gt;, ≤ או ≥).
                </p>
              )}
            </>
          )}

          {tab === "ops" && (
            <>
              {isRelation ? (
                <>
                  <section className="algebra-section">
                    <h4>שברים, חזקות ושורשים</h4>
                    <div className="algebra-grid-actions">
                      <button
                        type="button"
                        disabled={!canClearDen}
                        data-testid="alg-clear-den"
                        onClick={() => applyStep(canClearDen)}
                      >
                        <Divide size={15} />
                        <span>מכנה משותף</span>
                      </button>
                      <button
                        type="button"
                        disabled={!canCross}
                        data-testid="alg-cross-mul"
                        onClick={() => applyStep(canCross)}
                      >
                        <ArrowLeftRight size={15} />
                        <span>כפל בהצלבה</span>
                      </button>
                      <button
                        type="button"
                        data-testid="alg-square"
                        onClick={() => applyStep(applyBothSides(activeEq, "sq"))}
                      >
                        <Superscript size={15} />
                        <span>העלה בריבוע</span>
                      </button>
                      <button
                        type="button"
                        data-testid="alg-sqrt"
                        onClick={() => applyStep(applyBothSides(activeEq, "sqrt"))}
                      >
                        <Radical size={15} />
                        <span>הוצא שורש</span>
                      </button>
                    </div>
                  </section>

                  <section className="algebra-section">
                    <h4>פעולה על שני האגפים</h4>
                    <div className="alg-both-row">
                      <div className="alg-op-switch" role="group" aria-label="בחירת פעולה">
                        {(["add", "sub", "mul", "div"] as const).map((op) => (
                          <button
                            key={op}
                            type="button"
                            className={bothOp === op ? "active" : ""}
                            onClick={() => setBothOp(op)}
                          >
                            {OP_LABELS[op]}
                          </button>
                        ))}
                      </div>
                      <input
                        type="text"
                        dir="ltr"
                        className="alg-operand-input"
                        data-testid="alg-operand-input"
                        value={operand}
                        placeholder="2, a, x"
                        aria-label="ערך לפעולה על שני האגפים"
                        onChange={(e) => setOperand(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && operand.trim()) {
                            e.preventDefault();
                            applyStep(applyBothSides(activeEq, bothOp, operand));
                          }
                        }}
                      />
                      <button
                        type="button"
                        className="primary-btn alg-apply-btn"
                        data-testid="alg-apply-both"
                        disabled={!operand.trim()}
                        onClick={() =>
                          applyStep(applyBothSides(activeEq, bothOp, operand))
                        }
                      >
                        החל
                      </button>
                    </div>
                    <div className="algebra-chip-row compact" dir="ltr">
                      {QUICK_OPERANDS.map((q) => (
                        <button
                          key={q}
                          type="button"
                          className={operand === q ? "active" : ""}
                          onClick={() => setOperand(q)}
                        >
                          {q}
                        </button>
                      ))}
                    </div>
                  </section>
                </>
              ) : (
                <p className="alg-empty-hint">
                  פעולות על שני האגפים זמינות במשוואות ואי־שוויונות.
                </p>
              )}
            </>
          )}

          {tab === "sub" && (
            <section className="algebra-section">
              <h4>
                <Replace size={14} /> הצבת ערכים במשתנים
              </h4>
              {vars.length > 0 && (
                <div className="algebra-chip-row compact" dir="ltr">
                  {vars.map((v) => (
                    <button
                      key={v}
                      type="button"
                      className="alg-var-btn"
                      onClick={() => appendSubVar(v)}
                    >
                      {v} =
                    </button>
                  ))}
                </div>
              )}
              <div className="alg-both-row alg-sub-row">
                <input
                  ref={subRef}
                  type="text"
                  dir="ltr"
                  className="alg-operand-input"
                  data-testid="alg-sub-input"
                  value={subInput}
                  placeholder="למשל: x = 3 או m = 4, a = 3"
                  aria-label="ערכים להצבה"
                  onChange={(e) => setSubInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && subPreview) {
                      e.preventDefault();
                      applyStep(subPreview);
                    }
                  }}
                />
                <button
                  type="button"
                  className="primary-btn alg-apply-btn"
                  data-testid="alg-sub-apply"
                  disabled={!subPreview}
                  onClick={() => applyStep(subPreview)}
                >
                  הצב
                </button>
              </div>
              {subPreview && (
                <div className="alg-sub-preview" dir="ltr">
                  <span
                    dangerouslySetInnerHTML={{
                      __html: miniTex(subPreview.latex),
                    }}
                  />
                </div>
              )}
            </section>
          )}
        </div>

        <footer className="algebra-sheet-foot">
          {onMarkFinal && activeEq.trim() && (
            <button
              type="button"
              className="secondary-btn alg-final-btn"
              data-testid="alg-mark-final"
              onClick={() => {
                onMarkFinal();
                onClose();
              }}
            >
              <Check size={15} />
              <span>סמן כתשובה</span>
            </button>
          )}
          <button
            type="button"
            className="primary-btn alg-done-btn"
            data-testid="alg-done-btn"
            onClick={onClose}
          >
            סיום
          </button>
        </footer>
      </div>
    </div>,
    document.body,
  );
}
