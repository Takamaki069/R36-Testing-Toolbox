#!/bin/bash
cd "$(dirname "$(readlink -f "$0")")/r36_toolbox" || exit 1
SDL_AUDIODRIVER=alsa python3 toolbox.py > toolbox_error.log 2>&1
