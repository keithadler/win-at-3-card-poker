#!/usr/bin/env python3
"""
coverage_report.py - Which figures in the book are actually under test?

`test_book.py` asserts a long list of numbers. This answers the different and
more useful question: of every distinct figure PRINTED IN THE BOOK, how many does
the test suite actually check?

It works the crude, honest way round. It scrapes every percentage and every
"1 in N" out of the manuscript, scrapes every number asserted in test_book.py,
and reports what is in the first set and not the second.

    python3 coverage_report.py            the summary
    python3 coverage_report.py --list     every uncovered figure, with context

WHY THIS EXISTS. "92 checks passing" sounds like coverage and is not. A test
suite can assert ninety-two things and still miss the one figure on the back
cover. The number that matters is the proportion of the book's own claims that a
reader could verify by running this repository, and until this script existed
nobody knew what it was - including me.

Two honest caveats:

  * A figure appearing in the book is not always a claim this code should prove.
    Blackjack's house edge is quoted in Chapter 45 from published sources, and
    the book says plainly that it does not vouch for it. Those live in EXTERNAL
    below and are excluded from the denominator rather than counted as failures.
  * Matching is NUMERIC, not textual - the first version compared strings and
    reported 20.7% because the book prints 3.373% where the test asserts
    "3.3730". Anything comparing printed figures to asserted ones has to
    normalise numerically or it measures formatting.
  * A figure the test computes but never names as a literal will still not
    match, so this under-reports slightly. That is the right direction for a
    tool whose job is to find gaps.

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
BOOK = HERE.parent.parent / "book" / "win_at_3_card_poker.md"
TESTS = HERE / "test_book.py"

# Figures that appear in the book and are NOT this repository's to prove.
# Each is quoted from a published source and labelled as such in the text.
EXTERNAL = {
    "0.5",      # blackjack, basic strategy - Chapter 45, explicitly not vouched for
    "1.41",     # craps pass line
    "1.06",     # baccarat banker
    "5.26",     # double-zero roulette
    "2",        # casual blackjack, rounded
}

# Numbers that are structural rather than results: page counts, chapter numbers,
# years, and the deck itself.
STRUCTURAL = re.compile(r"^(1|2|3|4|5|6|7|8|9|10|12|13|20|21|22|26|40|48|49|50|52|1994|2026)$")


def figures_in(text):
    """Every percentage and every '1 in N' the book states."""
    out = {}
    for m in re.finditer(r"(\d+\.\d+)\s*%", text):
        out.setdefault(m.group(1), []).append(context(text, m.start()))
    for m in re.finditer(r"1 in ([\d,]+)", text):
        n = m.group(1).replace(",", "")
        out.setdefault(n, []).append(context(text, m.start()))
    return out


def context(text, i, width=64):
    s = text[max(0, i - width):i + width]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def numbers_in_tests(text):
    """
    Every number the test suite mentions, as FLOATS.

    Textual matching was the first attempt and it under-reported badly: the book
    prints 3.373% and the test asserts pct("3.3730"), which are the same figure
    and do not match as strings. Anything that compares printed numbers to
    asserted numbers has to normalise numerically or it measures formatting.
    """
    got = set()
    for m in re.finditer(r'"(\d+\.?\d*)"', text):          # pct("3.3730")
        got.add(float(m.group(1)))
    for m in re.finditer(r"Fraction\((-?\d+),\s*(\d+)\)", text):
        a, b = int(m.group(1)), int(m.group(2))
        got.add(abs(a))
        got.add(b)
        if b:
            got.add(abs(a) / b)              # a fraction is often a percentage
            got.add(100.0 * abs(a) / b)
    for m in re.finditer(r"Fraction\(\"([\d.]+)\"\)", text):
        got.add(float(m.group(1)))
    for m in re.finditer(r"\b(\d[\d_]*\.?\d*)\b", text):  # bare numbers
        try:
            got.add(float(m.group(1).replace("_", "")))
        except ValueError:
            pass
    return got


def main():
    # The manuscript is the book, so it is not in this repository - which means
    # this one script cannot run from a clone. Say so plainly rather than dying
    # in a traceback: the figure it reports is quoted in the README, and a reader
    # checking that number deserves to know why they cannot reproduce it here.
    if not BOOK.exists():
        print("The manuscript is not part of this repository, so this script -")
        print("alone among these files - cannot run from a clone. It scrapes")
        print("every figure printed in the book and checks it against the")
        print("assertions in test_book.py; without the book there is nothing to")
        print("scrape. The result it produces is quoted in README.md.")
        print()
        print("Everything else here runs standalone. Start with:")
        print("    python3 test_book.py fast")
        return
    book = BOOK.read_text()
    body = book[book.index("# Start Here"):]
    tests = TESTS.read_text()

    printed = figures_in(body)
    asserted = numbers_in_tests(tests)

    covered, rounded, uncovered, external = [], [], [], []
    for fig, ctxs in sorted(printed.items(), key=lambda kv: -len(kv[1])):
        if fig in EXTERNAL:
            external.append((fig, ctxs))
            continue
        # numeric match with a tolerance that survives rounding for print:
        # the book may print 3.373 where the test asserts 3.3730 or 0.033730
        v = float(fig)
        hit = any(abs(v - a) < 5e-4 or abs(v - a * 100.0) < 5e-4
                  or abs(v * 100.0 - a) < 5e-4
                  for a in asserted)
        if hit:
            covered.append((fig, ctxs))
            continue
        # A ROUNDING of something asserted is still pinned. The book prints 3.4%
        # where the test asserts 3.3730%; nobody can change the solver without
        # breaking that test, and 3.4 is the same number shown to fewer places.
        # Counting it as a gap measures formatting, not coverage - but it is
        # reported separately so the headline stays honest.
        dec = len(fig.split(".")[1]) if "." in fig else 0
        near = 0.5 * 10 ** (-dec)
        if any(abs(v - a) < near or abs(v - a * 100.0) < near for a in asserted):
            rounded.append((fig, ctxs))
        else:
            uncovered.append((fig, ctxs))

    total = len(covered) + len(rounded) + len(uncovered)
    pinned = len(covered) + len(rounded)
    pct = 100.0 * pinned / total if total else 0.0

    print("BOOK FIGURE COVERAGE")
    print("  distinct figures printed in the book : %d" % (total + len(external)))
    print("  quoted from external sources         : %d  (excluded - see EXTERNAL)"
          % len(external))
    print("  in scope for this repository         : %d" % total)
    print()
    print("  asserted exactly                     : %d" % len(covered))
    print("  a rounding of an asserted figure     : %d" % len(rounded))
    print("  ---------------------------------------")
    print("  PINNED (cannot change without a test failing) : %d" % pinned)
    print("  not pinned                           : %d" % len(uncovered))
    print("  coverage                             : %.1f%%" % pct)

    if "--list" in sys.argv and uncovered:
        print("\nUNCOVERED FIGURES, most-mentioned first")
        for fig, ctxs in uncovered:
            print("\n  %s   (appears %d time%s)"
                  % (fig, len(ctxs), "" if len(ctxs) == 1 else "s"))
            for c in ctxs[:2]:
                print("      ...%s..." % c[:96])

    if uncovered and "--list" not in sys.argv:
        print("\n  Run with --list to see them.")


if __name__ == "__main__":
    main()
