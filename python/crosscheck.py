#!/usr/bin/env python3
"""
crosscheck.py - the same figures crosscheck.mjs prints, from the Python solver.

Run both and compare. They must agree to ten decimal places; if they do not,
one of them is wrong and the book should not be quoting either until you know
which.

Run both from the research/ directory, not from the repository root:

    cd research
    node crosscheck.mjs
    python3 python/crosscheck.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""

from itertools import combinations

import threecard as t


def main():
    cls = t.hand_classes()
    g = t.solve_game()
    q = sum(1 for h in combinations(t.DECK, 3) if t.eval3(*h) >= t.QUALIFY)
    out = [
        ("classes", len(cls)),
        ("weightsSum", sum(c["weight"] for c in cls)),
        ("houseEdge", float(g["house_edge"])),
        ("playFrequency", float(g["play_frequency"])),
        ("neverFolding", float(-g["ev_always_play"])),
        ("dealerQualifies", q / 22100),
    ]
    for k, v in out:
        print(k.ljust(18), v if isinstance(v, int) else "%.10f" % v)


if __name__ == "__main__":
    main()
