"""
Cakewalk Sonar MCP Toolkit (`sonar_midi_toolkit`)
Zero-dependency Python compiler, anti-stuck-note sanitizer, harmonic collision
auditor, and CakeScript (Lua) / Type-1 MIDI dual exporter for AI DAW workflows.
"""

from .harmony import (
    PPQN,
    ChordSpec,
    SectionSpec,
    TrackSpec,
    TimelinePlan,
    DEFAULT_ZERO_B9_CHORDS,
    verify_chord_zero_semitone,
    snap_to_chord,
    chord_arp,
)
from .sanitizer import sanitize_project_clips
from .auditor import AuditReport, audit_project_clips, audit_dump_file
from .exporter import export_cakescript_stream, export_type1_midi

__all__ = [
    "PPQN",
    "ChordSpec",
    "SectionSpec",
    "TrackSpec",
    "TimelinePlan",
    "DEFAULT_ZERO_B9_CHORDS",
    "verify_chord_zero_semitone",
    "snap_to_chord",
    "chord_arp",
    "sanitize_project_clips",
    "AuditReport",
    "audit_project_clips",
    "audit_dump_file",
    "export_cakescript_stream",
    "export_type1_midi",
]

__version__ = "1.0.0"
