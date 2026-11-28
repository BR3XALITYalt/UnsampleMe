"""Command-line interface for UnsampleMe."""

import argparse
import json
from pathlib import Path

from .analyzer import find_matches


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="unsampleme",
        description="Find likely placements of a source sample inside a finished track.",
    )
    parser.add_argument("source", help="Known source recording")
    parser.add_argument("track", help="Finished song to search")
    parser.add_argument("--top", type=int, default=10, help="Candidate count (default: 10)")
    parser.add_argument("--tempo-min", type=float, default=0.80, help="Minimum playback-speed ratio")
    parser.add_argument("--tempo-max", type=float, default=1.25, help="Maximum playback-speed ratio")
    parser.add_argument("--tempo-steps", type=int, default=19, help="Number of ratios to test")
    parser.add_argument("--min-score", type=float, default=0.55, help="Minimum similarity score")
    parser.add_argument("--output", default="matches.json", help="JSON output path")
    args = parser.parse_args()

    report = find_matches(
        args.source,
        args.track,
        top=args.top,
        tempo_min=args.tempo_min,
        tempo_max=args.tempo_max,
        tempo_steps=args.tempo_steps,
        min_score=args.min_score,
    )
    output = Path(args.output)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {len(report['matches'])} candidate match(es) to {output}")


if __name__ == "__main__":
    main()
