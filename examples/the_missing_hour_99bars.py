# -*- coding: utf-8 -*-
"""
Major Overhaul Generator for 《借来的时辰 · The Missing Hour》 (gmmcptest.cwp)
99 Bars, 9 Chapters, Variable Time Signatures (4/4, 5/4, 2/4, 3/4), 12 Tracks, 97 Section Clips.
Enforces:
- 100% Unified Master Harmonic Timeline (0 m2 clashes, 0 b9 clashes across all 11 pitched tracks)
- Strict 4-Zone Acoustic Register Separation & Local Sample Ceiling Discipline
- Zero same-pitch overlap (sameOv == 0) on all tracks & zero any-overlap (anyOv == 0) on mono tracks
- Preserves and glorifies both original motifs:
  * Motif A ("天狗的口哨 / 十三响"): B-B -> C#-D-B -> G-F#-E (and blue-note C natural harmonized cleanly!)
  * Motif B ("借来的时辰"): G5 -> A5 -> E5 -> G5 -> B5 -> A5 -> F#5 -> D5 -> E5
"""

import os
import struct
from collections import defaultdict

from pathlib import Path
OUT_DIR = str(Path(__file__).resolve().parents[1] / "out" / "missing_hour")
os.makedirs(OUT_DIR, exist_ok=True)

PPQN = 960
B = 960  # 1 quarter-note beat

# Exact 9 Sections in gmmcptest.cwp: (sec_idx, name, start_tick, end_tick, start_mbt, end_mbt)
SECTIONS = [
    (1, "偷走一拍",       0,      19200,  "1:01:000",  "6:01:000"),
    (2, "天狗的口哨",     19200,  70080,  "6:01:000",  "19:01:000"),
    (3, "雨从下往上落",   70080,  118080, "19:01:000", "32:01:000"),
    (4, "隔山答",         118080, 160320, "32:01:000", "43:01:000"),
    (5, "借来的时辰",     160320, 217920, "43:01:000", "58:01:000"),
    (6, "钟楼无重力",     217920, 238080, "58:01:000", "65:01:000"),
    (7, "追自己的影子",   238080, 286080, "65:01:000", "78:01:000"),
    (8, "双重地平线",     286080, 351360, "78:01:000", "95:01:000"),
    (9, "多出来的那一响", 351360, 370560, "95:01:000", "100:01:000"),
]

# Active sections per track (exact 97 clips in gmmcptest.cwp)
ACTIVE_CLIPS = {
    "537": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 暮色 · Warm Pad (poly)
    "501": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 倒针 · Serum (mono)
    "547": {2, 3, 4, 5, 7, 8, 9},        # 远山 · Horn (mono)
    "304": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 借来的时辰 · Pianoteq (poly)
    "557": {2, 3, 4, 5, 7, 8, 9},        # 逆流 · Strings (poly)
    "567": {2, 3, 4, 5, 6, 7, 8},        # 失重 · Violins (mono)
    "577": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 落钟 · Timpani (mono)
    "485": {2, 3, 4, 5, 6, 7, 8, 9},     # 追影 · SI Bass (mono)
    "422": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 疾风 · SI Kit (poly, ch 10)
    "593": {2, 4, 5, 7, 8, 9},           # 第十三响 · Trumpet (mono)
    "603": {1, 2, 3, 4, 5, 6, 7, 8, 9},  # 雨燕 · Koto (mono)
    "613": {2, 3, 4, 5, 6, 7, 8, 9},     # 隙间 · Flute (mono)
}

TRACK_META = {
    "537": ("暮色 · Warm Pad",      1,  False, (55, 78)),
    "501": ("倒针 · Serum",         1,  True,  (68, 95)),
    "547": ("远山 · Horn",          1,  True,  (55, 71)),
    "304": ("借来的时辰 · Pianoteq", 1,  False, (64, 93)),
    "557": ("逆流 · Strings",       1,  False, (50, 69)),
    "567": ("失重 · Violins",       1,  True,  (66, 88)),
    "577": ("落钟 · Timpani",       1,  True,  (50, 62)),
    "485": ("追影 · SI Bass",       1,  True,  (35, 55)),
    "422": ("疾风 · SI Kit",        10, False, (35, 59)),
    "593": ("第十三响 · Trumpet",    1,  True,  (59, 79)),
    "603": ("雨燕 · Koto",          1,  True,  (62, 84)),
    "613": ("隙间 · Flute",         1,  True,  (68, 88)),
}

# ---------------------------------------------------------------------------
# Pure zero-b9 Chord Vocabulary
# Notice: Every chord defines:
# - bass: primary root in SI Bass range (36..47)
# - alt_bass: fifth/alternating bass in SI Bass range (38..52)
# - timp: resonant Timpani pitch in [50..62]
# - str_mid: 3-note open voicing in [52..67] for Strings
# - pad_air: 2-note airy open 5th/6th/maj7 in [55..76] for Warm Pad
# - horn_n: primary consonant Horn anchor in [55..69]
# - safe_pcs: ordered list of pitch classes guaranteed to have ZERO semitone
#   or minor-9th clashes against bass, str_mid, pad_air, and each other!
#   Wait: notice that within ANY set of pitch classes that contains NO pair
#   differing by 1 semitone (mod 12), NO TWO NOTES IN ANY OCTAVE CAN EVER
#   HAVE diff == 1 OR diff % 12 == 1 OR diff % 12 == 11!
#   Wait: let's verify that mathematical theorem!!
#   If a chord's active pitch-class palette S (size 5 or 6, e.g. Pentatonic /
#   Hexatonic / 9th chord without semitone-adjacent pitch classes!) has NO
#   pair (x, y) in S with (x - y) % 12 == 1:
#   Then for ANY two pitches p1, p2 chosen from S across ALL 11 tracks and
#   ANY octaves:
#     abs(p1 - p2) % 12 is NEVER 1 and NEVER 11!!
#   Therefore:
#     - Direct semitone clashes (diff == 1): MATHEMATICALLY ZERO!
#     - Minor-9th clashes (diff % 12 == 1): MATHEMATICALLY ZERO!
# ---------------------------------------------------------------------------
# Let's check the 5- and 6-note palettes for E Dorian / Touhou Progression!
# 1. Em9:      {E(4), G(7), A(9), B(11), D(2)} or {E(4), F#(6), A(9), B(11), D(2)} or {E(4), G(7), B(11), D(2)} + F#(6) -> wait: F#(6) & G(7) are 1 st apart!
#    So on Em_dor: {E(4), G(7), A(9), B(11), C#(1), D? no C#(1)-D(2) is 1!} -> {E(4), G(7), A(9), B(11), D(2)} (5-note E minor pentatonic/m11!)
#    AND when melody hits F# or C# on E minor (Emadd9 / E Dorian): {E(4), F#(6), A(9), B(11), C#(1)} (5-note E6/9 Dorian shimmer - ZERO semitones!)
# 2. Cmaj9_6:  {C(0), D(2), E(4), G(7), A(9)} (Lush C6/9 Touhou IV chord - 5 notes, ZERO semitones!)
#    Or Cmaj7#11_noC: when B is present over C bass, C2(36) to B4(71) has diff=35 (35%12=11, major 7th + 2 octaves, NOT b9!), while B3 to C5 would be 13 (b9)! Using C6/9 {C(0), D(2), E(4), G(7), A(9)} gives glorious nostalgic ZUN warmth with ZERO b9 in any inversion!
# 3. D69:      {D(2), E(4), F#(6), A(9), B(11)} (Radiant D6/9 Touhou V-of-III - 5 notes, ZERO semitones!)
# 4. G69:      {G(7), A(9), B(11), D(2), E(4)} (Soaring G6/9 - 5 notes, ZERO semitones!)
# 5. Am9:      {A(9), C(0), D(2), E(4), G(7)} (Wistful Am11/9 - 5 notes, ZERO semitones! Supports Motif A's blue-note C5 cleanly!)
# 6. Bm7:      {B(11), D(2), E(4), F#(6), A(9)} (Noble Bm11 - 5 notes, ZERO semitones!)
# 7. F#m7:     {F#(6), A(9), B(11), C#(1), E(4)} (Dorian F#m11 - 5 notes, ZERO semitones! Supports C#5 cleanly!)
# 8. B7:       {B(11), D#(3), F#(6), A(9), C#(1)} (Heroic B9 Harmonic-Minor Dominant! Look at {11, 1, 3, 6, 9}: gaps are 2, 2, 3, 3, 2 - ZERO semitones!! Gives blazing D# leading-tone dominant tension!)
# 9. G#dim7:   {G#(8), B(11), D(2), F(5)} (ZUN Diminished Passing Chord! Gaps are 3, 3, 3, 3 - ZERO semitones!)
# 10. A13:     {A(9), C#(1), E(4), G(7), B(11)} (Dorian IV Dominant A9! Gaps between {9, 11, 1, 4, 7}: 2, 2, 3, 3, 2 - ZERO semitones! Supports Motif A's C#5 leap!)
# 11. Emaj69:  {E(4), F#(6), G#(8), B(11), C#(1)} (Chapter 9 Radiant Picardy E Major 6/9! Gaps: 2, 2, 3, 2, 3 - ZERO semitones!!)
# 12. C#m7:    {C#(1), E(4), F#(6), G#(8), B(11)} (Chapter 9 Warm C#m11! ZERO semitones!)
# 13. Amaj69:  {A(9), B(11), C#(1), E(4), F#(6)} (Chapter 9 Luminous A6/9! ZERO semitones!)
# 14. B9sus:   {B(11), C#(1), E(4), F#(6), A(9)} (Chapter 9 Suspended Dawn Dominant! ZERO semitones!)
# 15. Bmaj_dom:{B(11), C#(1), D#(3), F#(6), G#(8)} (Chapter 9 Pure E-Major V6/9! Gaps: 2, 2, 3, 2, 3 - ZERO semitones!)

CHORDS = {
    "Em":     dict(bass=40, alt=47, timp=52, str=[52, 59, 67], pad=[59, 67], horn=59, pcs=[4, 7, 9, 11, 2]),
    "Em69":   dict(bass=40, alt=47, timp=52, str=[52, 59, 66], pad=[59, 66], horn=61, pcs=[4, 6, 9, 11, 1]),
    "C69":    dict(bass=36, alt=43, timp=55, str=[52, 57, 62], pad=[60, 67], horn=60, pcs=[0, 2, 4, 7, 9]),
    "D69":    dict(bass=38, alt=45, timp=50, str=[54, 57, 62], pad=[62, 69], horn=62, pcs=[2, 4, 6, 9, 11]),
    "G69":    dict(bass=43, alt=50, timp=55, str=[55, 59, 62], pad=[59, 67], horn=62, pcs=[7, 9, 11, 2, 4]),
    "Am9":    dict(bass=45, alt=40, timp=57, str=[52, 57, 64], pad=[57, 64], horn=60, pcs=[9, 0, 2, 4, 7]),
    "Bm7":    dict(bass=47, alt=42, timp=59, str=[54, 59, 62], pad=[59, 66], horn=62, pcs=[11, 2, 4, 6, 9]),
    "F#m7":   dict(bass=42, alt=49, timp=54, str=[54, 57, 64], pad=[57, 66], horn=61, pcs=[6, 9, 11, 1, 4]),
    "A9":     dict(bass=45, alt=52, timp=57, str=[55, 61, 64], pad=[57, 64], horn=61, pcs=[9, 11, 1, 4, 7]),
    "B9":     dict(bass=47, alt=42, timp=59, str=[54, 59, 63], pad=[59, 66], horn=63, pcs=[11, 1, 3, 6, 9]),
    "G#dim7": dict(bass=44, alt=47, timp=56, str=[56, 59, 62], pad=[59, 68], horn=62, pcs=[8, 11, 2, 5]),
    # Chapter 9 Radiant E Major (keySig = 4)
    "Emaj":   dict(bass=40, alt=47, timp=52, str=[52, 59, 68], pad=[59, 68], horn=64, pcs=[4, 6, 8, 11, 1]),
    "C#m9":   dict(bass=37, alt=44, timp=56, str=[52, 56, 63], pad=[56, 64], horn=61, pcs=[1, 4, 6, 8, 11]),  # wait: 63 is Eb! Fix str to [52, 56, 64] -> {4, 8, 4}!
    "Amaj":   dict(bass=45, alt=52, timp=57, str=[52, 57, 61], pad=[57, 66], horn=61, pcs=[9, 11, 1, 4, 6]),
    "B9sus":  dict(bass=47, alt=42, timp=59, str=[54, 59, 64], pad=[59, 66], horn=61, pcs=[11, 1, 4, 6, 9]),
    "B69":    dict(bass=47, alt=42, timp=59, str=[54, 59, 63], pad=[59, 66], horn=63, pcs=[11, 1, 3, 6, 8]),
}
# Fix C#m9 str_mid so all pitches are strictly in C#m9 pcs {1,4,6,8,11}: [56 (G#3), 61 (C#4), 64 (E4)]
CHORDS["C#m9"]["str"] = [56, 61, 64]

# Verify mathematically that EVERY chord's str, pad, bass, alt, timp, horn belong to pcs and pcs has ZERO semitone pairs!
for cname, cd in CHORDS.items():
    pcs = set(cd["pcs"])
    for x in pcs:
        assert ((x + 1) % 12) not in pcs, f"Semitone pair in {cname}: {pcs}"
    for k in ("bass", "alt", "timp", "horn"):
        assert (cd[k] % 12) in pcs, f"{cname} {k}={cd[k]} not in {pcs}"
    for p in cd["str"] + cd["pad"]:
        assert (p % 12) in pcs, f"{cname} voicing {p} not in {pcs}"


def snap_to_chord(pitch, cname, lo, hi):
    """Snap any target MIDI pitch to the nearest consonant pitch in CHORDS[cname]['pcs'] within [lo, hi]."""
    pcs = set(CHORDS[cname]["pcs"])
    candidates = [p for p in range(lo, hi + 1) if (p % 12) in pcs]
    return min(candidates, key=lambda p: (abs(p - pitch), -p))


def chord_arp(cname, lo, hi):
    """Return sorted consonant pitches of chord cname within [lo, hi]."""
    pcs = set(CHORDS[cname]["pcs"])
    return [p for p in range(lo, hi + 1) if (p % 12) in pcs]


# ---------------------------------------------------------------------------
# Build Exact 99-Bar Timeline (Bar -> (sec_idx, start_tick, beats, chord_per_beat))
# Total beats = 386 (370,560 ticks)
# ---------------------------------------------------------------------------
BAR_PLAN = []

def add_bar(sec, beats, chords):
    if isinstance(chords, str):
        chords = [chords] * beats
    assert len(chords) == beats
    st = BAR_PLAN[-1][1] + BAR_PLAN[-1][2] * B if BAR_PLAN else 0
    BAR_PLAN.append((sec, st, beats, chords))

# Sec 1: 偷走一拍 (Bars 1-5, 5x 4/4 = 20b, 0..19200)
add_bar(1, 4, ["Em69", "Em69", "Em", "Em"])
add_bar(1, 4, ["C69",  "C69",  "D69", "D69"])
add_bar(1, 4, ["Am9",  "Am9",  "Em",  "Em"])
add_bar(1, 4, ["F#m7", "F#m7", "Bm7", "Bm7"])
add_bar(1, 4, ["B9",   "B9",   "B9",  "B9"])   # Bar 5: Beat 3.5 Stop-time pickup!

# Sec 2: 天狗的口哨 (Bars 6-17 in 4/4 + Bar 18 in 5/4 = 53b, 19200..70080)
add_bar(2, 4, ["Em",   "Em",   "Em69", "Em"])    # Bar 6: Motif A (B4-B4 -> C#5 -> D5-B4)
add_bar(2, 4, ["C69",  "C69",  "D69",  "D69"])   # Bar 7: Blue-note C5 -> A4 -> F#4
add_bar(2, 4, ["Em",   "Em",   "Bm7",  "Bm7"])   # Bar 8: Flute/Koto answer
add_bar(2, 4, ["Am9",  "Am9",  "B9",   "B9"])    # Bar 9: Turnaround
add_bar(2, 4, ["Em",   "Em",   "A9",   "A9"])    # Bar 10: Motif A' Dorian C#5 lift
add_bar(2, 4, ["C69",  "C69",  "B9",   "B9"])    # Bar 11: Chromatic C5 -> D#5 tension
add_bar(2, 4, ["G69",  "G69",  "D69",  "D69"])   # Bar 12: Bright Gensokyo sky
add_bar(2, 4, ["F#m7", "F#m7", "B9",   "B9"])    # Bar 13
add_bar(2, 4, ["C69",  "C69",  "D69",  "D69"])   # Bar 14: Violins + Trumpet pre-climb
add_bar(2, 4, ["Bm7",  "Bm7",  "Em",   "Em"])    # Bar 15
add_bar(2, 4, ["Am9",  "Am9",  "C69",  "C69"])   # Bar 16
add_bar(2, 4, ["F#m7", "F#m7", "B9",   "B9"])    # Bar 17
add_bar(2, 5, ["Am9",  "Am9",  "Am9",  "B9", "B9"])  # Bar 18: 5/4 (3+2) Prog Tutti Launch!

# Sec 3: 雨从下往上落 (Bars 19-30 in 4/4 + Bar 31 in 2/4 = 50b, 70080..118080)
add_bar(3, 4, ["C69",  "C69",  "C69",  "C69"])   # Bar 19: Rising rain arpeggios begin
add_bar(3, 4, ["D69",  "D69",  "D69",  "D69"])   # Bar 20
add_bar(3, 4, ["Bm7",  "Bm7",  "Em",   "Em"])    # Bar 21
add_bar(3, 4, ["Am9",  "Am9",  "D69",  "D69"])   # Bar 22
add_bar(3, 4, ["G69",  "G69",  "D69",  "D69"])   # Bar 23
add_bar(3, 4, ["C69",  "C69",  "B9",   "B9"])    # Bar 24
add_bar(3, 4, ["Em",   "Em",   "Em69", "Em69"])  # Bar 25
add_bar(3, 4, ["C69",  "C69",  "D69",  "D69"])   # Bar 26
add_bar(3, 4, ["G69",  "G69",  "Bm7",  "Bm7"])   # Bar 27
add_bar(3, 4, ["C69",  "C69",  "Am9",  "Am9"])   # Bar 28
add_bar(3, 4, ["F#m7", "F#m7", "Bm7",  "Bm7"])   # Bar 29
add_bar(3, 4, ["C69",  "C69",  "F#m7", "F#m7"])  # Bar 30
add_bar(3, 2, ["B9",   "B9"])                    # Bar 31: 2/4 Stop-Time Breath!

# Sec 4: 隔山答 (Bars 32-42, 11x 4/4 = 44b, 118080..160320)
add_bar(4, 4, ["Em",   "Em",   "Em",   "Em"])    # Bar 32: Horn (-16% L) mountain call 1
add_bar(4, 4, ["G69",  "G69",  "G69",  "G69"])   # Bar 33: Flute (+27% R) valley echo 1
add_bar(4, 4, ["C69",  "C69",  "C69",  "C69"])   # Bar 34: Koto (-33% L) call 2
add_bar(4, 4, ["D69",  "D69",  "D69",  "D69"])   # Bar 35: Pianoteq/Serum (+R) echo 2
add_bar(4, 4, ["Am9",  "Am9",  "Bm7",  "Bm7"])   # Bar 36: 2-beat rapid stereo dialogue
add_bar(4, 4, ["C69",  "C69",  "D69",  "D69"])   # Bar 37: 2-beat rapid stereo dialogue
add_bar(4, 4, ["Em",   "Em",   "D69",  "D69"])   # Bar 38: Storm gathers
add_bar(4, 4, ["C69",  "C69",  "Am9",  "Am9"])   # Bar 39: Ascending bass energy
add_bar(4, 4, ["Em",   "Em",   "F#m7", "F#m7"])  # Bar 40: Trumpet fanfare enters!
add_bar(4, 4, ["G69",  "G69",  "A9",   "A9"])    # Bar 41: Full orchestra climb
add_bar(4, 4, ["B9",   "B9",   "B9",   "B9"])    # Bar 42: Blazing dominant roll into Chorus!

# Sec 5: 借来的时辰 (Bars 43-57, 15x 4/4 = 60b, 160320..217920)
add_bar(5, 4, ["C69",    "C69",    "C69",  "C69"])   # Bar 43: Grand Chorus Motif B! (G5-A5-E5-G5)
add_bar(5, 4, ["D69",    "D69",    "D69",  "D69"])   # Bar 44: (B5 held -> A5 -> F#5)
add_bar(5, 4, ["Bm7",    "Bm7",    "Bm7",  "Bm7"])   # Bar 45: (F#5 -> D5 -> E5 -> F#5)
add_bar(5, 4, ["Em",     "Em",     "D69",  "D69"])   # Bar 46: (G5 -> E5, Horn/Flute turn!)
add_bar(5, 4, ["Am9",    "Am9",    "Am9",  "Am9"])   # Bar 47: (E5 -> G5 -> A5 -> C6/A5)
add_bar(5, 4, ["B9",     "B9",     "B9",   "B9"])    # Bar 48: (B5 -> F#5 -> D#5 -> F#5)
add_bar(5, 4, ["Em",     "Em",     "D69",  "D69"])   # Bar 49: Soaring Touhou lift
add_bar(5, 4, ["G69",    "G69",    "B9",   "B9"])    # Bar 50: Turnaround into 2nd half
add_bar(5, 4, ["C69",    "C69",    "D69",  "D69"])   # Bar 51: 2nd Chorus Surge
add_bar(5, 4, ["G#dim7", "G#dim7", "Am9",  "Am9"])   # Bar 52: Classic ZUN G#dim7 -> Am9!
add_bar(5, 4, ["F#m7",   "F#m7",   "B9",   "B9"])    # Bar 53
add_bar(5, 4, ["Em",     "Em",     "A9",   "A9"])    # Bar 54: Dorian warmth
add_bar(5, 4, ["C69",    "C69",    "D69",  "D69"])   # Bar 55: Ritardando begins (170->149 BPM)
add_bar(5, 4, ["Bm7",    "Bm7",    "F#m7", "F#m7"])  # Bar 56: Floating upward
add_bar(5, 4, ["B9",     "B9",     "B9",   "B9"])    # Bar 57: Gravity dissolves into 3/4 waltz

# Sec 6: 钟楼无重力 (Bars 58-64, 7x 3/4 = 21b, 217920..238080)
add_bar(6, 3, ["Em",   "Em",   "Em"])            # Bar 58 (3/4)
add_bar(6, 3, ["D69",  "D69",  "D69"])           # Bar 59 (3/4)
add_bar(6, 3, ["C69",  "C69",  "C69"])           # Bar 60 (3/4)
add_bar(6, 3, ["G69",  "G69",  "G69"])           # Bar 61 (3/4)
add_bar(6, 3, ["Am9",  "Am9",  "Am9"])           # Bar 62 (3/4)
add_bar(6, 3, ["F#m7", "F#m7", "F#m7"])          # Bar 63 (3/4)
add_bar(6, 3, ["B9",   "B9",   "B9"])            # Bar 64 (3/4): Accelerando into Canon!

# Sec 7: 追自己的影子 (Bars 65-76 in 4/4 + Bar 77 in 2/4 = 50b, 238080..286080)
add_bar(7, 4, ["Em",   "Em",   "Em",   "Em"])    # Bar 65: Canon Voice 1 (Violins) -> Voice 2 (Flute at beat 3)
add_bar(7, 4, ["Am9",  "Am9",  "Am9",  "Am9"])   # Bar 66
add_bar(7, 4, ["D69",  "D69",  "D69",  "D69"])   # Bar 67
add_bar(7, 4, ["G69",  "G69",  "B9",   "B9"])    # Bar 68
add_bar(7, 4, ["Em",   "Em",   "A9",   "A9"])    # Bar 69: 3-Voice Chase (Trumpet + Horn + Flute/Piano)
add_bar(7, 4, ["C69",  "C69",  "D69",  "D69"])   # Bar 70
add_bar(7, 4, ["Bm7",  "Bm7",  "Em",   "Em"])    # Bar 71
add_bar(7, 4, ["F#m7", "F#m7", "B9",   "B9"])    # Bar 72
add_bar(7, 4, ["C69",  "C69",  "C69",  "C69"])   # Bar 73: Virtuoso Prog Unison Sprint (177 BPM!)
add_bar(7, 4, ["D69",  "D69",  "D69",  "D69"])   # Bar 74
add_bar(7, 4, ["Em",   "Em",   "G69",  "G69"])   # Bar 75
add_bar(7, 4, ["F#m7", "F#m7", "A9",   "A9"])    # Bar 76
add_bar(7, 2, ["B9",   "B9"])                    # Bar 77: 2/4 Tutti Hit + Vacuum Snare Flam!

# Sec 8: 双重地平线 (Bars 78-94, 17x 4/4 = 68b, 286080..351360, 180 BPM Double-Theme Climax!)
add_bar(8, 4, ["C69",    "C69",    "C69",  "C69"])   # Bar 78: Motif B (Violins/Flute) + Motif A (Trumpet/Horn)!
add_bar(8, 4, ["D69",    "D69",    "D69",  "D69"])   # Bar 79
add_bar(8, 4, ["Bm7",    "Bm7",    "Bm7",  "Bm7"])   # Bar 80
add_bar(8, 4, ["Em",     "Em",     "D69",  "D69"])   # Bar 81
add_bar(8, 4, ["Am9",    "Am9",    "Am9",  "Am9"])   # Bar 82
add_bar(8, 4, ["B9",     "B9",     "B9",   "B9"])    # Bar 83
add_bar(8, 4, ["Em",     "Em",     "A9",   "A9"])    # Bar 84
add_bar(8, 4, ["G69",    "G69",    "B9",   "B9"])    # Bar 85
add_bar(8, 4, ["C69",    "C69",    "D69",  "D69"])   # Bar 86: Climax II Ecstatic Soar
add_bar(8, 4, ["G#dim7", "G#dim7", "Am9",  "Am9"])   # Bar 87
add_bar(8, 4, ["C69",    "C69",    "D69",  "D69"])   # Bar 88
add_bar(8, 4, ["Bm7",    "Bm7",    "Em",   "Em"])    # Bar 89
add_bar(8, 4, ["Am9",    "Am9",    "D69",  "D69"])   # Bar 90
add_bar(8, 4, ["G69",    "G69",    "F#m7", "F#m7"])  # Bar 91
add_bar(8, 4, ["C69",    "C69",    "C69",  "C69"])   # Bar 92: Horizon Dissolution (175->162 BPM)
add_bar(8, 4, ["Am9",    "Am9",    "F#m7", "F#m7"])  # Bar 93
add_bar(8, 4, ["B9sus",  "B9sus",  "B9",   "B9"])    # Bar 94: Shimmering threshold before E Major!

# Sec 9: 多出来的那一响 (Bars 95-99, 5x 4/4 = 20b, 351360..370560, keySig=4 Radiant E Major!)
add_bar(9, 4, ["Emaj",  "Emaj",  "Emaj",  "Emaj"])   # Bar 95: Picardy G# blossoms!
add_bar(9, 4, ["C#m9",  "C#m9",  "C#m9",  "C#m9"])   # Bar 96: Trumpet & Flute sunset benediction
add_bar(9, 4, ["Amaj",  "Amaj",  "Amaj",  "Amaj"])   # Bar 97: 12 decelerating clock ticks begin (1-6)
add_bar(9, 4, ["B9sus", "B9sus", "B69",   "B69"])    # Bar 98: Clock ticks (7-12) hush to stillness
add_bar(9, 4, ["Emaj",  "Emaj",  "Emaj",  "Emaj"])   # Bar 99: Beat 2 = THE 13TH CHIME!

assert len(BAR_PLAN) == 99, f"Expected 99 bars, got {len(BAR_PLAN)}"
assert BAR_PLAN[-1][1] + BAR_PLAN[-1][2] * B == 370560, "Total ticks mismatch!"

# Verify section boundaries align 100%
for sec_idx, sname, s0, s1, _, _ in SECTIONS:
    sbars = [b for b in BAR_PLAN if b[0] == sec_idx]
    assert sbars[0][1] == s0 and sbars[-1][1] + sbars[-1][2] * B == s1, f"Section {sec_idx} misaligned!"


def chord_at_tick(tick):
    """Lookup authoritative chord name at any project tick [0..370559]."""
    for sec, st, beats, chs in BAR_PLAN:
        en = st + beats * B
        if st <= tick < en:
            bi = min(beats - 1, (tick - st) // B)
            return chs[bi]
    return "Emaj"


# ---------------------------------------------------------------------------
# Event Collector: notes_by_track[tid] = list of (st, dur, pitch, vel)
# ---------------------------------------------------------------------------
raw_notes = defaultdict(list)

def emit(tid, st, dur, pitch, vel, snap=True):
    st = int(round(st))
    dur = int(round(dur))
    if dur < 35 or st < 0 or st >= 370516:
        return
    # Verify track has an active clip in the section containing st
    sec_idx = None
    sec_end = None
    for s_idx, _, s0, s1, _, _ in SECTIONS:
        if s0 <= st < s1:
            sec_idx = s_idx
            sec_end = s1
            break
    if sec_idx is None or sec_idx not in ACTIVE_CLIPS[tid]:
        return
    # Clamp note inside section clip safety margin (sec_end - 48) AND inside a single chord window if snap=True!
    max_end = sec_end - 48
    if st >= max_end - 30:
        return
    if tid != "422" and snap:
        lo, hi = TRACK_META[tid][3]
        c0 = chord_at_tick(st)
        pitch = snap_to_chord(int(round(pitch)), c0, lo, hi)
        # Ensure sustained note never bleeds across a chord change into an incompatible pitch class!
        check_t = ((st // B) + 1) * B
        while check_t < min(st + dur, max_end):
            c_next = chord_at_tick(check_t)
            if (pitch % 12) not in CHORDS[c_next]["pcs"]:
                max_end = min(max_end, check_t - 24)
                break
            check_t += B
    if st + dur > max_end:
        dur = max_end - st
    if dur < 35:
        return
    vel = max(28, min(124, int(round(vel))))
    raw_notes[tid].append((st, dur, int(pitch), vel))


def emit_phrase(tid, base_st, events, vel_boost=0):
    """events: list of (beat_offset, beat_dur, target_pitch, vel)"""
    for bo, bd, p, v in events:
        emit(tid, base_st + bo * B, bd * B - 24, p, v + vel_boost, snap=True)


# ---------------------------------------------------------------------------
# Drum Helper (Channel 10: Kick=36, Rim=37, Snare=38,CH=42, OH=46, LowTom=45, MidTom=47, HiTom=50, Crash=49, Ride=51, RideBell=53)
# ---------------------------------------------------------------------------
def drum(st, pitch, vel, dur=120):
    emit("422", st, dur, pitch, vel, snap=False)


# ===========================================================================
# COMPOSE ALL 9 CHAPTERS (BARS 1 TO 99)
# ===========================================================================

# Motif Helper Patterns (in target pitches; snap_to_chord guarantees 100% harmonic purity!)
# Motif A ("天狗的口哨"): jaunty ZUN syncopated hook (2 bars = 8 beats)
MOTIF_A_TRP = [
    (0.0,  0.45, 71, 96),   # B4
    (0.5,  0.45, 71, 92),   # B4
    (1.0,  0.95, 74, 102),  # D5 / E5
    (2.0,  0.70, 73, 104),  # C#5 / E5 Dorian sparkle
    (2.75, 1.15, 71, 98),   # B4
    (4.0,  0.95, 72, 103),  # C5 blue note (over C69/Am9!)
    (5.0,  0.50, 69, 95),   # A4
    (5.5,  0.95, 67, 94),   # G4
    (6.5,  1.35, 66, 98),   # F#4
]

# Motif B ("借来的时辰"): soaring Touhou chorus melody (4 bars = 16 beats)
def motif_b_chorus(oct_shift=0):
    s = oct_shift
    return [
        # Bar 1 (C69): G -> A -> E -> G -> A
        (0.0,  1.45, 67 + s, 104),
        (1.5,  0.50, 69 + s, 100),
        (2.0,  0.95, 64 + s, 96),
        (3.0,  0.50, 67 + s, 100),
        (3.5,  0.45, 69 + s, 103),
        # Bar 2 (D69): B (soar!) -> A -> F#
        (4.0,  1.95, 71 + s, 110),
        (6.0,  0.95, 69 + s, 102),
        (7.0,  0.95, 66 + s, 98),
        # Bar 3 (Bm7): F# -> D -> E -> F# -> A
        (8.0,  1.45, 66 + s, 102),
        (9.5,  0.50, 62 + s, 94),
        (10.0, 0.95, 64 + s, 98),
        (11.0, 0.95, 66 + s, 102),
        # Bar 4 (Em -> D69): G -> E (breath for flute/koto turn!)
        (12.0, 1.95, 67 + s, 105),
        (14.0, 1.75, 66 + s, 96),
    ]

def motif_b_second_half(oct_shift=0):
    s = oct_shift
    return [
        # Bar 5 (Am9): E -> G -> A -> C6(72)
        (0.0,  0.95, 64 + s, 100),
        (1.0,  0.95, 67 + s, 103),
        (2.0,  1.45, 69 + s, 108),
        (3.5,  0.45, 72 + s, 110),
        # Bar 6 (B9): B -> A -> F# -> D#(63)
        (4.0,  1.45, 71 + s, 110),
        (5.5,  0.50, 69 + s, 102),
        (6.0,  0.95, 66 + s, 104),
        (7.0,  0.95, 63 + s, 100),
        # Bar 7 (Em -> D69): E -> G -> B -> A
        (8.0,  1.45, 64 + s, 104),
        (9.5,  0.50, 67 + s, 102),
        (10.0, 0.95, 71 + s, 108),
        (11.0, 0.95, 69 + s, 104),
        # Bar 8 (G69 -> B9): G -> B -> F#
        (12.0, 1.95, 67 + s, 106),
        (14.0, 1.75, 66 + s, 102),
    ]


# ---------------------------------------------------------------------------
# SECTION 1: 偷走一拍 (Bars 1-5, 0..19200)
# Stolen-beat 3+3+2 clockwork syncopation, skeletal Motif A, Bar 5 launch!
# ---------------------------------------------------------------------------
for b_idx in range(0, 5):
    _, st, beats, chs = BAR_PLAN[b_idx]
    c0, c2 = chs[0], chs[2]
    # Warm Pad: airy mist dyad on Bars 1-4, stopping at Bar 5 Beat 3!
    if b_idx < 4:
        for p in CHORDS[c0]["pad"]:
            emit("537", st, 3.8 * B, p + 12, 58 + b_idx * 3)
    else:
        for p in CHORDS[c0]["pad"]:
            emit("537", st, 2.4 * B, p + 12, 68)

    # Serum Chronometer: 3+3+2 eighths stolen-beat crystal escapement ticks!
    arp_hi = chord_arp(c0, 74, 89)
    arp_hi2 = chord_arp(c2, 74, 89)
    if b_idx < 4:
        pattern_8ths = [(0.0, 82, arp_hi[-1]), (1.5, 74, arp_hi[1]), (2.5, 68, arp_hi2[0]), (3.0, 78, arp_hi2[-2])]
        for bo, v, p in pattern_8ths:
            emit("501", st + bo * B, 0.35 * B, p, v)
    else:
        # Bar 5: 6 rapid ticks then STOP-TIME VACUUM on beat 3!
        for k in range(6):
            emit("501", st + k * 0.5 * B, 0.32 * B, arp_hi[k % len(arp_hi)], 74 + k * 5)

    # Timpani: deep clock strikes on Bars 1, 3, 5
    if b_idx in (0, 2, 4):
        emit("577", st, 1.8 * B, CHORDS[c0]["timp"], 74 + b_idx * 5)

    # Pocket-watch Rimshot + Hat groove on SI Kit
    if b_idx < 4:
        for k in range(8):
            drum(st + k * 0.5 * B, 42 if k % 2 == 0 else 37, 64 if k in (0, 3, 6) else 46)
    else:
        # Bar 5: Stop-time at Beat 2.5, vacuum Beat 2.5..3.0, blazing tom/snare fill Beat 3.0..4.0!
        drum(st, 36, 94)
        drum(st, 49, 78)
        drum(st + 1.0 * B, 37, 74)
        drum(st + 2.0 * B, 38, 92)
        # Beat 3..4 fill launching 174 BPM!
        fill = [(3.0, 50, 92), (3.25, 50, 96), (3.5, 47, 102), (3.75, 38, 112)]
        for bo, dp, dv in fill:
            drum(st + bo * B, dp, dv)

# Pianoteq (Right) & Koto (Left) mysterious stolen-beat dialogue in Sec 1
emit_phrase("304", 0, [
    (0.5, 0.45, 71, 82), (1.0, 0.90, 71, 86), (2.0, 1.40, 73, 90), (3.5, 0.45, 74, 84),
    (4.0, 1.40, 76, 88), (6.0, 1.70, 74, 84),
])
emit_phrase("603", BAR_PLAN[2][1], [
    (0.0, 0.90, 72, 86), (1.0, 0.90, 69, 82), (2.0, 1.75, 71, 88),
    (4.0, 0.90, 73, 86), (5.0, 0.90, 69, 84), (6.0, 1.80, 66, 86),
])
# Bar 5 ascending crystal pickup in Pianoteq
emit_phrase("304", BAR_PLAN[4][1], [
    (0.0, 0.45, 71, 88), (0.5, 0.45, 75, 92), (1.0, 0.45, 78, 96), (1.5, 0.45, 81, 100), (2.0, 0.70, 83, 106),
])


# ---------------------------------------------------------------------------
# SECTION 2: 天狗的口哨 (Bars 6-18: 12x 4/4 + Bar 18 5/4, 19200..70080)
# Crisp high-speed Touhou Stage-4 wind-rider groove + 5/4 Prog Tutti Launch!
# ---------------------------------------------------------------------------
for b_idx in range(5, 18):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel_b = b_idx - 5  # 0..12 (rel_b == 12 is the 5/4 Bar 18!)

    if beats == 4:
        # SI Bass & SI Kit tight Touhou prog-rock groove
        for beat in range(4):
            ch_n = chs[beat]
            cd = CHORDS[ch_n]
            root = cd["bass"]
            fifth = cd["alt"]
            if beat in (0, 2):
                emit("485", st + beat * B, 0.44 * B, root, 98 if beat == 0 else 92)
                emit("485", st + (beat + 0.5) * B, 0.42 * B, root + 12 if root + 12 <= 55 else fifth, 84)
            else:
                emit("485", st + beat * B, 0.44 * B, fifth, 88)
                emit("485", st + (beat + 0.5) * B, 0.42 * B, root, 86)

            # Drums: brisk ZUN groove
            if beat in (0, 2):
                drum(st + beat * B, 36, 104 if beat == 0 else 98)
                if beat == 2 and rel_b % 2 == 1:
                    drum(st + (beat + 0.5) * B, 36, 90)
            else:
                drum(st + beat * B, 38, 102)
            drum(st + beat * B, 42, 74)
            drum(st + (beat + 0.5) * B, 46 if (beat == 3 and rel_b % 2 == 1) else 42, 68)
        if rel_b in (0, 4, 8):
            drum(st, 49, 98)
            emit("577", st, 1.4 * B, CHORDS[chs[0]]["timp"], 88)
        if rel_b in (3, 7, 11):
            drum(st + 3.5 * B, 38, 104)
            drum(st + 3.75 * B, 47, 96)

        # Strings: rhythmic off-beat & marcato mid-harmonic pocket (sole mid chord layer!)
        for half in (0, 2):
            ch_n = chs[half]
            for p in CHORDS[ch_n]["str"]:
                emit("557", st + (half + 0.5) * B, 1.15 * B, p, 78 + (6 if rel_b >= 8 else 0))

        # Serum: nimble off-beat clockwork crystal sparks on beats 1.5 & 3.5
        arp0 = chord_arp(chs[1], 76, 90)
        arp2 = chord_arp(chs[3], 76, 90)
        emit("501", st + 1.5 * B, 0.35 * B, arp0[-1], 76)
        emit("501", st + 3.5 * B, 0.35 * B, arp2[0], 74)

        # Pianoteq: crisp upper ZUN staccato chordal sparks on beats 1 & 2.5 (MIDI 69..88)
        p_arp = chord_arp(chs[0], 69, 86)
        p_arp2 = chord_arp(chs[2], 69, 86)
        for p in p_arp[-2:]:
            emit("304", st + 0.5 * B, 0.40 * B, p, 80)
        for p in p_arp2[-2:]:
            emit("304", st + 2.5 * B, 0.45 * B, p, 84)

    else:
        # BAR 18 (5/4 = 3 + 2 Prog-ZUN Syncopated Tutti Launch! Beats 0, 1.5, 3.0, 4.0)
        accents_5_4 = [(0.0, 1.35, "Am9", 108), (1.5, 1.35, "Am9", 104), (3.0, 0.90, "B9", 110), (4.0, 0.85, "B9", 114)]
        for bo, bd, cn, v in accents_5_4:
            cd = CHORDS[cn]
            emit("485", st + bo * B, bd * B - 24, cd["bass"], v)
            for p in cd["str"]:
                emit("557", st + bo * B, bd * B - 28, p, v - 14)
            emit("547", st + bo * B, bd * B - 28, cd["horn"], v - 10)
            p_top = chord_arp(cn, 72, 88)
            for p in p_top[-2:]:
                emit("304", st + bo * B, bd * B - 30, p, v - 8)
            drum(st + bo * B, 36, v)
            drum(st + bo * B, 49 if bo in (0.0, 3.0) else 38, v - 6)
        emit("577", st + 0.0 * B, 1.4 * B, CHORDS["Am9"]["timp"], 96)
        emit("577", st + 3.0 * B, 1.8 * B, CHORDS["B9"]["timp"], 104)
        drum(st + 4.5 * B, 38, 112)
        drum(st + 4.75 * B, 50, 106)
        # Trumpet + Violins + Flute blazing 5/4 climb!
        emit_phrase("593", st, [(0.0, 1.35, 72, 104), (1.5, 1.35, 76, 106), (3.0, 0.90, 75, 108), (4.0, 0.85, 78, 112)])
        emit_phrase("567", st, [(0.0, 1.35, 76, 102), (1.5, 1.35, 79, 104), (3.0, 0.90, 81, 108), (4.0, 0.85, 83, 112)])
        emit_phrase("613", st, [(0.0, 1.35, 81, 100), (1.5, 1.35, 84, 104), (3.0, 0.90, 83, 106), (4.0, 0.85, 87, 110)])

# Melodic Call & Response across Bars 6-17 (Sec 2)
# Bars 6-7: Trumpet Call (Motif A) | Bars 8-9: Flute (+27% R) & Koto (-33% L) nimble answer!
emit_phrase("593", BAR_PLAN[5][1], MOTIF_A_TRP, vel_boost=2)
emit_phrase("613", BAR_PLAN[7][1], [
    (0.0, 0.45, 76, 98), (0.5, 0.45, 79, 100), (1.0, 0.95, 83, 104), (2.0, 0.95, 81, 100), (3.0, 0.90, 78, 96),
    (4.0, 0.70, 76, 98), (4.75, 0.70, 79, 102), (5.5, 0.45, 81, 104), (6.0, 1.80, 78, 102),
])
emit_phrase("603", BAR_PLAN[7][1], [
    (0.5, 0.45, 71, 90), (1.5, 0.45, 74, 92), (2.5, 0.90, 78, 94),
    (4.0, 0.90, 72, 92), (5.0, 0.90, 76, 94), (6.0, 1.75, 75, 96),
])

# Bars 10-11: Trumpet Variation A' (Dorian C#5 -> D#5 tension!) | Bars 12-13: Violins + Flute soaring answer!
emit_phrase("593", BAR_PLAN[9][1], [
    (0.0, 0.45, 71, 98), (0.5, 0.45, 74, 96), (1.0, 0.95, 76, 104), (2.0, 1.80, 73, 106),
    (4.0, 0.95, 74, 102), (5.0, 0.95, 76, 104), (6.0, 1.80, 75, 106),
])
emit_phrase("547", BAR_PLAN[9][1], [
    (2.0, 1.80, 61, 88), (6.0, 1.80, 63, 92),
])
emit_phrase("567", BAR_PLAN[11][1], [
    (0.0, 0.95, 79, 100), (1.0, 0.95, 83, 104), (2.0, 1.40, 81, 102), (3.5, 0.45, 78, 96),
    (4.0, 0.95, 78, 100), (5.0, 0.95, 81, 104), (6.0, 1.80, 83, 106),
])
emit_phrase("613", BAR_PLAN[11][1], [
    (2.0, 0.45, 86, 96), (2.5, 0.45, 83, 94), (3.0, 0.90, 81, 96),
    (6.0, 0.45, 83, 98), (6.5, 0.45, 85, 100), (7.0, 0.90, 87, 104),
])

# Bars 14-17: Pre-Bridge Antiphony (Trumpet + Horn vs Violins + Flute + Koto)
emit_phrase("593", BAR_PLAN[13][1], [
    (0.0, 1.45, 76, 102), (1.5, 0.45, 74, 98), (2.0, 1.80, 78, 106),
    (8.0, 1.45, 76, 104), (9.5, 0.45, 79, 106), (10.0, 1.80, 76, 104),
])
emit_phrase("567", BAR_PLAN[13][1], [
    (4.0, 0.95, 83, 102), (5.0, 0.95, 79, 98), (6.0, 1.80, 76, 100),
    (12.0, 0.95, 78, 102), (13.0, 0.95, 81, 106), (14.0, 1.80, 78, 108),
])
emit_phrase("547", BAR_PLAN[13][1], [
    (0.0, 1.80, 60, 86), (2.0, 1.80, 62, 88), (4.0, 1.80, 62, 88), (6.0, 1.80, 59, 86),
    (8.0, 1.80, 60, 88), (10.0, 1.80, 64, 90), (12.0, 1.80, 61, 92), (14.0, 1.80, 63, 94),
])
# Subtle Warm Pad breath on Bars 8-9 & Bars 14-15, plus Koto off-beat plucks in Bars 10-16
for p in CHORDS["Em"]["pad"]:
    emit("537", BAR_PLAN[7][1], 3.7 * B, p, 56)
for p in CHORDS["C69"]["pad"]:
    emit("537", BAR_PLAN[13][1], 3.7 * B, p, 58)
for kb in (9, 11, 13, 15):
    kst = BAR_PLAN[kb][1]
    ka = chord_arp(BAR_PLAN[kb][3][0], 64, 82)
    emit("603", kst + 1.5 * B, 0.45 * B, ka[1 % len(ka)], 86)
    emit("603", kst + 3.0 * B, 0.85 * B, ka[-1], 88)


# ---------------------------------------------------------------------------
# SECTION 3: 雨从下往上落 (Bars 19-31: 12x 4/4 + Bar 31 2/4, 70080..118080)
# Inverted upward-rising rain arpeggios (Pianoteq + Serum + Koto) + wistful Violins/Flute duet!
# ---------------------------------------------------------------------------
for b_idx in range(18, 31):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel_b = b_idx - 18  # 0..12 (rel_b == 12 is Bar 31 in 2/4!)

    if beats == 4:
        # Continuous ASCENDING raindrop cascades (8 eighth-notes climbing strictly UPWARD every half-bar!)
        for half in (0, 2):
            cn = chs[half]
            asc_pno = chord_arp(cn, 67, 92)
            # Pick 4 strictly ascending notes!
            seq4 = asc_pno[:4] if half == 0 else asc_pno[-4:]
            for k, p in enumerate(seq4):
                t_st = st + (half + k * 0.5) * B
                emit("304", t_st, 0.44 * B, p, 76 + k * 4)
                # Serum echoes every upward drop 16th-note / off-step in crystal upper octave!
                if k in (1, 3):
                    emit("501", t_st + 0.25 * B, 0.22 * B, min(93, p + 12) if p + 12 <= 93 else p, 72 + k * 3)
            # Koto plucks upward 3-note swallow figures on beats 0, 0.5, 1.0 of every other bar
            if (rel_b + half // 2) % 2 == 0:
                k_arp = chord_arp(cn, 64, 83)[:3]
                for k, kp in enumerate(k_arp):
                    emit("603", st + (half + k * 0.5) * B, 0.42 * B, kp, 80 + k * 4)

        # Lyrical Bass & flowing half-time / brushed ride drum pulse
        emit("485", st + 0.0 * B, 1.40 * B, CHORDS[chs[0]]["bass"], 88)
        emit("485", st + 1.5 * B, 0.44 * B, CHORDS[chs[0]]["alt"], 78)
        emit("485", st + 2.0 * B, 1.40 * B, CHORDS[chs[2]]["bass"], 86)
        emit("485", st + 3.5 * B, 0.44 * B, CHORDS[chs[2]]["alt"], 80)

        drum(st + 0.0 * B, 36, 92)
        drum(st + 2.0 * B, 38 if rel_b >= 4 else 37, 86)
        drum(st + 2.5 * B, 36, 82)
        for beat in range(4):
            drum(st + beat * B, 51, 68)
            drum(st + (beat + 0.5) * B, 42, 54)
        if rel_b in (0, 6):
            drum(st, 49, 82)
            emit("577", st, 1.8 * B, CHORDS[chs[0]]["timp"], 74)

        # Warm Pad (first 6 bars) -> hands off cleanly to Strings (bars 7-12) so mid-range never muddies!
        if rel_b < 6:
            for p in CHORDS[chs[0]]["pad"]:
                emit("537", st, 3.75 * B, p, 62)
        else:
            for half in (0, 2):
                for p in CHORDS[chs[half]]["str"]:
                    emit("557", st + half * B, 1.85 * B, p, 74)
            emit("547", st + 0.0 * B, 1.85 * B, CHORDS[chs[0]]["horn"], 80)
            emit("547", st + 2.0 * B, 1.85 * B, CHORDS[chs[2]]["horn"], 82)

    else:
        # BAR 31 (2/4 Stop-Time Breath: single suspended B9 upward rain-gliss vanishing into mist!)
        emit("485", st, 0.90 * B, CHORDS["B9"]["bass"], 86)
        emit("577", st, 1.20 * B, CHORDS["B9"]["timp"], 84)
        for p in CHORDS["B9"]["pad"]:
            emit("537", st, 1.40 * B, p + 12, 66)
        drum(st, 53, 76)
        asc_b9 = chord_arp("B9", 69, 93)[:5]
        for k, p in enumerate(asc_b9):
            emit("304", st + k * 0.25 * B, 0.22 * B, p, 78 + k * 4)
            emit("603", st + k * 0.25 * B, 0.22 * B, max(63, p - 12), 74 + k * 4)

# Wistful Falling-Melody vs Rising-Rain Counterpoint in Sec 3 (Violins -23% L & Flute +27% R)
emit_phrase("567", BAR_PLAN[18][1], [
    (0.0, 2.45, 83, 94), (2.5, 1.45, 81, 90), (4.0, 2.95, 78, 94), (7.0, 0.90, 76, 88),
    (8.0, 1.95, 78, 92), (10.0, 1.95, 79, 96), (12.0, 2.95, 81, 98),
    (16.0, 1.95, 83, 98), (18.0, 1.95, 81, 94), (20.0, 1.95, 79, 96), (22.0, 1.85, 78, 98),
])
emit_phrase("613", BAR_PLAN[18][1], [
    (14.0, 0.95, 84, 90), (15.0, 0.90, 81, 88),
    (24.0, 1.95, 79, 96), (26.0, 1.95, 81, 98), (28.0, 1.45, 84, 102), (29.5, 0.45, 86, 100), (30.0, 1.85, 81, 98),
    (32.0, 1.95, 83, 100), (34.0, 1.95, 78, 96), (36.0, 1.95, 79, 98), (38.0, 1.85, 81, 102),
])
emit_phrase("567", BAR_PLAN[28][1], [
    (0.0, 1.95, 78, 96), (2.0, 1.95, 81, 100), (4.0, 1.95, 84, 104), (6.0, 1.85, 85, 106),
])


# ---------------------------------------------------------------------------
# SECTION 4: 隔山答 (Bars 32-42, 11x 4/4 = 44b, 118080..160320)
# True Stereo Mountain-to-Mountain Antiphony (Bars 32-37) -> Ascending Storm Fanfare (Bars 38-42)!
# ---------------------------------------------------------------------------
# Part 1 (Bars 32-35): Spacious valley mist + Left Peak Call -> Right Peak Echo!
for b_idx in range(31, 37):
    _, st, beats, chs = BAR_PLAN[b_idx]
    for p in CHORDS[chs[0]]["pad"]:
        emit("537", st, 3.7 * B, p + 12, 60)
    emit("485", st, 1.8 * B, CHORDS[chs[0]]["bass"], 78)
    if b_idx >= 35:
        emit("485", st + 2.0 * B, 1.8 * B, CHORDS[chs[2]]["bass"], 82)
    drum(st, 36, 80)
    drum(st + 2.0 * B, 53, 66)
    drum(st + 3.0 * B, 37, 68)

# Bar 32: Horn (-16% L) Noble Mountain Call -> Bar 33: Flute (+27% R) Valley Echo (+1 octave)!
emit_phrase("547", BAR_PLAN[31][1], [(0.0, 0.95, 59, 96), (1.0, 0.95, 64, 100), (2.0, 0.95, 67, 104), (3.0, 0.90, 64, 96)])
emit_phrase("613", BAR_PLAN[32][1], [(0.5, 0.95, 71, 90), (1.5, 0.95, 76, 94), (2.5, 0.95, 79, 98), (3.5, 0.40, 81, 92)])
emit_phrase("501", BAR_PLAN[32][1], [(1.0, 0.35, 83, 72), (2.0, 0.35, 86, 74), (3.0, 0.35, 91, 76)])

# Bar 34: Koto (-33% L) Pentatonic Call -> Bar 35: Pianoteq (+9% R) & Serum (+17% R) Crystal Echo!
emit_phrase("603", BAR_PLAN[33][1], [(0.0, 0.70, 67, 96), (0.75, 0.70, 69, 98), (1.5, 0.45, 72, 100), (2.0, 1.80, 76, 102)])
emit_phrase("304", BAR_PLAN[34][1], [(0.5, 0.70, 74, 88), (1.25, 0.70, 76, 90), (2.0, 0.45, 78, 94), (2.5, 1.35, 81, 96)])
emit_phrase("501", BAR_PLAN[34][1], [(0.5, 0.35, 86, 76), (1.25, 0.35, 88, 78), (2.5, 0.45, 93, 80)])

# Bars 36-37: Faster 2-beat Stereo Dialogue (Horn + Violins Left vs Flute + Pianoteq Right)
emit_phrase("547", BAR_PLAN[35][1], [(0.0, 1.80, 64, 98), (4.0, 1.80, 67, 102)])
emit_phrase("567", BAR_PLAN[35][1], [(0.0, 0.90, 72, 92), (1.0, 0.90, 76, 96), (4.0, 0.90, 76, 96), (5.0, 0.90, 79, 100)])
emit_phrase("613", BAR_PLAN[35][1], [(2.0, 0.90, 78, 96), (3.0, 0.90, 81, 100), (6.0, 0.90, 81, 102), (7.0, 0.85, 86, 104)])
emit_phrase("304", BAR_PLAN[35][1], [(2.0, 0.45, 74, 88), (2.5, 0.45, 78, 90), (3.0, 0.85, 81, 94), (6.0, 0.45, 78, 92), (6.5, 0.45, 81, 94), (7.0, 0.85, 86, 98)])

# Part 2 (Bars 38-42): Ascending Storm Build & Heroic Pre-Chorus Roll!
for b_idx in range(37, 42):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel = b_idx - 37  # 0..4 (rel==4 is Bar 42 B9 Dominant Roll!)
    v_base = 84 + rel * 6
    for beat in range(4):
        cd = CHORDS[chs[beat]]
        emit("485", st + beat * B, 0.44 * B, cd["bass"], v_base + 6)
        emit("485", st + (beat + 0.5) * B, 0.42 * B, cd["alt"], v_base)
        for p in cd["str"]:
            if beat in (0, 2) or rel == 4:
                emit("557", st + beat * B, (0.90 if rel == 4 else 1.80) * B, p, v_base - 6)
    if rel < 4:
        for beat in range(4):
            drum(st + beat * B, 36 if beat in (0, 2) else 38, v_base + 8)
            drum(st + beat * B, 42, 74)
            drum(st + (beat + 0.5) * B, 46 if beat == 3 else 42, 72)
        if rel in (0, 2):
            emit("577", st, 1.5 * B, CHORDS[chs[0]]["timp"], v_base + 4)
    else:
        # BAR 42: Thunderous Orchestral Snare + Timpani Crescendo + Beat 3.5 Brass Anacrusis!
        drum(st, 49, 104)
        for s16 in range(14):
            sv = 78 + s16 * 3
            drum(st + s16 * 0.25 * B, 38, sv)
            if s16 % 4 == 0:
                drum(st + s16 * 0.25 * B, 36, sv)
            if s16 % 2 == 0:
                emit("577", st + s16 * 0.25 * B, 0.42 * B, CHORDS["B9"]["timp"], 80 + s16 * 2)
        drum(st + 3.5 * B, 38, 118)
        drum(st + 3.75 * B, 50, 114)

# Rising Fanfare Lines across Bars 38-42
emit_phrase("567", BAR_PLAN[37][1], [
    (0.0, 1.90, 76, 96), (2.0, 1.90, 78, 98), (4.0, 1.90, 79, 100), (6.0, 1.90, 81, 102),
    (8.0, 1.90, 79, 104), (10.0, 1.90, 81, 106), (12.0, 1.90, 83, 108), (14.0, 1.90, 85, 110),
    (16.0, 2.80, 83, 114),
])
emit_phrase("593", BAR_PLAN[39][1], [  # Trumpet enters heroically at Bar 40!
    (0.0, 1.45, 71, 100), (1.5, 0.45, 76, 102), (2.0, 1.90, 73, 104),
    (4.0, 1.45, 74, 106), (5.5, 0.45, 76, 108), (6.0, 1.90, 76, 110),
    (8.0, 2.40, 75, 112), (11.0, 0.45, 71, 106), (11.5, 0.40, 75, 110),  # Pickup into Chorus!
])
emit_phrase("547", BAR_PLAN[39][1], [
    (0.0, 1.90, 59, 92), (2.0, 1.90, 61, 96), (4.0, 1.90, 62, 100), (6.0, 1.90, 64, 104), (8.0, 2.80, 63, 108),
])
emit_phrase("613", BAR_PLAN[40][1], [
    (0.0, 0.95, 83, 102), (1.0, 0.95, 86, 104), (2.0, 1.90, 85, 108), (4.0, 2.80, 87, 112),
])
# Rapid rising Pianoteq + Koto sweep in Bar 42
b42_arp = chord_arp("B9", 68, 92)[:7]
for k, p in enumerate(b42_arp):
    emit("304", BAR_PLAN[41][1] + k * 0.5 * B, 0.44 * B, p, 88 + k * 4)
    emit("603", BAR_PLAN[41][1] + k * 0.5 * B, 0.44 * B, max(63, p - 12), 84 + k * 4)


# ---------------------------------------------------------------------------
# SECTION 5: 借来的时辰 (Bars 43-57, 15x 4/4 = 60b, 160320..217920)
# Grand Symphonic Touhou Chorus (Motif B) -> Ritardando dissolution (Bars 55-57)
# ---------------------------------------------------------------------------
for b_idx in range(42, 57):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel = b_idx - 42  # 0..14 (12..14 = Ritardando Bars 55-57!)

    if rel < 12:
        # Driving Touhou Chorus Rhythm Section
        for beat in range(4):
            cd = CHORDS[chs[beat]]
            emit("485", st + beat * B, 0.44 * B, cd["bass"], 104 if beat == 0 else 96)
            emit("485", st + (beat + 0.5) * B, 0.42 * B, min(55, cd["bass"] + 12), 90)
            drum(st + beat * B, 51, 82)  # Shimmering Ride cymbal
            if beat in (0, 2):
                drum(st + beat * B, 36, 108 if beat == 0 else 102)
                drum(st + (beat + 0.5) * B, 36 if beat == 2 else 42, 92 if beat == 2 else 70)
            else:
                drum(st + beat * B, 38, 106)
                drum(st + (beat + 0.5) * B, 42, 72)
        if rel % 4 == 0:
            drum(st, 49, 106)
            emit("577", st, 1.6 * B, CHORDS[chs[0]]["timp"], 96)
        if rel % 4 == 3:
            drum(st + 3.5 * B, 38, 108)
            drum(st + 3.75 * B, 47, 102)

        # Strings: lush full-bar / half-bar symphonic mid-harmonic bed (sole mid chord owner!)
        for half in (0, 2):
            for p in CHORDS[chs[half]]["str"]:
                emit("557", st + half * B, 1.88 * B, p, 84)

        # Pianoteq: ZUN's signature sparkling high broken-octave arpeggios (MIDI 72..92)
        for half in (0, 2):
            pa = chord_arp(chs[half], 72, 92)
            pat = [pa[0], pa[2 % len(pa)], pa[-1], pa[1 % len(pa)]]
            for k, p in enumerate(pat):
                emit("304", st + (half + k * 0.5) * B, 0.44 * B, p, 84 + (4 if k == 2 else 0))

        # Serum: subtle crystal bell accent on beat 2.5 & 3.5
        sa = chord_arp(chs[2], 78, 92)
        emit("501", st + 2.5 * B, 0.35 * B, sa[-1], 76)
        if rel % 2 == 1:
            emit("501", st + 3.5 * B, 0.35 * B, sa[0], 74)

    else:
        # Bars 55-57: Graceful Ritardando into Zero-Gravity Clocktower (170 -> 149 BPM)
        fade = (rel - 12) * 8
        emit("485", st + 0.0 * B, 1.85 * B, CHORDS[chs[0]]["bass"], 88 - fade)
        if rel < 14:
            emit("485", st + 2.0 * B, 1.85 * B, CHORDS[chs[2]]["bass"], 84 - fade)
            for half in (0, 2):
                for p in CHORDS[chs[half]]["str"]:
                    emit("557", st + half * B, 1.85 * B, p, 76 - fade)
            drum(st, 36, 86 - fade)
            drum(st + 2.0 * B, 53, 72 - fade)
        else:
            # Bar 57: Suspended B9 clocktower threshold
            for p in CHORDS["B9"]["pad"]:
                emit("537", st, 3.6 * B, p + 12, 66)
            emit("577", st, 2.2 * B, CHORDS["B9"]["timp"], 80)
            drum(st, 53, 70)
        # Slowing upper crystal droplets
        pa = chord_arp(chs[0], 73, 91)[:4]
        for k, p in enumerate(pa):
            emit("304", st + k * 1.0 * B, 0.85 * B, p, 80 - fade + k * 2)
            if k % 2 == 1:
                emit("501", st + k * 1.0 * B, 0.45 * B, min(93, p + 12) if p + 12 <= 93 else p, 72 - fade)

# Chorus Lead Melodies (Motif B): Trumpet [62..79] + Violins (+1 Octave [74..88])!
emit_phrase("593", BAR_PLAN[42][1], motif_b_chorus(0), vel_boost=2)
emit_phrase("567", BAR_PLAN[42][1], motif_b_chorus(12), vel_boost=0)
emit_phrase("593", BAR_PLAN[46][1], motif_b_second_half(0), vel_boost=2)
emit_phrase("567", BAR_PLAN[46][1], motif_b_second_half(12), vel_boost=0)

# Flute & Koto sparkling Touhou fills across Chorus phrases!
for kb in (43, 45, 47, 49, 51, 53, 55):
    kst = BAR_PLAN[kb][1]
    ka = chord_arp(BAR_PLAN[kb][3][2], 66, 83)
    emit("603", kst + 2.0 * B, 0.45 * B, ka[0], 88)
    emit("603", kst + 2.5 * B, 0.45 * B, ka[1 % len(ka)], 90)
    emit("603", kst + 3.0 * B, 0.85 * B, ka[-1], 94)
emit_phrase("613", BAR_PLAN[43][1], [(2.5, 0.45, 81, 94), (3.0, 0.90, 78, 96)])
emit_phrase("613", BAR_PLAN[45][1], [(2.0, 0.45, 78, 98), (2.5, 0.45, 81, 100), (3.0, 0.45, 83, 104), (3.5, 0.40, 86, 106)])
emit_phrase("613", BAR_PLAN[47][1], [(2.5, 0.45, 78, 98), (3.0, 0.90, 83, 102)])
emit_phrase("613", BAR_PLAN[49][1], [(2.0, 0.45, 78, 100), (2.5, 0.45, 81, 102), (3.0, 0.90, 87, 106)])

# Bars 51-54 (2nd Chorus Surge with G#dim7 -> Am9 dramatic turn!)
surge_mel = [
    (0.0, 1.45, 72, 106), (1.5, 0.45, 74, 104), (2.0, 1.90, 78, 110),
    (4.0, 1.45, 77, 108), (5.5, 0.45, 74, 104), (6.0, 1.90, 76, 108),  # G#dim7 (F5=77) -> Am9 (E5=76)!
    (8.0, 0.95, 73, 104), (9.0, 0.95, 76, 106), (10.0, 1.90, 75, 108),
    (12.0, 1.95, 76, 108), (14.0, 1.85, 73, 102),
]
emit_phrase("593", BAR_PLAN[50][1], surge_mel)
emit_phrase("567", BAR_PLAN[50][1], [(bo, bd, min(88, p + 12), v) for bo, bd, p, v in surge_mel])
emit_phrase("613", BAR_PLAN[50][1], [(bo, bd, min(88, p + 12), v - 4) for bo, bd, p, v in surge_mel])

# Noble French Horn Counter-Melody across Bars 43-56
for b_idx in range(42, 56):
    _, st, _, chs = BAR_PLAN[b_idx]
    emit("547", st + 0.0 * B, 1.85 * B, CHORDS[chs[0]]["horn"], 90 if b_idx < 54 else 78)
    emit("547", st + 2.0 * B, 1.85 * B, CHORDS[chs[2]]["horn"] + 2, 92 if b_idx < 54 else 76)


# ---------------------------------------------------------------------------
# SECTION 6: 钟楼无重力 (Bars 58-64, 7x 3/4 = 21b, 217920..238080)
# Ethereal Zero-Gravity 3/4 Glass Waltz inside the Clocktower!
# ---------------------------------------------------------------------------
for b_idx in range(57, 64):
    _, st, beats, chs = BAR_PLAN[b_idx]  # beats == 3
    rel = b_idx - 57  # 0..6
    cn = chs[0]
    cd = CHORDS[cn]

    # Airy Warm Pad halo
    for p in cd["pad"]:
        emit("537", st, 2.75 * B, p + 12, 60)

    # Gentle short pizz-style SI Bass touch ONLY on Beat 1 of each 3/4 bar
    emit("485", st, 0.65 * B, cd["bass"] + 12 if cd["bass"] < 40 else cd["bass"], 74 + rel * 2)

    # Pianoteq crystalline 3/4 Music-Box Waltz (6 eighth-notes per 3/4 bar, MIDI 69..92)
    wa = chord_arp(cn, 69, 92)
    waltz6 = [wa[0], wa[2 % len(wa)], wa[3 % len(wa)], wa[-1], wa[3 % len(wa)], wa[1 % len(wa)]]
    for k, p in enumerate(waltz6):
        emit("304", st + k * 0.5 * B, 0.44 * B, p, (82 if k == 0 else 72) + rel * 2)

    # Serum reverse-gravity chime on Beat 2 & Beat 3.5
    emit("501", st + 1.0 * B, 0.40 * B, wa[-1], 72 + rel * 2)
    emit("501", st + 2.5 * B, 0.35 * B, wa[-2], 68 + rel * 2)

    # Koto delicate Beat-3 harmonic pluck
    ka = chord_arp(cn, 66, 83)
    emit("603", st + 2.0 * B, 0.85 * B, ka[-1], 78 + rel * 2)

    # Feather-light 3/4 ride bell & rimshot, building in Bar 64 into Section 7!
    drum(st + 0.0 * B, 53, 68 + rel * 3)
    drum(st + 1.0 * B, 42, 52 + rel * 3)
    drum(st + 2.0 * B, 37, 58 + rel * 4)
    if rel == 6:
        # Bar 64: 3/4 snare + timpani spin back into 4/4!
        emit("577", st, 1.4 * B, cd["timp"], 88)
        drum(st + 1.5 * B, 38, 90)
        drum(st + 2.0 * B, 38, 98)
        drum(st + 2.5 * B, 47, 104)

# Flute (+27% R) dreamy 3/4 Waltz Solo + Violins (-23% L, "失重 · Violins"!) weightless harmonics
waltz_flute = [
    (0.0, 1.90, 79, 90), (2.0, 0.90, 83, 88),   # Bar 58 (Em)
    (3.0, 1.90, 81, 92), (5.0, 0.90, 78, 88),   # Bar 59 (D69)
    (6.0, 1.90, 76, 90), (8.0, 0.90, 79, 92),   # Bar 60 (C69)
    (9.0, 2.75, 83, 94),                         # Bar 61 (G69)
    (12.0, 1.90, 84, 96), (14.0, 0.90, 81, 94), # Bar 62 (Am9)
    (15.0, 1.90, 81, 98), (17.0, 0.90, 85, 100),# Bar 63 (F#m7)
    (18.0, 1.40, 83, 102), (19.5, 1.30, 87, 106),# Bar 64 (B9 lift!)
]
emit_phrase("613", BAR_PLAN[57][1], waltz_flute)
emit_phrase("567", BAR_PLAN[57][1], [
    (0.0, 2.75, 83, 76), (3.0, 2.75, 86, 78), (6.0, 2.75, 84, 78), (9.0, 2.75, 86, 80),
    (12.0, 2.75, 81, 82), (15.0, 2.75, 83, 86), (18.0, 2.75, 87, 94),
])


# ---------------------------------------------------------------------------
# SECTION 7: 追自己的影子 (Bars 65-77: 12x 4/4 + Bar 77 2/4, 238080..286080)
# High-Velocity 2-Beat Canon Chase -> 3-Voice Brass/Wind Chase -> Prog Unison Sprint -> 2/4 Tutti Break!
# ---------------------------------------------------------------------------
for b_idx in range(64, 77):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel = b_idx - 64  # 0..12 (rel == 12 is Bar 77 in 2/4!)

    if beats == 4:
        # Urgent 8th-note chasing SI Bass & double-energy drums
        for beat in range(4):
            cd = CHORDS[chs[beat]]
            emit("485", st + beat * B, 0.44 * B, cd["bass"], 100 + (4 if rel >= 8 else 0))
            emit("485", st + (beat + 0.5) * B, 0.42 * B, cd["alt"], 92)
            drum(st + beat * B, 42 if rel < 8 else 51, 78)
            drum(st + (beat + 0.5) * B, 42, 70)
            if beat in (0, 2):
                drum(st + beat * B, 36, 104)
                if rel >= 8:
                    drum(st + (beat + 0.5) * B, 36, 94)  # Double-kick sprint in Bars 73-76!
            else:
                drum(st + beat * B, 38, 104)
        if rel in (0, 4, 8):
            drum(st, 49, 100)
            emit("577", st, 1.2 * B, CHORDS[chs[0]]["timp"], 92)

        # Strings tense spiccato pulse on beats 0, 1, 2, 3
        for beat in range(4):
            if beat in (1, 3) or rel >= 8:
                for p in CHORDS[chs[beat]]["str"]:
                    emit("557", st + beat * B, 0.72 * B, p, 80 + (6 if rel >= 8 else 0))

        # Serum rapid ticking chronometer on every beat off-step!
        for beat in range(4):
            sa = chord_arp(chs[beat], 76, 91)
            emit("501", st + (beat + 0.5) * B, 0.32 * B, sa[(beat + rel) % len(sa)], 78)

        # Warm Pad airy twilight tension swell on Bars 67-68 & 71-72
        if rel in (2, 3, 6, 7):
            for p in CHORDS[chs[0]]["pad"]:
                emit("537", st, 3.70 * B, p, 58)

    else:
        # BAR 77 (2/4 Breathless Tutti Hit on Beat 1 + Absolute Vacuum + Beat 2.5 Snare Flam into 180 BPM!)
        cd = CHORDS["B9"]
        emit("485", st, 0.75 * B, cd["bass"], 116)
        emit("577", st, 0.85 * B, cd["timp"], 114)
        emit("547", st, 0.75 * B, cd["horn"], 112)
        emit("593", st, 0.75 * B, 75, 114)  # D#5 blazing dominant third!
        emit("567", st, 0.75 * B, 83, 114)  # B5
        emit("613", st, 0.75 * B, 87, 114)  # D#6
        for p in cd["str"]:
            emit("557", st, 0.75 * B, p, 106)
        for p in [75, 81, 83]:
            emit("304", st, 0.75 * B, p, 112)
        drum(st, 36, 120)
        drum(st, 49, 114)
        # Beat 0.80 .. 1.50 = TOTAL ORCHESTRAL VACUUM! Then crisp Snare Flam pickup at 1.50 & 1.75!
        drum(st + 1.50 * B, 38, 108)
        drum(st + 1.75 * B, 38, 120)

# Bars 65-68: 2-Beat Canon Chase! Leader = Violins (-23% L), Follower (+2 beats!) = Flute (+27% R) & Koto (-33% L)
canon_leader = [
    (0.0, 0.45, 76, 102), (0.5, 0.45, 79, 100), (1.0, 0.45, 83, 106), (1.5, 0.45, 81, 102), (2.0, 1.80, 79, 104),
    (4.0, 0.45, 76, 102), (4.5, 0.45, 81, 104), (5.0, 0.45, 84, 108), (5.5, 0.45, 81, 102), (6.0, 1.80, 79, 104),
    (8.0, 0.45, 78, 104), (8.5, 0.45, 81, 106), (9.0, 0.45, 86, 110), (9.5, 0.45, 83, 104), (10.0, 1.80, 81, 106),
    (12.0, 0.95, 83, 106), (13.0, 0.95, 79, 104), (14.0, 1.80, 81, 108),
]
emit_phrase("567", BAR_PLAN[64][1], canon_leader)
canon_follower = [(bo + 2.0, bd, p, v - 2) for bo, bd, p, v in canon_leader if bo + 2.0 + bd <= 16.0]
emit_phrase("613", BAR_PLAN[64][1], canon_follower)
emit_phrase("603", BAR_PLAN[64][1], [(bo, bd, max(64, p - 12), v - 6) for bo, bd, p, v in canon_follower])

# Bars 69-72: 3-Voice Brass/Piano Chase (Trumpet leads, Horn & Pianoteq/Flute chase at 2-beat offset!)
chase_trp = [
    (0.0, 0.45, 71, 104), (0.5, 0.45, 74, 102), (1.0, 0.95, 76, 108), (2.0, 1.80, 73, 108),
    (4.0, 0.45, 72, 104), (4.5, 0.45, 76, 106), (5.0, 0.95, 79, 110), (6.0, 1.80, 78, 108),
    (8.0, 0.95, 74, 106), (9.0, 0.95, 78, 108), (10.0, 1.80, 76, 108),
    (12.0, 0.95, 73, 106), (13.0, 0.95, 76, 108), (14.0, 1.80, 75, 110),
]
emit_phrase("593", BAR_PLAN[68][1], chase_trp)
emit_phrase("547", BAR_PLAN[68][1], [(bo + 2.0, bd, max(57, p - 12), v - 4) for bo, bd, p, v in chase_trp if bo + 2.0 + bd <= 16.0])
emit_phrase("613", BAR_PLAN[68][1], [(bo + 2.0, bd, min(88, p + 12), v - 2) for bo, bd, p, v in chase_trp if bo + 2.0 + bd <= 16.0])
emit_phrase("304", BAR_PLAN[68][1], [(bo + 1.0, min(0.45, bd), min(91, p + 12), v - 4) for bo, bd, p, v in chase_trp if bo + 1.0 + 0.45 <= 16.0])

# Bars 73-76: Virtuoso Prog-ZUN 4-Bar Ascending Unison Sprint (Pianoteq + Violins + Flute + Trumpet harmony!)
for rel_u in range(4):
    u_st = BAR_PLAN[72 + rel_u][1]
    cn0, cn2 = BAR_PLAN[72 + rel_u][3][0], BAR_PLAN[72 + rel_u][3][2]
    run0 = chord_arp(cn0, 72 + rel_u, 88)
    run2 = chord_arp(cn2, 73 + rel_u, 90)
    seq8 = (run0[:4] + run2[-4:])
    for k, p in enumerate(seq8[:8]):
        emit("304", u_st + k * 0.5 * B, 0.43 * B, min(92, p), 96 + rel_u * 3)
        emit("567", u_st + k * 0.5 * B, 0.43 * B, min(88, p), 98 + rel_u * 3)
        emit("613", u_st + k * 0.5 * B, 0.43 * B, min(88, p), 96 + rel_u * 3)
        if k % 2 == 0:
            emit("603", u_st + k * 0.5 * B, 0.43 * B, max(64, p - 12), 94 + rel_u * 3)
    # Trumpet & Horn blaze long rising brass pillars underneath the unison run!
    emit("593", u_st + 0.0 * B, 1.85 * B, 72 + rel_u * 2, 106 + rel_u * 2)
    emit("593", u_st + 2.0 * B, 1.85 * B, 74 + rel_u, 108 + rel_u * 2)
    emit("547", u_st + 0.0 * B, 3.80 * B, CHORDS[cn0]["horn"] + 2, 98 + rel_u * 3)


# ---------------------------------------------------------------------------
# SECTION 8: 双重地平线 (Bars 78-94, 17x 4/4 = 68b, 286080..351360, 180 BPM!)
# Ultimate Contrapuntal Finale:
# - Upper Horizon (Violins + Flute + high Pianoteq): Soaring Motif B ("借来的时辰")!
# - Mid/Brass Horizon (Trumpet + Horn): Syncopated Motif A ("天狗的口哨") AT THE SAME TIME!
# ---------------------------------------------------------------------------
for b_idx in range(77, 94):
    _, st, beats, chs = BAR_PLAN[b_idx]
    rel = b_idx - 77  # 0..16 (14..16 = Bars 92-94 Horizon Dissolution!)

    if rel < 14:
        # Full 180 BPM Touhou Final-Boss Symphonic Rhythm Engine
        for beat in range(4):
            cd = CHORDS[chs[beat]]
            emit("485", st + beat * B, 0.44 * B, cd["bass"], 108 if beat == 0 else 100)
            emit("485", st + (beat + 0.5) * B, 0.42 * B, min(55, cd["bass"] + 12), 94)
            drum(st + beat * B, 51, 88)
            drum(st + (beat + 0.5) * B, 42, 74)
            if beat in (0, 2):
                drum(st + beat * B, 36, 112 if beat == 0 else 106)
                drum(st + (beat + 0.5) * B, 36, 96)
            else:
                drum(st + beat * B, 38, 110)
        if rel % 4 == 0 or rel in (8, 10):
            drum(st, 49, 110)
            emit("577", st, 1.5 * B, CHORDS[chs[0]]["timp"], 102)
        if rel % 4 == 3 or rel == 13:
            drum(st + 3.0 * B, 50, 104)
            drum(st + 3.5 * B, 38, 114)
            drum(st + 3.75 * B, 47, 108)

        # Strings: rich symphonic mid-bed
        for half in (0, 2):
            for p in CHORDS[chs[half]]["str"]:
                emit("557", st + half * B, 1.88 * B, p, 88)

        # Pianoteq + Koto + Serum sparkling high arpeggio engine (MIDI 74..93)
        for half in (0, 2):
            pa = chord_arp(chs[half], 74, 92)
            pat = [pa[0], pa[1 % len(pa)], pa[-1], pa[2 % len(pa)]]
            for k, p in enumerate(pat):
                emit("304", st + (half + k * 0.5) * B, 0.43 * B, p, 88 + (5 if k == 2 else 0))
            emit("603", st + (half + 0.5) * B, 0.42 * B, max(65, pa[0] - 12), 88)
            emit("501", st + (half + 1.5) * B, 0.34 * B, pa[-1], 80)

    else:
        # Bars 92-94: Horizon Dissolution (175 -> 162 BPM) preparing Radiant E Major!
        fade = (rel - 14) * 6
        for p in CHORDS[chs[0]]["pad"]:
            emit("537", st, 3.75 * B, p + 12, 66)
        for p in CHORDS[chs[0]]["str"]:
            emit("557", st, 3.75 * B, p, 78 - fade)
        emit("485", st, 1.90 * B, CHORDS[chs[0]]["bass"], 90 - fade)
        emit("485", st + 2.0 * B, 1.85 * B, CHORDS[chs[2]]["bass"], 86 - fade)
        emit("547", st, 3.75 * B, CHORDS[chs[0]]["horn"], 86 - fade)
        if rel < 16:
            drum(st, 36, 86 - fade)
            drum(st + 2.0 * B, 51, 72 - fade)
            pa = chord_arp(chs[0], 72, 90)[:4]
            for k, p in enumerate(pa):
                emit("304", st + k * 1.0 * B, 0.88 * B, p, 82 - fade)
        else:
            # Bar 94: Shimmering B9sus -> B9 cymbal & timpani roll into E Major dawn!
            for s8 in range(8):
                emit("577", st + s8 * 0.5 * B, 0.44 * B, CHORDS["B9"]["timp"], 72 + s8 * 3)
                drum(st + s8 * 0.5 * B, 51 if s8 < 7 else 49, 64 + s8 * 4)
            emit_phrase("304", st, [(0.0, 0.90, 76, 80), (1.0, 0.90, 78, 82), (2.0, 0.90, 81, 86), (3.0, 0.85, 83, 90)])
            emit_phrase("613", st, [(2.0, 1.80, 83, 88)])

# BARS 78-85: SIMULTANEOUS DOUBLE HORIZON COUNTERPOINT!
# Horizon 1 (Violins -23% L + Flute +27% R): Motif B ("借来的时辰") in soaring high register!
emit_phrase("567", BAR_PLAN[77][1], motif_b_chorus(12), vel_boost=4)
emit_phrase("613", BAR_PLAN[77][1], motif_b_chorus(12), vel_boost=2)
emit_phrase("567", BAR_PLAN[81][1], motif_b_second_half(12), vel_boost=4)
emit_phrase("613", BAR_PLAN[81][1], motif_b_second_half(12), vel_boost=2)

# Horizon 2 (Trumpet 0% [62..79] + Horn -16% L [55..71]): Motif A ("天狗的口哨") locked in rhythmic counterpoint!
double_horizon_motif_a = [
    # Against Bar 78-79 (C69 | D69): syncopated Motif A whistle answering every sustained note of Motif B!
    (0.5, 0.45, 72, 102), (1.0, 0.45, 72, 100), (1.5, 0.95, 76, 106), (2.5, 1.40, 74, 104),
    (4.5, 0.45, 74, 104), (5.0, 0.45, 74, 102), (5.5, 0.95, 78, 108), (6.5, 1.40, 74, 104),
    # Against Bar 80-81 (Bm7 | Em -> D69):
    (8.5, 0.45, 71, 102), (9.0, 0.45, 74, 104), (9.5, 0.95, 78, 108), (10.5, 1.40, 74, 104),
    (12.0, 0.95, 71, 104), (13.0, 0.95, 76, 108), (14.0, 1.80, 74, 106),
    # Against Bar 82-85 (Am9 | B9 | Em->A9 | G69->B9):
    (16.5, 0.45, 72, 104), (17.0, 0.95, 76, 108), (18.0, 1.85, 74, 106),
    (20.5, 0.45, 71, 104), (21.0, 0.95, 75, 108), (22.0, 1.85, 78, 110),
    (24.0, 0.95, 76, 106), (25.0, 0.95, 79, 110), (26.0, 1.85, 73, 108),
    (28.0, 1.45, 74, 108), (29.5, 0.45, 76, 106), (30.0, 1.80, 75, 110),
]
emit_phrase("593", BAR_PLAN[77][1], double_horizon_motif_a)
emit_phrase("547", BAR_PLAN[77][1], [(bo, bd, max(57, p - 12), v - 8) for bo, bd, p, v in double_horizon_motif_a])

# BARS 86-91: Climax II Ecstatic Grand Tutti Soar!
climax2_trp = [
    (0.0, 1.45, 76, 108), (1.5, 0.45, 79, 110), (2.0, 1.90, 78, 112),
    (4.0, 1.45, 77, 110), (5.5, 0.45, 74, 106), (6.0, 1.90, 76, 110),
    (8.0, 1.45, 76, 108), (9.5, 0.45, 79, 112), (10.0, 1.90, 78, 112),
    (12.0, 1.90, 74, 108), (14.0, 1.90, 76, 110),
    (16.0, 1.90, 72, 104), (18.0, 1.90, 74, 106),
    (20.0, 1.90, 74, 104), (22.0, 1.85, 73, 100),
]
emit_phrase("593", BAR_PLAN[85][1], climax2_trp)
emit_phrase("567", BAR_PLAN[85][1], [(bo, bd, min(88, p + 12), v) for bo, bd, p, v in climax2_trp])
emit_phrase("613", BAR_PLAN[85][1], [(bo, bd, min(88, p + 12), v - 2) for bo, bd, p, v in climax2_trp])
emit_phrase("547", BAR_PLAN[85][1], [(bo, bd, max(58, p - 12), v - 8) for bo, bd, p, v in climax2_trp])


# ---------------------------------------------------------------------------
# SECTION 9: 多出来的那一响 (Bars 95-99, 5x 4/4 = 20b, 351360..370560)
# keySignature = 4: RADIANT PICARDY E MAJOR + 12 Clock Ticks + THE 13TH CHIME!
# ---------------------------------------------------------------------------
s9_st = BAR_PLAN[94][1]  # 351360

# Bars 95-98: Warm glowing E Major Sunset Halo
for rel in range(4):
    _, st, _, chs = BAR_PLAN[94 + rel]
    cd0 = CHORDS[chs[0]]
    for p in cd0["pad"]:
        emit("537", st, 3.75 * B, p + 12, 66 - rel * 3)
    for p in cd0["str"]:
        emit("557", st, 3.75 * B, p, 72 - rel * 4)
    emit("485", st, 3.60 * B, cd0["bass"], 80 - rel * 5)

# Bar 95: G# Major Third blossoms! Soft ride shimmer + Timpani E3 + Pianoteq/Koto dawn arpeggio
drum(s9_st, 49, 72)
drum(s9_st + 2.0 * B, 53, 58)
emit("577", s9_st, 2.5 * B, 52, 78)  # E3
emit_phrase("304", s9_st, [
    (0.0, 0.95, 68, 82), (1.0, 0.95, 71, 84), (2.0, 0.95, 75, 86), (3.0, 0.95, 80, 88),  # G#4 - B4 - C#5/D#5->C#5 - G#5!
])
emit_phrase("547", s9_st, [(0.0, 3.75, 68, 82)])  # Warm Horn G#4!

# Bar 96 (C#m9): "第十三响 · Trumpet" sings its warm, noble distant E-Major sunset benediction, answered by Flute!
emit_phrase("593", BAR_PLAN[95][1], [
    (0.0, 1.45, 68, 84), (1.5, 0.45, 71, 82), (2.0, 1.90, 73, 86),  # G#4 -> B4 -> C#5
])
emit_phrase("613", BAR_PLAN[95][1], [
    (2.0, 0.95, 76, 80), (3.0, 0.95, 80, 84),                       # E5 -> G#5
])
emit_phrase("603", BAR_PLAN[95][1], [
    (0.5, 0.90, 68, 78), (1.5, 0.90, 73, 80), (2.5, 1.35, 76, 82),
])

# Bars 97-98 (Amaj -> B9sus/B69): 12 Quiet Decelerating Clock Ticks (6 per bar = 12 chimes on B5=83!)
# Wait: B5 (83, pitch class 11) is in Amaj {9,11,1,4,6}, B9sus {11,1,4,6,9}, AND B69 {11,1,3,6,8}!!
for tick_i in range(12):
    # 6 ticks across Bar 97 (beats 0..4 -> every 2/3 beat = 640 ticks!) and 6 ticks across Bar 98!
    t_tick = BAR_PLAN[96][1] + tick_i * 640
    v_tick = 74 - tick_i * 2
    emit("501", t_tick, 280, 83, v_tick)          # Serum crystal clock hand B5
    emit("304", t_tick, 360, 83, v_tick - 4)      # Pianoteq high bell B5
    if tick_i % 3 == 0:
        drum(t_tick, 53, max(36, 56 - tick_i * 2))  # Soft pocket-watch ride bell
emit_phrase("613", BAR_PLAN[96][1], [(0.0, 3.60, 81, 76)])  # Gentle A5 sigh
emit_phrase("547", BAR_PLAN[97][1], [(0.0, 3.50, 59, 72)])  # Soft Horn B3

# BAR 99 (366720 .. 370560): Silence after the 12th chime... then Beat 2 (367680) = "多出来的那一响" (THE 13TH CHIME)!
b99_st = BAR_PLAN[98][1]  # 366720
# Beat 1 (366720): hushed warm E2 breath
emit("485", b99_st, 3.70 * B, 40, 72)             # E2 deep foundation
for p in CHORDS["Emaj"]["pad"]:
    emit("537", b99_st, 3.75 * B, p + 12, 62)     # B4 + G#5 sunset glow
for p in CHORDS["Emaj"]["str"]:
    emit("557", b99_st, 3.75 * B, p, 66)          # E3 + B3 + G#4

# Beat 2 (367680): THE EXTRA 13TH CHIME! (Decaying naturally to 370480 = sec_end - 80)
chime_st = b99_st + 1.0 * B  # 367680
chime_dur = 2780             # ends at 370460 (< 370520 CC123!)
emit("577", chime_st, 2400, 52, 74)               # Timpani resonant E3
emit("547", chime_st, chime_dur, 59, 66)          # Horn warm B3
emit("593", chime_st, chime_dur, 68, 68)          # "第十三响 · Trumpet" golden G#4!
emit("613", chime_st, chime_dur, 83, 72)          # Flute luminous B5
emit("603", chime_st, 2200, 80, 82)               # Koto G#5 bell pluck
emit("501", chime_st, 1800, 88, 80)               # Serum E6 crystal chime
drum(chime_st, 53, 56)                            # Delicate ride-bell shimmer
for k, p in enumerate([68, 71, 78, 80, 88]):      # Pianoteq rolled Emaj9 bell chord (G#4-B4-F#5-G#5-E6)!
    emit("304", chime_st + k * 35, chime_dur - k * 35, p, 78 + k * 2)


# ===========================================================================
# SANITIZE PER SECTION CLIP + FULL-PROJECT ZERO-OVERLAP & ZERO-CLASH AUDIT
# ===========================================================================
clean_clips = {}  # (tid, sec_idx) -> list of (abs_st, dur, pitch, vel)

for tid, (tname, ch, is_mono, (lo, hi)) in TRACK_META.items():
    for sec_idx, sname, s0, s1, _, _ in SECTIONS:
        if sec_idx not in ACTIVE_CLIPS[tid]:
            continue
        max_end = s1 - 44
        ns = [n for n in raw_notes[tid] if s0 <= n[0] < max_end]
        # Sort by (st, pitch, -vel) and deduplicate same (st, pitch)
        ns.sort(key=lambda x: (x[0], x[2], -x[3]))
        dedup = []
        for st, dur, p, v in ns:
            dur = min(dur, max_end - st)
            if dur < 30:
                continue
            if dedup and dedup[-1][0] == st and dedup[-1][2] == p:
                dedup[-1] = (st, max(dedup[-1][1], dur), p, max(dedup[-1][3], v))
            else:
                dedup.append([st, dur, p, v])

        if is_mono:
            # Collapse simultaneous starts (keep highest pitch) and enforce >= 22 ticks gap
            col = []
            for n in dedup:
                if col and col[-1][0] == n[0]:
                    if n[2] > col[-1][2]:
                        col[-1] = n
                else:
                    col.append(n)
            for i in range(len(col) - 1):
                max_d = col[i + 1][0] - col[i][0] - 22
                if col[i][1] > max_d:
                    col[i][1] = max(30, max_d)
            dedup = [n for n in col if n[0] + n[1] <= max_end and (i == len(col) - 1 or True)]
            # Re-verify strict non-overlap
            final_ns = []
            for n in dedup:
                if final_ns and final_ns[-1][0] + final_ns[-1][1] > n[0] - 20:
                    new_d = n[0] - 20 - final_ns[-1][0]
                    if new_d < 30:
                        continue
                    final_ns[-1][1] = new_d
                final_ns.append(n)
            dedup = final_ns

        # Enforce >= 24 ticks same-pitch gap on ALL tracks
        by_p = defaultdict(list)
        for n in dedup:
            by_p[n[2]].append(n)
        kept = []
        for p, plist in by_p.items():
            plist.sort(key=lambda x: x[0])
            p_clean = []
            for n in plist:
                if p_clean and p_clean[-1][0] + p_clean[-1][1] > n[0] - 24:
                    new_d = n[0] - 24 - p_clean[-1][0]
                    if new_d < 30:
                        continue
                    p_clean[-1][1] = new_d
                p_clean.append(n)
            kept.extend(p_clean)
        kept.sort(key=lambda x: (x[0], x[2]))
        clean_clips[(tid, sec_idx)] = [(n[0], n[1], n[2], n[3]) for n in kept]


# ---------------------------------------------------------------------------
# STRICT AUDIT: Overlaps, Ranges, Clip Coverage, AND Cross-Track Clashes!
# ---------------------------------------------------------------------------
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
def pn(p):
    return f"{NAMES[p % 12]}{p // 12 - 1}"

track_all = defaultdict(list)
total_notes = 0
empty_clips = []

print("=== OVERHAULED SCORE TRACK AUDIT ===")
for tid, (tname, ch, is_mono, (lo, hi)) in TRACK_META.items():
    for sec_idx, _, s0, s1, _, _ in SECTIONS:
        if (tid, sec_idx) in clean_clips:
            cns = clean_clips[(tid, sec_idx)]
            if not cns:
                empty_clips.append((tid, tname, sec_idx))
            for st, dur, p, v in cns:
                assert s0 <= st and st + dur <= s1 - 44, f"Clip boundary breach on {tid} sec {sec_idx}"
                track_all[tid].append((st, dur, p, v))
    ns = sorted(track_all[tid], key=lambda x: (x[0], x[2]))
    total_notes += len(ns)
    ps = [n[2] for n in ns]
    assert min(ps) >= lo and max(ps) <= hi, f"Range breach on {tid}: [{min(ps)}..{max(ps)}] vs [{lo}..{hi}]"

    same_ov, any_ov = 0, 0
    by_p = defaultdict(list)
    for i, n in enumerate(ns):
        if i > 0 and ns[i - 1][0] < n[0] and ns[i - 1][0] + ns[i - 1][1] > n[0]:
            any_ov += 1
        by_p[n[2]].append(n)
    for p, pl in by_p.items():
        for i in range(len(pl) - 1):
            if pl[i][0] + pl[i][1] > pl[i + 1][0]:
                same_ov += 1
    assert same_ov == 0, f"sameOv={same_ov} on {tid}"
    if is_mono:
        assert any_ov == 0, f"anyOv={any_ov} on mono track {tid}"
    print(f"  {tid:3s} ({tname:18s}): clips={len(ACTIVE_CLIPS[tid])} notes={len(ns):4d} range=[{pn(min(ps))}({min(ps)})..{pn(max(ps))}({max(ps)})] sameOv={same_ov} anyOv={any_ov}")

assert not empty_clips, f"Empty active clips found: {empty_clips}"
print(f"TOTAL_CLIPS={len(clean_clips)}  TOTAL_NOTES={total_notes}")

# Cross-track harmonic collision audit across all 11 pitched tracks!
mel_ids = [t for t in TRACK_META if t != "422"]
clashes_m2 = []
clashes_b9 = []
for i in range(len(mel_ids)):
    for j in range(i + 1, len(mel_ids)):
        tA, tB = mel_ids[i], mel_ids[j]
        for a in track_all[tA]:
            for b in track_all[tB]:
                ov0 = max(a[0], b[0])
                ov1 = min(a[0] + a[1], b[0] + b[1])
                if ov1 - ov0 >= 80:
                    diff = abs(a[2] - b[2])
                    if diff == 1:
                        clashes_m2.append((ov0, ov1 - ov0, tA, pn(a[2]), tB, pn(b[2])))
                    elif diff % 12 == 1:
                        clashes_b9.append((ov0, ov1 - ov0, tA, pn(a[2]), tB, pn(b[2]), diff))

print(f"CROSS-TRACK DIRECT SEMITONE (diff=1) CLASHES (>=80t): {len(clashes_m2)}")
print(f"CROSS-TRACK MINOR-9TH (diff%12==1) CLASHES (>=80t): {len(clashes_b9)}")
assert len(clashes_m2) == 0, f"Found m2 clashes: {clashes_m2[:10]}"
assert len(clashes_b9) == 0, f"Found b9 clashes: {clashes_b9[:10]}"


# ===========================================================================
# EXPORT 1: Line-Oriented Clip Stream for CakeScript Atomic Loader
# Notice: Event ticks inside CLIP are CLIP-RELATIVE (0 .. (s1 - s0 - 40))!
# ===========================================================================
txt_path = os.path.join(OUT_DIR, "overhauled_events.txt")
sec_lookup = {s[0]: s for s in SECTIONS}

with open(txt_path, "w", encoding="utf-8") as f:
    for tid, (tname, ch, is_mono, _) in TRACK_META.items():
        for sec_idx in sorted(ACTIVE_CLIPS[tid]):
            _, sname, s0, s1, mbt0, mbt1 = sec_lookup[sec_idx]
            clip_len = s1 - s0
            end_cc = clip_len - 40
            f.write(f"CLIP|{tid}|{s0}|{s1}|{mbt0}|{mbt1}|{ch}\n")
            f.write(f"C|0|64|0\n")
            f.write(f"C|0|123|0\n")
            for abs_st, dur, p, v in clean_clips[(tid, sec_idx)]:
                rel_st = abs_st - s0
                assert 0 <= rel_st and rel_st + dur <= end_cc - 4
                f.write(f"N|{rel_st}|{dur}|{p}|{v}\n")
            f.write(f"C|{end_cc}|64|0\n")
            f.write(f"C|{end_cc}|123|0\n")
    f.write("END\n")

print("Wrote CakeScript stream:", txt_path)


# ===========================================================================
# EXPORT 2: Standard Type-1 Multi-Track MIDI Backup (with exact Tempo & Meter Map!)
# ===========================================================================
TEMPO_MAP = [
    (0, 151.0), (15360, 161.0), (19200, 174.0), (49920, 169.0),
    (70080, 178.0), (100800, 172.0), (112320, 159.0), (118080, 158.0),
    (141120, 162.0), (152640, 168.0), (160320, 176.0), (198720, 170.0),
    (210240, 149.0), (217920, 133.0), (226560, 142.0), (235200, 158.0),
    (238080, 172.0), (268800, 177.0), (280320, 166.0), (286080, 180.0),
    (332160, 175.0), (343680, 162.0), (351360, 145.0), (359040, 128.0),
    (362880, 110.0), (366720, 91.0),
]

METER_MAP = [
    (0, 4, 2), (65280, 5, 2), (70080, 4, 2), (116160, 2, 2),
    (118080, 4, 2), (217920, 3, 2), (238080, 4, 2), (284160, 2, 2),
    (286080, 4, 2),
]

def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n > 0:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))

def build_midi_track(events):
    events.sort(key=lambda x: (x[0], x[1]))
    buf = bytearray()
    prev = 0
    for tick, prio, payload in events:
        buf.extend(vlq(max(0, tick - prev)))
        buf.extend(payload)
        prev = tick
    buf.extend(b"\x00\xFF\x2F\x00")
    return b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf)

meta_evs = []
t_bytes = "借来的时辰 · The Missing Hour (Overhauled)".encode("utf-8")
meta_evs.append((0, 0, b"\xFF\x03" + vlq(len(t_bytes)) + t_bytes))
for tick, num, den_pow in METER_MAP:
    meta_evs.append((tick, 1, bytes([0xFF, 0x58, 0x04, num, den_pow, 24, 8])))
for tick, bpm in TEMPO_MAP:
    mpqn = int(round(60_000_000 / bpm))
    meta_evs.append((tick, 2, bytes([0xFF, 0x51, 0x03, (mpqn >> 16) & 0xFF, (mpqn >> 8) & 0xFF, mpqn & 0xFF])))
for _, sname, s0, _, _, _ in SECTIONS:
    mb = sname.encode("utf-8")
    meta_evs.append((s0, 3, b"\xFF\x06" + vlq(len(mb)) + mb))

GM_PROGS = {
    "537": 89, "501": 98, "547": 60, "304": 0, "557": 48, "567": 40,
    "577": 47, "485": 33, "422": 0,  "593": 56, "603": 107, "613": 73,
}

midi_tracks = [build_midi_track(meta_evs)]
for idx, (tid, (tname, ch, _, _)) in enumerate(TRACK_META.items()):
    m_ch = 9 if ch == 10 else (idx % 15 if idx % 15 < 9 else (idx % 15) + 1)
    evs = []
    nb = tname.encode("utf-8")
    evs.append((0, 0, b"\xFF\x03" + vlq(len(nb)) + nb))
    if m_ch != 9:
        evs.append((0, 1, bytes([0xC0 | m_ch, GM_PROGS[tid]])))
    for st, dur, p, v in track_all[tid]:
        evs.append((st, 3, bytes([0x90 | m_ch, p, v])))
        evs.append((st + dur, 2, bytes([0x80 | m_ch, p, 0])))
    midi_tracks.append(build_midi_track(evs))

mid_path = os.path.join(OUT_DIR, "The_Missing_Hour_Overhauled.mid")
with open(mid_path, "wb") as mf:
    mf.write(b"MThd" + struct.pack(">IHhH", 6, 1, len(midi_tracks), PPQN))
    for trk in midi_tracks:
        mf.write(trk)

print("Wrote Type-1 MIDI backup:", mid_path)

