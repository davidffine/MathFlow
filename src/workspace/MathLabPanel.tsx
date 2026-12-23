import { useEffect, useMemo, useRef, useState } from "react";
import {
  ChartNoAxesCombined,
  FlaskConical,
  ListPlus,
  Plus,
  X,
} from "lucide-react";
import { analyzeExpression, formatNumber } from "../lab/mathLab";
import {
  LAB_MATH_SNIPPETS,
  insertAtCursor,
  type StepMathSnippet,
} from "../lab/smartInput";

interface MathLabPanelProps {
  open: boolean;
  expression: string;
  activeMode?: "notebook" | "steps" | "sketch";
  onChangeExpression: (expr: string) => void;
  onClose: () => void;
  onInsertFormula: (expr: string) => void;
  onInsertToSteps: (expr: string) => void;
  onOpenFullGraph: (expr: string) => void;
}

const LAB_EXAMPLES = [
  "x^2 - 4x + 3",
  "sin(x)",
  "2x + 5 = 11",
  "x^3 - 3x",
];

export function MathLabPanel({
  open,
  expression,
  activeMode = "notebook",
  onChangeExpression,
  onClose,
  onInsertFormula,
  onInsertToSteps,
  onOpenFullGraph,
}: MathLabPanelProps) {
  const [xVal, setXVal] = useState(1);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const raf = requestAnimationFrame(() => {
      const el = inputRef.current;
      if (!el) return;
      el.focus();
      el.select();
    });
    return () => cancelAnimationFrame(raf);
  }, [open]);

  const analysis = useMemo(
    () => analyzeExpression(expression, xVal, -6, 6),
    [expression, xVal],
  );

  const svgPath = useMemo(() => {
    if (!analysis.valid || !analysis.points.length) return "";
    const w = 280;
    const h = 136;
    const xMin = -6;
    const xMax = 6;
    const { yMin, yMax } = analysis;
    const sx = (x: number) => ((x - xMin) / (xMax - xMin)) * w;
    const sy = (y: number) => h - ((y - yMin) / (yMax - yMin)) * h;
    let d = "";
    let penDown = false;
    for (const pt of analysis.points) {
      if (!Number.isFinite(pt.y)) {
        penDown = false;
        continue;
      }
      const py = Math.max(-20, Math.min(h + 20, sy(pt.y)));
      d += `${penDown ? "L" : "M"}${sx(pt.x).toFixed(1)},${py.toFixed(1)} `;
      penDown = true;
    }
    return d.trim();
  }, [analysis]);

  function insertSnippet(snippet: StepMathSnippet) {
    const el = inputRef.current;
    const start = el?.selectionStart ?? expression.length;
    const end = el?.selectionEnd ?? expression.length;
    const { value, cursor } = insertAtCursor(
      expression,
      start,
      end,
      snippet.insert,
      snippet.cursorOffset,
    );
    onChangeExpression(value);
    requestAnimationFrame(() => {
      if (!inputRef.current) return;
      inputRef.current.focus();
      inputRef.current.setSelectionRange(cursor, cursor);
    });
  }

  if (!open) return null;

  const w = 280;
  const h = 136;
  const zeroY =
    analysis.yMin < 0 && analysis.yMax > 0
      ? h - ((0 - analysis.yMin) / (analysis.yMax - analysis.yMin)) * h
      : null;
  const zeroX = w / 2;
  const markerX = ((xVal - -6) / 12) * w;
  const markerY =
    analysis.valueAtX !== null
      ? Math.max(
          4,
          Math.min(
            h - 4,
            h -
              ((analysis.valueAtX - analysis.yMin) /
                (analysis.yMax - analysis.yMin)) *
                h,
          ),
        )
      : null;

  return (
    <aside
      className="math-lab-panel"
      role="region"
      aria-label="מעבדה וטיוטה חיה"
      data-testid="math-lab-panel"
    >
      <header className="lab-head">
        <div>
          <FlaskConical size={17} />
          <h3>מעבדה חיה</h3>
        </div>
        <button
          type="button"
          className="drawer-close"
          onClick={onClose}
          aria-label="סגירת המעבדה"
        >
          <X size={18} />
        </button>
      </header>

      <div className="lab-body">
        <label className="lab-label">
          <span>הקלידו פונקציה, ביטוי או משוואה</span>
          <input
            ref={inputRef}
            type="text"
            dir="ltr"
            data-testid="lab-expr-input"
            value={expression}
            onChange={(e) => onChangeExpression(e.target.value)}
            placeholder="x^2 - 4x + 3"
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.preventDefault();
                onClose();
              } else if (e.key === "Enter" && expression.trim()) {
                e.preventDefault();
                if (e.shiftKey) {
                  if (activeMode === "steps") onInsertFormula(expression.trim());
                  else onInsertToSteps(expression.trim());
                } else {
                  if (activeMode === "steps") onInsertToSteps(expression.trim());
                  else onInsertFormula(expression.trim());
                }
              }
            }}
          />
        </label>

        <div className="lab-snippet-rail" role="group" aria-label="פונקציות מהירות" dir="ltr">
          {LAB_MATH_SNIPPETS.map((s) => (
            <button
              key={s.id}
              type="button"
              title={s.title}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => insertSnippet(s)}
            >
              {s.label}
            </button>
          ))}
        </div>

        <div className="lab-examples">
          {LAB_EXAMPLES.map((ex) => (
            <button
              key={ex}
              type="button"
              dir="ltr"
              onClick={() => {
                onChangeExpression(ex);
                requestAnimationFrame(() => inputRef.current?.focus());
              }}
            >
              {ex}
            </button>
          ))}
        </div>

        {!analysis.valid && expression.trim() && (
          <p className="lab-error">{analysis.error || "בדקו את התחביר"}</p>
        )}

        {analysis.valid && (
          <>
            <div className="lab-plot-box" dir="ltr">
              <svg viewBox={`0 0 ${w} ${h}`} className="lab-svg" aria-label="גרף מקדים">
                {zeroY !== null && (
                  <line x1={0} y1={zeroY} x2={w} y2={zeroY} stroke="#cbd5e1" strokeWidth="1" />
                )}
                <line x1={zeroX} y1={0} x2={zeroX} y2={h} stroke="#cbd5e1" strokeWidth="1" />
                {svgPath && (
                  <path d={svgPath} fill="none" stroke="#1e4ed8" strokeWidth="2.2" />
                )}
                {markerY !== null && (
                  <circle cx={markerX} cy={markerY} r="4.5" fill="#146c43" stroke="#fff" strokeWidth="1.5" />
                )}
              </svg>
            </div>

            <div className="lab-slider-row">
              <span dir="ltr">x = {formatNumber(xVal)}</span>
              <input
                type="range"
                min="-5"
                max="5"
                step="0.25"
                value={xVal}
                aria-label="בחירת ערך x"
                onChange={(e) => setXVal(Number(e.target.value))}
              />
            </div>

            <dl className="lab-stats">
              <div>
                <dt>ערך בנקודה</dt>
                <dd dir="ltr">f({formatNumber(xVal)}) = {formatNumber(analysis.valueAtX)}</dd>
              </div>
              <div>
                <dt>שיפוע (נגזרת מקורבת)</dt>
                <dd dir="ltr">f&apos;({formatNumber(xVal)}) ≈ {formatNumber(analysis.derivativeAtX)}</dd>
              </div>
              <div>
                <dt>שורשים בטווח [−10, 10]</dt>
                <dd dir="ltr">
                  {analysis.roots.length
                    ? analysis.roots.map((r) => formatNumber(r)).join(", ")
                    : "לא נמצאו"}
                </dd>
              </div>
            </dl>
          </>
        )}

        <div className="lab-actions">
          <button
            type="button"
            className="primary-btn"
            disabled={!expression.trim()}
            onClick={() => onInsertFormula(expression.trim())}
            title="הוסף למחברת (Enter)"
          >
            <Plus size={15} />
            <span>הוסף נוסחה למחברת</span>
          </button>
          <button
            type="button"
            className="secondary-btn"
            disabled={!expression.trim()}
            onClick={() => onInsertToSteps(expression.trim())}
            title="שלח ללוח שלבים (Shift+Enter)"
          >
            <ListPlus size={15} />
            <span>שלח ללוח שלבים</span>
          </button>
          <button
            type="button"
            className="secondary-btn"
            onClick={() => onOpenFullGraph(expression.trim())}
          >
            <ChartNoAxesCombined size={15} />
            <span>פתח בגרף מלא</span>
          </button>
        </div>
      </div>
    </aside>
  );
}
