import { Check, Square } from "lucide-react";
import {
  answerModeLabel,
  nextAnswerMode,
  type FinalAnswerMode,
} from "./finalAnswer";

export function FinalAnswerToggle({
  mode,
  onClick,
}: {
  mode: FinalAnswerMode;
  onClick: () => void;
}) {
  const active = mode !== "off";
  const label = `תשובה סופית: ${answerModeLabel[mode]}. לחצו למעבר למצב ${answerModeLabel[nextAnswerMode(mode)]}`;
  const shortState =
    mode === "off" ? "כבוי" : mode === "line" ? "שורה" : "חלק";
  return (
    <button
      type="button"
      className={`final-toggle${active ? " selected" : ""}`}
      data-answer-mode={mode}
      aria-pressed={active}
      aria-label={label}
      title={label}
      onClick={onClick}
    >
      {active ? (
        <Check size={14} strokeWidth={2.5} aria-hidden="true" />
      ) : (
        <Square size={14} strokeWidth={2} aria-hidden="true" />
      )}
      <span className="answer-toggle-copy">
        <span className="answer-toggle-label">סופית</span>
        <span className="answer-toggle-sep" aria-hidden="true">
          ·
        </span>
        <small>{shortState}</small>
      </span>
    </button>
  );
}
