"""
upcard.py - Re-solve the decision against each exposed dealer card.

    Chapter 28 - When the Dealer Shows a Card
    Appendix B - Strategy by Exposed Upcard
    PROVEN ENUMERATION

The California game turns one dealer card face up before you act, and the
memorised line stops applying immediately. For each of the thirteen possible
upcards, every hand is re-solved over the C(48,2) = 1,128 completions the dealer
can still make.

Thirteen complete strategy tables. This is the largest single computation in the
book and the one that most needs publishing, because nothing else states it.

TWO THINGS TO BE CAREFUL ABOUT, both of which produced wrong tables here first:

1. The exposed card is a CARD, not a rank. Which suit he is showing changes your
   flush chances, so every answer below averages over each specific card of that
   rank not already in the player's hand, rather than picking one and hoping.

2. A class representative stands for its whole class only if the class is a
   real suit-isomorphism class. threecard.class_key was incomplete when this
   file was first written - it merged Q-6-4 with all suits different and Q-6-4
   with two cards sharing, which have different expected values - and the
   boundary hands here came out wrong in the third decimal as a result. Fixed
   in threecard.py; the note stays because it is the failure this file is most
   exposed to.

Standard library only. Reproduce with:

    python3 upcard.py

Runtime is a few minutes.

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

from threecard import (DECK, QUALIFY, RANKS, rank, eval3, category,
                       hand_classes, pretty, EV_FOLD, is_flush_pattern)


def ev_play_vs_upcard(rep, up_rank, qualify=QUALIFY, ante_bonus=None):
    """
    Expected value of PLAYING this hand when the dealer shows a card of
    up_rank, as an exact Fraction, averaged over which suit he is showing.

    ante_bonus defaults to none, because the rooms that expose a card are the
    rooms that do not pay one. Pass threecard.ANTE_BONUS_1_4_5 to model a table
    that does both, which is rare but exists.
    """
    player = eval3(*rep)
    bonus = Fraction(0)
    if ante_bonus:
        bonus = Fraction(ante_bonus.get(category(player), 0))

    num = 0
    den = 0
    for shown in [c for c in DECK if rank(c) == up_rank and c not in rep]:
        rest = [c for c in DECK if c not in rep and c != shown]
        for a, b in combinations(rest, 2):          # C(48,2) = 1,128
            dealer = eval3(shown, a, b)
            den += 1
            if dealer < qualify:
                num += 1
            elif player > dealer:
                num += 2
            elif player < dealer:
                num -= 2
    return bonus + Fraction(num, den)


def solve_against_upcard(upcard_rank, qualify=QUALIFY, ante_bonus=None):
    """
    One complete table: every distinct hand re-solved against this upcard.

    Returns dict with rows [(class_key, weight, ev_play)], the play frequency
    and the exact house edge given optimal play against this card.
    """
    rows = []
    num = Fraction(0)
    den = 0
    played = total = 0
    for cls in hand_classes():
        ev = ev_play_vs_upcard(cls["rep"], upcard_rank, qualify, ante_bonus)
        w = cls["weight"]
        rows.append((cls["key"], w, ev))
        # weight by how many (dealer hand, which card is exposed) pairs actually
        # show this rank, not by the class weight alone
        n = len([c for c in DECK if rank(c) == upcard_rank and c not in cls["rep"]])
        num += w * n * max(ev, EV_FOLD)
        den += w * n
        total += w
        if ev > EV_FOLD:
            played += w
    return dict(rows=rows,
                play_frequency=Fraction(played, total),
                house_edge=-(num / den))


def strategy_table(upcard_rank, **kw):
    """[(hand, play?)] for every distinct hand, strongest first."""
    t = solve_against_upcard(upcard_rank, **kw)
    return [(pretty(k), ev > EV_FOLD)
            for k, w, ev in sorted(t["rows"], key=lambda r: -r[2])]


def boundary(upcard_rank, table=None, **kw):
    """The worst hand still worth playing, and the best hand worth folding."""
    rows = (table or solve_against_upcard(upcard_rank, **kw))["rows"]
    play = sorted([r for r in rows if r[2] > EV_FOLD], key=lambda r: r[2])
    fold = sorted([r for r in rows if r[2] <= EV_FOLD], key=lambda r: -r[2])
    return (play[0] if play else None), (fold[0] if fold else None)


def simple_rule(upcard_rank, hand_key):
    """
    The rule Chapter 28 prints, expressed as code so it can be CHECKED against
    the solve rather than asserted:

        showing 2..J : play every hand.
        showing Q,K,A: play any pair or better; play if your top card beats his;
                       if your top card matches his, play with a nine or better;
                       otherwise fold.
    """
    if upcard_rank <= 11:
        return True
    ranks, pattern = hand_key
    a, b, c = ranks
    paired = (a == b) or (b == c)
    straight = (a != b != c and a != c and a - c == 2) or ranks == (14, 3, 2)
    if paired or straight or is_flush_pattern(pattern):
        return True
    if a > upcard_rank:
        return True
    if a == upcard_rank:
        return b >= 9
    return False


def main():
    print("Re-solving every hand against each exposed dealer card.")
    print("13 upcards x %d classes x C(48,2) completions. A few minutes.\n"
          % len(hand_classes()))
    tables = {up: solve_against_upcard(up) for up in range(2, 15)}

    print("THE EXPOSED-CARD GAME                 proven enumeration")
    print("  %-9s %10s %12s" % ("he shows", "you play", "cost/ante"))
    for up in range(2, 15):
        t = tables[up]
        print("  %-9s %9.2f%% %11.4f%%" %
              (RANKS[up], float(t["play_frequency"]) * 100,
               float(t["house_edge"]) * 100))

    print("\nBOUNDARY HANDS                        proven enumeration")
    for up in (12, 13, 14):
        p, f = boundary(up, tables[up])
        print("  showing %s   worst play %-14s %+.6f" %
              (RANKS[up], pretty(p[0]), float(p[2])))
        print("  %-11s best fold  %-14s %+.6f" % ("", pretty(f[0]), float(f[2])))

    print("\nDOES THE RULE PRINTED IN CHAPTER 28 MATCH THE SOLVE?")
    bad = 0
    for up in range(2, 15):
        for key, w, ev in tables[up]["rows"]:
            if simple_rule(up, key) != (ev > EV_FOLD):
                bad += 1
                if bad <= 6:
                    print("  MISMATCH  showing %s  %-16s ev %+.6f" %
                          (RANKS[up], pretty(key), float(ev)))
    print("  %s  (%d disagreements over %d hand/upcard pairs)" %
          ("RULE IS EXACT" if bad == 0 else "RULE IS WRONG", bad,
           len(hand_classes()) * 13))


if __name__ == "__main__":
    main()
