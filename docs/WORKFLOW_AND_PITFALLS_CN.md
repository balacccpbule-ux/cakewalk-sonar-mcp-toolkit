# Cakewalk Sonar MCP 编曲工具链 — 完整开发流程与七大避坑手册

本文档系统沉淀了通过 **Cakewalk Sonar 内置 MCP 服务器（`http://127.0.0.1:53124/mcp`）** 驱动 AI 代理完成多曲风完整工程（管弦交响、前卫变拍、游戏无缝循环战斗 BGM、芯片摇滚、日系流行改编）的开发流程、底层引擎陷阱与声学工程规范。

---

## 一、 双层 MCP 调用架构与宿主边界

Cakewalk Sonar 的 `CakeServices.exe` 暴露的是**「高频直连工具 + `search_tools` 动态检索 500+ 子工具 + `run_cakescript` Lua 批量引擎」**双层架构：

```mermaid
flowchart LR
    A["AI 代理 / Python 编译器"] --> B["15+ 直连高频工具<br/>list_tracks / set_track_volume 等"]
    A --> C["search_tools 动态发现<br/>返回子工具 Schema + 实时工程快照"]
    C --> D["call_query_tool<br/>只读查询 (零弹窗)"]
    C --> E["call_edit_tool<br/>单步可撤销编辑 (Undoable)"]
    A --> F["search_cakescript_docs<br/>会话必调门禁"]
    F --> G["run_cakescript<br/>Lua 批量 MIDI 流式灌入与回读审计"]
```

### 1.1 连接与前置门禁
1. 在 Sonar 顶部菜单打开 **视图 (View) → AI Assist → MCP**，开启 **「启用 MCP 服务器」**（开启后内置聊天自动停用，因同一时刻仅允许单一 AI 控制活动工程）。
2. **宿主必须已打开一个 `.cwp` 活动工程**，否则项目级查询均返回无活动工程。
3. **`run_cakescript` 强制前置门禁**：每个会话首次调用 `run_cakescript` 前，**必须先调用至少一次 `search_cakescript_docs`**，否则宿主会直接拒绝运行脚本。
4. **模态对话框禁区**：MCP 不支持静默保存 `.cwp` 或自动导出音频文件（触发原生 Win32 文件弹窗会导致阻塞）。一旦工具返回 `execution: "awaiting_user"` 或 `dialogOpen: true`，必须立即停止后续调用并提示用户手动处理弹窗；完工后提醒用户按 **`Ctrl+S`** 保存，并通过 **文件 → 导出 → 音频** 导出。

---

## 二、 七大致命陷阱与强制规避协议（必读）

### 陷阱 1：免费版 BandLab 自带 VST3 效果器注入「每 30.5 秒断音黑洞」
- **现象**：向 `Master` 总线或任意分轨插入 BandLab 自带 VST3 效果器（如 `Clean Limiter`、`Studio Reverb`、`EQ3-M`）后，播放与导出的音频每 **`30.5 秒`** 出现持续 **`0.48 秒` 的 `-97.1 dB` 静音黑洞**，并在 **`15.0 秒`** 处出现 `-10 dB` 周期性衰减（未激活试用门控）。
- **强制规避**：
  1. **`Master` 总线保持 `0` 插件直通**（先用 `get_fx_rack` 检查 `Master` 并清空任何 BandLab 限制器/EQ），通过分轨推子（`-8.0 dB` 至 `-14.5 dB`）预留约 `-4 dB` 总线峰值余量。
  2. **空间混响统一走独立发送总线（如 `FX Concert Hall`）**，仅挂载永久免费或已授权的第三方 VST3 混响（如 `Cymatics Space Lite`，设 `100% Wet`）。

### 陷阱 2：云端未下载音色「假加载无声」与本地采样硬拉失真
- **现象 A（全轨无声）**：`search_plugins` 会列出 200+ 款 `BandLab VST Shell` 音源，但未在本地下载的云端音色在磁盘上只有空目录（`0` 个 `.wav`）。调用 `create_instrument_track` 会返回 `isValid: true, isLoaded: true`，实际播放 **100% 无声**。
- **现象 B（高音发尖失真）**：即便音色库已下载，若编写的旋律超出本地最高 `.wav` 采样音高过多（例如本地 `trumpet-clean` 最高采样为 `077-trumpet-clean.wav = F5`，却把小号写到 `C6 = MIDI 84` 强行硬拉 `+7` 个半音），会产生严重的塑料感变调失真。
- **强制规避**：建轨与配器前先运行 [`scripts/scan_bandlab_soundbanks.ps1`](../scripts/scan_bandlab_soundbanks.ps1)，**仅使用体积 `> 0.5 MB` 的本地音色库，且严格把各轨音域限制在实测最高采样音高 +2 半音以内**（更高旋律交由采样上限达 `MIDI 100+` 的 `Violin Section`、`Flute` 或物理建模 `Pianoteq 9`）。

### 陷阱 3：空壳采样器、VST2 双 ID 混淆与 `Serum` 粗调移调炸弹
- **空壳与黑盒插件**：`Kontakt 7/8`、`Spitfire LABS`、`sforzando` 新建轨道默认无音色；`Vital` 的合成参数在 MCP 中返回 `unavailable: true`。优先选用开箱即响的原生 `SI-*` 系列、`Pianoteq 9` 与 315 个参数全可读写的 `Serum`。
- **VST2 双 ID 混淆**：`create_instrument_track` **必须传入 `search_plugins` 查到的目录 `pluginId`**（如 `Serum` 为 `{0E248FBC-633A-096E-049F-F2ADB8C384F8}`），严禁把建轨后 `get_track` 返回的 VST2 桥接包装 ID（`{141AC902-...}`）拿去建轨。
- **`Serum` 粗调音高炸弹**：`Serum` 的 `parameterNum: 10`（`A CoarsePit`）与 `23`（`B CoarsePit`）必须保持 **`0.5`（`valueText == "--"`）** 才是标准零移调！捏完音色后必须回读校验 `10` 与 `23` 均为 `"--"`。

### 陷阱 4：持续类采样器「长音无限卡死」与无缝循环 `CC 123` 切尾咔哒声
- **现象**：BandLab 持续类采样音源（弦乐、圆号、小号、长笛、古筝、Pad）一旦遇到同音重叠（`sameOv > 0`）、连奏单音重叠（`anyOv > 0`）或音符尾部贴住片段裁剪右边界 `cropEndTime`，极易丢失 `NoteOff` 导致停止播放后仍有长音一直响。
- **强制防挂音清洗协议（已内置于 `sonar_midi_toolkit.sanitizer`）**：
  1. **全轨零同音重叠（`sameOv == 0`）**：同音高相邻两音之间强制保留 `>= 24 ticks` 松键间隙。
  2. **单音/连奏轨零任意重叠（`anyOv == 0`）**：`Serum Lead/Pluck`、`Trumpet`、`Horn`、`Flute`、`Violins`、`Koto`、`SI-Bass`、`Timpani` 同一时刻只保留单音，相邻音强制保留 `>= 22 ticks` 间隙。
  3. **右边界退让**：所有音符满足 `note_end <= clip_end - 44 ticks`。
  4. **完结曲 vs 无缝循环曲 `CC 123` 区分**：
     - **完结曲目**：每个分段 Clip 起点 `0` 与终点 `clip_len - 40` 均写入 `CC 64 = 0` 与 `CC 123 = 0`。
     - **游戏无缝循环 BGM**：**仅在起点写 `CC 64 = 0`，严禁在循环接缝终点写 `CC 123 = 0`**（否则回绕瞬间会一刀切断混响与 Pad 释音产生咔哒断点）。
  5. **引擎复位**：大规模改写 MIDI 后执行 `command_reset_midi_and_audio`。

### 陷阱 5：CakeScript (Lua) 三大回滚与坐标炸弹
1. **炸弹 A（`clip.name` 整批回滚）**：在 Lua 中对关联乐器轨片段赋值 `clip.name = "..."` 会触发底层 `"Failed to set clip name"` 异常并**回滚该次脚本内的全部 `SetMIDIEvents` 写入**（即便包在 `pcall` 中也不安全）。需要重命名片段时，律用 MCP 子工具 `rename_clip`。
2. **炸弹 B（`SetMIDIEvents` 自动缩水片段）**：调用 `clip:SetMIDIEvents(evs)` 后，片段右边界会自动收缩到最末事件位置。必须在紧随其后显式重设：
   ```lua
   clip:SetMIDIEvents(evs)
   clip.cropStartTime = project:ToTime(mbt0)
   clip.cropEndTime   = project:ToTime(mbt1)
   ```
3. **炸弹 C（多章节分段 Clip 相对坐标、乱序集合与伪三元排序崩溃）**：
   - `GetMIDIEvents()` / `SetMIDIEvents()` 中的 **`se.ticksStart` 永远相对于 `clip.startTime.ticks`（从 `0` 起算）**，绝非工程全局绝对 Tick！
   - 执行 `copy_clip` 或片段编辑后，`tr.clips:GetAt(i)` 的内部顺序**不保证按时间先后排列**。灌入多章节工程时，必须按 `tostring(cl.cropStartTime.ticks)` 建立哈希映射定位目标 Clip。
   - Lua 的 `table.sort` 比较器严禁写成 `return (a.st ~= b.st) and (a.st < b.st) or (a.p < b.p)`（当 `a.st < b.st` 为 `false` 时会穿透求值 `a.p < b.p`，破坏严格弱序引发排序崩溃），必须写成显式 `if a.st ~= b.st then return a.st < b.st end; return a.p < b.p`。

### 陷阱 6：`run_cakescript` 64 KB 源码长度上限
- `run_cakescript` 的 `code` 参数上限为 `65,536` 字节。凡是超过 `1,500` 音符的中大型多轨编曲，一律采用本仓库的 **「Python 离线编译审计 → 生成行式相对坐标事件流 `.txt` + 备份 `.mid` → CakeScript `io.open` 流式原子灌入」** 架构，一次 Undo 事务即可毫秒级灌入上万音符。

### 陷阱 7：多轨跨八度小九度（`b9`）碰撞与中低频泥沼
- **数学根治方案（无半音对和弦色盘定理）**：许多 AI 按轨独立生成旋律与伴奏时，极易在同一拍混入 `C` 与 `C#`、`B3` 与 `C5`（`diff = 13`，刺耳小九度）或 `F` 与 `F#`。在 `sonar_midi_toolkit.harmony` 中，每一拍由唯一的主和声对象统管；只要该拍激活的五音/六音和弦色盘 $S \subset \mathbb{Z}_{12}$ 中**不含任何相邻半音对**（即 $\forall x \in S, (x+1) \bmod 12 \notin S$），则全工程 11 条有调乐器轨在任意八度上同时发声的任意两音 $p_1, p_2$ 必然满足 $|p_1 - p_2| \neq 1$ 且 $|p_1 - p_2| \bmod 12 \neq 1$，从数学上保证 **0 直接半音冲突 + 0 跨八度小九度冲突**。
- **四层音区硬隔离**：
  - **地基区（`MIDI 35..55`）**：`SI-Bass` 独占并与底鼓 `1:1` 瞬态咬合；`Timpani` 仅在 `50..62` 敲击和弦根五音重音。
  - **唯一中频和声床（`MIDI 52..68`）**：同一段落只允许一件中频铺底乐器（如 `Strings` 或 `Electric Piano`），严禁原声钢琴再在此区间踩踏板砸厚和弦。
  - **主奏对答区（`MIDI 59..88`）**：利用左右声像（如左圆号 `-16%` / 古筝 `-33%` 对答右长笛 `+27%` / 钢琴 `+9%`）做一问一答（Call & Response），高潮段再做双主题复调合流。
  - **高频晶莹区（`MIDI 67..93`）**：`Pianoteq 9` 清脆高音跑句与短衰减（`< 180 ms`、关停内置 Delay）的 `Serum` 钟表晶石脉冲。

---

## 三、 标准六步端到端工作流

1. **工程盘点与采样扫描**：运行 `scripts/scan_bandlab_soundbanks.ps1`；若是对既有 `.cwp` 工程做诊断或大修，先运行 `cakescript/01_dump_project_score.lua` 导出全轨事件，再执行 `python -m sonar_midi_toolkit audit live_project_dump.txt` 定位所有重叠与跨轨碰撞点。
2. **搭建时间轴、片段与总线混响**：配置拍号表、速度表（`add_or_replace_tempo_map_entry`）、章节标记（`replace_markers`）、初始分段 Clip（`copy_clip`）及挂载 `Cymatics Space Lite` 的 `FX Concert Hall` 发送总线（`Master` 保持 `0` 插件）。
3. **合成器与混音重塑**：用 `set_instrument_plugin_parameter` 精调 `Serum` 包络/滤波/合唱并回读确认 `10`、`23` 号粗调参数为 `"--"`；按声部层级设定各轨推子与声像。
4. **Python 离线编译与零碰撞门禁**：调用 `sonar_midi_toolkit` 编译总谱、执行防挂音清洗 `sanitize_project_clips` 与全项审计 `audit_project_clips`（断言 `report.passed == True`），同时导出 `.txt` 事件流与标准 Type-1 `.mid` 备份。
5. **CakeScript 原子流式灌入**：先调用一次 `search_cakescript_docs`，再运行 `cakescript/02_atomic_stream_loader.lua` 一键写入全部片段；若有复制的新增片段，用 MCP `rename_clip` 规范命名。
6. **实机回读验收与走带归零**：运行 `cakescript/04_post_write_readback_audit.lua` 确认实机 `sameOv=0`、单音轨 `anyOv=0`、`cropErr=0`、`live_m2_clashes=0`、`live_b9_clashes=0`，最后执行 `command_reset_midi_and_audio` 并将播放头归零至 `1:01:000`，按 **「已验证／未验证／设计边界／残余风险」** 四分法输出交付报告。
