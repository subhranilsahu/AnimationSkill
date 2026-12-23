#!/bin/bash
# One private Python environment. No models, no accounts.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
env="${ANIMATION_ENV:-$HOME/.animation-skill/venv}"
command -v ffmpeg >/dev/null || { echo "ffmpeg missing (macOS: brew install ffmpeg)" >&2; exit 1; }
[ -x "$env/bin/python" ] || python3 -m venv "$env"
"$env/bin/python" -m pip install -q -r "$here/requirements.txt"
curl -s -m 3 -o /dev/null "${VOICE_URL:-http://localhost:3900}" && echo "voice server: ready" || echo "voice server: not running (needed for voices and transcripts)"
echo "python: $env/bin/python"
