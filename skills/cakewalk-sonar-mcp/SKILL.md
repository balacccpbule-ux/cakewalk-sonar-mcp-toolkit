---
name: cakewalk-sonar-mcp
description: End-to-end AI arrangement, mixing, synth sound design, anti-stuck-note MIDI sanitization, and CakeScript (Lua) atomic streaming guide for Cakewalk Sonar MCP (`http://127.0.0.1:53124/mcp`). Activate whenever composing, remixing, auditing, or editing music in Cakewalk Sonar via MCP.
---

# Cakewalk Sonar MCP — AI Agent Arrangement & Engineering Skill

Follow every rule in this skill whenever interacting with Cakewalk Sonar's built-in MCP server (`http://127.0.0.1:53124/mcp`). Skipping any of the 7 Critical Pitfalls below causes periodic 30-second audio dropouts, completely silent cloud tracks, permanent stuck notes, harsh pitch-stretch distortion, or full Lua Undo rollbacks.

---

## 1. Connection & Dual-Layer MCP Architecture

- **Endpoint**: `http://127.0.0.1:53124/mcp` (Streamable HTTP, hosted by `CakeServices.exe`).
- **Enable in Sonar**: **View → AI Assist → MCP → Enable MCP Server** (an active `.cwp` project must be open).
- **Two-Tier Tool Model**:
  1. **Direct High-Frequency Tools**: `list_tracks`, `get_track`, `set_track_volume`, `set_track_pan`, `set_track_mute`, `set_track_name`, `list_markers`, `get_now_time`, `get_project_duration`, `search_tools`, `search_cakescript_docs`, `call_query_tool`, `call_edit_tool`, `run_cakescript`.
  2. **500+ Dynamic Sub-Tools**: Discover exact schemas with `search_tools({ query: "..." })` (which also returns live project/track/plugin snapshots in `state`), then invoke via `call_query_tool` (read-only) or `call_edit_tool` (undoable edits).
  3. **Mandatory CakeScript Guard**: You **MUST** call `search_cakescript_docs` at least once in a session before calling `run_cakescript`, otherwise Sonar refuses the script run.
- **Modal Dialog Boundary**: Never invoke silent `.cwp` save or audio export commands via MCP (they open blocking Win32 file dialogs). If any tool returns `execution: "awaiting_user"` or `dialogOpen: true`, stop immediately and ask the user to close the dialog. Always remind the user to press `Ctrl+S` and export via **File → Export → Audio** when finished.

---

## 2. Seven Critical Pitfalls & Mandatory Safeguards

### Pitfall 1: Free-Tier BandLab VST3 Effects Inject 30.5s Audio Blackouts
- **Never** insert BandLab bundled VST3 FX (`Clean Limiter`, `Studio Reverb`, `EQ3-M`, etc.) on `Master` or any track/bus in free-tier Cakewalk Sonar. Unactivated trial gating injects a **0.48s `-97.1 dB` mute blackout every `30.5s`** plus a **`-10 dB` gain drop at `15.0s`**.
- **Rule**: Keep `Master` at **`0` plugins** (`0.0 dB`), reserve headroom via track faders (`-8.0 dB` to `-14.5 dB`), and put a permanently free or licensed third-party VST3 reverb (e.g. `Cymatics Space Lite`, `100% Wet`) on a dedicated send bus (`FX Concert Hall`).

### Pitfall 2: Silent Cloud Soundbanks & Sample Pitch-Stretch Distortion
- `search_plugins` lists 200+ `BandLab VST Shell` instruments, but un-downloaded cloud banks only have empty folders on disk (`0` `.wav` files). `create_instrument_track` succeeds (`isValid: true, isLoaded: true`), yet plays **100% silently**.
- Even on downloaded banks, pushing notes `> 3` semitones above the highest local `.wav` file (e.g. `trumpet-clean` highest file `077-trumpet-clean.wav = F5`, pushed to `C6 = 84`) causes thin, chipmunk pitch-stretched distortion.
- **Rule**: Run `scripts/scan_bandlab_soundbanks.ps1` first; only load banks with `.wav` files `> 0.5 MB` and keep each track within its sampled MIDI sweet spot.

### Pitfall 3: Empty Shell Samplers, Dual VST2 IDs & Serum Coarse-Pitch Bomb
- Do not instantiate empty samplers (`Kontakt 7/8`, `Spitfire LABS`, `sforzando`) without user GUI patch selection, nor black-box synths (`Vital` exposes `unavailable: true` on synth parameters).
- Prefer instant-sound instruments: Cakewalk native `SI-Drum Kit`, `SI-Bass Guitar`, `SI-String Section`, `SI-Electric Piano`, `Pianoteq 9` (VST3), `Serum` (VST2, all 315 parameters readable/writable), plus verified local BandLab `.wav` soundbanks.
- **VST2 Catalog vs Wrapper ID**: Always pass the `pluginId` from `search_plugins` (e.g. Serum `{0E248FBC-633A-096E-049F-F2ADB8C384F8}`) to `create_instrument_track` — **never** pass the `{141AC902-...}` bridge ID reported afterward by `get_track`.
- **Serum Coarse-Pitch Bomb**: In `Serum`, `parameterNum: 10` (`A CoarsePit`) and `23` (`B CoarsePit`) **must remain `0.5` (`valueText == "--"`)** for zero transposition! Always read back `10` and `23` after sound design.

### Pitfall 4: Stuck Notes on Sustain Samplers & Loop Seam `CC 123` Tail-Chopping
- BandLab sustain samplers (`Strings`, `Horn`, `Trumpet`, `Flute`, `Koto`, `Warm Pad`) deadlock into infinite stuck notes if same-pitch notes overlap (`sameOv > 0`), legato/mono voices overlap (`anyOv > 0`), or a note tail touches `clip.cropEndTime`.
- **Rule**:
  - Enforce `sameOv == 0` (`>= 24 ticks` gap) on **all** tracks.
  - Enforce `anyOv == 0` (`>= 22 ticks` gap) on **all** monophonic/legato tracks (`Lead`, `Trumpet`, `Horn`, `Flute`, `Violins`, `Koto`, `Bass`, `Timpani`).
  - Clamp every note end to `<= clipEnd - 44 ticks`.
  - **Full Songs**: Write `CC 64 = 0` and `CC 123 = 0` at clip start `0` and `clipLen - 40`.
  - **Seamless Game BGM Loops**: Write `CC 64 = 0` at `0` only; **NEVER write `CC 123 = 0` at the loop end** (it chops reverb/pad tails and causes an audible click on wrap-around).
  - Call `command_reset_midi_and_audio` after major MIDI or synth edits.

### Pitfall 5: The Three CakeScript (Lua) Rollback & Coordinate Bombs
1. **Never write `clip.name = ...` in Lua**: Throws `"Failed to set clip name"` on linked instrument clips and rolls back all `SetMIDIEvents` in the run. Use MCP `rename_clip` via `call_edit_tool` instead.
2. **Always restore `cropStartTime` and `cropEndTime` after `clip:SetMIDIEvents(evs)`**: `SetMIDIEvents` shrinks the clip's right edge to the last event.
3. **Section-Clip Relative Coordinates & Unordered Clip Collections**:
   - `MIDISeqEvent.ticksStart` inside `GetMIDIEvents()` / `SetMIDIEvents()` is **always relative to `clip.startTime.ticks`** (`0 .. clipLen`), **NOT** project-absolute!
   - `tr.clips:GetAt(i)` is **not** guaranteed to be in chronological order after `copy_clip` / edits. Always index clips by `tostring(cl.cropStartTime.ticks)`!
   - Inside Lua `table.sort`, always write explicit `if a.st ~= b.st then return a.st < b.st end; return a.p < b.p` (never Lua `and/or` pseudo-ternaries, which violate strict weak ordering when the second branch is false!).

### Pitfall 6: 64 KB `run_cakescript` Limit on Large Arrangements
- `run_cakescript` accepts at most `65,536` bytes of Lua code. For full multi-section arrangements (`2,000–10,000+` notes), compile and audit offline in Python (`sonar_midi_toolkit`), export a line-oriented clip-relative stream `.txt` + backup Type-1 `.mid`, and ingest via `io.open` in `cakescript/02_atomic_stream_loader.lua`.

### Pitfall 7: Cross-Track `m2`/`b9` Clashes & Low-Mid Frequency Mud
- Enforce one **Master Harmonic Timeline** across all tracks per beat using semitone-free chord pitch-class palettes (`0` direct `diff == 1` clashes and `0` compound `diff % 12 == 1` minor-9th clashes).
- Enforce **4-Zone Register Separation**:
  - Zone 1 (`MIDI 35..55`): `SI-Bass` locked 1:1 with `SI-Drum Kit` Kick (`36`); `Timpani` strictly `50..62` on chord roots/fifths.
  - Zone 2 (`MIDI 52..68`): **At most ONE active mid-chord bed** (`Strings` or `Electric Piano` or `Warm Pad`); never pound low/mid piano chords here.
  - Zone 3 (`MIDI 59..88`): Spotlight leads (`Trumpet <= 79`, `Horn 55..71`, `Violins 67..88`, `Flute 69..88`, `Koto 62..83`) trading stereo **Call & Response**.
  - Zone 4 (`MIDI 67..93`): `Pianoteq 9` crisp upper bell/unison figures & short-decay (`< 180 ms`, no internal Delay) `Serum` crystal plucks.

---

## 3. Standard 6-Step Execution Workflow

1. **Inspect & Scan**: Query `list_tracks`, `get_project_context`, and run `scripts/scan_bandlab_soundbanks.ps1`. If auditing/overhauling an existing project, dump with `cakescript/01_dump_project_score.lua` and run `python -m sonar_midi_toolkit audit dump.txt`.
2. **Setup Timeline & Mix**: Configure `meterKeys`, `add_or_replace_tempo_map_entry`, `replace_markers`, initial clips (`copy_clip`), third-party reverb send bus (`FX Concert Hall` at `-2.5 dB`, no send on Bass), and balanced track faders (`-8.0 dB` to `-14.5 dB`, `Master` 0 plugins).
3. **Sound Design**: Shape `Serum` / `Space Lite` parameters via `set_instrument_plugin_parameter` / `set_plugin_parameter` and verify `Serum` params `10` & `23` read `"--"`.
4. **Offline Compile & Zero-Clash Audit**: Build score with `sonar_midi_toolkit`, assert `report.passed == True` (`sameOv == 0`, mono `anyOv == 0`, `m2 == 0`, `b9 == 0`), and export `.txt` + `.mid`.
5. **Atomic Ingestion**: Call `search_cakescript_docs`, then run `cakescript/02_atomic_stream_loader.lua`. Rename any copied clips via MCP `rename_clip`.
6. **Live Readback Gate & Transport Reset**: Run `cakescript/04_post_write_readback_audit.lua`, confirm `live_m2_clashes=0` and `live_b9_clashes=0`, then run `command_reset_midi_and_audio` and `set_now_time` (`1:01:000`).
