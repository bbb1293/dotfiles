#!/usr/bin/env bash
# Show a star for bells in sessionx, including installations with the old idle patch.

set -e
f="$HOME/.tmux/plugins/tmux-sessionx/scripts/sessionx.sh"

[[ -f "$f" ]] || exit 0
if grep -Fq '#{?window_bell_flag,*,#{?window_silence_flag,*,}}' "$f"; then
  sed -i '' 's|#{?window_bell_flag,\*,#{?window_silence_flag,\*,}}|#{?window_bell_flag,*,}|' "$f"
elif ! grep -Fq 'window_bell_flag' "$f"; then
  sed -i '' 's|#{window_name}|#{window_name}#{?window_bell_flag,*,}|' "$f"
fi
