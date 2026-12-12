"""
Example 1: 16-Bar Seamless Game Combat Loop Generator (`IS_SEAMLESS_LOOP = True`).

Demonstrates:
- Unified 4-zone register separation (Bass [36..52], Mid Strings [52..68], Lead [64..84], High Sparkle [74..92])
- Zero cross-track semitone / minor-9th collisions
- Seamless loop boundary engineering (`B9sus -> Em` loop-back cadence, matching
  opening/closing texture, and `is_seamless_loop=True` omitting `CC 123` tail-cut).
"""

import os
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sonar_midi_toolkit import (
    PPQN,
    SectionSpec,
    TimelinePlan,
    TrackSpec,
    audit_project_clips,
    chord_arp,
    export_cakescript_stream,
    export_type1_midi,
    sanitize_project_clips,
)


def build_seamless_combat_loop(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    b = PPQN

    sections = [
        SectionSpec(1, "Combat Loop", 0, 16 * 4 * b, "1:01:000", "17:01:000"),
    ]
    tracks = [
        TrackSpec("501", "Chrono Lead (Serum)",   1,  True,  (67, 88), gm_program=81),
        TrackSpec("557", "Tactical Strings",      1,  False, (52, 68), gm_program=48),
        TrackSpec("304", "High Bell Piano",       1,  False, (71, 93), gm_program=0),
        TrackSpec("485", "Pulse Bass (SI-Bass)",  1,  True,  (36, 55), gm_program=33),
        TrackSpec("422", "Combat Kit (SI-Drums)", 10, False, (35, 59), gm_program=0),
    ]

    plan = TimelinePlan()
    prog = [
        "Em", "C69", "D69", "Bm7",
        "Am9", "C69", "F#m7", "B9",
        "C69", "D69", "G69", "Em",
        "Am9", "F#m7", "B9sus", "B9",  # Bar 16 B9 resolves seamlessly back to Bar 1 Em!
    ]
    for cname in prog:
        plan.add_bar(1, 4, cname)

    raw = defaultdict(list)

    def add_pitched(tid: str, st: float, dur: float, pitch: int, vel: int) -> None:
        tr = next(t for t in tracks if t.track_id == tid)
        lo, hi = tr.pitch_range
        res = plan.clamp_note_to_harmony(int(st), int(dur), pitch, lo, hi, sections[0].end_tick)
        if res:
            raw[tid].append((res[0], res[1], res[2], vel))

    for bar_i, bar in enumerate(plan.bars):
        st = bar.start_tick
        ch = plan.chords[bar.chords_per_beat[0]]

        # 1:1 Bass & Kick transient lock
        for beat in range(4):
            add_pitched("485", st + beat * b, 0.44 * b, ch.bass, 102 if beat == 0 else 94)
            add_pitched("485", st + (beat + 0.5) * b, 0.42 * b, ch.alt_bass, 88)
            raw["422"].append((st + beat * b, 120, 36 if beat in (0, 2) else 38, 106))
            raw["422"].append((st + beat * b, 100, 42, 76))
            raw["422"].append((int(st + (beat + 0.5) * b), 100, 42, 68))

        # Sole mid-register harmonic bed
        for half in (0, 2):
            for p in ch.str_mid:
                add_pitched("557", st + half * b, 1.85 * b, p, 82)

        # Call & Response between Lead (first 2 beats) and High Bell Piano (beats 3-4)
        lead_arp = chord_arp(ch, 71, 86)
        add_pitched("501", st + 0.0 * b, 0.90 * b, lead_arp[1 % len(lead_arp)], 98)
        add_pitched("501", st + 1.0 * b, 0.44 * b, lead_arp[2 % len(lead_arp)], 96)
        add_pitched("501", st + 1.5 * b, 0.90 * b, lead_arp[-1], 102)

        pno_arp = chord_arp(ch, 74, 92)
        add_pitched("304", st + 2.5 * b, 0.44 * b, pno_arp[0], 86)
        add_pitched("304", st + 3.0 * b, 0.44 * b, pno_arp[1 % len(pno_arp)], 88)
        if bar_i < 15:
            add_pitched("304", st + 3.5 * b, 0.42 * b, pno_arp[-1], 90)

    clean = sanitize_project_clips(raw, tracks, sections)
    report = audit_project_clips(clean, tracks, sections)
    print(report.format_summary())
    if not report.passed:
        raise RuntimeError("Audit failed on seamless combat loop!")

    stream_path = out_dir / "seamless_loop_events.txt"
    midi_path = out_dir / "seamless_combat_loop_126bpm.mid"
    export_cakescript_stream(str(stream_path), clean, tracks, sections, is_seamless_loop=True)
    export_type1_midi(
        str(midi_path),
        title="Seamless Combat Loop Demo (126 BPM)",
        clean_clips=clean,
        tracks=tracks,
        sections=sections,
        tempo_map=[(0, 126.0)],
        meter_map=[(0, 4, 2)],
    )
    print(f"Exported: {stream_path} and {midi_path}")


if __name__ == "__main__":
    build_seamless_combat_loop(ROOT / "out" / "seamless_demo")
