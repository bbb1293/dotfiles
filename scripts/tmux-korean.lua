-- The Korean IME can hold a letter for composition before tmux sees it.
-- Let Ctrl+a through, then forward just the shortcut via tmux's key table.
local tmux = "/opt/homebrew/bin/tmux"
local letters = {}
for letter in ("abcdefghijklmnopqrstuvwxyz"):gmatch(".") do
  letters[hs.keycodes.map[letter]] = letter
end

local function prefixClient()
  local clients = hs.execute(tmux .. [[ list-clients -F '#{client_tty} #{client_key_table} #{client_flags}' 2>/dev/null]])
  local target
  for line in clients:gmatch("[^\n]+") do
    local tty, flags = line:match("^(/dev/ttys%d+) prefix (%S+)$")
    if tty and ("," .. flags .. ","):find(",focused,", 1, true) then
      if target then return nil end
      target = tty
    end
  end
  return target
end

local pending = false
local tap = hs.eventtap.new({hs.eventtap.event.types.keyDown}, function(event)
  local code = event:getKeyCode()
  if not pending and code ~= hs.keycodes.map.a then return false end

  local flags = event:getFlags()
  local followUp = pending
  pending = false
  if flags.cmd or flags.alt or flags.fn then return false end
  if hs.keycodes.currentSourceID() ~= "com.apple.inputmethod.Korean.2SetKorean" then return false end
  if flags.ctrl then
    pending = not followUp and code == hs.keycodes.map.a and not flags.shift
    return false
  end

  local letter = letters[code]
  if not followUp or not letter then return false end
  local tty = prefixClient()
  if not tty then return false end
  if flags.shift then letter = letter:upper() end
  local _, sent = hs.execute(tmux .. " send-keys -K -c " .. tty .. " " .. letter)
  -- Recheck the actual prefix table on each repeat, including after timeout.
  pending = sent and letter:match("^[HJKL]$") ~= nil
  return sent == true
end)

local function update(app)
  pending = false
  if app and app:bundleID() == "com.googlecode.iterm2" then
    tap:start()
  else
    tap:stop()
  end
end

local watcher = hs.application.watcher
local apps = watcher.new(function(_, event, app)
  if event == watcher.activated then update(app) end
  if event == watcher.deactivated then update(nil) end
end)
apps:start()
update(hs.application.frontmostApplication())
return apps
