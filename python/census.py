"""
census.py - What actually happens, across every hand that can be dealt.

    Chapter 30 - Pushes, Ties and Dead Hands
    PROVEN ENUMERATION

Chapter 23 asks what the game costs. This asks what it feels like, which is a
different question with a different answer, and the answer surprises people:

    a third of your hands are folded before anything happens
    one in five is a dealer who does not qualify
    ties are one hand in about fifteen hundred
    and of the hands you play, you WIN more often than you lose - and still
    lose money, because the qualification rule pays you one unit when he is
    weak and takes two when he is strong

The census walks all 1,755 distinct player hands against all 18,424 dealer hands,
weighted back up to the full 407,170,400 confrontations.

Standard library only. Reproduce with:

    python3 census.py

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

from threecard import (DECK, QUALIFY, RANKS, eval3, category, hand_classes,
                       solve_game, pretty, EV_FOLD, ANTE_BONUS_1_4_5)

TOTAL_CONFRONTATIONS = 407170400


def census(ante_bonus=ANTE_BONUS_1_4_5, qualify=QUALIFY):
    """
    Outcome shares under correct strategy, as exact Fractions.

    Returns (dict of outcome -> Fraction, total confrontations counted).
    """
    solved = solve_game(ante_bonus, qualify)
    play = {key for key, w, cat, ev in solved["rows"] if ev > EV_FOLD}

    out = {"folded": 0, "played and won": 0, "played and lost": 0,
           "dealer did not qualify": 0, "tie": 0}
    total = 0
    for cls in hand_classes():
        w = cls["weight"]
        rep = cls["rep"]
        decide = cls["key"] in play
        player = eval3(*rep)
        rest = [c for c in DECK if c not in rep]
        sub = dict.fromkeys(out, 0)
        for a, b, c in combinations(rest, 3):
            dealer = eval3(a, b, c)
            if not decide:
                sub["folded"] += 1
            elif dealer < qualify:
                sub["dealer did not qualify"] += 1
            elif player > dealer:
                sub["played and won"] += 1
            elif player < dealer:
                sub["played and lost"] += 1
            else:
                sub["tie"] += 1
        for k, v in sub.items():
            out[k] += v * w
        total += w * 18424
    return {k: Fraction(v, total) for k, v in out.items()}, total


def dealer_qualifies(qualify=QUALIFY):
    """How often the dealer qualifies, ignoring the player entirely."""
    n = q = 0
    for hand in combinations(DECK, 3):
        n += 1
        if eval3(*hand) >= qualify:
            q += 1
    return Fraction(q, n)


def straight_flushes_by_value(ante_bonus=ANTE_BONUS_1_4_5):
    """
    Chapter 30's closing figure: the mini royal is the LEAST valuable straight
    flush, because holding A-K-Q strips three of the dealer's qualifying cards
    and a dealer who cannot qualify pays one unit instead of two.
    """
    solved = solve_game(ante_bonus)
    return sorted(((ev, pretty(key)) for key, w, cat, ev in solved["rows"]
                   if cat == 5), reverse=True)


def main():
    print("Walking 1,755 x 18,424 confrontations. About a minute.\n")
    shares, total = census()

    print("WHAT ACTUALLY HAPPENS                 proven enumeration")
    for k in ("folded", "played and won", "played and lost",
              "dealer did not qualify", "tie"):
        print("  %-24s %8.4f%%" % (k, float(shares[k]) * 100))
    print("  %-24s %d" % ("confrontations", total))
    print("  %-24s %s" % ("identity holds",
                          total == TOTAL_CONFRONTATIONS))
    print("  %-24s 1 in %.0f" % ("a tie is", 1 / shares["tie"]))

    print("\n  dealer qualifies (any hand)  %8.4f%%" %
          (float(dealer_qualifies()) * 100))

    won = shares["played and won"]
    lost = shares["played and lost"]
    print("\n  of hands you play you win more often than you lose (%.4f%% vs"
          " %.4f%%)" % (float(won) * 100, float(lost) * 100))
    print("  and still lose money - the edge is in the SIZE of the results,")
    print("  not the count of them.")

    print("\nTHE MINI ROYAL IS THE WORST STRAIGHT FLUSH   proven enumeration")
    for ev, label in straight_flushes_by_value():
        print("  %-14s %+.6f" % (label, float(ev)))


if __name__ == "__main__":
    main()
