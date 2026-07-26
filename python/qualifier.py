"""
qualifier.py - Re-solve the whole game at every qualification threshold.

    Chapter 37 - What If the Rule Were Different?
    Appendix F - What If the Qualifier Were Different?
    PROVEN ENUMERATION

Queen high is the rule. Why that one? Re-solve at nine high, ten, jack,
queen, king, ace, pair-or-better, and with no qualifier at all.

The answer is that queen high is very nearly the only threshold producing a game
a casino can offer and a player will sit at. This traces the curve Webb was
standing on.

The answer is that the house edge is positive at exactly TWO of the thresholds
a designer could plausibly have picked, and queen high is the better of the two.
Chapter 37's table comes out of this file.

Standard library only. Reproduce with:

    python3 qualifier.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""


from itertools import combinations
from fractions import Fraction

from threecard import (DECK, RANKS, eval3, solve_game, ANTE_BONUS_1_4_5)

# Every threshold a designer could plausibly have chosen. A qualifier is just a
# minimum hand strength, so any packed score works; these are the meaningful ones.
THRESHOLDS = [
    ("no qualifier",    0),
    ("8 high",          8 << 8),
    ("9 high",          9 << 8),
    ("10 high",        10 << 8),
    ("jack high",      11 << 8),
    ("queen high",     12 << 8),      # the actual rule
    ("king high",      13 << 8),
    ("ace high",       14 << 8),
    ("pair or better",  1 << 20),
    ("flush or better", 2 << 20),
]


def qualify_frequency(threshold):
    """How often the dealer makes the cut, over all 22,100 hands."""
    n = sum(1 for h in combinations(DECK, 3) if eval3(*h) >= threshold)
    return Fraction(n, 22100)


def solve_at(threshold, ante_bonus=ANTE_BONUS_1_4_5):
    """The whole game re-solved at one threshold."""
    g = solve_game(ante_bonus, threshold)
    return dict(qualifies=qualify_frequency(threshold),
                play_frequency=g["play_frequency"],
                house_edge=g["house_edge"],
                never_fold=-g["ev_always_play"])


def sweep(ante_bonus=ANTE_BONUS_1_4_5):
    return [(name, solve_at(q, ante_bonus)) for name, q in THRESHOLDS]


def offerable(row):
    """
    A threshold a casino could actually spread: the house has to make money,
    and the player has to have a decision worth making. If the solve says play
    every hand, there is no game - just a coin toss with extra steps.
    """
    return row["house_edge"] > 0 and row["play_frequency"] < 1


def main():
    print("Re-solving the entire game at every qualification threshold.")
    print("This is the chapter that could not be written without computing it.\n")

    print("%-16s %10s %10s %11s %11s" %
          ("qualifier", "he makes", "you play", "house edge", "never fold"))
    rows = sweep()
    for name, r in rows:
        print("%-16s %9.3f%% %9.3f%% %+10.4f%% %+10.4f%%" %
              (name, float(r["qualifies"]) * 100,
               float(r["play_frequency"]) * 100,
               float(r["house_edge"]) * 100,
               float(r["never_fold"]) * 100))

    print("\nA negative house edge is a game the casino cannot offer.")
    print("A play frequency of 100% is a game with no decision in it.\n")
    good = [n for n, r in rows if offerable(r)]
    print("Thresholds that are BOTH profitable and still a game: %s"
          % (", ".join(good) if good else "none"))
    best = max((r["house_edge"], n) for n, r in rows if offerable(r))
    print("Best of them for the house: %s, at %.4f%%" % (best[1], float(best[0]) * 100))


if __name__ == "__main__":
    main()
