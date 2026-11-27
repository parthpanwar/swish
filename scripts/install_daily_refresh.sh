#!/bin/bash
# Install (or remove) the macOS launchd job that runs scripts/daily_refresh.sh every day.
#   ./scripts/install_daily_refresh.sh            install, daily at 13:00 local time
#   ./scripts/install_daily_refresh.sh 14 30      install, daily at 14:30
#   ./scripts/install_daily_refresh.sh --remove   uninstall
# 13:00 IST is after US night games finish (~10:30 IST). If the Mac is asleep then, launchd
# runs the missed job once on wake.
set -eu
LABEL="com.swish.daily-refresh"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
REPO="$(cd "$(dirname "$0")/.." && pwd)"

if [ "${1:-}" = "--remove" ]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  echo "removed $LABEL"
  exit 0
fi

HOUR="${1:-13}"
MINUTE="${2:-0}"
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/swish"
cat >"$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>$REPO/scripts/daily_refresh.sh</string></array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>$HOUR</integer><key>Minute</key><integer>$MINUTE</integer></dict>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/swish/launchd.out.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/swish/launchd.err.log</string>
  <key>RunAtLoad</key><false/>
</dict>
</plist>
EOF
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "installed $LABEL: daily at $(printf '%02d:%02d' "$HOUR" "$MINUTE")"
echo "run now:  launchctl kickstart gui/$(id -u)/$LABEL"
echo "logs:     ~/Library/Logs/swish/"
