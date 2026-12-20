#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
AUTOSTART_DIR="$HOME/.config/autostart"

mkdir -p "$BIN_DIR" "$AUTOSTART_DIR"

install -m 755 "$SCRIPT_DIR/prevent-sleep-tray.py" "$BIN_DIR/prevent-sleep-tray.py"

sed "s|^Exec=.*|Exec=$BIN_DIR/prevent-sleep-tray.py|" \
    "$SCRIPT_DIR/prevent-sleep.desktop" > "$AUTOSTART_DIR/prevent-sleep.desktop"

echo "설치 완료:"
echo "  실행 파일: $BIN_DIR/prevent-sleep-tray.py"
echo "  자동 시작: $AUTOSTART_DIR/prevent-sleep.desktop"
echo ""
echo "지금 바로 실행하려면:"
echo "  $BIN_DIR/prevent-sleep-tray.py &"
