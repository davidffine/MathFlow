"""Check and render lesson files.

  mathvideo.sh check  lesson.py [Scene ...]             errors, report and contact sheets; no video, takes seconds
  mathvideo.sh render lesson.py [-q draft|final] [-o out.mp4] [Scene ...]
  -f tall (default, a phone held upright) | wide (a computer screen)
"""
import argparse
import ast
import hashlib
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUALITY = {"draft": (480, 15), "final": (1080, 30)}      # short side of the picture, frames per second


def pixels(short):
    """Width and height in the chosen format."""
    long = round(short * 16 / 9 / 2) * 2
    return (long, short) if os.environ.get("MV_FORMAT") == "wide" else (short, long)


def scenes(path):
    """(name, source that affects it, number of parts) of the top-level Lesson classes in file order. A part is the scene
    itself or a section() inside it; each has a piece of the bar at the top of the screen and a chapter in the video."""
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    names = [c.name for c in classes if not c.name.startswith("_") and any(isinstance(b, ast.FunctionDef) and b.name == "construct" for b in c.body)]
    shared = "".join(ast.get_source_segment(src, n) or "" for n in tree.body if getattr(n, "name", None) not in names)
    parts = {c.name: 1 + sum(isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "section" for n in ast.walk(c)) for c in classes}
    return [(c.name, shared + ast.get_source_segment(src, c), parts[c.name]) for c in classes if c.name in names]


def preload(path):
    """Imports everything slow once; each scene then starts from a fork of this process."""
    import logging
    import warnings
    warnings.filterwarnings("ignore")
    sys.path[:0] = [str(HERE), str(path.parent)]
    import mathvideo                                       # noqa: F401
    from sympy.parsing.latex import parse_latex
    parse_latex("x")
    from manim import logger
    logger.setLevel(logging.ERROR)


def worker(path, name, mode, quality, build, env, log):
    os.environ.update(env)
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    from manim import config
    short, fps = (540, 15) if mode == "check" else QUALITY[quality]
    w, h = pixels(short)
    config.update(dict(pixel_width=w, pixel_height=h, frame_rate=fps, disable_caching=True, progress_bar="none",
                       media_dir=str(build / "media" / name), dry_run=mode == "check", output_file=name))
    from mathvideo.theme import W, H
    config.frame_height, config.frame_width = H, W
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("lesson", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        scene = getattr(mod, name)()
        scene.render()
        if mode != "check":
            out = build / quality / f"{name}.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(scene.renderer.file_writer.movie_file_path, out)
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        at = [f for f in tb if Path(f.filename).resolve() == path]
        where = f"{path.name}:{at[-1].lineno}  {at[-1].line}" if at else ""
        print(f"{type(e).__name__} at {where}\n{e}", file=sys.stderr)
        if type(e).__name__ not in ("LayoutError", "MathError"):
            print("".join(traceback.format_list(tb[-3:])), file=sys.stderr)
        sys.stderr.flush()
        os._exit(1)


def engine_hash():
    h = hashlib.sha256()
    for f in sorted((HERE / "mathvideo").glob("*.py")) + [Path(__file__)]:
        h.update(f.read_bytes())
    return h.hexdigest()


def run_all(path, picked, mode, quality, build, jobs):
    todo = scenes(path)
    if not todo:
        sys.exit("no scene classes with a construct() method in this file")
    unknown = set(picked) - {n for n, *_ in todo}
    if unknown:
        sys.exit(f"no such scene: {', '.join(unknown)}; the file has {', '.join(n for n, *_ in todo)}")
    eng, res = engine_hash(), {}

    ks = [k for k, (n, *_) in enumerate(todo) if not picked or n in picked]
    total = sum(p for *_, p in todo)
    waiting, running = [], []
    for k in ks:
        name, src, _ = todo[k]
        first = sum(p for *_, p in todo[:k])
        rep = build / "reports" / f"{name}.{mode}.json"
        rep.parent.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(f"{eng}{src}{quality}{first}/{total}".encode()).hexdigest()
        mark, out = build / quality / f"{name}.key", build / quality / f"{name}.mp4"
        res[name] = (1, "did not run", None)
        if mode != "check" and out.exists() and rep.exists() and mark.exists() and mark.read_text() == key:
            res[name] = (0, "", json.loads(rep.read_text()))
            continue
        rep.unlink(missing_ok=True)
        shots = build / "shots" / name
        if mode == "check":
            shutil.rmtree(shots, ignore_errors=True)
        env = dict(MV_MODE=mode, MV_INDEX=str(first), MV_COUNT=str(total), MV_REPORT=str(rep), MV_SHOTS=str(shots))
        waiting.append((name, rep, mark, key, build / "reports" / f"{name}.log", env))
    if waiting:
        preload(path)
    ctx = mp.get_context("fork")
    while waiting or running:
        while waiting and len(running) < jobs:
            job = waiting.pop(0)
            p = ctx.Process(target=worker, args=(path, job[0], mode, quality, build, job[5], str(job[4])))
            p.start()
            running.append((p, job))
        for p, job in [r for r in running if not r[0].is_alive()]:
            p.join()
            running.remove((p, job))
            name, rep, mark, key, log, _ = job
            err = log.read_text(errors="replace").strip() if log.exists() else ""
            res[name] = (p.exitcode, err, json.loads(rep.read_text()) if rep.exists() else None)
            if p.exitcode == 0 and mode != "check":
                mark.write_text(key)
        time.sleep(0.02)
    return res


def sheets(res, build):
    from PIL import Image, ImageDraw, ImageFont
    shots = [(n, s) for n, (_, _, rep) in res.items() if rep for s in rep["shots"]]
    out = build / "sheets"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    wide = os.environ.get("MV_FORMAT") == "wide"
    W, H, B, cols, rows = (640, 360, 26, 3, 4) if wide else (360, 640, 24, 5, 2)
    font = ImageFont.load_default(17 if wide else 13)
    files = []
    for p in range(0, len(shots), cols * rows):
        page = shots[p:p + cols * rows]
        im = Image.new("RGB", (cols * W, ((len(page) + cols - 1) // cols) * (H + B)), "white")
        d = ImageDraw.Draw(im)
        for i, (n, s) in enumerate(page):
            x, y = (i % cols) * W, (i // cols) * (H + B)
            d.text((x + 5, y + 3), f"{s['t']}s {n} {s['label']}"[:52], fill="black", font=font)
            im.paste(Image.open(s["file"]).resize((W, H)), (x, y + B))
        f = out / f"sheet_{p // (cols * rows) + 1:02d}.png"
        im.save(f)
        files.append(f)
    return files


def report(res, again=()):
    bad, total, open_, warned, said = 0, 0.0, [], 0, []
    for name, (code, err, rep) in res.items():
        if code:
            bad += 1
            print(f"\n[ERROR] {name}\n{err}")
            continue
        total += rep["duration"]
        steps = [s for s in rep["steps"] if s["status"] != "n/a"]
        ok = sum(s["status"] == "ok" for s in steps)
        print(f"[ok] {name}: {rep['duration']:.0f}s, {len(rep['steps'])} steps, math verified {ok}/{len(steps)}")
        for s in rep["steps"]:
            if s["status"] in ("unverified", "by hand"):
                open_.append((name, s))
            elif "needs " in s["note"]:
                print(f"     condition at step {s['n']} ({s['shown']}): {s['note']}")
        said += rep["said"]
        for w in rep["warnings"]:
            warned += 1
            print(f"     warning {w}")
    for r in again:
        bad += 1
        print(f"\n[ERROR] {r}")
    if open_:
        print("\nNot verified by machine - re-derive each one yourself before rendering:")
        for n, s in open_:
            print(f"  {n} step {s['n']} [{s['status']}] {s['shown']}   ({s['note']})")
    if said and total:
        far = [q["far"] for q in said if q["far"]]
        print(f"\nwords: {len(said)} sentences, {sum(q['n'] for q in said)} words, {sum(q['n'] for q in said) * 60 / total:.0f} per minute"
              + (f"; from the words to what they talk about: {sum(far) / len(far):.1f} units on average, {max(far):.1f} at most" if far else ""))
    seen = list(dict.fromkeys(s for *_, rep in res.values() if rep for s in rep["symbols"]))
    if seen:
        print(f"\nsymbols on screen: {'  '.join(seen)}\n  explained in the material -> explained in the video too; only used there -> assumed known; not there -> replace it or say what it is")
    print(f"\ntotal {int(total // 60)}:{int(total % 60):02d}   errors {bad}   warnings {warned}   unverified {len(open_)}")
    return bad


def restarts(todo, res):
    """Neighbouring scenes in which the second one builds again what the first one had on screen when it ended."""
    names = {"line": "the same line", "matrix": "the same matrix", "curve": "the same graph", "goal": "the same goal"}
    out = []
    for (a, *_), (b, *_) in zip(todo, todo[1:]):
        x, y = (res.get(n, (1, "", None))[2] for n in (a, b))
        if not x or not y or y.get("fresh"):
            continue
        same = [names[k] for k, v in y["first"].items() if v and x["last"].get(k) and (v in x["last"][k] if k == "curve" else v == x["last"][k])]
        if same:
            out.append(f"{b} opens with {' and '.join(same)} that {a} ended with, so the screen is cleared and built again. Make them one class: "
                       f"goal() for a new purpose, section() for a new title")
    return out


def join(path, res, build, quality, out):
    d = build / quality
    lst, meta, t = [], [";FFMETADATA1"], 0
    for name, (_, _, rep) in res.items():
        lst.append(f"file '{(d / (name + '.mp4')).resolve()}'")
        marks = [(t + int(at * 1000), title or name) for title, at in rep["sections"]]
        t += int(rep["duration"] * 1000)
        for (start, title), (end, _) in zip(marks, marks[1:] + [(t, "")]):
            meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={start}", f"END={end}", f"title={title}"]
    (d / "list.txt").write_text("\n".join(lst))
    (d / "meta.txt").write_text("\n".join(meta), encoding="utf-8")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(d / "list.txt"), "-i", str(d / "meta.txt"),
           "-map_metadata", "1", "-c", "copy", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    print(f"video: {out}  ({out.stat().st_size / 1e6:.1f} MB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "render"])
    ap.add_argument("lesson", type=Path)
    ap.add_argument("scene", nargs="*")
    ap.add_argument("-q", "--quality", choices=QUALITY, default="final")
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("-f", "--format", choices=["tall", "wide"], default="tall")
    ap.add_argument("-j", "--jobs", type=int, default=max(1, min(os.cpu_count() or 2, 8)))
    a = ap.parse_args()
    os.environ["MV_FORMAT"] = a.format
    path = a.lesson.resolve()
    build = path.parent / "build" / (path.stem + ("_wide" if a.format == "wide" else ""))
    res = run_all(path, a.scene, a.cmd, a.quality, build, a.jobs)
    bad = report(res, restarts(scenes(path), res))
    if a.cmd == "check":
        for f in sheets(res, build):
            print("sheet:", f)
    elif not bad:
        join(path, res, build, a.quality, (a.out or path.with_name(f"{path.stem}_{a.quality}.mp4")).resolve())
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
