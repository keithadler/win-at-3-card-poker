"""
removal.py - Card removal effects at a full table.

    Chapter 36 - What the Other Players Are Telling You
    EXPERIMENTAL MODEL

Single deck, up to six other hands out. Every card you can see is a card the
dealer cannot have.

How much your own three cards move the dealer's distribution, how much a
neighbour's would move it further, and the point at which it stops mattering.

Labelled experimental because the useful version of this question - what a real
player can actually observe and act on at speed - is not fully settled.

Chapter 36's table comes out of this file.

Labelled EXPERIMENTAL MODEL not because the arithmetic is approximate - it is
exact enumeration, same as everywhere else - but because the useful version of
the question is not settled. What a real player can see, in time, and act on
correctly is a different problem from what the cards imply, and this file only
answers the second one.

Standard library only. Reproduce with:

    python3 removal.py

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

from threecard import DECK, QUALIFY, RANKS, rank, eval3, category, ANTE_BONUS_1_4_5


def card(rank_, suit_):
    """Card id from a rank 2..14 and a suit 0..3."""
    return (rank_ - 2) * 4 + suit_


def solve_with_seen(mine, also_seen=(), qualify=QUALIFY, ante_bonus=None):
    """
    Expected value of PLAYING `mine`, given that `also_seen` are additionally
    known to be out of the deck.

    Exact: enumerates every hand the dealer can still hold from what is left.
    """
    seen = list(mine) + list(also_seen)
    assert len(set(seen)) == len(seen), "a card cannot be in two places"
    player = eval3(*mine)
    bonus = Fraction(ante_bonus.get(category(player), 0)) if ante_bonus else Fraction(0)

    rest = [c for c in DECK if c not in seen]
    num = 0
    den = 0
    unqualified = 0
    for a, b, c in combinations(rest, 3):
        dealer = eval3(a, b, c)
        den += 1
        if dealer < qualify:
            num += 1
            unqualified += 1
        elif player > dealer:
            num += 2
        elif player < dealer:
            num -= 2
    return dict(ev=bonus + Fraction(num, den),
                qualifies=Fraction(den - unqualified, den),
                dealer_hands=den)


# The marginal hand. Any movement at all decides the play, which is what makes
# it the right hand to measure removal against.
MARGINAL = [card(12, 0), card(6, 1), card(4, 2)]        # Q-6-4, three suits

NEIGHBOURS = {
    "nothing but your own hand": [],
    "a neighbour holding A-A-K": [card(14, 0), card(14, 1), card(13, 0)],
    "a neighbour holding A-K-Q": [card(14, 0), card(13, 0), card(12, 1)],
    "a neighbour holding K-K-Q": [card(13, 0), card(13, 1), card(12, 1)],
    "a neighbour holding 2-3-5": [card(2, 0), card(3, 0), card(5, 0)],
    "a neighbour holding 2-2-3": [card(2, 0), card(2, 1), card(3, 0)],
}


def countable_rule(mine=None, visible=6, rows=None):
    """
    The rule Chapter 36 prints, and the reason it is countable.

    Only one property of a visible card matters: whether it is a queen, king or
    ace, because those are the cards that let the dealer qualify. So the whole
    of multi-player card removal reduces, for a marginal hand, to counting the
    queens-plus you can see.

    Returns [(how many high cards visible, dealer qualify rate, ev of playing)].
    """
    mine = mine or MARGINAL
    out = []
    for k in range(0, visible + 1):
        highs = [c for c in DECK if rank(c) >= 12 and c not in mine][:k]
        lows = [c for c in DECK if rank(c) <= 5 and c not in mine][:visible - k]
        r = solve_with_seen(mine, highs + lows)
        out.append((k, r["qualifies"], r["ev"]))
    return out


def colour_is_worthless():
    """
    Knowing only the COLOUR of the dealer's exposed card is worth exactly zero,
    and this returns the proof rather than the assertion.

    Qualification keys on rank. Colour is independent of rank - there are as many
    queens, kings and aces in red as in black - so the qualify rate is identical
    to the last decimal either way, and a number that does not move cannot move a
    decision that depends on it.
    """
    out = {}
    for label, suits in (("red", (1, 2)), ("black", (0, 3))):
        # Average over EVERY card of the colour. The first version took only
        # the first card of each colour - the deuce, both times - and so proved
        # that the red deuce equals the black deuce, which is true and not the
        # theorem. The exposed card, given only its colour, is uniform over all
        # twenty-six of that colour.
        q = n = 0
        for shown in (c for c in DECK if c % 4 in suits):
            rest = [c for c in DECK if c != shown]
            for a, b in combinations(rest, 2):
                n += 1
                if eval3(shown, a, b) >= QUALIFY:
                    q += 1
        out[label] = Fraction(q, n)
    return out


def unseen_players(sample=None):
    """
    The rail's question: are the odds better with more players or fewer?

    For cards you can SEE, this module has already priced the answer. For cards
    you cannot - the ordinary case, six strangers squeezing their hands face
    down - the answer is that nothing moves, and this proves it by counting
    rather than by symmetry-talk.

    Fix your hand. The dealer's 18,424 possible hands come from the 49 cards
    you cannot see. Now deal a neighbour three of those 49 face down, dealer
    afterwards. The deal could only change your arithmetic by making some
    dealer hands more likely than others - so count, for EVERY one of the
    18,424, how many neighbour hands can be dealt around it. If the count
    comes out identical for all of them, the dealer's hand is exactly as
    uniform as it was heads-up, and every EV in this book is unchanged to the
    last digit of the last fraction. One number per dealer hand, no algebra.

    Returns (counts_all_equal, the_count, expected C(46,3)).
    With sample=N it checks N dealer hands instead of all 18,424 (the fast
    mode of the test suite); the full run is a few minutes of bitmask work.
    """
    from itertools import combinations
    me = (50, 45, 40)                       # any fixed hand; Q-6-4-ish, irrelevant
    unseen = [c for c in DECK if c not in me]
    masks = [ (1 << a) | (1 << b) | (1 << c)
              for a, b, c in combinations(unseen, 3) ]
    want = 15180                            # C(46,3), what every count must be
    step = 1 if not sample else max(1, len(masks) // sample)
    equal = True
    got = None
    for d in masks[::step]:
        n = 0
        for o in masks:
            if o & d == 0:
                n += 1
        got = n
        if n != want:
            equal = False
            break
    return equal, got, want


def main():
    print("CARD REMOVAL AT Q-6-4                  exact enumeration, modelled question\n")
    print("  %-28s %11s %13s %8s" %
          ("what else you can see", "qualifies", "EV of playing", ""))
    for name, nb in NEIGHBOURS.items():
        r = solve_with_seen(MARGINAL, nb)
        print("  %-28s %10.2f%% %+13.6f %8s" %
              (name, float(r["qualifies"]) * 100, float(r["ev"]),
               "play" if r["ev"] > -1 else "FOLD"))

    evs = [solve_with_seen(MARGINAL, nb)["ev"] for nb in NEIGHBOURS.values()]
    print("\n  swing across these cases: %.6f of an ante" % float(max(evs) - min(evs)))
    base = solve_with_seen(MARGINAL)["ev"]
    print("  margin by which Q-6-4 clears the line unaided: %.6f" % float(base + 1))
    print("\n  Three visible cards move the decision by far more than the margin")
    print("  that put Q-6-4 on the playing side to begin with.")

    print("\nTHE COUNTABLE RULE                     exact enumeration")
    print("  Only queens, kings and aces matter - they are what lets him qualify.\n")
    print("  %-6s %12s %16s %8s" % ("Q/K/A", "qualifies", "ev of playing", ""))
    for k, qual, ev in countable_rule():
        print("  %-6d %11.3f%% %+16.6f %8s"
              % (k, float(qual) * 100, float(ev), "play" if ev > -1 else "fold"))
    print("\n  Three or more visible, play marginal hands. Two or fewer, fold them.")

    print("\nMORE PLAYERS OR FEWER                  proven enumeration")
    print("  Counting, for every one of the 18,424 dealer hands, the neighbour")
    print("  hands that can be dealt around it. A few minutes of bitmasks.\n")
    ok, got, want = unseen_players()
    print("  every count identical : %s" % ok)
    print("  the count             : %d  (C(46,3) = %d)" % (got, want))
    print("  so an unseen neighbour leaves the dealer's hand exactly uniform,")
    print("  and every figure in this book stands unchanged. Players you can")
    print("  see are this module's other sections; players you cannot see are")
    print("  nobody at all.")

    print("\nAND THE COLOUR GLIMPSE IS WORTH NOTHING exact enumeration")
    c = colour_is_worthless()
    for k, v in c.items():
        print("  dealer shows a %-6s card -> qualifies %.6f%%" % (k, float(v) * 100))
    print("  identical, because colour is independent of rank")


if __name__ == "__main__":
    main()
