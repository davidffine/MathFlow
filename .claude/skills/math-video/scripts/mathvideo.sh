#!/usr/bin/env bash
# mathvideo.sh check lesson.py | mathvideo.sh render lesson.py [-q draft|final] [-o out.mp4]
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py="${MATHVIDEO_VENV:-$HOME/.cache/mathvideo/venv}/bin/python"
[ -x "$py" ] || { echo "run $here/setup.sh first" >&2; exit 1; }
exec "$py" -W ignore "$here/render.py" "$@"
