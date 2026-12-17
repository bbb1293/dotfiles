#!/usr/bin/env bash
# Claude captures hook output, so send BEL directly to its tmux pane.
[[ -n ${TMUX:-} && -n ${TMUX_PANE:-} ]] || exit 0
tty=$(tmux display-message -p -t "$TMUX_PANE" '#{pane_tty}' 2>/dev/null) || exit 0
[[ -c "$tty" && -w "$tty" ]] || exit 0
printf '\a' > "$tty"
