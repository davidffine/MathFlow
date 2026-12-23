import "fake-indexeddb/auto";
import { describe, expect, it } from "vitest";
import { openDB } from "idb";
import {
  PersistenceService,
  signature,
  type FlowDocument,
} from "../src/persistence/PersistenceService";
import {
  EXERCISE_TEMPLATES,
  QUICK_SNIPPETS,
  duplicateLineContent,
  makeMathNodeFromItems,
} from "../src/workspace/templates";
import { renderPdfDocument } from "../src/pdf/PdfRenderer";
import { latex, sequence, uid, type MathNode, type Sequence } from "../src/math/model";

function collectIds(seq: Sequence, out: Set<string>) {
  out.add(seq.id);
  for (const item of seq.items) {
    out.add(item.id);
    if (item.kind === "fraction") {
      collectIds(item.numerator, out);
      collectIds(item.denominator, out);
    } else if (item.kind === "root" || item.kind === "group" || item.kind === "box") {
      collectIds(item.body, out);
    } else if (item.kind === "script") {
      out.add(item.base.id);
      collectIds(item.sup, out);
      collectIds(item.sub, out);
    }
  }
}

describe("Student Studio: multi-course notebooks", () => {
  it("lists, switches, migrates legacy current, and removes notebooks cleanly", async () => {
    // Seed a legacy "current" record without a library prefix.
    const rawDb = await openDB("mathflow", 1, {
      upgrade(db) {
        db.createObjectStore("documents");
        db.createObjectStore("assets");
      },
    });
    const legacyDoc: FlowDocument = {
      schemaVersion: 1,
      id: "legacy-1",
      title: "תרגיל ישן",
      updatedAt: 1000,
      content: { type: "doc", content: [{ type: "paragraph" }] },
    };
    await rawDb.put("documents", legacyDoc, "current");
    rawDb.close();

    const service = new PersistenceService();
    const migrated = await service.list();
    expect(migrated.some((d) => d.id === "legacy-1")).toBe(true);

    const calcDoc: FlowDocument = {
      schemaVersion: 1,
      id: "calc-1",
      title: "חדו״א תרגיל 1",
      course: "חדו״א",
      paperStyle: "grid",
      pageDensity: "compact",
      updatedAt: 2000,
      content: { type: "doc", content: [{ type: "paragraph" }] },
    };
    const physDoc: FlowDocument = {
      schemaVersion: 1,
      id: "phys-1",
      title: "מכניקה 2",
      course: "פיזיקה",
      paperStyle: "dots",
      updatedAt: 3000,
      content: { type: "doc", content: [{ type: "paragraph" }] },
    };
    await service.save(calcDoc);
    await service.save(physDoc);

    const listed = await service.list();
    expect(listed.map((d) => d.id).slice(0, 2)).toEqual(["phys-1", "calc-1"]);
    expect((await service.get("calc-1"))?.course).toBe("חדו״א");

    // Signature changes when page layout metadata changes.
    expect(signature(calcDoc)).not.toBe(
      signature({ ...calcDoc, paperStyle: "lined" }),
    );
    expect(signature(calcDoc)).not.toBe(
      signature({ ...calcDoc, pageDensity: "wide" }),
    );
    expect(signature(calcDoc)).not.toBe(
      signature({ ...calcDoc, course: "פיזיקה" }),
    );

    const switched = await service.setCurrent("calc-1");
    expect(switched?.id).toBe("calc-1");
    expect((await service.load())?.id).toBe("calc-1");

    await service.remove("calc-1");
    const afterRemove = await service.list();
    expect(afterRemove.some((d) => d.id === "calc-1")).toBe(false);
    // Removing active clears "current" so load() falls back to remaining doc.
    expect((await service.load())?.id).toBe("phys-1");
  });
});

describe("Student Studio: templates, snippets & line cloning", () => {
  it("builds valid TipTap docs for every course template with valid math trees", () => {
    expect(EXERCISE_TEMPLATES.length).toBeGreaterThanOrEqual(5);
    for (const tpl of EXERCISE_TEMPLATES) {
      const doc = tpl.build();
      expect(doc.type).toBe("doc");
      expect(Array.isArray(doc.content)).toBe(true);
      expect(doc.content!.length).toBeGreaterThanOrEqual(4);

      const walk = (node: any) => {
        if (node.type === "mathExpression") {
          expect(typeof node.attrs?.id).toBe("string");
          expect(node.attrs?.tree?.items?.length).toBeGreaterThan(0);
          expect(latex(node.attrs.tree)).toBeTruthy();
        }
        if (Array.isArray(node.content)) node.content.forEach(walk);
      };
      walk(doc);
    }
  });

  it("deep-clones a line with fresh mathExpression and nested MathNode IDs", () => {
    const fracNode: MathNode = {
      id: uid(),
      kind: "fraction",
      numerator: sequence([{ id: uid(), kind: "token", latex: "x", role: "operand" }]),
      denominator: sequence([
        {
          id: uid(),
          kind: "script",
          base: { id: uid(), kind: "token", latex: "a", role: "operand" },
          sup: sequence([{ id: uid(), kind: "token", latex: "2", role: "operand" }]),
          sub: sequence(),
        },
      ]),
    };
    const mathJson = makeMathNodeFromItems([fracNode], true, "left");
    const originalLine = {
      type: "paragraph",
      content: [
        { type: "text", text: "שלב: " },
        mathJson,
      ],
    };

    const originalIds = new Set<string>([String(mathJson.attrs?.id)]);
    collectIds(mathJson.attrs?.tree as Sequence, originalIds);

    const clonedLine = duplicateLineContent(originalLine);
    const clonedMath = clonedLine.content?.[1];
    expect(clonedMath?.type).toBe("mathExpression");
    expect(clonedMath?.attrs?.id).not.toBe(mathJson.attrs?.id);
    expect(clonedMath?.attrs?.align).toBe("left");
    expect(clonedMath?.attrs?.latex).toBe(mathJson.attrs?.latex);

    const clonedIds = new Set<string>([String(clonedMath?.attrs?.id)]);
    collectIds(clonedMath?.attrs?.tree as Sequence, clonedIds);

    for (const id of clonedIds) {
      expect(originalIds.has(id)).toBe(false);
    }
  });

  it("provides valid quick snippets with non-empty latex", () => {
    for (const s of QUICK_SNIPPETS) {
      expect(s.latex.trim().length).toBeGreaterThan(0);
      if (s.buildItems) {
        const items = s.buildItems();
        expect(items.length).toBeGreaterThan(0);
        expect(latex(sequence(items)).length).toBeGreaterThan(0);
      }
    }
  });
});

describe("Student Studio: PDF export fidelity", () => {
  it("renders paperStyle, pageDensity, course header, highlights, and display math alignment", async () => {
    const storage = new PersistenceService();
    const doc: FlowDocument = {
      schemaVersion: 1,
      id: "pdf-1",
      title: "סיכום חדו״א",
      course: "חדו״א 1",
      paperStyle: "grid",
      pageDensity: "wide",
      updatedAt: Date.now(),
      content: {
        type: "doc",
        content: [
          {
            type: "paragraph",
            content: [
              {
                type: "text",
                text: "משפט חשוב",
                marks: [{ type: "highlight", attrs: { color: "yellow" } }],
              },
            ],
          },
          {
            type: "paragraph",
            content: [
              {
                type: "mathExpression",
                attrs: {
                  id: "eq-1",
                  latex: "x^2 + 1 = 0",
                  display: true,
                  align: "left",
                },
              },
            ],
          },
        ],
      },
    };
    const html = await renderPdfDocument(doc, storage);
    expect(html).toContain('data-paper="grid"');
    expect(html).toContain('data-density="wide"');
    expect(html).toContain("חדו״א 1");
    expect(html).toContain("flow-highlight-yellow");
    expect(html).toContain("math-align-left");
    expect(html).toContain("text-align:left");
    expect(html).toContain("linear-gradient");
  });
});
