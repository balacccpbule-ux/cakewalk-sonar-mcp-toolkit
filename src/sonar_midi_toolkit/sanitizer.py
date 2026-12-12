"""
Anti-Stuck-Note MIDI Sanitizer for Cakewalk Sonar Sustain & Sampled Instruments.

BandLab VST Shell sustain instruments (Strings, Horn, Trumpet, Flute, Koto, Pad)
and legato basses will suffer permanent stuck notes (lost NoteOff state) if:
1. Two notes of the same pitch overlap (`sameOv > 0`).
2. A monophonic/legato track triggers overlapping pitches (`anyOv > 0`).
3. A note's NoteOff touches or crosses `clip.cropEndTime`.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Sequence, Tuple

from .harmony import SectionSpec, TrackSpec

# (abs_start_tick, duration_ticks, midi_pitch, velocity)
NoteTuple = Tuple[int, int, int, int]


def sanitize_clip_notes(
    notes: Iterable[NoteTuple],
    clip_start: int,
    clip_end: int,
    is_mono: bool,
    right_margin: int = 44,
    mono_gap: int = 22,
    same_pitch_gap: int = 24,
    min_dur: int = 30,
) -> List[NoteTuple]:
    """
    Sanitize all notes belonging to one section clip `[clip_start, clip_end)`:
    - Clamps all note ends to `<= clip_end - right_margin`
    - Deduplicates identical `(start, pitch)` triggers
    - Enforces `anyOv == 0` with `>= mono_gap` ticks on monophonic tracks
    - Enforces `sameOv == 0` with `>= same_pitch_gap` ticks on all tracks
    """
    max_end = clip_end - right_margin
    valid = [
        (int(st), int(dur), int(p), max(1, min(127, int(v))))
        for st, dur, p, v in notes
        if clip_start <= int(st) < max_end and int(dur) >= min_dur
    ]
    valid.sort(key=lambda x: (x[0], x[2], -x[3]))

    dedup: List[List[int]] = []
    for st, dur, p, v in valid:
        clamped_dur = min(dur, max_end - st)
        if clamped_dur < min_dur:
            continue
        if dedup and dedup[-1][0] == st and dedup[-1][2] == p:
            dedup[-1][1] = max(dedup[-1][1], clamped_dur)
            dedup[-1][3] = max(dedup[-1][3], v)
        else:
            dedup.append([st, clamped_dur, p, v])

    if is_mono:
        collapsed: List[List[int]] = []
        for n in dedup:
            if collapsed and collapsed[-1][0] == n[0]:
                if n[2] > collapsed[-1][2]:
                    collapsed[-1] = n
            else:
                collapsed.append(n)
        mono_clean: List[List[int]] = []
        for n in collapsed:
            if mono_clean and mono_clean[-1][0] + mono_clean[-1][1] > n[0] - mono_gap:
                new_d = n[0] - mono_gap - mono_clean[-1][0]
                if new_d < min_dur:
                    continue
                mono_clean[-1][1] = new_d
            mono_clean.append(n)
        dedup = mono_clean

    by_pitch: Dict[int, List[List[int]]] = defaultdict(list)
    for n in dedup:
        by_pitch[n[2]].append(n)

    kept: List[NoteTuple] = []
    for _, plist in by_pitch.items():
        plist.sort(key=lambda x: x[0])
        p_clean: List[List[int]] = []
        for n in plist:
            if p_clean and p_clean[-1][0] + p_clean[-1][1] > n[0] - same_pitch_gap:
                new_d = n[0] - same_pitch_gap - p_clean[-1][0]
                if new_d < min_dur:
                    continue
                p_clean[-1][1] = new_d
            p_clean.append(n)
        for st, dur, p, v in p_clean:
            kept.append((st, dur, p, v))

    kept.sort(key=lambda x: (x[0], x[2]))
    return kept


def sanitize_project_clips(
    raw_notes_by_track: Dict[str, Sequence[NoteTuple]],
    tracks: Sequence[TrackSpec],
    sections: Sequence[SectionSpec],
    right_margin: int = 44,
) -> Dict[Tuple[str, int], List[NoteTuple]]:
    """
    Partition and sanitize `raw_notes_by_track` across every active `(track_id, section_index)` clip.
    """
    all_sec_ids = tuple(s.index for s in sections)
    sec_map = {s.index: s for s in sections}
    clean_clips: Dict[Tuple[str, int], List[NoteTuple]] = {}

    for tr in tracks:
        active = tr.active_sections if tr.active_sections is not None else all_sec_ids
        t_notes = raw_notes_by_track.get(tr.track_id, ())
        for sec_idx in active:
            sec = sec_map[sec_idx]
            sub = [n for n in t_notes if sec.start_tick <= n[0] < sec.end_tick]
            clean_clips[(tr.track_id, sec_idx)] = sanitize_clip_notes(
                sub,
                clip_start=sec.start_tick,
                clip_end=sec.end_tick,
                is_mono=tr.is_mono,
                right_margin=right_margin,
            )
    return clean_clips
