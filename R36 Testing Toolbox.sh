#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/r36_toolbox" || exit 1
export SDL_AUDIODRIVER=alsa
exec > toolbox_error.log 2>&1
python3 --version
if ! python3 -c "import pygame" 2>/dev/null; then
  export PYTHONPATH="$PWD/vendor/$(python3 -c 'import sys;print("cp%d%d" % sys.version_info[:2])')"
  echo "Using bundled pygame: $PYTHONPATH"
  [ -d "$PYTHONPATH/pygame" ] || { echo "No bundled pygame for this Python version"; exit 1; }
  # The bundled SDL may not drive the screen, so use the console's own SDL
  sdl=$(/sbin/ldconfig -p | awk '/libSDL2-2.0.so.0 .*AArch64/ {print $NF; exit}')
  [ -n "$sdl" ] && export SDL_DYNAMIC_API="$sdl" && echo "Using system SDL: $sdl"
fi
python3 toolbox.py
