# Verified Plugins, Synth Parameters & 4-Zone Acoustic Reference

> [!IMPORTANT]
> Before loading any `BandLab Technologies` VST3 instrument on a new workstation, always run [`scripts/scan_bandlab_soundbanks.ps1`](../scripts/scan_bandlab_soundbanks.ps1) to confirm which soundbanks have downloaded `.wav` files (`> 0.5 MB`) and what their highest sampled MIDI note is.

---

## 1. Whitelisted Zero-Dropout Plugins (Catalog `pluginId`)

Pass these catalog `pluginId` UUIDs to `create_instrument_track` or FX insertion tools (verify via `search_plugins` if plugin versions differ on another machine):

| Role | Plugin Name | Format / Vendor | Catalog `pluginId` | Sweet Spot & Notes |
|---|---|---|---|---|
| **Synth / Pluck / Lead** | `Serum` | VST2 (Xfer Records) | `{0E248FBC-633A-096E-049F-F2ADB8C384F8}` | 315 parameters exposed; keep Param `10` & `23` = `0.5` (`"--"`) |
| **Grand Piano** | `Pianoteq 9` | VST3 (Modartt) | `{56535450-7439-7170-6961-6E6F74657120}` | Physical modeling; keep in `MIDI 64..93` in full mixes to avoid low-mid mud |
| **Concert Hall Reverb** | `Cymatics Space Lite` | VST3 FX (Cymatics) | `{ABCDEF01-9182-FAEB-4379-6D615370634C}` | Free, `100% Wet` on send bus; **zero** BandLab 30.5s trial mute dropouts |
| **Acoustic / Rock Drums** | `SI-Drum Kit` | VST2 (Cakewalk Native) | `{81D81D45-1F37-2F4E-E157-6500190E09D8}` | Instant load, MIDI Channel `10` |
| **Electric Bass** | `SI-Bass Guitar` | VST2 (Cakewalk Native) | `{AF26DB3B-FEC7-E526-C7C5-3815B438FD06}` | Tight low end `MIDI 35..55`; `anyOv = 0`; no reverb send |
| **Synth Strings** | `SI-String Section` | VST2 (Cakewalk Native) | `{0D9CD314-8203-ACA3-F1BA-7896F2C3BCD7}` | Lightweight zero-cloud ensemble pad |
| **Electric Piano** | `SI-Electric Piano` | VST2 (Cakewalk Native) | `{9A2FD0E5-C1C5-2926-3FA0-8B45DBEDA75C}` | Lightweight zero-cloud Rhodes/EP |
| **Rhodes Mid Bed** | `Electric Piano` | VST3 (BandLab Local) | `{01F48D25-ADB9-D0FA-F79C-8B51BEADA2C9}` | `~42.4 MB` WAVs; warm dedicated mid-chord bed (`MIDI 53..69`) |
| **Ambient Halo** | `Warm Pad` | VST3 (BandLab Local) | `{0C51AFB5-A014-6665-DED8-1BE758AFFA53}` | `~23.4 MB` WAVs; airy open 5ths/6ths (`MIDI 57..78`) |
| **Symphonic Strings** | `String Orchestra` | VST3 (BandLab Local) | `{CC3ED262-A0E2-F2A9-F844-C77997C5C7AE}` | `~19.0 MB` WAVs; mid harmonic bed & spiccato ostinatos (`MIDI 50..69`) |
| **Lyrical High Strings** | `Violin Section` | VST3 (BandLab Local) | `{7A1D32D4-616F-B388-B029-7322326CD90D}` | `~10.5 MB` WAVs (sampled to `MIDI 100`); soaring leads (`MIDI 67..88`, `anyOv=0`) |
| **Agile Woodwind** | `Flute` | VST3 (BandLab Local) | `{25923EAB-EFC8-C176-D217-0B5F92B7DA65}` | `~8.35 MB` WAVs (sampled to `MIDI 105`); agile lead/echo (`MIDI 69..88`, `anyOv=0`) |
| **Noble Brass** | `French Horn` | VST3 (BandLab Local) | `{0B840840-20F3-A5CA-79D0-B12C9DFBD356}` | `~6.08 MB` WAVs; counter-melody & stereo calls (`MIDI 55..71`, `anyOv=0`) |
| **Heroic Lead Brass** | `Trumpet` | VST3 (BandLab Local) | `{865C01B9-268B-C160-1A67-0181957E41C4}` | `~3.87 MB` WAVs (**highest WAV = `F5 / MIDI 77`**; cap at `MIDI 59..79`, `anyOv=0`!) |
| **Orchestral Kettle Drum**| `Timpani` | VST3 (BandLab Local) | `{73493A25-94A5-916D-7DDF-E1189BED36A5}` | `~3.07 MB` WAVs (sampled `50..67`); strictly chord roots/fifths (`MIDI 50..62`, `anyOv=0`) |
| **Japanese Plucked** | `Koto` | VST3 (BandLab Local) | `{C5D27DF9-B4F5-58C6-5F48-EA5098A50DB0}` | `~1.34 MB` WAVs; pentatonic/Dorian plucks (`MIDI 62..83`, `anyOv=0`) |

---

## 2. `Serum` & `Cymatics Space Lite` Parameter Recipes

- **Instrument Parameters**: `call_edit_tool({ name: "set_instrument_plugin_parameter", arguments: { trackId, parameterNum, value } })`
- **Bus FX Parameters**: `call_edit_tool({ name: "set_plugin_parameter", arguments: { trackId: "<BusId>", pluginIndex: 1, parameterNum, value } })`

| Plugin | `parameterNum` | Parameter | Recommended Recipes (`value` → `valueText`) |
|---|---:|---|---|
| **Serum** | `10` / `23` | `A CoarsePit` / `B CoarsePit` | **MUST STAY `0.5` (`"--"`)** — changing this transposes the whole synth out of key! |
| **Serum** | `6` / `7` | `A Unison` / `A UniDet` | Clockwork Crystal Pluck: `6 = 0.14` (`3` voices), `7 = 0.13` (`0.02`); Soaring Lead: `6 = 0.20` (`4`), `7 = 0.18` (`0.03`) |
| **Serum** | `215` / `170` / `33` / `43` | `Osc S On` / `SubOscShape` / `Sub Level` / `OscS>Fil` | Warm Bell Body: `215=1.0`, `170=0.4` (`Triangle`), `33=0.42`, `43=1.0`; Chiptune Bite: `170=0.8` (`Square`), `33=0.52` |
| **Serum** | `35` / `37` / `38` / `39` | `Env1 Atk / Dec / Sus / Rel` | Chronometer Celeste: `37=0.355` (`180 ms`), `38=0.0` (`-oo dB`), `39=0.32` (`107 ms`); Singing Lead: `38=0.88`, `39=0.34` |
| **Serum** | `216` / `45` / `46` / `47` | `Filter On` / `Cutoff` / `Reso` / `Driv` | Sparkling Crystal: `216=1.0`, `45=0.81` (`~4924 Hz`), `46=0.11`; Dark Tactical Pulse: `45=0.56` (`~683 Hz`), `47=0.34` |
| **Serum** | `157` / `116` / `158` / `160` | `Cho Enable` / `Cho_Wet` / `Dly` / `Rev` | `157=1.0`, `116=0.16` (`16%`); **always disable internal Delay & Reverb in dense mixes**: `158=0.0`, `160=0.0` |
| **Space Lite** | `244417433` | `GlobalMix` | `1.0` (`100%` Wet on send bus) |
| **Space Lite** | `1049873321` | `Mode` | `0.0` (`Space`) |
| **Space Lite** | `1453391819` | `Decay` | Symphonic/Pop Hall: `0.35..0.40` (`35%–40%`); Dark Ambient Hangar: `0.56..0.62` |
| **Space Lite** | `1050046983` | `Size` | Concert Hall: `0.52..0.58`; Vast Space: `0.75` |
| **Space Lite** | `1261458374` | `Predelay` | `0.11..0.14` (`28–35 ms`, preserves dry transient clarity) |
| **Space Lite** | `2112071064` / `2112074908` | `HPF` / `LPF` | `HPF = 0.40` (`235 Hz`, keeps low-end mud out of reverb); `LPF = 0.88` (`11.8 kHz`) |

---

## 3. `SI-Drum Kit` Channel 10 Key Map

| MIDI Pitch | Note | Drum Piece | Typical Usage |
|---:|---|---|---|
| `36` | `C2` | Kick Drum | Locked 1:1 with `SI-Bass` primary downbeat/syncopated transients |
| `37` | `C#2`| Side Stick / Rimshot | Clockwork intro ticks, `3/4` waltz pulse, quiet mountain verses |
| `38` | `D2` | Acoustic Snare | Backbeats (`2` & `4`), Stop-Time flam pickups, crescendo rolls |
| `42` | `F#2`| Closed Hi-Hat | 8th / 16th rhythmic pocket |
| `45` / `47` / `50` | `A2` / `B2` / `D3` | Low / Mid / High Tom | Section transition fills |
| `46` | `A#2`| Open Hi-Hat | End-of-phrase off-beat lift |
| `49` | `C#3`| Crash Cymbal | Section downbeat pillars & Tutti hits |
| `51` | `D#3`| Ride Cymbal | Chorus & Final-Boss high-speed drive |
| `53` | `F3` | Ride Bell | Delicate `3/4` clocktower waltz & final bell shimmer |
