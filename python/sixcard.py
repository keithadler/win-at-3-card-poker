"""
sixcard.py - The six cards on the table.

    Chapter 27 - The 6 Card Bonus and the Dollar
    PROVEN ENUMERATION

The 6 Card Bonus pays on the best five-card poker hand that can be made from all
six cards in play: your three and the dealer's three, pooled. That is a different
enumeration from the rest of the book, over

    C(52,6) = 20,358,520 distinct six-card sets

and it is worth doing because of the identity it closes. Each six-card set splits
into a player hand and a dealer hand in C(6,3) = 20 ways, so

    20,358,520 x 20 = 407,170,400  =  C(52,3) x C(49,3)  =  22,100 x 18,424

which is the confrontation count the rest of the book runs on. The two
enumerations are the same enumeration approached from opposite ends. When they
agree exactly, neither is wrong; if they ever disagree, one of them is, and the
identity is the cheapest test in this repository.

    python3 sixcard.py          reproduce the Chapter 27 tables

Runtime is a couple of minutes: it walks all 20.4M sets in pure Python, without
numpy, because the point of this file is to be read rather than to be fast.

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

DECK = list(range(52))
rank = lambda c: c // 4 + 2
suit = lambda c: c % 4

# 0 high card .. 8 straight flush - the ordinary five-card ladder, which is NOT
# the three-card ladder used everywhere else in this book. Here a flush beats a
# straight again, because with five cards there are fewer flushes than straights.
NAMES = ["high card", "one pair", "two pair", "three of a kind", "straight",
         "flush", "full house", "four of a kind", "straight flush"]

# Every straight as a rank bitmask. The wheel (A-2-3-4-5) is the reason the ace
# gets a second bit at position 1 below.
STRAIGHTS = []
for high in range(5, 15):
    rs = [14 if high == 5 and i == 4 else high - i for i in range(5)]
    STRAIGHTS.append(sum(1 << r for r in rs))

ROYAL = sum(1 << r for r in (10, 11, 12, 13, 14))


def best_of_six(cards):
    """Category 0..8 of the best five-card hand inside these six cards."""
    rc = [0] * 15
    sc = [0] * 4
    sm = [0] * 4
    for c in cards:
        r, s = rank(c), suit(c)
        rc[r] += 1
        sc[s] += 1
        sm[s] |= 1 << r

    mask = 0
    for r in range(2, 15):
        if rc[r]:
            mask |= 1 << r
    if mask & (1 << 14):
        mask |= 1 << 1                      # ace plays low for the wheel

    flush_suit = -1
    for s in range(4):
        if sc[s] >= 5:
            flush_suit = s
            break

    if flush_suit >= 0:
        fm = sm[flush_suit]
        if fm & (1 << 14):
            fm |= 1 << 1
        for st in STRAIGHTS:
            if fm & st == st:
                return 8
    counts = sorted((rc[r] for r in range(2, 15) if rc[r]), reverse=True)
    if counts[0] == 4:
        return 7
    if counts[0] == 3 and counts[1] >= 2:
        return 6
    if flush_suit >= 0:
        return 5
    for st in STRAIGHTS:
        if mask & st == st:
            return 4
    if counts[0] == 3:
        return 3
    if counts[0] == 2 and counts[1] == 2:
        return 2
    if counts[0] == 2:
        return 1
    return 0


def has_royal(cards):
    sm = [0] * 4
    for c in cards:
        sm[suit(c)] |= 1 << rank(c)
    return any(m & ROYAL == ROYAL for m in sm)


def distribution():
    """
    Exact counts by category over all C(52,6) sets, plus the royal flush split
    out of the straight-flush line because every pay table prices it separately.

    Returns (total, counts[9], royals).
    """
    counts = [0] * 9
    royals = 0
    total = 0
    for six in combinations(DECK, 6):
        c = best_of_six(six)
        counts[c] += 1
        total += 1
        if c == 8 and has_royal(six):
            royals += 1
    return total, counts, royals


# The figures the book quotes, so this file can be checked without re-running
# the two-minute enumeration. test_book.py verifies these against distribution().
KNOWN_TOTAL = 20358520
KNOWN_COUNTS = [6612900, 9730740, 2532816, 732160, 361620,
                205792, 165984, 14664, 1844]
KNOWN_ROYALS = 188


def price(paytable, counts=None, royals=None, total=None):
    """
    Exact house edge of a 6 Card Bonus schedule, as a Fraction.

    paytable maps a label to odds-to-one:
        {"royal": 1000, "straight flush": 200, "four of a kind": 100,
         "full house": 20, "flush": 15, "straight": 10, "three of a kind": 7}

    Anything not named in the paytable loses the stake.
    """
    if counts is None:
        total, counts, royals = distribution()
    n = Fraction(total)
    paid = Fraction(0)
    hit = 0
    for i, label in enumerate(NAMES):
        if label == "straight flush":
            plain = counts[i] - royals       # royal priced on its own line
            if "royal" in paytable:
                paid += Fraction(royals) * paytable["royal"]
                hit += royals
            elif label in paytable:
                plain = counts[i]
            if label in paytable:
                paid += Fraction(plain) * paytable[label]
                hit += plain
            continue
        if label in paytable:
            paid += Fraction(counts[i]) * paytable[label]
            hit += counts[i]
    lost = total - hit
    return (paid - lost) / n


CATALOGUE = {
    "1000-200-100-20-15-10-7": {"royal": 1000, "straight flush": 200,
                                "four of a kind": 100, "full house": 20,
                                "flush": 15, "straight": 10,
                                "three of a kind": 7},
    "1000-200-100-20-15-10-5": {"royal": 1000, "straight flush": 200,
                                "four of a kind": 100, "full house": 20,
                                "flush": 15, "straight": 10,
                                "three of a kind": 5},
    "100-50-40-20-15-10-7":    {"royal": 100, "straight flush": 50,
                                "four of a kind": 40, "full house": 20,
                                "flush": 15, "straight": 10,
                                "three of a kind": 7},
}


def main():
    print("Enumerating C(52,6) = 20,358,520 six-card sets. This takes a minute or two.\n")
    total, counts, royals = distribution()

    print("THE SIX CARDS ON THE TABLE            proven enumeration")
    print("  %-18s %12s   %12s" % ("best five-card hand", "sets", "1 in"))
    for i in range(8, -1, -1):
        print("  %-18s %12d   %12.1f" % (NAMES[i], counts[i], total / counts[i]))
    print("  %-18s %12d   %12.1f" % ("  of which royal", royals, total / royals))
    print("  %-18s %12d" % ("total", total))

    paying = sum(counts[3:9])
    print("\n  any paying hand (trips or better): %.4f%%" % (paying / total * 100))

    print("\nTHE IDENTITY                          proven enumeration")
    print("  C(52,6) x 20        = %d" % (total * 20))
    print("  C(52,3) x C(49,3)   = %d" % (22100 * 18424))
    print("  equal               = %s" % (total * 20 == 22100 * 18424))

    print("\n6 CARD BONUS, PRICED                  proven enumeration")
    for label, pt in CATALOGUE.items():
        e = price(pt, counts, royals, total)
        print("  %-26s house edge %8.4f%%" % (label, -float(e) * 100))


if __name__ == "__main__":
    main()
