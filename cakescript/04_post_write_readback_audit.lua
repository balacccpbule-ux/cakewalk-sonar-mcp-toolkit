-- ============================================================================
-- 04_post_write_readback_audit.lua
-- Mandatory post-write verification gate. Reads back every instrument track and
-- clip directly from Sonar's live engine and verifies:
--   1. `sameOv == 0` across all tracks
--   2. `anyOv == 0` across all monophonic / legato tracks
--   3. `cropErr == 0` (no note crosses clip start/cropEnd safety margin)
--   4. `live_m2_clashes == 0` and `live_b9_clashes == 0` across pitched tracks
-- ============================================================================

local project = cakeapp.projects:GetActiveProject()
if not project then error("No active project") end

-- Update `monoSet` and `drumSet` with your project's trackIds if needed:
local monoSet = {
  ["501"] = true, ["547"] = true, ["567"] = true, ["577"] = true,
  ["485"] = true, ["593"] = true, ["603"] = true, ["613"] = true,
}
local drumSet = { ["422"] = true }

local allTrackNotes = {}
local melIds = {}
local grandNotes, grandClips = 0, 0

for ti = 1, project.tracks.count do
  local tr = project.tracks:GetAt(ti)
  local cc = (tr and tr.clips) and tr.clips.count or 0
  if cc > 0 then
    local tid = tostring(tr.trackId)
    grandClips = grandClips + cc
    local notes = {}
    local cc64, cc123, cropErr = 0, 0, 0
    local minP, maxP = 999, -1
    local sawCh10 = false

    for ci = 1, cc do
      local cl = tr.clips:GetAt(ci)
      local base = cl.startTime.ticks
      local c0 = cl.cropStartTime.ticks
      local c1 = cl.cropEndTime.ticks
      if base ~= c0 or c1 <= c0 then cropErr = cropErr + 1 end
      local evs = cl:GetMIDIEvents()
      for ei = 1, #evs do
        local se = evs[ei]
        local ev = se.event
        if ev.type == EMIDIEventType.Note then
          if ev.chan == 10 then sawCh10 = true end
          local st = base + se.ticksStart
          local en = st + se.ticksDur
          if st < c0 or en > c1 - 36 then cropErr = cropErr + 1 end
          if ev.note < minP then minP = ev.note end
          if ev.note > maxP then maxP = ev.note end
          table.insert(notes, { st = st, en = en, p = ev.note })
        elseif ev.type == EMIDIEventType.CtrlChange then
          if ev.cc == 64 and ev.value == 0 then cc64 = cc64 + 1 end
          if ev.cc == 123 and ev.value == 0 then cc123 = cc123 + 1 end
        end
      end
    end

    table.sort(notes, function(a, b)
      if a.st ~= b.st then return a.st < b.st end
      return a.p < b.p
    end)

    local sameOv, anyOv = 0, 0
    local byP = {}
    for i, n in ipairs(notes) do
      if i > 1 and notes[i - 1].st < n.st and notes[i - 1].en > n.st then
        anyOv = anyOv + 1
      end
      byP[n.p] = byP[n.p] or {}
      table.insert(byP[n.p], n)
    end
    for _, pl in pairs(byP) do
      for i = 1, #pl - 1 do
        if pl[i].en > pl[i + 1].st then sameOv = sameOv + 1 end
      end
    end

    allTrackNotes[tid] = notes
    if not drumSet[tid] and not sawCh10 then
      table.insert(melIds, tid)
    end
    grandNotes = grandNotes + #notes
    print(string.format(
      "VERIFY %s (%s): clips=%d notes=%d pitch=[%d..%d] sameOv=%d anyOv=%d mono=%s cc64=%d cc123=%d cropErr=%d",
      tid, tr.name, cc, #notes, minP, maxP, sameOv, anyOv,
      tostring(monoSet[tid] == true), cc64, cc123, cropErr
    ))
  end
end

local m2Count, b9Count = 0, 0
for i = 1, #melIds do
  for j = i + 1, #melIds do
    local nA = allTrackNotes[melIds[i]]
    local nB = allTrackNotes[melIds[j]]
    local bStart = 1
    for ai = 1, #nA do
      local a = nA[ai]
      while bStart <= #nB and nB[bStart].en <= a.st do
        bStart = bStart + 1
      end
      for bi = bStart, #nB do
        local b = nB[bi]
        if b.st >= a.en then break end
        local ov0 = math.max(a.st, b.st)
        local ov1 = math.min(a.en, b.en)
        if ov1 - ov0 >= 80 then
          local diff = math.abs(a.p - b.p)
          if diff == 1 then
            m2Count = m2Count + 1
          elseif (diff % 12) == 1 then
            b9Count = b9Count + 1
          end
        end
      end
    end
  end
end

print(string.format("GRAND_TOTAL: clips=%d notes=%d live_m2_clashes=%d live_b9_clashes=%d",
  grandClips, grandNotes, m2Count, b9Count))
