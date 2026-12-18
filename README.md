# dotfiles

Personal config for **tmux** + **Neovim**, optimized for parallel Claude Code sessions.

- `tmux.conf` — tmux 3.6+ with 7 plugins (sessionx, resurrect/continuum, thumbs, …). The sidebar shows task titles and window alerts.
- `scripts/` — window sidebar (open by default, toggle with `Ctrl+a e`, Python 3.9+ with curses), sessionx patch
- `nvim/` — Neovim 0.12+ fork of [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim) with vim-tmux-navigator

See [CHEATSHEET.md](./CHEATSHEET.md) for the keys you'll actually use day-to-day.

### Agent notifications

To show a red `*` in tmux when a background agent finishes or needs input, merge these settings into each CLI's configuration.

In `~/.codex/config.toml`, use the existing `[tui]` section if present.

```toml
[tui]
notifications = true
notification_method = "bel"
notification_condition = "always"
```

In `~/.claude/settings.json`, append these entries to any existing hook lists. They signal the originating pane at the time of the event.

```json
{
  "hooks": {
    "Stop": [{"hooks": [{"type": "command", "command": "~/dotfiles/scripts/tmux-bell.sh"}]}],
    "PermissionRequest": [{"hooks": [{"type": "command", "command": "~/dotfiles/scripts/tmux-bell.sh"}]}],
    "PreToolUse": [{"matcher": "AskUserQuestion", "hooks": [{"type": "command", "command": "~/dotfiles/scripts/tmux-bell.sh"}]}],
    "Elicitation": [{"hooks": [{"type": "command", "command": "~/dotfiles/scripts/tmux-bell.sh"}]}]
  }
}
```

In `~/.gemini/antigravity-cli/settings.json`, enable notifications and publish conversation titles to tmux.

```json
{
  "notifications": true,
  "title": {
    "type": "command",
    "command": "jq -r '.conversation_title // \"Antigravity\"'"
  }
}
```

---

## Install on a fresh Mac

### 1. Prerequisites (Homebrew)

```bash
brew install tmux neovim fzf bat ripgrep fd zoxide rust go tree-sitter
npm install -g tree-sitter-cli
```

### 2. Clone this repo

```bash
git clone https://github.com/bbb1293/dotfiles ~/dotfiles
```

### 3. Run the installer

```bash
~/dotfiles/install.sh
```

This symlinks:
- `~/.tmux.conf` → `~/dotfiles/tmux.conf`
- `~/.config/nvim` → `~/dotfiles/nvim`

### 4. Install tmux plugins (TPM)

```bash
git clone https://github.com/tmux-plugins/tpm ~/.tmux/plugins/tpm
~/.tmux/plugins/tpm/bin/install_plugins
# Build tmux-thumbs binary (Apple Silicon: no prebuilt arm64 release)
cd ~/.tmux/plugins/tmux-thumbs && cargo build --release
```

### 5. Install Neovim plugins

First launch of `nvim` auto-installs everything:
- All plugins via `vim.pack.add` (kickstart base + custom)
- Default LSPs via `mason-tool-installer`:
  `pyright`, `ruff`, `ts_ls`, `bashls`, `jsonls`, `yamlls`, `marksman`, `lua_ls`, `gopls`, `jdtls`, `buf_ls`
- Formatters: `prettier`, `stylua`, `shfmt`, `gofumpt`, `goimports`, `buf`

Go files run `goimports` + `gofumpt` on save, so imports for newly-used packages are added (and unused ones removed) automatically.

Java additionally needs a system JDK: `brew install --cask temurin`.

The Claude Code plugin (`<leader>a*` keymaps) shells out to the `claude` CLI — install it from <https://docs.claude.com/claude-code> if you want that integration.

Optionally pre-install Treesitter parsers for syntax highlighting:
```vim
:TSInstall lua python javascript typescript json yaml markdown bash
```

To add more LSPs later, either edit `nvim/init.lua` (the `servers` table) or run `:Mason` and press `i` on any package.

### 6. Install a Nerd Font + configure iTerm2

Sessionx, neo-tree, and other plugins use Nerd Font glyphs for icons.

```bash
brew install --cask font-jetbrains-mono-nerd-font
```

In **iTerm2 → Settings → Profiles → Text**:

- Set **Font** to `JetBrainsMono Nerd Font Mono`
- **Uncheck "Use a different font for non-ASCII text."** Nerd Font glyphs live in Unicode's private-use area, which iTerm2 classifies as "non-ASCII" — if this box is checked, your non-ASCII font (often `Monaco`) gets used and the icons render as tofu boxes (`▯`).

### Korean shortcuts in iTerm2 (optional)

For Apple's Korean 2-Set keyboard, add this to `~/.hammerspoon/init.lua` and reload Hammerspoon.

```lua
local helper = os.getenv("HOME") .. "/dotfiles/scripts/tmux-korean.lua"
if hs.fs.attributes(helper, "mode") == "file" then
  tmuxKorean = dofile(helper)
end
```

Press `Ctrl+a` then `e` to toggle the sidebar while Korean stays selected. You can also keep Ctrl held through `e`. Hammerspoon forwards letters only when a focused local tmux client is waiting for a prefix command. This uses the default tmux socket, `/opt/homebrew/bin/tmux`, and Hammerspoon's keyboard event access.

---

## Layout

```
dotfiles/
├── README.md
├── CHEATSHEET.md      ← daily-use keys
├── install.sh         ← symlink installer
├── tmux.conf          ← → ~/.tmux.conf
└── nvim/              ← → ~/.config/nvim
    ├── init.lua
    └── lua/custom/plugins/
        └── tmux-navigator.lua
```

## Credits

- nvim base: [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim) (MIT)
