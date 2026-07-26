"""
paytables.py - Price any sign on the layout.

    Chapters 24, 25, 27 - Reading the Sign / The Ante Bonus / The 6 Card Bonus
    Appendix C - Every Pay Table, Priced
    PROVEN ENUMERATION

Prices a Pair Plus, ante bonus or 6 Card Bonus schedule from the exact
distribution. Handles a mini royal tier separately from a plain straight flush,
which several signs pay differently and most published figures ignore.

    price_pair_plus({1:1, 2:4, 3:6, 4:30, 5:40})  -> exact Fraction house edge
    CATALOGUE                                     -> every sign known to be spread

Every figure printed in Chapters 24, 25 and 27 comes out of this file, and
test_book.py asserts each of them against the text.

Standard library only. Reproduce with:

    python3 paytables.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""


from fractions import Fraction

from threecard import DECK, RANKS, combinations, eval3, category, distribution

# Category codes, from threecard.eval3:
#   0 high card  1 pair  2 flush  3 straight  4 three of a kind  5 straight flush
LABELS = ["high card", "pair", "flush", "straight",
          "three of a kind", "straight flush"]

TOTAL = 22100
MINI_ROYAL = 4          # A-K-Q of one suit: 4 of the 48 straight flushes


def counts():
    """The distribution, as a list indexed by category. Proven enumeration."""
    return distribution()


def price_pair_plus(table, royal=None, dist=None):
    """
    Exact house edge of a Pair Plus sign, as a Fraction.

    table maps category code -> odds-to-one, e.g. the common American sign
        {1: 1, 2: 4, 3: 6, 4: 30, 5: 40}
    is pair 1, flush 4, straight 6, trips 30, straight flush 40.

    royal, if given, pays the four mini royals (A-K-Q suited) at their own rate
    instead of the straight-flush rate. Several signs do this and most published
    house-edge figures quietly ignore it.
    """
    d = dist or counts()
    paid = Fraction(0)
    hit = 0
    for cat, odds in table.items():
        n = d[cat]
        if cat == 5 and royal is not None:
            n -= MINI_ROYAL
            paid += Fraction(MINI_ROYAL) * royal
            hit += MINI_ROYAL
        paid += Fraction(n) * odds
        hit += n
    return (paid - (TOTAL - hit)) / Fraction(TOTAL)


def price_ante_bonus(table, dist=None):
    """
    Exact value TO THE PLAYER of an ante bonus schedule, as a Fraction of the
    ante. Positive: the bonus is a rebate, not a charge.

    table maps category code -> units paid, e.g. the common American schedule
        {3: 1, 4: 4, 5: 5}
    is straight 1, trips 4, straight flush 5.

    Paid whether the hand wins or loses, so it is a straight sum over the
    distribution with no reference to the dealer at all.
    """
    d = dist or counts()
    return sum(Fraction(d[c]) * pay for c, pay in table.items()) / Fraction(TOTAL)


def ante_bonus_shares(table, dist=None):
    """
    Where the value of an ante bonus actually comes from.

    Chapter 25 turns on this: the straight is nearly two thirds of the 1-4-5
    schedule despite paying least, because you make one fifteen times as often
    as a straight flush.
    """
    d = dist or counts()
    total = price_ante_bonus(table, d)
    return {LABELS[c]: (Fraction(d[c]) * pay / Fraction(TOTAL),
                        Fraction(d[c]) * pay / Fraction(TOTAL) / total)
            for c, pay in table.items()}


def price_six_card(table):
    """
    Exact house edge of a 6 Card Bonus schedule. Delegates to sixcard.py,
    which enumerates C(52,6) rather than C(52,3) - a different problem.
    """
    import sixcard
    return sixcard.price(table)


# Every sign the book prices, so a reader can check the four-row table in
# Chapter 24 without typing anything in.
CATALOGUE = {
    "pair plus": {
        "1-4-6-30-40": {1: 1, 2: 4, 3: 6, 4: 30, 5: 40},
        "1-4-5-30-40": {1: 1, 2: 4, 3: 5, 4: 30, 5: 40},
        "1-3-6-30-40": {1: 1, 2: 3, 3: 6, 4: 30, 5: 40},
        "1-3-6-25-40": {1: 1, 2: 3, 3: 6, 4: 25, 5: 40},
        "1-4-6-25-35": {1: 1, 2: 4, 3: 6, 4: 25, 5: 35},
        "1-3-6-30-50": {1: 1, 2: 3, 3: 6, 4: 30, 5: 50},
    },
    "ante bonus": {
        "1-4-5": {3: 1, 4: 4, 5: 5},
        "1-4-6": {3: 1, 4: 4, 5: 6},
        "1-3-4": {3: 1, 4: 3, 5: 4},
        "1-4-7": {3: 1, 4: 4, 5: 7},
        "none":  {},
    },
}


def main():
    d = counts()
    print("THE DISTRIBUTION                      proven enumeration")
    for c in range(5, -1, -1):
        print("  %-16s %6d  %8.4f%%" % (LABELS[c], d[c], d[c] / TOTAL * 100))
    pair_plus_hits = sum(d[1:])
    print("  %-16s %6d  %8.4f%%" % ("pair or better", pair_plus_hits,
                                    pair_plus_hits / TOTAL * 100))

    print("\nPAIR PLUS                             proven enumeration")
    for name, t in CATALOGUE["pair plus"].items():
        print("  %-14s house edge %8.4f%%" % (name, -float(price_pair_plus(t, dist=d)) * 100))

    print("\nANTE BONUS  (value to the player)     proven enumeration")
    for name, t in CATALOGUE["ante bonus"].items():
        v = price_ante_bonus(t, d)
        print("  %-8s worth %7.4f%% of every ante" % (name, float(v) * 100))
    print("\n  where the 1-4-5 schedule's value comes from:")
    for label, (value, share) in ante_bonus_shares(CATALOGUE["ante bonus"]["1-4-5"], d).items():
        print("    %-16s %7.4f%%   %5.1f%% of the bonus" %
              (label, float(value) * 100, float(share) * 100))


if __name__ == "__main__":
    main()
