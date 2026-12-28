#!/usr/bin/env bash
# Installs what the videos need. Safe to run again: finished parts are skipped.
set -euo pipefail
VENV="${MATHVIDEO_VENV:-$HOME/.cache/mathvideo/venv}"
ok() { "$VENV/bin/python" -W ignore -c 'import manim, sympy, antlr4, fontTools' >/dev/null 2>&1; }
tex() { command -v latex >/dev/null && command -v dvisvgm >/dev/null && kpsewhich standalone.cls mathtools.sty >/dev/null 2>&1; }

need=()
tex || need+=(texlive-latex-extra dvisvgm)
command -v ffmpeg >/dev/null || need+=(ffmpeg)
if ! ok; then
  pkg-config --exists cairo pangocairo 2>/dev/null || need+=(libcairo2-dev libpango1.0-dev pkg-config)
  command -v cc >/dev/null || need+=(build-essential)
fi
if ((${#need[@]})); then
  if ! command -v apt-get >/dev/null; then
    echo "Missing: ${need[*]} (Debian names). Install them with this system's package manager and run again." >&2; exit 1
  fi
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
  echo "installing: ${need[*]}"
  $SUDO apt-get update -qq
  DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq --no-install-recommends "${need[@]}" >/dev/null
fi
if ! ok; then
  py=""
  for p in python3.13 python3.12 python3.11 python3; do
    if command -v $p >/dev/null && $p -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,13))'; then py=$(command -v $p); break; fi
  done
  [ -n "$py" ] || { echo "Python 3.11-3.13 is needed" >&2; exit 1; }
  if command -v uv >/dev/null; then
    uv venv -q --clear --python "$py" "$VENV"
    uv pip install -q --python "$VENV/bin/python" 'manim==0.22.*' sympy fonttools 'antlr4-python3-runtime==4.11.*'
  else
    "$py" -m venv "$VENV"
    "$VENV/bin/pip" install -q 'manim==0.22.*' sympy fonttools 'antlr4-python3-runtime==4.11.*'
  fi
fi
ok && tex && command -v ffmpeg >/dev/null && echo "ready"
