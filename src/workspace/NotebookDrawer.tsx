import { useEffect, useMemo, useState } from "react";
import { BookOpen, Copy, Plus, Search, Trash2, X } from "lucide-react";
import type {
  FlowDocument,
  PaperStyle,
} from "../persistence/PersistenceService";
import { COURSE_PRESETS } from "./templates";

interface NotebookDrawerProps {
  open: boolean;
  docs: FlowDocument[];
  activeId: string;
  onClose: () => void;
  onSelect: (id: string) => void;
  onCreate: (course: string) => void;
  onDuplicate: (doc: FlowDocument) => void;
  onDelete: (id: string) => void;
  onRenameCourse: (id: string, course: string) => void;
}

const PAPER_LABEL: Record<PaperStyle, string> = {
  blank: "חלק",
  grid: "משבצות",
  lined: "שורות",
  dots: "נקודות",
};

function formatDate(ts: number): string {
  if (!ts) return "";
  try {
    return new Intl.DateTimeFormat("he-IL", {
      day: "numeric",
      month: "short",
    }).format(new Date(ts));
  } catch {
    return "";
  }
}

export function NotebookDrawer({
  open,
  docs,
  activeId,
  onClose,
  onSelect,
  onCreate,
  onDuplicate,
  onDelete,
  onRenameCourse,
}: NotebookDrawerProps) {
  const [query, setQuery] = useState("");
  const [courseFilter, setCourseFilter] = useState<string>("all");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [editingCourseId, setEditingCourseId] = useState<string | null>(null);
  const [courseDraft, setCourseDraft] = useState("");

  useEffect(() => {
    if (!open) {
      setConfirmDeleteId(null);
      setEditingCourseId(null);
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const courses = useMemo(() => {
    const found = new Set<string>();
    for (const d of docs) {
      if (d.course?.trim()) found.add(d.course.trim());
    }
    for (const preset of COURSE_PRESETS) {
      if (found.size < 8) found.add(preset);
    }
    return Array.from(found);
  }, [docs]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return docs.filter((doc) => {
      if (courseFilter !== "all" && (doc.course || "").trim() !== courseFilter)
        return false;
      if (!q) return true;
      return (
        (doc.title || "").toLowerCase().includes(q) ||
        (doc.course || "").toLowerCase().includes(q)
      );
    });
  }, [docs, query, courseFilter]);

  if (!open) return null;

  return (
    <div
      className="drawer-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <aside
        className="notebook-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="המחברות שלי"
        data-testid="notebook-drawer"
      >
        <header className="drawer-head">
          <div className="drawer-title">
            <BookOpen size={19} />
            <h2>המחברות שלי</h2>
          </div>
          <button
            type="button"
            className="drawer-close"
            onClick={onClose}
            aria-label="סגירת מגירת המחברות"
          >
            <X size={19} />
          </button>
        </header>

        <div className="drawer-actions">
          <div className="drawer-search">
            <Search size={16} aria-hidden="true" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="חיפוש מחברת או קורס..."
              aria-label="חיפוש מחברת או קורס"
            />
          </div>
          <button
            type="button"
            className="drawer-new-btn"
            data-testid="drawer-new-notebook"
            onClick={() =>
              onCreate(courseFilter === "all" ? "" : courseFilter)
            }
          >
            <Plus size={17} />
            <span>מחברת חדשה</span>
          </button>
        </div>

        <nav className="drawer-courses" aria-label="סינון לפי קורס">
          <button
            type="button"
            className={courseFilter === "all" ? "active" : ""}
            onClick={() => setCourseFilter("all")}
          >
            הכל ({docs.length})
          </button>
          {courses.map((course) => {
            const count = docs.filter(
              (d) => (d.course || "").trim() === course,
            ).length;
            if (!count && courseFilter !== course) return null;
            return (
              <button
                key={course}
                type="button"
                className={courseFilter === course ? "active" : ""}
                onClick={() => setCourseFilter(course)}
              >
                {course} ({count})
              </button>
            );
          })}
        </nav>

        <div className="drawer-list" role="list">
          {filtered.length === 0 ? (
            <div className="drawer-empty">
              <p>לא נמצאו מחברות תואמות.</p>
              <button
                type="button"
                onClick={() => {
                  setQuery("");
                  setCourseFilter("all");
                }}
              >
                הצג את כל המחברות
              </button>
            </div>
          ) : (
            filtered.map((doc) => {
              const isCurrent = doc.id === activeId;
              const isConfirming = confirmDeleteId === doc.id;
              const isEditingCourse = editingCourseId === doc.id;
              const metaParts = [
                doc.course?.trim() || "ללא קורס",
                PAPER_LABEL[doc.paperStyle || "blank"],
                formatDate(doc.updatedAt),
              ].filter(Boolean);

              return (
                <article
                  key={doc.id}
                  role="listitem"
                  className={`notebook-item ${isCurrent ? "is-current" : ""}`}
                >
                  <button
                    type="button"
                    className="notebook-item-main"
                    onClick={() => onSelect(doc.id)}
                  >
                    <strong dir="auto">{doc.title || "מחברת ללא שם"}</strong>
                    <span className="notebook-meta">
                      {metaParts.join(" · ")}
                    </span>
                  </button>

                  {isEditingCourse ? (
                    <form
                      className="notebook-course-edit"
                      onSubmit={(e) => {
                        e.preventDefault();
                        onRenameCourse(doc.id, courseDraft.trim());
                        setEditingCourseId(null);
                      }}
                    >
                      <input
                        type="text"
                        list="course-presets-datalist"
                        value={courseDraft}
                        onChange={(e) => setCourseDraft(e.target.value)}
                        placeholder="שם הקורס"
                        autoFocus
                      />
                      <button type="submit">שמור</button>
                      <button
                        type="button"
                        className="quiet"
                        onClick={() => setEditingCourseId(null)}
                      >
                        ביטול
                      </button>
                    </form>
                  ) : (
                    <div className="notebook-item-tools">
                      <button
                        type="button"
                        className="tool-link"
                        onClick={() => {
                          setCourseDraft(doc.course || "");
                          setEditingCourseId(doc.id);
                          setConfirmDeleteId(null);
                        }}
                      >
                        שיוך לקורס
                      </button>
                      <div className="tool-icons">
                        <button
                          type="button"
                          aria-label={`שכפול ${doc.title || "מחברת"}`}
                          title="שכפול מחברת"
                          onClick={() => onDuplicate(doc)}
                        >
                          <Copy size={15} />
                        </button>
                        {isConfirming ? (
                          <span className="inline-confirm">
                            <button
                              type="button"
                              className="confirm-danger"
                              onClick={() => {
                                onDelete(doc.id);
                                setConfirmDeleteId(null);
                              }}
                            >
                              מחק
                            </button>
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(null)}
                            >
                              ביטול
                            </button>
                          </span>
                        ) : (
                          <button
                            type="button"
                            aria-label={`מחיקת ${doc.title || "מחברת"}`}
                            title="מחיקה"
                            onClick={() => {
                              setConfirmDeleteId(doc.id);
                              setEditingCourseId(null);
                            }}
                          >
                            <Trash2 size={15} />
                          </button>
                        )}
                      </div>
                    </div>
                  )}
                </article>
              );
            })
          )}
        </div>
        <datalist id="course-presets-datalist">
          {COURSE_PRESETS.map((c) => (
            <option key={c} value={c} />
          ))}
        </datalist>
      </aside>
    </div>
  );
}
