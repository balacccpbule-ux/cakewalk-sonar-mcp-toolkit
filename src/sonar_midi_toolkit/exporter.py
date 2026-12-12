"""
Dual Exporter:
1. Line-oriented CakeScript clip-relative stream (`overhauled_events.txt`) for
   `cakescript/02_atomic_stream_loader.lua` (bypasses the 65,536-byte `run_cakescript`
   source limit and handles multi-section clips cleanly).
2. Standard Type-1 Multi-Track MIDI (`.mid`) file with embedded variable meter map,
   variable tempo map, and section markers.
"""

from __future__ import annotations

import struct
from collections import defaultdict
from typing import Dict, List, Sequence, Tuple

from .harmony import PPQN, SectionSpec, TrackSpec
from .sanitizer import NoteTuple


def export_cakescript_stream(
    out_path: str,
    clean_clips: Dict[Tuple[str, int], List[NoteTuple]],
    tracks: Sequence[TrackSpec],
    sections: Sequence[SectionSpec],
    is_seamless_loop: bool = False,
) -> None:
    """
    Write clip-relative MIDI events for CakeScript atomic ingestion.

    CRITICAL COORDINATE RULE:
    In Sonar CakeScript `clip:SetMIDIEvents(evs)`, `MIDISeqEvent.ticksStart` is
    ALWAYS relative to `clip.startTime.ticks` (`0 .. clip_len`), NOT project-absolute!
    For seamless game loops (`is_seamless_loop=True`), `CC 123 = 0` (All Notes Off)
    is omitted at the loop seam so reverb/pad release tails are not chopped.
    """
    sec_map = {s.index: s for s in sections}
    all_sec_ids = tuple(s.index for s in sections)

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for tr in tracks:
            active = tr.active_sections if tr.active_sections is not None else all_sec_ids
            for sec_idx in active:
                if (tr.track_id, sec_idx) not in clean_clips:
                    continue
                sec = sec_map[sec_idx]
                clip_len = sec.end_tick - sec.start_tick
                end_cc_tick = clip_len - 40
                f.write(
                    f"CLIP|{tr.track_id}|{sec.start_tick}|{sec.end_tick}|"
                    f"{sec.start_mbt}|{sec.end_mbt}|{tr.channel}\n"
                )
                f.write("C|0|64|0\n")
                if not is_seamless_loop:
                    f.write("C|0|123|0\n")
                for abs_st, dur, p, v in clean_clips[(tr.track_id, sec_idx)]:
                    rel_st = abs_st - sec.start_tick
                    if rel_st < 0 or rel_st + dur > end_cc_tick - 2:
                        raise ValueError(
                            f"Clip-relative bound error on track {tr.track_id} sec {sec_idx}: "
                            f"rel_st={rel_st}, dur={dur}, end_cc={end_cc_tick}"
                        )
                    f.write(f"N|{rel_st}|{dur}|{p}|{v}\n")
                if not is_seamless_loop:
                    f.write(f"C|{end_cc_tick}|64|0\n")
                    f.write(f"C|{end_cc_tick}|123|0\n")
        f.write("END\n")


def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n > 0:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _build_mtrk(events: List[Tuple[int, int, bytes]]) -> bytes:
    events.sort(key=lambda x: (x[0], x[1]))
    buf = bytearray()
    prev = 0
    for tick, _, payload in events:
        buf.extend(_vlq(max(0, tick - prev)))
        buf.extend(payload)
        prev = tick
    buf.extend(b"\x00\xFF\x2F\x00")
    return b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf)


def export_type1_midi(
    out_path: str,
    title: str,
    clean_clips: Dict[Tuple[str, int], List[NoteTuple]],
    tracks: Sequence[TrackSpec],
    sections: Sequence[SectionSpec],
    tempo_map: Sequence[Tuple[int, float]],
    meter_map: Sequence[Tuple[int, int, int]],
    ppqn: int = PPQN,
) -> None:
    """
    Export a standard Type-1 `.mid` file embedding variable meter signatures,
    tempo curves, section markers, and GM program assignments.
    `meter_map` entries are `(tick, numerator, denominator_power_of_two)` (e.g. 4/4 -> `(0, 4, 2)`).
    """
    meta_evs: List[Tuple[int, int, bytes]] = []
    tb = title.encode("utf-8")
    meta_evs.append((0, 0, b"\xFF\x03" + _vlq(len(tb)) + tb))
    for tick, num, den_pow in meter_map:
        meta_evs.append((tick, 1, bytes([0xFF, 0x58, 0x04, num, den_pow, 24, 8])))
    for tick, bpm in tempo_map:
        mpqn = int(round(60_000_000 / float(bpm)))
        meta_evs.append(
            (tick, 2, bytes([0xFF, 0x51, 0x03, (mpqn >> 16) & 0xFF, (mpqn >> 8) & 0xFF, mpqn & 0xFF]))
        )
    for sec in sections:
        mb = sec.name.encode("utf-8")
        meta_evs.append((sec.start_tick, 3, b"\xFF\x06" + _vlq(len(mb)) + mb))

    notes_by_track: Dict[str, List[NoteTuple]] = defaultdict(list)
    for (tid, _), cns in clean_clips.items():
        notes_by_track[tid].extend(cns)

    mtrks = [_build_mtrk(meta_evs)]
    non_drum_slot = 0
    for tr in tracks:
        if tr.channel == 10:
            m_ch = 9
        else:
            m_ch = non_drum_slot if non_drum_slot < 9 else non_drum_slot + 1
            non_drum_slot = (non_drum_slot + 1) % 15

        evs: List[Tuple[int, int, bytes]] = []
        nb = tr.name.encode("utf-8")
        evs.append((0, 0, b"\xFF\x03" + _vlq(len(nb)) + nb))
        if m_ch != 9:
            evs.append((0, 1, bytes([0xC0 | m_ch, tr.gm_program & 0x7F])))
        for st, dur, p, v in sorted(notes_by_track[tr.track_id], key=lambda x: (x[0], x[2])):
            evs.append((st, 3, bytes([0x90 | m_ch, p & 0x7F, v & 0x7F])))
            evs.append((st + dur, 2, bytes([0x80 | m_ch, p & 0x7F, 0])))
        mtrks.append(_build_mtrk(evs))

    with open(out_path, "wb") as mf:
        mf.write(b"MThd" + struct.pack(">IHhH", 6, 1, len(mtrks), ppqn))
        for chunk in mtrks:
            mf.write(chunk)
