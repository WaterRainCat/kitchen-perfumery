#!/usr/bin/env python3
"""Kitchen Perfumery: an inspired-by Black Opium recipe.

Pure-standard-library program that assembles one short DIY perfume
recipe (grams per ingredient, mixing steps, maceration/curing time,
patch-test notes) from a weighed ingredient table, validates it
against the competition gate (UTF-8 text, 1-1000 characters) and the
brief (all eight public notes present, batch sums to 30.00g at about
15% concentrate, bitter coffee kept ahead of the vanilla), then
writes it to ``entry.txt`` and reads it back verbatim.

This is an original kitchen blend inspired by publicly known notes,
not any proprietary formula and not a copy of a branded product.

Pass ``--check`` to validate and report the character count without
writing anything; ``--quiet`` (or ``MAKEFUN_QUIET=1``) skips the
little blending animation.

Environment variables:
    MAKEFUN_OUTPUT_DIR: directory for ``entry.txt`` (default
        ``/output``; created if missing).
    MAKEFUN_QUIET: ``1``/``true``/``yes`` skips the animation.
"""

import argparse
import os
import sys
import time
from pathlib import Path

MAX_CHARS = 1000  # competition gate: entry.txt must be 1-1000 characters
BATCH_GRAMS = 30.00

# (ingredient, grams, role) -- order is the order of addition:
# the dark coffee/vanilla base first, florals and pear next, and the
# pepper/patchouli/cedar anchor last so the top stays bright.
INGREDIENTS = (
    ("coffee absolute", 1.40, "dark, bitter lead"),
    ("vanilla oleoresin", 1.25, "warm gourmand body"),
    ("jasmine absolute (10%)", 0.60, "white-floral glow"),
    ("orange blossom absolute (10%)", 0.40, "white-floral glow"),
    ("pear accord", 0.30, "juicy top lift"),
    ("pink pepper oil", 0.08, "sparkling top lift"),
    ("patchouli oil", 0.25, "earthy base anchor"),
    ("cedarwood oil", 0.22, "dry woody base anchor"),
    ("perfumer's alcohol", 25.50, "carrier"),
)

# Every publicly known note the brief names must survive future edits.
REQUIRED_NOTES = (
    "coffee", "vanilla", "jasmine", "orange blossom",
    "pear", "pink pepper", "patchouli", "cedar",
)

STEPS = (
    ("Warming the perfumer's alcohol...", 0.3),
    ("Dissolving vanilla and coffee -- the dark base leads...", 0.4),
    ("Folding in jasmine, orange blossom and pear...", 0.35),
    ("Anchoring with pink pepper, patchouli and cedar...", 0.35),
    ("Sealing the bottle: macerate 3 weeks, cure 1 more...", 0.45),
)


def build_entry() -> str:
    """Assemble the recipe text from the ingredient table."""
    weighed = "; ".join(
        f"{name} {grams:.2f}g" for name, grams, _role in INGREDIENTS
    )
    return (
        "Midnight Pantry — 30.00g (~15% concentrate), inspired by "
        "Black Opium's notes, not its formula.\n"
        f"Weigh: {weighed}.\n"
        "Method: warm alcohol in lukewarm water; stir in vanilla and "
        "coffee until dissolved — this dark, bitter base must lead. "
        "Add jasmine, orange blossom, pear, then pink pepper, "
        "patchouli, cedar last. Seal, label/date, shake 1 minute, rest 48h dark, "
        "shaking daily.\n"
        "Macerate 3 weeks cool/dark; chill 24h, coffee-filter into a "
        "spray bottle, cure 1 more week. Coffee stays roasted and "
        "bitter against vanilla: deep gourmand, never café syrup. "
        "Pear/pepper lift the top, white florals glow midway, "
        "patchouli/cedar hold the base.\n"
        "Safety: patch-test inner elbow, wait 24h; stop if red/itchy. "
        "Avoid eyes/broken skin, keep from flame/children, check "
        "supplier usage limits before wearing."
    )


ENTRY = build_entry()


def _quiet_requested(cli_quiet: bool) -> bool:
    """--quiet wins; otherwise honour MAKEFUN_QUIET=1/true/yes."""
    if cli_quiet:
        return True
    return os.environ.get("MAKEFUN_QUIET", "").strip().lower() in {
        "1", "true", "yes",
    }


def validate_entry() -> int:
    """Check ENTRY against the gate and brief; return its length.

    Fails fast (before any file is written) if the text is empty,
    over the limit, missing a named note, missing the method /
    maceration / patch-test sections, or if the ingredient table no
    longer sums to a 30.00g batch at roughly 15% concentrate with
    coffee kept strong against the vanilla.
    """
    problems = []
    if not 1 <= len(ENTRY) <= MAX_CHARS:
        problems.append(f"{len(ENTRY)} characters, gate is 1-{MAX_CHARS}")
    if ENTRY != ENTRY.strip() or not ENTRY.strip():
        problems.append("blank or padded with leading/trailing whitespace")
    if "\t" in ENTRY or "  " in ENTRY or any(ord(ch) < 32 and ch != "\n"
                                              for ch in ENTRY):
        problems.append("tab, double space, or control character")
    lowered = ENTRY.lower()
    for note in REQUIRED_NOTES:
        if note not in lowered:
            problems.append(f"missing named note: {note!r}")
    names = [name for name, _grams, _role in INGREDIENTS]
    if len(set(names)) != len(names) or any(g <= 0 for _n, g, _r in INGREDIENTS):
        problems.append("ingredient table has a duplicate name or non-positive grams")
    for fragment in ("30.00g", "15%", "Method:", "label/date", "Macerate 3 weeks",
                     "cure 1 more week", "patch-test", "bitter"):
        if fragment not in ENTRY:
            problems.append(f"missing required element: {fragment!r}")
    total = sum(grams for _name, grams, _role in INGREDIENTS)
    if abs(total - BATCH_GRAMS) > 0.005:
        problems.append(f"ingredients sum to {total:.2f}g, not {BATCH_GRAMS:.2f}g")
    concentrate = total - INGREDIENTS[-1][1]  # everything but the alcohol
    if not 14.0 <= concentrate / total * 100 <= 16.0:
        problems.append(f"concentrate is {concentrate / total * 100:.1f}%, not ~15%")
    coffee = INGREDIENTS[0][1]
    vanilla = INGREDIENTS[1][1]
    if coffee <= vanilla:
        problems.append("coffee must outweigh vanilla or the blend turns to café syrup")
    if problems:
        print(f"error: invalid entry: {'; '.join(problems)}", file=sys.stderr)
        raise SystemExit(1)
    return len(ENTRY)


def write_entry() -> Path:
    """Write ENTRY verbatim to entry.txt; exit cleanly on I/O errors."""
    validate_entry()
    # An empty/whitespace MAKEFUN_OUTPUT_DIR means "unset", not a
    # directory literally named with spaces.
    output_dir = Path(
        (os.environ.get("MAKEFUN_OUTPUT_DIR") or "").strip() or "/output"
    )
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / "entry.txt"
        target.write_text(ENTRY, encoding="utf-8")
        if target.read_text(encoding="utf-8") != ENTRY:
            print(f"error: {target} does not match the recipe verbatim",
                  file=sys.stderr)
            raise SystemExit(1)
    except OSError as exc:
        print(f"error: cannot write entry.txt under {output_dir}: {exc}",
              file=sys.stderr)
        raise SystemExit(1) from exc
    return target


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Print the kitchen-perfumery recipe and write it to entry.txt.",
        epilog="Set MAKEFUN_OUTPUT_DIR to choose where entry.txt goes "
               "(default /output); MAKEFUN_QUIET=1 also skips the animation.",
    )
    parser.add_argument("--quiet", action="store_true",
                        help="skip the animation, print only the recipe")
    parser.add_argument("--check", action="store_true",
                        help="validate the recipe and report its length; write nothing")
    args = parser.parse_args(argv)

    if args.check:
        print(f"ok: {validate_entry()}/{MAX_CHARS} characters")
        return

    if not _quiet_requested(args.quiet):
        for step, pause in STEPS:
            print(f"[...] {step}", flush=True)
            time.sleep(pause)
        print("[...] Bottled. Now patience: dark shelf, daily shake.", flush=True)
        print()
    print(ENTRY)
    write_entry()


if __name__ == "__main__":
    main()
