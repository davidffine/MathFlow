#!/usr/bin/env bash
# Installs what the videos need. Safe to run again: finished parts are skipped.
set -euo pipefail
VENV="${MATHVIDEO_VENV:-$HOME/.cache/mathvideo/venv}"
ok() { "$VENV/bin/python" -W ignore -c 'import manim, sympy, antlr4, fontTools' >/dev/null 2>&1; }
tex() { command -v latex >/dev/null && command -v dvisvgm >/dev/null && kpsewhich standalone.cls mathtools.sty >/dev/null 2>&1; }
updated=""
install() {   # names of Debian packages
  if ! command -v apt-get >/dev/null; then
    echo "Missing: $* (Debian names). Install them with this system's package manager and run again." >&2; return 1
  fi
  local sudo=""; [ "$(id -u)" = 0 ] || sudo="sudo"
  echo "installing: $*"
  [ -n "$updated" ] || $sudo apt-get update -qq || echo "some package lists could not be refreshed; going on" >&2
  updated=1
  $sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "$@" >/dev/null
}

need=()
tex || need+=(texlive-latex-extra dvisvgm)
command -v ffmpeg >/dev/null || need+=(ffmpeg)
if ! ok; then
  pkg-config --exists cairo pangocairo 2>/dev/null || need+=(libcairo2-dev libpango1.0-dev pkg-config)
  command -v cc >/dev/null || need+=(build-essential)
fi
((${#need[@]} == 0)) || install "${need[@]}" || exit 1

if ! ok; then
  py=""
  for p in python3.13 python3.12 python3.11 python3; do
    if command -v $p >/dev/null && $p -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,13))'; then py=$(command -v $p); break; fi
  done
  [ -n "$py" ] || { echo "Python 3.11-3.13 is needed" >&2; exit 1; }
  v=$("$py" -c 'import sys; print("python%d.%d" % sys.version_info[:2])')
  # Some systems ship Python without the parts that build an environment, and for some builds of it there is no package to add.
  "$py" -c 'import os, sys, sysconfig; sys.exit(not os.path.exists(os.path.join(sysconfig.get_path("include"), "Python.h")))' \
    || install "$v-dev" || echo "no headers for $v; going on" >&2
  libs=('manim==0.22.*' sympy fonttools 'antlr4-python3-runtime==4.11.*')
  uv=$(command -v uv || true)
  if [ -z "$uv" ] && ! "$py" -c 'import ensurepip' 2>/dev/null; then
    own="$HOME/.cache/mathvideo/uv"
    if "$py" -m pip install -q --disable-pip-version-check --upgrade --target "$own" uv 2>/dev/null; then uv="$own/bin/uv"
    else install "$v-venv" || { echo "Python cannot create an environment here: install uv or $v-venv and run again" >&2; exit 1; }; fi
  fi
  if [ -n "$uv" ]; then
    "$uv" venv -q --clear --python "$py" "$VENV"
    "$uv" pip install -q --python "$VENV/bin/python" "${libs[@]}"
  else
    "$py" -m venv --clear "$VENV"
    "$VENV/bin/pip" install -q --disable-pip-version-check "${libs[@]}"
  fi
fi
ok && tex && command -v ffmpeg >/dev/null && echo "ready"
