import type { Editor } from "@tiptap/react";
import { TextSelection } from "@tiptap/pm/state";
import {
  editableState,
  type MathState,
  type Sequence,
} from "../math/model";
import { duplicateLineContent } from "../workspace/templates";

export interface DuplicateLineResult {
  insertedPos: number;
  activatedMath: { id: string; state: MathState } | null;
}

/**
 * Duplicates the paragraph containing either the current text selection
 * or the currently active mathExpression node, inserting the fresh copy
 * immediately below with unique mathExpression and tree IDs.
 */
export function duplicateActiveParagraph(
  editor: Editor,
  activeMathId: string | null,
): DuplicateLineResult | null {
  const { state } = editor;
  let targetPos = -1;
  let targetNode = null as ReturnType<typeof state.doc.nodeAt>;

  if (activeMathId) {
    state.doc.descendants((node, pos) => {
      if (targetPos >= 0) return false;
      if (node.type.name === "paragraph") {
        let found = false;
        node.descendants((child) => {
          if (
            child.type.name === "mathExpression" &&
            child.attrs.id === activeMathId
          ) {
            found = true;
            return false;
          }
          return true;
        });
        if (found) {
          targetPos = pos;
          targetNode = node;
          return false;
        }
      }
      return true;
    });
  }

  if (targetPos < 0 || !targetNode) {
    const { $from } = state.selection;
    if ($from.depth >= 1) {
      const candidate = $from.node(1);
      if (candidate.type.name === "paragraph") {
        targetPos = $from.before(1);
        targetNode = candidate;
      }
    }
  }

  if (targetPos < 0 || !targetNode) return null;

  const clonedJson = duplicateLineContent(targetNode.toJSON());
  const pmNode = state.schema.nodeFromJSON(clonedJson);
  const insertAt = targetPos + targetNode.nodeSize;

  let firstMath: { id: string; root: Sequence } | null = null;
  pmNode.descendants((child) => {
    if (!firstMath && child.type.name === "mathExpression" && child.attrs.tree) {
      firstMath = {
        id: String(child.attrs.id),
        root: child.attrs.tree as Sequence,
      };
      return false;
    }
    return true;
  });

  const tr = state.tr.insert(insertAt, pmNode);
  const cursorPos = Math.min(
    tr.doc.content.size,
    insertAt + Math.max(1, pmNode.nodeSize - 1),
  );
  tr.setSelection(TextSelection.near(tr.doc.resolve(cursorPos), -1));
  editor.view.dispatch(tr.scrollIntoView());

  return {
    insertedPos: insertAt,
    activatedMath: firstMath
      ? {
          id: (firstMath as { id: string; root: Sequence }).id,
          state: editableState((firstMath as { id: string; root: Sequence }).root),
        }
      : null,
  };
}
