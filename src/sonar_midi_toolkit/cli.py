"""
Command-line interface for `cakewalk-sonar-mcp-toolkit`.

Usage:
  python -m sonar_midi_toolkit audit <sonar_dump.txt>
"""

from __future__ import annotations

import argparse
import sys

from .auditor import audit_dump_file


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sonar-midi-toolkit",
        description="Cakewalk Sonar MCP MIDI score auditor & harmonic collision X-Ray",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Audit a live Sonar score dump exported by 01_dump_project_score.lua")
    p_audit.add_argument("dump_path", help="Path to dump text file")
    p_audit.add_argument(
        "--min-overlap",
        type=int,
        default=180,
        help="Minimum overlap in ticks to flag a cross-track semitone/b9 collision (default: 180)",
    )

    args = parser.parse_args(argv)
    if args.cmd == "audit":
        rep = audit_dump_file(args.dump_path, min_clash_overlap_ticks=args.min_overlap)
        print(rep.format_summary())
        return 0 if rep.passed else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
