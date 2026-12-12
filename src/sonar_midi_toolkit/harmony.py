"""
Master Harmonic Timeline & Zero-b9 Chord Vocabulary Engine.

Key Theorem (Semitone-Free Pitch-Class Palette):
If a beat's active pitch-class palette S (subset of Z_12) contains NO adjacent
semitone pair (i.e. for all x in S, (x + 1) mod 12 not in S), then ANY two notes
p1, p2 chosen from S across ALL tracks and ANY octaves satisfy:
  - abs(p1 - p2) != 1        (0 direct minor-2nd clashes)
  - abs(p1 - p2) % 12 != 1   (0 compound minor-9th / b9 clashes)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

PPQN = 960


@dataclass(frozen=True)
class ChordSpec:
    name: str
    bass: int
    alt_bass: int
    timp: int
    str_mid: Tuple[int, ...]
    pad_air: Tuple[int, ...]
    horn_anchor: int
    pcs: Tuple[int, ...]


@dataclass(frozen=True)
class SectionSpec:
    index: int
    name: str
    start_tick: int
    end_tick: int
    start_mbt: str
    end_mbt: str


@dataclass(frozen=True)
class TrackSpec:
    track_id: str
    name: str
    channel: int
    is_mono: bool
    pitch_range: Tuple[int, int]
    gm_program: int = 0
    active_sections: Optional[Tuple[int, ...]] = None


def verify_chord_zero_semitone(chord: ChordSpec) -> None:
    """Assert that chord.pcs has zero semitone-adjacent pitch classes and all voicings belong to pcs."""
    pc_set = set(chord.pcs)
    for x in pc_set:
        if ((x + 1) % 12) in pc_set:
            raise ValueError(f"Chord '{chord.name}' contains semitone-adjacent pitch classes in {chord.pcs}")
    for label, p in (
        ("bass", chord.bass),
        ("alt_bass", chord.alt_bass),
        ("timp", chord.timp),
        ("horn_anchor", chord.horn_anchor),
    ):
        if (p % 12) not in pc_set:
            raise ValueError(f"Chord '{chord.name}' {label}={p} (pc={p % 12}) not in pcs {chord.pcs}")
    for p in list(chord.str_mid) + list(chord.pad_air):
        if (p % 12) not in pc_set:
            raise ValueError(f"Chord '{chord.name}' voicing pitch {p} (pc={p % 12}) not in pcs {chord.pcs}")


DEFAULT_ZERO_B9_CHORDS: Dict[str, ChordSpec] = {
    "Em":     ChordSpec("Em",     40, 47, 52, (52, 59, 67), (59, 67), 59, (4, 7, 9, 11, 2)),
    "Em69":   ChordSpec("Em69",   40, 47, 52, (52, 59, 66), (59, 66), 61, (4, 6, 9, 11, 1)),
    "C69":    ChordSpec("C69",    36, 43, 55, (52, 57, 62), (60, 67), 60, (0, 2, 4, 7, 9)),
    "D69":    ChordSpec("D69",    38, 45, 50, (54, 57, 62), (62, 69), 62, (2, 4, 6, 9, 11)),
    "G69":    ChordSpec("G69",    43, 50, 55, (55, 59, 62), (59, 67), 62, (7, 9, 11, 2, 4)),
    "Am9":    ChordSpec("Am9",    45, 40, 57, (52, 57, 64), (57, 64), 60, (9, 0, 2, 4, 7)),
    "Bm7":    ChordSpec("Bm7",    47, 42, 59, (54, 59, 62), (59, 66), 62, (11, 2, 4, 6, 9)),
    "F#m7":   ChordSpec("F#m7",   42, 49, 54, (54, 57, 64), (57, 66), 61, (6, 9, 11, 1, 4)),
    "A9":     ChordSpec("A9",     45, 52, 57, (55, 61, 64), (57, 64), 61, (9, 11, 1, 4, 7)),
    "B9":     ChordSpec("B9",     47, 42, 59, (54, 59, 63), (59, 66), 63, (11, 1, 3, 6, 9)),
    "G#dim7": ChordSpec("G#dim7", 44, 47, 56, (56, 59, 62), (59, 68), 62, (8, 11, 2, 5)),
    "Emaj":   ChordSpec("Emaj",   40, 47, 52, (52, 59, 68), (59, 68), 64, (4, 6, 8, 11, 1)),
    "C#m9":   ChordSpec("C#m9",   37, 44, 56, (56, 61, 64), (56, 64), 61, (1, 4, 6, 8, 11)),
    "Amaj":   ChordSpec("Amaj",   45, 52, 57, (52, 57, 61), (57, 66), 61, (9, 11, 1, 4, 6)),
    "B9sus":  ChordSpec("B9sus",  47, 42, 59, (54, 59, 64), (59, 66), 61, (11, 1, 4, 6, 9)),
    "B69":    ChordSpec("B69",    47, 42, 59, (54, 59, 63), (59, 66), 63, (11, 1, 3, 6, 8)),
}

for _c in DEFAULT_ZERO_B9_CHORDS.values():
    verify_chord_zero_semitone(_c)


def snap_to_chord(pitch: int, chord: ChordSpec, lo: int, hi: int) -> int:
    """Snap target MIDI pitch to the closest pitch in chord.pcs within [lo, hi]."""
    pc_set = set(chord.pcs)
    candidates = [p for p in range(lo, hi + 1) if (p % 12) in pc_set]
    if not candidates:
        raise ValueError(f"No consonant pitch for chord '{chord.name}' in [{lo}..{hi}]")
    return min(candidates, key=lambda p: (abs(p - pitch), -p))


def chord_arp(chord: ChordSpec, lo: int, hi: int) -> List[int]:
    """Return sorted consonant MIDI pitches of chord within [lo, hi]."""
    pc_set = set(chord.pcs)
    return [p for p in range(lo, hi + 1) if (p % 12) in pc_set]


@dataclass
class BarEntry:
    bar_number: int
    section_index: int
    start_tick: int
    beats: int
    chords_per_beat: Tuple[str, ...]


@dataclass
class TimelinePlan:
    """Variable-meter bar-by-bar harmonic timeline with beat-accurate chord lookup."""
    chords: Dict[str, ChordSpec] = field(default_factory=lambda: dict(DEFAULT_ZERO_B9_CHORDS))
    ppqn: int = PPQN
    bars: List[BarEntry] = field(default_factory=list)

    @property
    def total_ticks(self) -> int:
        if not self.bars:
            return 0
        last = self.bars[-1]
        return last.start_tick + last.beats * self.ppqn

    def add_bar(self, section_index: int, beats: int, chords: Sequence[str] | str) -> BarEntry:
        if isinstance(chords, str):
            chord_list = tuple([chords] * beats)
        else:
            chord_list = tuple(chords)
        if len(chord_list) != beats:
            raise ValueError(f"Bar expects {beats} beat chords, got {len(chord_list)}")
        for cname in chord_list:
            if cname not in self.chords:
                raise KeyError(f"Unknown chord '{cname}'")
        st = self.total_ticks
        entry = BarEntry(
            bar_number=len(self.bars) + 1,
            section_index=section_index,
            start_tick=st,
            beats=beats,
            chords_per_beat=chord_list,
        )
        self.bars.append(entry)
        return entry

    def chord_at_tick(self, tick: int) -> ChordSpec:
        for b in self.bars:
            en = b.start_tick + b.beats * self.ppqn
            if b.start_tick <= tick < en:
                bi = min(b.beats - 1, (tick - b.start_tick) // self.ppqn)
                return self.chords[b.chords_per_beat[bi]]
        if not self.bars:
            raise ValueError("TimelinePlan has no bars")
        return self.chords[self.bars[-1].chords_per_beat[-1]]

    def clamp_note_to_harmony(
        self,
        st: int,
        dur: int,
        pitch: int,
        lo: int,
        hi: int,
        section_end_tick: int,
        right_margin: int = 48,
        bleed_gap: int = 24,
    ) -> Optional[Tuple[int, int, int]]:
        """
        Snap `pitch` to the active chord at `st` within `[lo, hi]` and truncate `dur`
        before any subsequent beat whose chord excludes `pitch % 12`, as well as
        before `section_end_tick - right_margin`.
        """
        max_end = section_end_tick - right_margin
        if st < 0 or st >= max_end - 30 or dur < 30:
            return None
        c0 = self.chord_at_tick(st)
        snapped = snap_to_chord(pitch, c0, lo, hi)
        check_t = ((st // self.ppqn) + 1) * self.ppqn
        while check_t < min(st + dur, max_end):
            c_next = self.chord_at_tick(check_t)
            if (snapped % 12) not in c_next.pcs:
                max_end = min(max_end, check_t - bleed_gap)
                break
            check_t += self.ppqn
        final_dur = min(dur, max_end - st)
        if final_dur < 30:
            return None
        return (st, final_dur, snapped)
