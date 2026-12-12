import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sonar_midi_toolkit import (
    DEFAULT_ZERO_B9_CHORDS,
    PPQN,
    ChordSpec,
    SectionSpec,
    TimelinePlan,
    TrackSpec,
    audit_dump_file,
    audit_project_clips,
    export_cakescript_stream,
    export_type1_midi,
    sanitize_project_clips,
    snap_to_chord,
    verify_chord_zero_semitone,
)


class TestSonarMidiToolkit(unittest.TestCase):
    def test_default_chords_have_zero_semitone_pairs(self):
        for cname, spec in DEFAULT_ZERO_B9_CHORDS.items():
            verify_chord_zero_semitone(spec)
            pcs = list(spec.pcs)
            for i in range(len(pcs)):
                for j in range(i + 1, len(pcs)):
                    diff_mod = abs(pcs[i] - pcs[j]) % 12
                    self.assertNotIn(diff_mod, (1, 11), f"Semitone adjacency in {cname}")

    def test_invalid_semitone_chord_rejected(self):
        bad = ChordSpec("Bad", 40, 47, 52, (52, 59, 60), (59, 67), 59, (4, 7, 11, 0))
        with self.assertRaises(ValueError):
            verify_chord_zero_semitone(bad)

    def test_sanitizer_eliminates_same_and_mono_overlaps_and_clamps_crop_end(self):
        sec = SectionSpec(1, "Intro", 0, 3840, "1:01:000", "2:01:000")
        mono_tr = TrackSpec("501", "Mono Lead", 1, True, (60, 90))
        poly_tr = TrackSpec("304", "Poly Piano", 1, False, (60, 90))

        raw = {
            "501": [
                (0, 1200, 72, 90),
                (480, 1200, 76, 95),   # overlaps previous mono note -> must truncate previous!
                (3600, 500, 79, 100),  # exceeds 3840 - 44 -> must clamp to 3796!
            ],
            "304": [
                (0, 960, 72, 85),
                (0, 960, 76, 85),      # simultaneous chord allowed on poly track
                (480, 960, 72, 90),    # same-pitch overlap on 72 -> must truncate first 72!
            ],
        }
        clean = sanitize_project_clips(raw, [mono_tr, poly_tr], [sec])
        rep = audit_project_clips(clean, [mono_tr, poly_tr], [sec])
        self.assertTrue(rep.passed, rep.format_summary())
        self.assertEqual(rep.tracks[0].any_ov, 0)
        self.assertEqual(rep.tracks[0].same_ov, 0)
        self.assertEqual(rep.tracks[1].same_ov, 0)
        self.assertLessEqual(clean[("501", 1)][-1][0] + clean[("501", 1)][-1][1], 3840 - 44)

    def test_auditor_catches_cross_track_b9_and_m2_clashes(self):
        sec = SectionSpec(1, "ClashTest", 0, 3840, "1:01:000", "2:01:000")
        t1 = TrackSpec("485", "Bass", 1, True, (35, 65))
        t2 = TrackSpec("593", "Lead", 1, True, (55, 85))

        # B3 (59) against C5 (72) -> diff = 13 (minor 9th / b9 clash!)
        # E4 (64) against F4 (65) -> diff = 1 (direct m2 clash!)
        clean = {
            ("485", 1): [(0, 900, 59, 90), (1200, 900, 64, 90)],
            ("593", 1): [(0, 900, 72, 90), (1200, 900, 65, 90)],
        }
        rep = audit_project_clips(clean, [t1, t2], [sec])
        self.assertFalse(rep.passed)
        self.assertEqual(len(rep.compound_b9_clashes), 1)
        self.assertEqual(len(rep.direct_m2_clashes), 1)

    def test_clip_relative_stream_and_midi_export_and_dump_audit(self):
        sections = [
            SectionSpec(1, "PartA", 0, 3840, "1:01:000", "2:01:000"),
            SectionSpec(2, "PartB", 3840, 7680, "2:01:000", "3:01:000"),
        ]
        tr = TrackSpec("501", "Lead", 1, True, (64, 88), gm_program=81)
        plan = TimelinePlan()
        plan.add_bar(1, 4, "Em")
        plan.add_bar(2, 4, "C69")

        p1 = snap_to_chord(72, plan.chord_at_tick(0), 64, 88)
        p2 = snap_to_chord(72, plan.chord_at_tick(3840), 64, 88)
        raw = {"501": [(480, 900, p1, 95), (3840 + 480, 900, p2, 98)]}
        clean = sanitize_project_clips(raw, [tr], sections)

        with tempfile.TemporaryDirectory() as tmp:
            txt_p = os.path.join(tmp, "events.txt")
            mid_p = os.path.join(tmp, "out.mid")
            dump_p = os.path.join(tmp, "dump.txt")

            export_cakescript_stream(txt_p, clean, [tr], sections, is_seamless_loop=False)
            text = Path(txt_p).read_text(encoding="utf-8")
            # Second clip starts at abs 3840, so note at 4320 MUST be written at clip-relative tick 480!
            self.assertIn("CLIP|501|3840|7680|2:01:000|3:01:000|1\nC|0|64|0\nC|0|123|0\nN|480|900|", text)

            export_type1_midi(
                mid_p,
                title="UnitTest",
                clean_clips=clean,
                tracks=[tr],
                sections=sections,
                tempo_map=[(0, 150.0)],
                meter_map=[(0, 4, 2)],
                ppqn=PPQN,
            )
            data = Path(mid_p).read_bytes()
            self.assertTrue(data.startswith(b"MThd"))
            self.assertIn(b"MTrk", data)

            Path(dump_p).write_text(
                "TRACK|501|Lead|2\nN|480|900|71|95|1\nN|4320|900|72|98|1\n",
                encoding="utf-8",
            )
            d_rep = audit_dump_file(dump_p)
            self.assertTrue(d_rep.passed)
            self.assertEqual(d_rep.total_notes, 2)


if __name__ == "__main__":
    unittest.main()
