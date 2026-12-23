import { openDB, type IDBPDatabase } from "idb";
import type { JSONContent } from "@tiptap/react";
import type { ExerciseProfile } from "../exercise/ExerciseProfile";

export type PaperStyle = "blank" | "grid" | "lined" | "dots";
export type PageDensity = "comfortable" | "compact" | "wide";
export type StepBlockRole = "given" | "step" | "note" | "answer";
export type StepLayout = "stack" | "split";

export interface StepBlock {
  id: string;
  role: StepBlockRole;
  latex: string;
  reason: string;
  width?: "full" | "half";
}

export interface FlowDocument {
  schemaVersion: 1;
  id: string;
  title: string;
  updatedAt: number;
  content: JSONContent;
  exerciseProfile?: ExerciseProfile | null;
  course?: string;
  paperStyle?: PaperStyle;
  pageDensity?: PageDensity;
  steps?: StepBlock[];
  stepLayout?: StepLayout;
}

export const signature = (d: FlowDocument) =>
  JSON.stringify(
    {
      title: d.title,
      content: d.content,
      exerciseProfile: d.exerciseProfile,
      course: d.course || "",
      paperStyle: d.paperStyle || "blank",
      pageDensity: d.pageDensity || "comfortable",
      steps: d.steps || [],
      stepLayout: d.stepLayout || "stack",
    },
    (key, value) => (key === "tree" ? undefined : value),
  );

const CURRENT_KEY = "current";
const LIBRARY_PREFIX = "doc:";

export class PersistenceService {
  private db: Promise<IDBPDatabase> = openDB("mathflow", 1, {
    upgrade(db) {
      db.createObjectStore("documents");
      db.createObjectStore("assets");
    },
  });
  private queue: Promise<void> = Promise.resolve();

  async load(): Promise<FlowDocument | undefined> {
    const db = await this.db;
    const current: FlowDocument | undefined = await db.get(
      "documents",
      CURRENT_KEY,
    );
    if (current) return current;
    const docs = await this.list();
    return docs[0];
  }

  save(doc: FlowDocument): Promise<void> {
    const snapshot = structuredClone(doc);
    this.queue = this.queue
      .catch(() => {})
      .then(async () => {
        const db = await this.db;
        const tx = db.transaction("documents", "readwrite");
        await tx.store.put(snapshot, CURRENT_KEY);
        await tx.store.put(snapshot, `${LIBRARY_PREFIX}${snapshot.id}`);
        await tx.done;
      });
    return this.queue;
  }

  async list(): Promise<FlowDocument[]> {
    const db = await this.db;
    const keys = await db.getAllKeys("documents");
    const docs: FlowDocument[] = [];
    const seen = new Set<string>();
    for (const key of keys) {
      if (typeof key === "string" && key.startsWith(LIBRARY_PREFIX)) {
        const doc: FlowDocument | undefined = await db.get("documents", key);
        if (doc && doc.id && !seen.has(doc.id)) {
          seen.add(doc.id);
          docs.push(doc);
        }
      }
    }
    const current: FlowDocument | undefined = await db.get(
      "documents",
      CURRENT_KEY,
    );
    if (current && current.id && !seen.has(current.id)) {
      docs.push(current);
      await db.put("documents", current, `${LIBRARY_PREFIX}${current.id}`);
    }
    return docs.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  }

  async get(id: string): Promise<FlowDocument | undefined> {
    const db = await this.db;
    const found: FlowDocument | undefined = await db.get(
      "documents",
      `${LIBRARY_PREFIX}${id}`,
    );
    if (found) return found;
    const current: FlowDocument | undefined = await db.get(
      "documents",
      CURRENT_KEY,
    );
    return current?.id === id ? current : undefined;
  }

  async setCurrent(id: string): Promise<FlowDocument | undefined> {
    const db = await this.db;
    const found = await this.get(id);
    if (!found) return undefined;
    await db.put("documents", structuredClone(found), CURRENT_KEY);
    return found;
  }

  async remove(id: string): Promise<void> {
    this.queue = this.queue
      .catch(() => {})
      .then(async () => {
        const db = await this.db;
        const tx = db.transaction("documents", "readwrite");
        await tx.store.delete(`${LIBRARY_PREFIX}${id}`);
        const current: FlowDocument | undefined = await tx.store.get(
          CURRENT_KEY,
        );
        if (current?.id === id) {
          await tx.store.delete(CURRENT_KEY);
        }
        await tx.done;
      });
    return this.queue;
  }

  async asset(id: string, blob: Blob) {
    return (await this.db).put("assets", blob, id);
  }

  async getAsset(id: string): Promise<Blob | undefined> {
    return (await this.db).get("assets", id);
  }
}
