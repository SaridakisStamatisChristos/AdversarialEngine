"""Command-line entrypoint."""
import argparse
import json
from pathlib import Path
import sys
from .core import run

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline ranking robustness benchmark")
    parser.add_argument("--sessions", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = json.dumps(run(args.sessions, args.seed), indent=2, sort_keys=True,
                            allow_nan=False) + "\n"
        if args.output is None:
            sys.stdout.write(report)
        else:
            # Exclusive create: never silently overwrite existing evidence.
            with args.output.open("x", encoding="utf-8") as f:
                f.write(report)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
