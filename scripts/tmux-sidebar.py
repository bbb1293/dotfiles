#!/usr/bin/env python3
"""Keep a full-height window list on the left of each visible tmux session."""

import curses
import fcntl
import os
from pathlib import Path
import subprocess
import sys


def tmux(*args):
    return subprocess.check_output(["tmux", *args], text=True).rstrip("\n")


def place_sidebar(session, window, previous=None):
    width, zoomed, layout = tmux("display-message", "-p", "-t", window,
                                 "#{window_width} #{window_zoomed_flag} #{window_layout}").split()
    size = str(min(34, int(width) // 3))
    flags = "-dhbfZ" if zoomed == "1" else "-dhbf"
    if previous and zoomed == "0":
        pane = previous
        tmux("move-pane", flags, "-s", pane, "-t", window, "-l", size)
    else:
        pane = tmux("split-window", flags, "-P", "-t", window, "-l", size,
                    "-F", "#{pane_id}", sys.executable, __file__, "view", session)
    tmux("set-option", "-p", "-t", pane, "@sidebar-before", layout, ";",
         "set-option", "-pF", "-t", pane, "@sidebar-after", "#{window_layout}", ";",
         "set-option", "-p", "-t", pane, "@sidebar-session", session)
    return pane


def sync():
    # Multiple clients viewing the same window share its panes.
    targets = {}
    if not tmux("show-options", "-gqv", "@sidebar-paused"):
        clients = tmux("list-clients", "-f", "#{!:#{||:#{client_control_mode},#{@sidebar-hidden}}}",
                       "-F", "#{session_id} #{window_id}")
        for row in clients.splitlines():
            session, window = row.split()
            if window not in targets.values():
                targets[session] = window

    existing = tmux("list-panes", "-a", "-f", "#{@sidebar-session}", "-F",
                    "#{pane_id} #{@sidebar-session} #{window_id} #{window_panes} "
                    "#{window_zoomed_flag} #{window_layout} #{@sidebar-before} #{@sidebar-after}")
    for row in set(existing.splitlines()):
        pane, session, window, count, zoomed, current, before, after = row.split()
        target = targets.pop(session, None)
        if target == window:
            continue
        # Move the running list between windows so it doesn't restart on each click.
        moved = target and place_sidebar(session, target, pane) == pane
        if not moved:
            tmux("kill-pane", "-t", pane)
        # Without this, the nearest neighbour gets all of the sidebar's width.
        if count != "1" and current == after:
            tmux("select-layout", "-t", window, before)
        if zoomed == "1" and int(count) > 2:
            tmux("resize-pane", "-t", window, "-Z")

    for session, window in targets.items():
        place_sidebar(session, window)


def pause():
    # Resurrect addresses both layouts and scrollback by pane number.
    tmux("set-option", "-g", "@sidebar-paused", "1")
    sync()


def resume():
    tmux("set-option", "-gu", "@sidebar-paused")
    sync()


def draw(screen, windows, current, selected, offset):
    height, width = screen.getmaxyx()
    rows = height - 2 if height >= 5 else height
    ids = list(windows)
    index = ids.index(selected)
    offset = max(0, index - rows + 1, min(offset, len(ids) - rows, index))
    screen.erase()
    for y, wid in enumerate(ids[offset:offset + rows]):
        alert, label = windows[wid]
        style = curses.A_NORMAL
        if wid == current:
            style = curses.color_pair(1) | curses.A_BOLD
        if wid == selected:
            style |= curses.A_REVERSE
        screen.hline(y, 0, " ", width, style)
        if width >= 5:
            screen.addstr(y, 0, " " + label, style)
        if alert and width >= 4:
            screen.addstr(y, width - 2, "*", curses.color_pair(2) | curses.A_BOLD)
    if height >= 5:
        hint = " ↑↓ Move  ↵ Open  q Hide" if width >= 24 else " ↵ Open  q Hide"
        screen.insstr(height - 1, 0, hint[:width], curses.A_DIM)
    screen.refresh()
    return offset, rows


def view(screen, session):
    pane = os.environ["TMUX_PANE"]
    curses.curs_set(0)
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_CYAN, -1)
    curses.init_pair(2, curses.COLOR_RED, -1)
    curses.set_escdelay(50)
    curses.mouseinterval(0)
    wheel_down = getattr(curses, "BUTTON5_PRESSED", 0)
    curses.mousemask(curses.BUTTON1_PRESSED | curses.BUTTON4_PRESSED | wheel_down)
    screen.timeout(400)
    selected = current = None
    offset = 0
    while True:
        # tmux truncates by display cells so wide names stay on one row.
        limit = max(1, screen.getmaxyx()[1] - 4)
        label = "#{=/" + str(limit) + "/…:#{p2:window_index}  #{window_name}}"
        lines = tmux("display-message", "-p", "-t", pane, "#{window_panes}", ";",
                     "list-windows", "-t", session, "-F",
                     "#{window_id} #{window_active} #{window_bell_flag} " + label)
        count, *lines = lines.splitlines()
        if count == "1":
            # Let the window close normally when its last work pane exits.
            tmux("kill-pane", "-t", pane)
            return

        previous = current
        windows = {}
        for line in lines:
            wid, active, alert, label = line.split(" ", 3)
            windows[wid] = (alert == "1", label)
            if active == "1":
                current = wid
        ids = list(windows)
        if current != previous or selected not in windows:
            selected = current
        offset, rows = draw(screen, windows, current, selected, offset)
        key = screen.getch()
        if key == curses.KEY_MOUSE:
            try:
                _, _, y, _, buttons = curses.getmouse()
            except curses.error:
                # Rapid clicks can leave a KEY_MOUSE with no event to read.
                continue
            if buttons & curses.BUTTON1_PRESSED and 0 <= y < min(rows, len(ids) - offset):
                selected = ids[offset + y]
                key = curses.KEY_ENTER
            elif buttons & curses.BUTTON4_PRESSED:
                key = curses.KEY_UP
            elif buttons & wheel_down:
                key = curses.KEY_DOWN
        if key in (ord("j"), curses.KEY_DOWN):
            selected = ids[(ids.index(selected) + 1) % len(ids)]
        elif key in (ord("k"), curses.KEY_UP):
            selected = ids[(ids.index(selected) - 1) % len(ids)]
        elif key in (10, 13, curses.KEY_ENTER, 27):
            tmux("last-pane", "-t", pane)
            if key != 27 and selected != current:
                # A window can disappear between a refresh and a click.
                subprocess.run(["tmux", "select-window", "-t", f"{session}:{selected}"],
                               stderr=subprocess.DEVNULL)
            selected = current
        elif key == ord("q"):
            tmux("set-option", "-t", session, "@sidebar-hidden", "1", ";",
                 "run-shell", "-b", "~/dotfiles/scripts/tmux-sidebar.py sync")


def toggle(session):
    # The saved preference can outlive a closed sidebar pane.
    window = f"{session}:"
    sidebar = tmux("list-panes", "-t", window, "-f", "#{@sidebar-session}",
                   "-F", "#{pane_active}")
    zoomed = tmux("display-message", "-p", "-t", window, "#{window_zoomed_flag}")
    visible = bool(sidebar) and (zoomed == "0" or sidebar == "1")
    if zoomed == "1" and not visible:
        # A zoomed work pane would cover the sidebar even after sync.
        tmux("resize-pane", "-t", window, "-Z")
    tmux("set-option", "-t", session, "@sidebar-hidden", "1" if visible else "0")
    sync()


def manage(action):
    if action == "toggle":
        toggle(sys.argv[2])
    elif action == "sync":
        sync()
    elif action == "pause":
        pause()
    elif action == "resume":
        resume()
    elif action in ("save", "quiet"):
        try:
            pause()
            script = Path.home() / ".tmux/plugins/tmux-resurrect/scripts/save.sh"
            subprocess.run([script, "quiet" if action == "quiet" else ""], check=True)
        finally:
            resume()


if __name__ == "__main__":
    if sys.argv[1] == "view":
        curses.wrapper(view, sys.argv[2])
    else:
        # Attach and window-change hooks can fire together.
        with open(__file__) as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            manage(sys.argv[1])
