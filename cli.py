#!/usr/bin/env python3
"""
HumanType CLI — Command Line Keystroke Simulator
Run from terminal to type any file directly into an active window.
"""

import argparse
import sys
import time
from engine.parser import parse_document
from engine.keyboard import get_keyboard_backend
from engine.typer import HumanTyper


def main():
    parser = argparse.ArgumentParser(description="HumanType — Type documents at human speed into active window.")
    parser.add_argument("file", help="Path to document (.txt, .docx, .pdf, .md)")
    parser.add_argument("--wpm", type=float, default=55.0, help="Target typing speed in Words Per Minute (default: 55)")
    parser.add_argument("--variance", type=float, default=0.35, help="Motor rhythm variance (default: 0.35)")
    parser.add_argument("--typo-rate", type=float, default=0.02, help="Self-correcting typo probability (default: 0.02)")
    parser.add_argument("--no-pauses", action="store_true", help="Disable cognitive thinking pauses")
    parser.add_argument("--countdown", type=int, default=5, help="Countdown seconds to switch window (default: 5)")

    args = parser.parse_args()

    try:
        text = parse_document(args.file)
    except Exception as e:
        print(f"Error reading file '{args.file}': {e}", file=sys.stderr)
        sys.exit(1)

    words = len(text.split())
    chars = len(text)
    est_minutes = (words / args.wpm) * (1.25 if not args.no_pauses else 1.0)

    print("=" * 60)
    print("  HumanType — CLI Keystroke Simulator")
    print("=" * 60)
    print(f"  Document:         {args.file}")
    print(f"  Length:           {words:,} words ({chars:,} characters)")
    print(f"  Target Speed:     {args.wpm} WPM")
    print(f"  Typo Rate:        {args.typo_rate * 100:.1f}%")
    print(f"  Cognitive Pauses: {'Disabled' if args.no_pauses else 'Enabled'}")
    print(f"  Est. Duration:    ~{est_minutes:.1f} minutes")
    print("=" * 60)
    print("  FAIL-SAFE: Move mouse to top-left corner (0,0) to abort.")
    print("=" * 60)

    for c in range(args.countdown, 0, -1):
        print(f"\r  >>> Switch focus to your Google Doc / Word window! Starting in {c}... ", end="", flush=True)
        time.sleep(1.0)
    print("\n  >>> Typing started!\n")

    keyboard = get_keyboard_backend()

    def progress_callback(stats):
        sys.stdout.write(
            f"\r  Progress: {stats['percent']}% | Words: {stats['words_typed']}/{stats['total_words']} | "
            f"WPM: {stats['current_wpm']} | Left: {stats['remaining_seconds']}s | Typos: {stats['typos_made']}  "
        )
        sys.stdout.flush()

    typer = HumanTyper(
        keyboard=keyboard,
        target_wpm=args.wpm,
        variance=args.variance,
        typo_rate=args.typo_rate,
        thinking_pauses=not args.no_pauses,
        on_progress=progress_callback
    )

    try:
        typer.type_text(text)
        print("\n\n  ✓ Typing finished successfully!\n")
    except KeyboardInterrupt:
        print("\n\n  Aborted by user.")


if __name__ == "__main__":
    main()
