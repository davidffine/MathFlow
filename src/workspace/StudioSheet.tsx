import { useEffect, useMemo, useState } from "react";
import katex from "katex";
import {
  BookTemplate,
  Grid,
  Plus,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import type {
  PageDensity,
  PaperStyle,
} from "../persistence/PersistenceService";
import {
  COURSE_PRESETS,
  DENSITY_OPTIONS,
  EXERCISE_TEMPLATES,
  PAPER_OPTIONS,
  QUICK_SNIPPETS,
  type ExerciseTemplate,
  type QuickSnippet,
} from "./templates";

export type StudioTab = "paper" | "templates" | "snippets";

interface StudioSheetProps {
  open: boolean;
  initialTab?: StudioTab;
  course: string;
  paperStyle: PaperStyle;
  pageDensity: PageDensity;
  customSnippets: QuickSnippet[];
  onClose: () => void;
  onChangeCourse: (course: string) => void;
  onChangePaper: (paper: PaperStyle) => void;
  onChangeDensity: (density: PageDensity) => void;
  onApplyTemplate: (template: ExerciseTemplate, mode: "append" | "new") => void;
  onInsertSnippet: (snippet: QuickSnippet) => void;
  onAddCustomSnippet: (snippet: QuickSnippet) => void;
  onDeleteCustomSnippet: (id: string) => void;
}

function renderMiniLatex(tex: string): string {
  try {
    return katex.renderToString(tex, {
      displayMode: false,
      throwOnError: false,
      strict: "ignore",
      trust: false,
      output: "html",
    });
  } catch {
    return tex;
  }
}

export function StudioSheet({
  open,
  initialTab = "paper",
  course,
  paperStyle,
  pageDensity,
  customSnippets,
  onClose,
  onChangeCourse,
  onChangePaper,
  onChangeDensity,
  onApplyTemplate,
  onInsertSnippet,
  onAddCustomSnippet,
  onDeleteCustomSnippet,
}: StudioSheetProps) {
  const [tab, setTab] = useState<StudioTab>(initialTab);
  const [courseDraft, setCourseDraft] = useState(course);
  const [snippetLabel, setSnippetLabel] = useState("");
  const [snippetLatex, setSnippetLatex] = useState("");
  const [snippetDisplay, setSnippetDisplay] = useState(true);
  const [snippetError, setSnippetError] = useState("");

  useEffect(() => {
    if (open) {
      setTab(initialTab);
      setCourseDraft(course);
      setSnippetError("");
    }
  }, [open, initialTab, course]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const renderedSnippets = useMemo(() => {
    const map = new Map<string, string>();
    for (const s of [...customSnippets, ...QUICK_SNIPPETS]) {
      map.set(s.id, renderMiniLatex(s.latex));
    }
    return map;
  }, [customSnippets]);

  const livePreviewHtml = useMemo(
    () => (snippetLatex.trim() ? renderMiniLatex(snippetLatex.trim()) : ""),
    [snippetLatex],
  );

  if (!open) return null;

  function handleSaveSnippet(e: React.FormEvent) {
    e.preventDefault();
    const label = snippetLabel.trim();
    const latex = snippetLatex.trim();
    if (!label || !latex) {
      setSnippetError("כדאי למלא שם ונוסחה.");
      return;
    }
    onAddCustomSnippet({
      id: `custom-${Date.now()}`,
      label,
      preview: label.slice(0, 6),
      latex,
      display: snippetDisplay,
      category: "שמור",
    });
    setSnippetLabel("");
    setSnippetLatex("");
    setSnippetError("");
  }

  return (
    <div
      className="sheet-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="studio-sheet"
        role="dialog"
        aria-modal="true"
        aria-label="עיצוב הדף, תבניות ונוסחאות מהירות"
        data-testid="studio-sheet"
      >
        <header className="studio-head">
          <h2>סטודיו לדף הפתרון</h2>
          <button
            type="button"
            className="drawer-close"
            onClick={onClose}
            aria-label="סגירה"
          >
            <X size={19} />
          </button>
        </header>

        <nav className="studio-tabs" role="tablist" aria-label="כלי עיצוב ותבניות">
          <button
            type="button"
            role="tab"
            aria-selected={tab === "paper"}
            className={tab === "paper" ? "active" : ""}
            onClick={() => setTab("paper")}
          >
            <Grid size={15} />
            <span>עיצוב הדף</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "templates"}
            className={tab === "templates" ? "active" : ""}
            onClick={() => setTab("templates")}
          >
            <BookTemplate size={15} />
            <span>תבניות</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "snippets"}
            className={tab === "snippets" ? "active" : ""}
            onClick={() => setTab("snippets")}
          >
            <Sparkles size={15} />
            <span>נוסחאות מהירות</span>
          </button>
        </nav>

        <div className="studio-body">
          {tab === "paper" && (
            <div className="studio-section">
              <div className="studio-group">
                <h3>רקע הדף</h3>
                <div className="paper-grid">
                  {PAPER_OPTIONS.map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      data-testid={`paper-option-${opt.id}`}
                      className={`paper-card ${paperStyle === opt.id ? "active" : ""}`}
                      onClick={() => onChangePaper(opt.id)}
                    >
                      <span
                        className={`paper-swatch paper-swatch-${opt.id}`}
                        aria-hidden="true"
                      />
                      <strong>{opt.label}</strong>
                      <small>{opt.hint}</small>
                    </button>
                  ))}
                </div>
              </div>

              <div className="studio-group">
                <h3>פריסה וצפיפות</h3>
                <div className="density-row">
                  {DENSITY_OPTIONS.map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      data-testid={`density-option-${opt.id}`}
                      className={`density-card ${pageDensity === opt.id ? "active" : ""}`}
                      onClick={() => onChangeDensity(opt.id)}
                    >
                      <strong>{opt.label}</strong>
                      <small>{opt.hint}</small>
                    </button>
                  ))}
                </div>
              </div>

              <div className="studio-group">
                <h3>קורס / נושא המחברת</h3>
                <div className="course-picker">
                  {COURSE_PRESETS.map((preset) => (
                    <button
                      key={preset}
                      type="button"
                      className={course === preset ? "active" : ""}
                      onClick={() => {
                        setCourseDraft(preset);
                        onChangeCourse(preset);
                      }}
                    >
                      {preset}
                    </button>
                  ))}
                </div>
                <form
                  className="course-custom-form"
                  onSubmit={(e) => {
                    e.preventDefault();
                    onChangeCourse(courseDraft.trim());
                  }}
                >
                  <input
                    type="text"
                    value={courseDraft}
                    onChange={(e) => setCourseDraft(e.target.value)}
                    placeholder="או הקלידו שם קורס מותאם..."
                    aria-label="שם קורס מותאם"
                  />
                  <button type="submit">עדכון</button>
                </form>
              </div>
            </div>
          )}

          {tab === "templates" && (
            <div className="studio-section">
              <p className="studio-intro">
                בחרו מבנה התחלתי לתרגיל — אפשר לפתוח כמחברת חדשה או להוסיף מתחת לכתיבה הנוכחית.
              </p>
              <div className="template-list">
                {EXERCISE_TEMPLATES.map((tpl) => (
                  <article key={tpl.id} className="template-card">
                    <div className="template-card-head">
                      <span className={`template-mini paper-swatch-${tpl.paperStyle}`} aria-hidden="true" />
                      <div>
                        <strong>{tpl.title}</strong>
                        <span className="template-course">{tpl.course}</span>
                      </div>
                    </div>
                    <p>{tpl.description}</p>
                    <div className="template-actions">
                      <button
                        type="button"
                        className="primary-btn"
                        data-testid={`template-new-${tpl.id}`}
                        onClick={() => onApplyTemplate(tpl, "new")}
                      >
                        מחברת חדשה
                      </button>
                      <button
                        type="button"
                        className="secondary-btn"
                        data-testid={`template-append-${tpl.id}`}
                        onClick={() => onApplyTemplate(tpl, "append")}
                      >
                        הוספה לדף
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}

          {tab === "snippets" && (
            <div className="studio-section">
              {customSnippets.length > 0 && (
                <div className="studio-group">
                  <h3>הנוסחאות השמורות שלי</h3>
                  <div className="snippet-grid">
                    {customSnippets.map((item) => (
                      <div key={item.id} className="snippet-card custom">
                        <button
                          type="button"
                          className="snippet-insert"
                          onClick={() => onInsertSnippet(item)}
                        >
                          <span
                            className="snippet-math"
                            dir="ltr"
                            dangerouslySetInnerHTML={{
                              __html: renderedSnippets.get(item.id) || "",
                            }}
                          />
                          <strong>{item.label}</strong>
                        </button>
                        <button
                          type="button"
                          className="snippet-del"
                          aria-label={`מחיקת ${item.label}`}
                          onClick={() => onDeleteCustomSnippet(item.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="studio-group">
                <h3>הוספה מהירה לדף</h3>
                <div className="snippet-grid">
                  {QUICK_SNIPPETS.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      data-testid={`snippet-${item.id}`}
                      className="snippet-card"
                      onClick={() => onInsertSnippet(item)}
                    >
                      <span
                        className="snippet-math"
                        dir="ltr"
                        dangerouslySetInnerHTML={{
                          __html: renderedSnippets.get(item.id) || "",
                        }}
                      />
                      <strong>{item.label}</strong>
                      <small>{item.category}</small>
                    </button>
                  ))}
                </div>
              </div>

              <div className="studio-group">
                <h3>שמירת נוסחה אישית</h3>
                <form className="snippet-form" onSubmit={handleSaveSnippet}>
                  <input
                    type="text"
                    value={snippetLabel}
                    onChange={(e) => setSnippetLabel(e.target.value)}
                    placeholder="שם קצר (למשל: חוק אוהם)"
                    aria-label="שם הנוסחה"
                  />
                  <input
                    type="text"
                    dir="ltr"
                    value={snippetLatex}
                    onChange={(e) => setSnippetLatex(e.target.value)}
                    placeholder="V = I \cdot R"
                    aria-label="קוד LaTeX לנוסחה"
                    className="mono-input"
                  />
                  {livePreviewHtml && (
                    <div
                      className="snippet-live-preview"
                      dir="ltr"
                      dangerouslySetInnerHTML={{ __html: livePreviewHtml }}
                    />
                  )}
                  <div className="snippet-form-foot">
                    <label className="snippet-check">
                      <input
                        type="checkbox"
                        checked={snippetDisplay}
                        onChange={(e) => setSnippetDisplay(e.target.checked)}
                      />
                      <span>כשורה ממורכזת</span>
                    </label>
                    <button type="submit" className="primary-btn">
                      <Plus size={15} />
                      <span>שמירה</span>
                    </button>
                  </div>
                  {snippetError && (
                    <p className="snippet-error">{snippetError}</p>
                  )}
                </form>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
