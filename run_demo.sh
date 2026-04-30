#!/usr/bin/env bash
# Orchestrator: launch Blender with the MCP addon, record the screen, run the demo client.
#
# Requirements:
#   - Blender installed (brew install --cask blender)
#   - Screen Recording permission granted to your terminal app
#     (System Settings → Privacy & Security → Screen Recording)
set -euo pipefail

cd "$(dirname "$0")"

OUT_DIR="results"
mkdir -p "$OUT_DIR"
TS="$(date +%Y%m%d_%H%M%S)"
VIDEO="$OUT_DIR/blender_mcp_demo_${TS}.mov"
LOG="$OUT_DIR/blender_${TS}.log"

DURATION="${DURATION:-45}"

echo "[run] Launching Blender..."
/Applications/Blender.app/Contents/MacOS/Blender \
  --python "$PWD/blender_startup.py" \
  >"$LOG" 2>&1 &
BLENDER_PID=$!
echo "[run] Blender PID: $BLENDER_PID"

cleanup() {
  echo "[run] Cleaning up..."
  if kill -0 "$BLENDER_PID" 2>/dev/null; then
    kill "$BLENDER_PID" || true
    sleep 1
    kill -9 "$BLENDER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "[run] Waiting for BlenderMCP socket on 127.0.0.1:9876 ..."
for i in $(seq 1 60); do
  if nc -z 127.0.0.1 9876 2>/dev/null; then
    echo "[run] Socket is up after ${i}s."
    break
  fi
  sleep 1
done

if ! nc -z 127.0.0.1 9876 2>/dev/null; then
  echo "[run] ERROR: BlenderMCP server never came up. See $LOG"
  exit 1
fi

sleep 2

# Tile Blender (left half) and Terminal (right half) so both are in the recording.
osascript <<'OSA' || true
tell application "Finder" to set sb to bounds of window of desktop
set screenW to item 3 of sb
set screenH to item 4 of sb
set halfW to screenW / 2

tell application "System Events"
    if exists (process "Blender") then
        tell process "Blender"
            set frontmost to true
            try
                set position of window 1 to {0, 25}
                set size of window 1 to {halfW, screenH - 25}
            end try
        end tell
    end if
    set termApp to ""
    repeat with p in {"Terminal", "iTerm2", "iTerm", "WezTerm", "Alacritty", "kitty", "Ghostty"}
        if exists (process (p as string)) then
            set termApp to (p as string)
            exit repeat
        end if
    end repeat
    if termApp is not "" then
        tell process termApp
            set frontmost to true
            try
                set position of window 1 to {halfW, 25}
                set size of window 1 to {halfW, screenH - 25}
            end try
        end tell
    end if
end tell
OSA

sleep 1

echo "[run] Starting screen recording -> $VIDEO (duration ${DURATION}s)"
# macOS native screencapture: -v video, -V seconds, -k show clicks, -C capture cursor, -x silent
screencapture -v -V "$DURATION" -k -C -x "$VIDEO" &
REC_PID=$!

# Give the recorder a moment to start
sleep 3

echo "[run] Running demo presenter..."
python3 -u scripts/presenter.py | tee "$OUT_DIR/demo_${TS}.log"

echo "[run] Demo done. Waiting for recorder to finish..."
wait "$REC_PID" || true

echo "[run] Saved video: $VIDEO"
echo "[run] Saved logs:  $LOG, $OUT_DIR/demo_${TS}.log"
