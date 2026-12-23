import {
  ChartNoAxesCombined,
  Divide,
  FlaskConical,
  LayoutTemplate,
  ListChecks,
  NotebookPen,
  PenTool,
  Radical,
  Sigma,
  SquareEqual,
  X,
} from "lucide-react";
import type { SlashCommandId, SlashCommandItem } from "../lab/smartInput";

const ICON_BY_ID: Record<SlashCommandId, typeof Sigma> = {
  "math-inline": Sigma,
  "math-display": SquareEqual,
  fraction: Divide,
  root: Radical,
  steps: ListChecks,
  sketch: PenTool,
  lab: FlaskConical,
  graph: ChartNoAxesCombined,
  exercise: NotebookPen,
  templates: LayoutTemplate,
};

interface SlashMenuProps {
  open: boolean;
  items: SlashCommandItem[];
  selectedIndex: number;
  x: number;
  y: number;
  sheetMode?: boolean;
  onSelect: (id: SlashCommandId) => void;
  onHover: (index: number) => void;
  onClose?: () => void;
}

export function SlashMenu({
  open,
  items,
  selectedIndex,
  x,
  y,
  sheetMode = false,
  onSelect,
  onHover,
  onClose,
}: SlashMenuProps) {
  if (!open || items.length === 0) return null;

  if (sheetMode) {
    return (
      <div
        className="slash-sheet-backdrop"
        onMouseDown={(e) => {
          if (e.target === e.currentTarget) onClose?.();
        }}
      >
        <div
          className="slash-menu is-sheet"
          role="dialog"
          aria-label="פעולות מהירות"
          data-testid="quick-actions-sheet"
        >
          <div className="slash-sheet-head">
            <span>פעולות מהירות</span>
            <button
              type="button"
              className="drawer-close"
              aria-label="סגירה"
              onClick={() => onClose?.()}
            >
              <X size={18} />
            </button>
          </div>
          <div className="slash-sheet-grid">
            {items.map((item) => {
              const Icon = ICON_BY_ID[item.id];
              return (
                <button
                  key={item.id}
                  type="button"
                  className="slash-sheet-tile"
                  data-testid={`quick-action-${item.id}`}
                  onPointerDown={(e) => e.preventDefault()}
                  onClick={() => onSelect(item.id)}
                >
                  <span className="slash-menu-icon">
                    <Icon size={18} />
                  </span>
                  <span className="slash-menu-label">{item.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  const vw = typeof window !== "undefined" ? window.innerWidth : 1024;
  const vh = typeof window !== "undefined" ? window.innerHeight : 768;
  const menuWidth = 264;
  const estHeight = Math.min(items.length * 42 + 16, 320);
  const left = Math.max(12, Math.min(vw - menuWidth - 12, x - menuWidth + 24));
  const top = y + estHeight + 16 > vh ? Math.max(12, y - estHeight - 10) : y + 10;

  return (
    <div
      className="slash-menu"
      role="listbox"
      aria-label="פקודות מהירות"
      data-testid="slash-menu"
      style={{ left, top }}
    >
      {items.map((item, idx) => {
        const Icon = ICON_BY_ID[item.id];
        return (
          <button
            key={item.id}
            type="button"
            role="option"
            aria-selected={idx === selectedIndex}
            className={idx === selectedIndex ? "active" : ""}
            onMouseEnter={() => onHover(idx)}
            onMouseDown={(e) => {
              e.preventDefault();
              onSelect(item.id);
            }}
          >
            <span className="slash-menu-icon">
              <Icon size={16} />
            </span>
            <span className="slash-menu-label">{item.label}</span>
            <kbd className="slash-menu-hint">{item.hint}</kbd>
          </button>
        );
      })}
    </div>
  );
}
