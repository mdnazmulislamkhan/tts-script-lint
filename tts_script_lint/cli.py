from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .core import check, estimate_seconds, fix, word_count


def _read(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="tts-script-lint", description="Check and fix voiceover scripts before text-to-speech.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="list what could trip the voice")
    c.add_argument("file", help="script file, or - for stdin")
    c.add_argument("--wpm", type=int, default=160, help="speaking speed (default 160)")
    c.add_argument("--min-seconds", type=float, help="fail if the script is shorter than this")
    c.add_argument("--max-seconds", type=float, help="fail if the script is longer than this")
    c.add_argument("--json", action="store_true", help="print JSON")

    f = sub.add_parser("fix", help="print the script with the safe fixes applied")
    f.add_argument("file", help="script file, or - for stdin")
    f.add_argument("-o", "--output", help="write to this file instead of the screen")

    args = parser.parse_args(argv)
    if getattr(args, "wpm", 1) < 1:
        parser.error("--wpm must be 1 or more")
    try:
        text = _read(args.file)
    except (OSError, UnicodeDecodeError) as err:
        print(f"tts-script-lint: cannot read {args.file}: {err}", file=sys.stderr)
        return 2

    if args.command == "fix":
        result = fix(text)
        if args.output:
            Path(args.output).write_text(result, encoding="utf-8")
        else:
            sys.stdout.write(result if result.endswith("\n") else result + "\n")
        left = [i for i in check(result)]
        if left:
            print(f"{len(left)} left for you to decide, run: tts-script-lint check", file=sys.stderr)
        return 0

    issues, words = check(text), word_count(fix(text))
    seconds = estimate_seconds(text, args.wpm)
    length = None
    if args.min_seconds is not None and seconds < args.min_seconds:
        length = f"too short: about {seconds:.0f}s, wanted at least {args.min_seconds:g}s"
    elif args.max_seconds is not None and seconds > args.max_seconds:
        length = f"too long: about {seconds:.0f}s, wanted at most {args.max_seconds:g}s"

    if args.json:
        print(json.dumps({"words": words, "seconds": round(seconds, 1), "length_problem": length,
                          "issues": [asdict(i) for i in issues]}, indent=2, ensure_ascii=False))
    else:
        for i in issues:
            arrow = "" if i.fix is None else f" -> {i.fix!r}" if i.fix else " -> remove"
            print(f"{i.line}:{i.col}  {i.rule:<15} {i.text!r}{arrow}  ({i.message})")
        if length:
            print(length)
        print(f"{len(issues)} issue{'s' * (len(issues) != 1)}, {words} words, "
              f"about {seconds:.0f} seconds at {args.wpm} words per minute")
    return 1 if issues or length else 0
