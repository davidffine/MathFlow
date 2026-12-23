import { useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  Circle,
  Download,
  Eraser,
  FilePlus2,
  Highlighter,
  Minus,
  PenTool,
  Redo2,
  Square,
  Trash2,
  Undo2,
} from "lucide-react";

type SketchTool = "pen" | "marker" | "eraser" | "line" | "arrow" | "rect" | "circle";
type SketchBg = "blank" | "grid" | "dots" | "axes";

const INK_COLORS_LIGHT = [
  { id: "#142033", label: "דיו" },
  { id: "#1e4ed8", label: "כחול" },
  { id: "#146c43", label: "ירוק" },
  { id: "#b45309", label: "ענבר" },
  { id: "#be123c", label: "אדום" },
];

const INK_COLORS_DARK = [
  { id: "#e2f1ff", label: "דיו" },
  { id: "#22d3ee", label: "ציאן" },
  { id: "#34d399", label: "מנטה" },
  { id: "#fbbf24", label: "ענבר" },
  { id: "#fb7185", label: "קורל" },
];

const WIDTHS = [2, 4, 7];

interface SketchCanvasProps {
  theme?: "light" | "dark";
  onInsertImage: (blob: Blob, alt: string) => Promise<void>;
}

function drawBackground(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  bg: SketchBg,
  isDark: boolean,
) {
  ctx.save();
  ctx.fillStyle = isDark ? "#08101c" : "#ffffff";
  ctx.fillRect(0, 0, w, h);

  if (bg === "grid" || bg === "axes") {
    ctx.strokeStyle = isDark
      ? "rgba(34, 211, 238, 0.1)"
      : "rgba(30, 78, 216, 0.11)";
    ctx.lineWidth = 1;
    const step = 28;
    for (let x = step; x < w; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = step; y < h; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
  } else if (bg === "dots") {
    ctx.fillStyle = isDark
      ? "rgba(34, 211, 238, 0.24)"
      : "rgba(30, 78, 216, 0.25)";
    const step = 24;
    for (let x = step; x < w; x += step) {
      for (let y = step; y < h; y += step) {
        ctx.beginPath();
        ctx.arc(x, y, 1.3, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  if (bg === "axes") {
    const cx = Math.round(w / 2);
    const cy = Math.round(h / 2);
    ctx.strokeStyle = isDark ? "rgba(125, 211, 252, 0.65)" : "#334155";
    ctx.lineWidth = 1.6;
    // x axis
    ctx.beginPath();
    ctx.moveTo(16, cy);
    ctx.lineTo(w - 16, cy);
    ctx.stroke();
    // x arrow
    ctx.beginPath();
    ctx.moveTo(w - 24, cy - 6);
    ctx.lineTo(w - 14, cy);
    ctx.lineTo(w - 24, cy + 6);
    ctx.stroke();
    // y axis
    ctx.beginPath();
    ctx.moveTo(cx, h - 16);
    ctx.lineTo(cx, 16);
    ctx.stroke();
    // y arrow
    ctx.beginPath();
    ctx.moveTo(cx - 6, 24);
    ctx.lineTo(cx, 14);
    ctx.lineTo(cx + 6, 24);
    ctx.stroke();

    ctx.fillStyle = isDark ? "#7dd3fc" : "#334155";
    ctx.font = "italic 16px 'STIX Two Text', serif";
    ctx.fillText("x", w - 20, cy + 20);
    ctx.fillText("y", cx + 12, 22);
  }
  ctx.restore();
}

function drawShape(
  ctx: CanvasRenderingContext2D,
  tool: SketchTool,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  color: string,
  width: number,
) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();

  if (tool === "line" || tool === "arrow") {
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
    ctx.stroke();
    if (tool === "arrow") {
      const angle = Math.atan2(y1 - y0, x1 - x0);
      const len = Math.max(11, width * 3.2);
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(
        x1 - len * Math.cos(angle - Math.PI / 6),
        y1 - len * Math.sin(angle - Math.PI / 6),
      );
      ctx.moveTo(x1, y1);
      ctx.lineTo(
        x1 - len * Math.cos(angle + Math.PI / 6),
        y1 - len * Math.sin(angle + Math.PI / 6),
      );
      ctx.stroke();
    }
  } else if (tool === "rect") {
    ctx.strokeRect(x0, y0, x1 - x0, y1 - y0);
  } else if (tool === "circle") {
    const rx = Math.abs(x1 - x0) / 2;
    const ry = Math.abs(y1 - y0) / 2;
    const cx = (x0 + x1) / 2;
    const cy = (y0 + y1) / 2;
    ctx.ellipse(cx, cy, Math.max(1, rx), Math.max(1, ry), 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();
}

export function SketchCanvas({
  theme = "dark",
  onInsertImage,
}: SketchCanvasProps) {
  const isDark = theme === "dark";
  const inkColors = isDark ? INK_COLORS_DARK : INK_COLORS_LIGHT;
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const overlayRef = useRef<HTMLCanvasElement>(null);
  const [tool, setTool] = useState<SketchTool>("pen");
  const [color, setColor] = useState(isDark ? "#22d3ee" : "#1e4ed8");
  const [strokeWidth, setStrokeWidth] = useState(3);
  const [bg, setBg] = useState<SketchBg>("axes");
  const [canUndo, setCanUndo] = useState(false);
  const [canRedo, setCanRedo] = useState(false);
  const [busy, setBusy] = useState(false);

  const historyRef = useRef<ImageData[]>([]);
  const redoRef = useRef<ImageData[]>([]);
  const drawState = useRef<{
    active: boolean;
    x0: number;
    y0: number;
    lastX: number;
    lastY: number;
  }>({ active: false, x0: 0, y0: 0, lastX: 0, lastY: 0 });

  function getCanvasMetrics() {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    return { w: canvas.width, h: canvas.height };
  }

  function snapshot() {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d", { willReadFrequently: true });
    if (!canvas || !ctx) return;
    historyRef.current.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
    if (historyRef.current.length > 25) historyRef.current.shift();
    redoRef.current = [];
    setCanUndo(historyRef.current.length > 1);
    setCanRedo(false);
  }

  useEffect(() => {
    const canvas = canvasRef.current;
    const overlay = overlayRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !overlay || !wrap) return;
    const rect = wrap.getBoundingClientRect();
    const w = Math.max(320, Math.round(rect.width));
    const h = Math.max(340, Math.min(540, Math.round(window.innerHeight * 0.56)));
    canvas.width = w;
    canvas.height = h;
    overlay.width = w;
    overlay.height = h;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) return;
    drawBackground(ctx, w, h, bg, isDark);
    historyRef.current = [ctx.getImageData(0, 0, w, h)];
    redoRef.current = [];
    setCanUndo(false);
    setCanRedo(false);
  }, []);

  useEffect(() => {
    setColor(isDark ? "#22d3ee" : "#1e4ed8");
    if (historyRef.current.length > 1) return;
    const m = getCanvasMetrics();
    const ctx = canvasRef.current?.getContext("2d", { willReadFrequently: true });
    if (!m || !ctx) return;
    drawBackground(ctx, m.w, m.h, bg, isDark);
    historyRef.current = [ctx.getImageData(0, 0, m.w, m.h)];
  }, [isDark]);

  function changeBg(nextBg: SketchBg) {
    setBg(nextBg);
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d", { willReadFrequently: true });
    if (!canvas || !ctx) return;
    drawBackground(ctx, canvas.width, canvas.height, nextBg, isDark);
    snapshot();
  }

  function getPoint(e: React.PointerEvent<HTMLCanvasElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const sx = e.currentTarget.width / rect.width;
    const sy = e.currentTarget.height / rect.height;
    return {
      x: (e.clientX - rect.left) * sx,
      y: (e.clientY - rect.top) * sy,
    };
  }

  function onPointerDown(e: React.PointerEvent<HTMLCanvasElement>) {
    const p = getPoint(e);
    drawState.current = {
      active: true,
      x0: p.x,
      y0: p.y,
      lastX: p.x,
      lastY: p.y,
    };
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {
      // Ignore synthetic pointers.
    }
  }

  function onPointerMove(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!drawState.current.active) return;
    const p = getPoint(e);
    const canvas = canvasRef.current;
    const overlay = overlayRef.current;
    if (!canvas || !overlay) return;

    if (tool === "pen" || tool === "marker" || tool === "eraser") {
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (!ctx) return;
      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      if (tool === "eraser") {
        ctx.strokeStyle = isDark ? "#08101c" : "#ffffff";
        ctx.lineWidth = strokeWidth * 4.5;
      } else if (tool === "marker") {
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.25;
        ctx.lineWidth = strokeWidth * 4;
      } else {
        ctx.strokeStyle = color;
        ctx.lineWidth = strokeWidth;
      }
      ctx.beginPath();
      ctx.moveTo(drawState.current.lastX, drawState.current.lastY);
      ctx.lineTo(p.x, p.y);
      ctx.stroke();
      ctx.restore();
      drawState.current.lastX = p.x;
      drawState.current.lastY = p.y;
    } else {
      const octx = overlay.getContext("2d", { willReadFrequently: true });
      if (!octx) return;
      octx.clearRect(0, 0, overlay.width, overlay.height);
      drawShape(
        octx,
        tool,
        drawState.current.x0,
        drawState.current.y0,
        p.x,
        p.y,
        color,
        strokeWidth,
      );
    }
  }

  function onPointerUp(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!drawState.current.active) return;
    drawState.current.active = false;
    const p = getPoint(e);
    const canvas = canvasRef.current;
    const overlay = overlayRef.current;
    if (!canvas || !overlay) return;

    if (tool !== "pen" && tool !== "marker" && tool !== "eraser") {
      const octx = overlay.getContext("2d", { willReadFrequently: true });
      octx?.clearRect(0, 0, overlay.width, overlay.height);
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (ctx) {
        drawShape(
          ctx,
          tool,
          drawState.current.x0,
          drawState.current.y0,
          p.x,
          p.y,
          color,
          strokeWidth,
        );
      }
    }
    snapshot();
  }

  function undo() {
    if (historyRef.current.length <= 1) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d", { willReadFrequently: true });
    if (!canvas || !ctx) return;
    const popped = historyRef.current.pop()!;
    redoRef.current.push(popped);
    ctx.putImageData(historyRef.current[historyRef.current.length - 1], 0, 0);
    setCanUndo(historyRef.current.length > 1);
    setCanRedo(true);
  }

  function redo() {
    if (!redoRef.current.length) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d", { willReadFrequently: true });
    if (!canvas || !ctx) return;
    const next = redoRef.current.pop()!;
    historyRef.current.push(next);
    ctx.putImageData(next, 0, 0);
    setCanUndo(true);
    setCanRedo(redoRef.current.length > 0);
  }

  function clearAll() {
    const m = getCanvasMetrics();
    const ctx = canvasRef.current?.getContext("2d");
    if (!m || !ctx) return;
    drawBackground(ctx, m.w, m.h, bg, isDark);
    snapshot();
  }

  function embedToNotebook() {
    const canvas = canvasRef.current;
    if (!canvas || busy) return;
    setBusy(true);
    canvas.toBlob(async (blob) => {
      try {
        if (blob) await onInsertImage(blob, "שרטוט מתמטי");
      } finally {
        setBusy(false);
      }
    }, "image/png");
  }

  function downloadPng() {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const link = document.createElement("a");
    link.download = "mathflow-sketch.png";
    link.href = canvas.toDataURL("image/png");
    link.click();
  }

  const tools: { id: SketchTool; label: string; icon: typeof PenTool }[] = [
    { id: "pen", label: "עט", icon: PenTool },
    { id: "marker", label: "מרקר", icon: Highlighter },
    { id: "line", label: "קו", icon: Minus },
    { id: "arrow", label: "חץ / כוח", icon: ArrowUpRight },
    { id: "rect", label: "מלבן", icon: Square },
    { id: "circle", label: "עיגול", icon: Circle },
    { id: "eraser", label: "מחק", icon: Eraser },
  ];

  return (
    <section className="sketch-workspace" data-testid="sketch-workspace" aria-label="לוח שרטוט חופשי">
      <div className="sketch-toolbar">
        <div className="sketch-tool-group" role="group" aria-label="כלי ציור">
          {tools.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              className={tool === id ? "active" : ""}
              aria-label={label}
              title={label}
              onClick={() => setTool(id)}
            >
              <Icon size={17} />
            </button>
          ))}
        </div>

        <div className="sketch-color-group" role="group" aria-label="צבע דיו">
          {inkColors.map((c) => (
            <button
              key={c.id}
              type="button"
              className={`ink-dot-btn${color === c.id ? " active" : ""}`}
              aria-label={c.label}
              title={c.label}
              onClick={() => setColor(c.id)}
            >
              <span style={{ backgroundColor: c.id }} />
            </button>
          ))}
        </div>

        <div className="sketch-width-group" role="group" aria-label="עובי קו">
          {WIDTHS.map((w) => (
            <button
              key={w}
              type="button"
              className={strokeWidth === w ? "active" : ""}
              onClick={() => setStrokeWidth(w)}
              aria-label={`עובי ${w}`}
            >
              <span style={{ width: w + 4, height: w + 4 }} />
            </button>
          ))}
        </div>

        <div className="sketch-bg-group" role="group" aria-label="רקע שרטוט">
          {(
            [
              ["axes", "צירים"],
              ["grid", "משבצות"],
              ["dots", "נקודות"],
              ["blank", "חלק"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={bg === id ? "active" : ""}
              onClick={() => changeBg(id)}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="sketch-actions">
          <button type="button" onClick={undo} disabled={!canUndo} aria-label="בטל">
            <Undo2 size={16} />
          </button>
          <button type="button" onClick={redo} disabled={!canRedo} aria-label="שחזר">
            <Redo2 size={16} />
          </button>
          <button type="button" onClick={clearAll} aria-label="נקה לוח" title="נקה לוח">
            <Trash2 size={16} />
          </button>
          <button type="button" onClick={downloadPng} aria-label="הורדת PNG" title="הורדה">
            <Download size={16} />
          </button>
          <button
            type="button"
            className="primary-btn"
            data-testid="insert-sketch-btn"
            disabled={busy}
            onClick={embedToNotebook}
          >
            <FilePlus2 size={16} />
            <span>{busy ? "שומר..." : "הטמע במחברת"}</span>
          </button>
        </div>
      </div>

      <div className="sketch-stage" ref={wrapRef}>
        <canvas ref={canvasRef} className="sketch-canvas" />
        <canvas
          ref={overlayRef}
          className="sketch-overlay"
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
        />
      </div>
    </section>
  );
}
