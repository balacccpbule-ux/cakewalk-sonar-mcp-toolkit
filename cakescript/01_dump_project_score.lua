-- ============================================================================
-- 01_dump_project_score.lua
-- Exports every track, clip, and MIDI event from the active Cakewalk Sonar
-- project into a line-oriented UTF-8 dump file for offline X-Ray diagnosis
-- (`python -m sonar_midi_toolkit audit <dump.txt>`).
--
-- IMPORTANT: Call `search_cakescript_docs` via MCP at least once in the session
-- before invoking `run_cakescript`. Replace `OUT_PATH` below with your desired
-- absolute output file path.
-- ============================================================================

local project = cakeapp.projects:GetActiveProject()
if not project then error("No active project") end

local OUT_PATH = [[K:\Project\cakewalk-sonar-mcp-toolkit\out\live_project_dump.txt]]
local f, err = io.open(OUT_PATH, "w")
if not f then error("Cannot open dump output file: " .. tostring(err)) end

local totalClips, totalNotes = 0, 0

for i = 1, project.tracks.count do
  local tr = project.tracks:GetAt(i)
  local cc = (tr and tr.clips) and tr.clips.count or 0
  totalClips = totalClips + cc
  f:write(string.format("TRACK|%s|%s|%d\n", tostring(tr.trackId), tostring(tr.name), cc))

  for ci = 1, cc do
    local cl = tr.clips:GetAt(ci)
    -- CRITICAL: `se.ticksStart` inside `cl:GetMIDIEvents()` is relative to `cl.startTime.ticks`!
    local base = cl.startTime.ticks
    f:write(string.format("CLIP|%d|%s|%d|%d|%d|%d\n",
      ci, tostring(cl.name), base, cl.endTime.ticks, cl.cropStartTime.ticks, cl.cropEndTime.ticks))

    local evs = cl:GetMIDIEvents()
    for ei = 1, #evs do
      local se = evs[ei]
      local ev = se.event
      local absTick = base + se.ticksStart
      if ev.type == EMIDIEventType.Note then
        totalNotes = totalNotes + 1
        f:write(string.format("N|%d|%d|%d|%d|%d\n", absTick, se.ticksDur, ev.note, ev.vel, ev.chan))
      elseif ev.type == EMIDIEventType.CtrlChange then
        f:write(string.format("C|%d|%d|%d|%d\n", absTick, ev.cc, ev.value, ev.chan))
      else
        f:write(string.format("O|%d|%s|%d|%d\n", absTick, tostring(ev.type), ev.value or 0, ev.chan))
      end
    end
  end
end

f:close()
print(string.format("DUMP_OK: tracks=%d clips=%d notes=%d path=%s",
  project.tracks.count, totalClips, totalNotes, OUT_PATH))
