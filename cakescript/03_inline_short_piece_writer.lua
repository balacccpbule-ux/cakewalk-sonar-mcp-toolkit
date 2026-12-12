-- ============================================================================
-- 03_inline_short_piece_writer.lua
-- Self-contained CakeScript template for short arrangements (< 1,500 notes,
-- single full-length clip per track) with built-in anti-stuck-note sanitization.
-- ============================================================================

local project = cakeapp.projects:GetActiveProject()
if not project then error("No active project") end

local BEAT = 960
local BAR  = 3840
local TOTAL_BARS       = 16
local END_TICK         = TOTAL_BARS * BAR
local MAX_NOTE_END     = END_TICK - 80
local END_CC_TICK      = END_TICK - 40
local START_TIME       = project:ToTime("1:01:000")
local END_TIME         = project:ToTime(tostring(TOTAL_BARS + 1) .. ":01:000")
local IS_SEAMLESS_LOOP = false -- Set `true` for seamless game BGM loops (omits end CC 123 tail-cut!)

local function makeCCEv(tick, ch, ccNum, val)
  local ev = MIDIEvent.new()
  ev.type = EMIDIEventType.CtrlChange; ev.chan = ch; ev.cc = ccNum; ev.value = val
  local se = MIDISeqEvent.new()
  se.ticksStart = tick; se.ticksDur = 0; se.event = ev
  return se
end

local function makeNoteEv(tick, dur, ch, pitch, vel)
  local ev = MIDIEvent.new()
  ev.type = EMIDIEventType.Note; ev.chan = ch; ev.note = pitch; ev.vel = vel
  local se = MIDISeqEvent.new()
  se.ticksStart = tick; se.ticksDur = math.max(30, dur); se.event = ev
  return se
end

-- Populate track IDs from `list_tracks` and note tables `{ {st=0, dur=480, pitch=64, vel=96}, ... }`
local targets = {
  -- { id = "501", ch = 1,  notes = trLead, monoNoOv = true  },
  -- { id = "304", ch = 1,  notes = trPno,  monoNoOv = false },
  -- { id = "485", ch = 1,  notes = trBass, monoNoOv = true  },
  -- { id = "422", ch = 10, notes = trDrum, monoNoOv = false },
}

for _, t in ipairs(targets) do
  local tr = project.tracks:Get(t.id)
  if not tr or tr.clips.count < 1 then error("Missing track or initial clip on " .. tostring(t.id)) end
  local clip = tr.clips:GetAt(1)
  local base = clip.startTime.ticks

  table.sort(t.notes, function(a, b)
    if a.st ~= b.st then return a.st < b.st end
    if a.pitch ~= b.pitch then return a.pitch < b.pitch end
    return a.vel > b.vel
  end)

  local notes = {}
  for _, n in ipairs(t.notes) do
    if n.st >= 0 and n.st < MAX_NOTE_END then
      if n.st + n.dur > MAX_NOTE_END then n.dur = math.max(30, MAX_NOTE_END - n.st) end
      if #notes > 0 and notes[#notes].st == n.st and notes[#notes].pitch == n.pitch then
        notes[#notes].dur = math.max(notes[#notes].dur, n.dur)
      else
        table.insert(notes, n)
      end
    end
  end

  if t.monoNoOv then
    local col = {}
    for _, n in ipairs(notes) do
      if #col > 0 and col[#col].st == n.st then
        if n.pitch > col[#col].pitch then col[#col] = n end
      else
        table.insert(col, n)
      end
    end
    notes = col
    for i = 1, #notes - 1 do
      local maxD = notes[i + 1].st - notes[i].st - 22
      if notes[i].dur > maxD then notes[i].dur = math.max(30, maxD) end
    end
  end

  local byPitch = {}
  for _, n in ipairs(notes) do
    byPitch[n.pitch] = byPitch[n.pitch] or {}
    table.insert(byPitch[n.pitch], n)
  end
  for _, plist in pairs(byPitch) do
    for i = 1, #plist - 1 do
      if plist[i + 1].st > plist[i].st then
        local maxD = plist[i + 1].st - plist[i].st - 24
        if plist[i].dur > maxD then plist[i].dur = math.max(30, maxD) end
      end
    end
  end

  local evs = { makeCCEv(0, t.ch, 64, 0) }
  if not IS_SEAMLESS_LOOP then table.insert(evs, makeCCEv(0, t.ch, 123, 0)) end
  for _, n in ipairs(notes) do
    table.insert(evs, makeNoteEv(n.st - base, n.dur, t.ch, n.pitch, n.vel))
  end
  if not IS_SEAMLESS_LOOP then
    table.insert(evs, makeCCEv(END_CC_TICK - base, t.ch, 64, 0))
    table.insert(evs, makeCCEv(END_CC_TICK - base, t.ch, 123, 0))
  end

  table.sort(evs, function(a, b)
    if a.ticksStart ~= b.ticksStart then return a.ticksStart < b.ticksStart end
    local an = (a.event.type == EMIDIEventType.Note) and 1 or 0
    local bn = (b.event.type == EMIDIEventType.Note) and 1 or 0
    if an ~= bn then return an < bn end
    return (a.event.note or 0) < (b.event.note or 0)
  end)

  clip:SetMIDIEvents(evs)
  clip.cropStartTime = START_TIME
  clip.cropEndTime   = END_TIME
  print(string.format("Wrote %s (%s): %d notes", t.id, tr.name, #notes))
end
