# Cakewalk Sonar MCP Toolkit 🎹

**AI Agent Skill, Zero-Clash MIDI Compiler, Anti-Stuck-Note Sanitizer & CakeScript (Lua) Atomic Loader for Cakewalk Sonar MCP**  
**Cakewalk Sonar MCP 编曲工具链、零冲突和声编译器、防断音/防卡音审计器与 AI 代理实战指南**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-success.svg)](pyproject.toml)

A battle-tested, zero-dependency music engineering toolchain and drop-in **AI Agent Skill (`SKILL.md`)** for driving **Cakewalk Sonar's built-in MCP Server (`http://127.0.0.1:53124/mcp`)** from Claude Code, Google Antigravity, Cursor, Codex, or Windsurf — verified across progressive variable-meter orchestral scores (`4/4`, `5/4`, `3/4`, `2/4`), seamless game combat BGM loops, chiptune-prog, and modern J-Pop remixes.

一套零外部依赖的 **Cakewalk Sonar MCP** 实战编曲工具链与即插即用 **AI 代理技能包（`SKILL.md`）**，适用于 Claude Code、Google Antigravity、Cursor、Codex 等 AI 代理。涵盖从本地音色库扫描、零小九度冲突主和声编译、防卡死音符清洗、突破 64 KB 上限的 CakeScript (Lua) 流式原子灌入，到实机回读校验的完整闭环。

---

## ✨ Why This Toolkit Exists / 为什么需要这套工具链？

Directly prompting an LLM to write MIDI into Cakewalk Sonar via MCP without domain guardrails almost always hits **7 catastrophic DAW pitfalls**:

未加工程约束地让 AI 直接调用 Cakewalk Sonar MCP 编曲，几乎必踩以下 **七大深坑**：

| # | Pitfall / 常见致命深坑 | Root Cause / 真实根因 | Toolkit Solution / 本工具链根治方案 |
|---:|---|---|---|
| **1** | **Audio cuts to `-97 dB` silence every `30.5s`**<br/>每 30.5 秒周期性断音黑洞 | Free-tier BandLab bundled VST3 FX (`Clean Limiter`, `Studio Reverb`, `EQ3-M`) apply trial-gating dropouts | Pure `0`-plugin `Master` bus + headroom fader staging + free 3rd-party `Cymatics Space Lite` (`100% Wet`) on send bus |
| **2** | **Track loads (`isLoaded: true`) but plays 100% silently or sounds thin/chipmunk**<br/>轨道假加载全轨无声或高音硬拉失真 | Cloud BandLab soundbanks have empty folders (`0` `.wav`s); or notes exceed highest local `.wav` pitch (e.g. `Trumpet` ceiling `F5 = 77` pushed to `C6 = 84`) | [`scripts/scan_bandlab_soundbanks.ps1`](scripts/scan_bandlab_soundbanks.ps1) scans local `.wav` MB size **and** true sampled MIDI pitch ceilings |
| **3** | **Entire synth track plays out of tune by 12+ semitones**<br/>`Serum` 整轨严重跑调 | Touching `Serum` `parameterNum: 10 / 23` (`A/B CoarsePit`) away from `0.5` (`"--"`), or passing VST2 bridge ID `{141AC902-...}` to `create_instrument_track` | Whitelisted catalog UUID table + post-edit `CoarsePit == "--"` assertion |
| **4** | **Infinite stuck drone notes after playback stops / loop seam click**<br/>停止播放后长音一直卡死 / 循环接缝咔哒声 | Sustain samplers lose `NoteOff` on overlapping notes (`sameOv > 0` / legato `anyOv > 0`) or notes touching `cropEndTime`; `CC 123` at loop end chops reverb tails | `sonar_midi_toolkit.sanitizer` enforces `sameOv == 0`, mono `anyOv == 0`, `cropEnd - 44t` margin, and loop-aware `CC 64 / 123` framing |
| **5** | **CakeScript rolls back all edits, shrinks clips, or scrambles section timing**<br/>Lua 脚本整批回滚、片段缩水或多章节错位 | Writing `clip.name` throws & rolls back transaction; `SetMIDIEvents` shrinks `cropEndTime`; `se.ticksStart` is **clip-relative** (`0..clipLen`), and `tr.clips:GetAt(i)` is unordered after `copy_clip` | [`cakescript/02_atomic_stream_loader.lua`](cakescript/02_atomic_stream_loader.lua) indexes clips by `cropStartTime.ticks`, converts to clip-relative ticks, avoids `clip.name`, and restores `cropStartTime..cropEndTime` |
| **6** | **`run_cakescript` fails on full songs (`> 65,536` bytes)**<br/>长曲超出 64 KB 脚本上限 | `run_cakescript` `code` maxLength is 64 KB | Python offline compiler exports compact `.txt` event stream + `.mid` backup; Lua `io.open` streams 10,000+ notes in `< 120` lines |
| **7** | **Harsh cross-track dissonance (`170+` `m2`/`b9` clashes) & low-mid mud**<br/>多轨各自用错音阶产生刺耳半音/小九度打架与中低频糊底 | Independent per-track generation mixes incompatible tensions (`C` vs `C#`, `B3` vs `C5` `b9`) and stacks Piano/Pad/Strings/Horn in `B1..G3` | `TimelinePlan` **Semitone-Free Chord Palette** engine (`0` `m2` + `0` `b9` clashes guaranteed!) + strict 4-zone register separation & `auditor.py` X-Ray gate |

---

## 🏗️ Architecture & End-to-End Workflow / 架构与工作流

```mermaid
flowchart TD
    S1["1. Environment & Project Scan<br/>scan_bandlab_soundbanks.ps1 + 01_dump_project_score.lua"] --> S2["2. Timeline & Clean Mix Setup<br/>Tempo/Meter Map + 0-Plugin Master + Space Lite Send Bus"]
    S2 --> S3["3. Offline Python Compile & Sanitize<br/>TimelinePlan (Zero-b9 Harmony) + sanitize_project_clips()"]
    S3 --> S4["4. Automated Quality Gate<br/>audit_project_clips(): sameOv=0, mono anyOv=0, m2=0, b9=0"]
    S4 --> S5["5. Dual Export<br/>Clip-Relative Stream (.txt) + Type-1 Multi-Track Backup (.mid)"]
    S5 --> S6["6. CakeScript Atomic Load & Live Readback<br/>02_atomic_stream_loader.lua -> 04_post_write_readback_audit.lua"]
```

---

## 📂 Repository Structure / 目录结构

```text
cakewalk-sonar-mcp-toolkit/
├── skills/
│   └── cakewalk-sonar-mcp/
│       └── SKILL.md                     # Drop-in AI Agent Skill (Claude Code / Antigravity / Cursor / Codex)
├── docs/
│   ├── WORKFLOW_AND_PITFALLS_CN.md      # 完整开发流程与七大避坑深度工程手册（中文详解）
│   └── PLUGIN_AND_SYNTH_REFERENCE.md    # Verified plugin UUIDs, Serum 315-param & Space Lite recipes
├── scripts/
│   └── scan_bandlab_soundbanks.ps1      # Scans local BandLab .wav soundbanks & true sampled MIDI pitch ceilings
├── cakescript/
│   ├── 01_dump_project_score.lua        # Exports live Sonar tracks/clips/events to text for offline X-Ray audit
│   ├── 02_atomic_stream_loader.lua      # Order-independent section-clip atomic MIDI stream loader
│   ├── 03_inline_short_piece_writer.lua # Self-contained <1,500-note Lua sanitizer & writer
│   └── 04_post_write_readback_audit.lua # Live Sonar engine verification (sameOv, anyOv, cropErr, m2/b9 clashes)
├── src/
│   └── sonar_midi_toolkit/              # Zero-dependency Python 3.9+ library & CLI
│       ├── harmony.py                   # Semitone-free zero-b9 chord vocabulary & variable-meter TimelinePlan
│       ├── sanitizer.py                 # Anti-stuck-note per-clip overlap & boundary sanitizer
│       ├── auditor.py                   # Range, overlap, and cross-track m2/b9 harmonic clash auditor
│       ├── exporter.py                  # Clip-relative CakeScript stream (.txt) & Type-1 (.mid) dual exporter
│       └── cli.py                       # `python -m sonar_midi_toolkit audit <dump.txt>`
├── examples/
│   ├── seamless_combat_loop_demo.py     # 16-bar seamless game combat BGM loop (`is_seamless_loop=True`)
│   └── the_missing_hour_99bars.py       # 99-bar, 9-chapter, variable-meter (4/4, 5/4, 3/4, 2/4), 12-track showcase
└── tests/
    └── test_toolkit.py                  # Unit test suite (math invariants, sanitizer, auditor, dual exporter)
```

---

## 🚀 Quick Start / 快速上手

### 1. Connect Cakewalk Sonar MCP / 开启 Sonar MCP 服务
1. Open **Cakewalk Sonar** and open or create an active project (`.cwp`).
2. Go to **View → AI Assist → MCP** and toggle **Enable MCP Server** (`http://127.0.0.1:53124/mcp`).
3. Add the streamable HTTP MCP server in your AI client:
   ```json
   {
     "mcpServers": {
       "sonar": {
         "type": "streamable-http",
         "url": "http://127.0.0.1:53124/mcp"
       }
     }
   }
   ```

### 2. Install the AI Agent Skill / 安装 AI 代理技能包
Copy [`skills/cakewalk-sonar-mcp`](skills/cakewalk-sonar-mcp) into your AI agent's skills directory:
- **Google Antigravity**: `~/.gemini/antigravity/skills/cakewalk-sonar-mcp/`
- **Claude Code**: `.claude/skills/cakewalk-sonar-mcp/` (or `~/.claude/skills/cakewalk-sonar-mcp/`)
- **Cursor / Codex / Windsurf**: Reference `skills/cakewalk-sonar-mcp/SKILL.md` in `.cursorrules` or `AGENTS.md`.

### 3. Scan Local Soundbanks & Pitch Ceilings / 扫描本机可用音源与采样音高上限
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\scan_bandlab_soundbanks.ps1
```

### 4. Compile & Audit Zero-Clash Arrangements / 离线编译与零冲突审计
Zero third-party packages are required (pure Python 3.9+ standard library):

```bash
# Install in editable mode (optional)
pip install -e .

# Generate 16-bar seamless game combat loop (.txt + .mid)
python examples/seamless_combat_loop_demo.py

# Generate 99-bar, 9-chapter variable-meter (4/4, 5/4, 3/4, 2/4) 12-track symphonic score (3,668 notes, 0 clashes)
python examples/the_missing_hour_99bars.py

# Audit a live Sonar score dump exported by cakescript/01_dump_project_score.lua
PYTHONPATH=src python -m sonar_midi_toolkit audit path/to/live_project_dump.txt

# Run unit tests
python -m unittest discover -s tests -v
```

---

## 📖 Deep-Dive Documentation / 深度文档索引

- 🇨🇳 **[完整开发流程与七大避坑手册 (`docs/WORKFLOW_AND_PITFALLS_CN.md`)](docs/WORKFLOW_AND_PITFALLS_CN.md)** — 详述双层工具调用机制、7 大致命陷阱复盘、无半音对和弦色盘数学定理、四层声学音区隔离及六步实机验收标准。
- 🎛️ **[白名单插件 UUID 与合成器调参速查 (`docs/PLUGIN_AND_SYNTH_REFERENCE.md`)](docs/PLUGIN_AND_SYNTH_REFERENCE.md)** — 已实测零断音 VST2/VST3 插件目录 ID、`Serum` 常用音色配方、`Cymatics Space Lite` 音乐厅混响参数与 `SI-Drum Kit` 键位表。
- 🤖 **[AI Agent Skill (`skills/cakewalk-sonar-mcp/SKILL.md`)](skills/cakewalk-sonar-mcp/SKILL.md)** — 供各类编码/编曲 AI 代理直接加载的系统级操作准则。

---

## 📜 License

Released under the [MIT License](LICENSE).
