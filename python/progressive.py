"""
progressive.py - The meter at which the dollar bet turns.

    Chapter 27 - The 6 Card Bonus and the Dollar
    Appendix E - The Progressive: Break-even by Meter
    PROVEN ENUMERATION

The only wager in the game with a moving price: part of it pays a percentage
of a meter, so its value rises as the meter does and there is a figure above which
it favours the player.

Solves that figure for any progressive schedule, and gives the value of each award
as a function of the meter.

The example ladder in Chapter 27 is priced here and asserted in test_book.py.
Every room's ladder is different; EXAMPLE below is one, not the one.

Standard library only. Reproduce with:

    python3 progressive.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""


from fractions import Fraction

from threecard import DECK, RANKS, combinations, eval3, category

TOTAL = 22100

# Exact frequencies, out of 22,100. These are the whole input to a progressive:
# the odds never move, only the meter does.
FREQ = {
    "mini royal suited":  Fraction(1, TOTAL),      # the one designated suit
    "mini royal other":   Fraction(3, TOTAL),      # the other three
    "straight flush":     Fraction(44, TOTAL),     # 48 less the 4 mini royals
    "three of a kind":    Fraction(52, TOTAL),
    "straight":           Fraction(720, TOTAL),
    "flush":              Fraction(1096, TOTAL),
    "pair":               Fraction(3744, TOTAL),
}


def verify_frequencies():
    """Recount FREQ from the deck rather than trusting the table above."""
    seen = {k: 0 for k in FREQ}
    for hand in combinations(DECK, 3):
        s = eval3(*hand)
        c = category(s)
        if c == 5:
            ranks = sorted((h // 4 + 2 for h in hand), reverse=True)
            if ranks == [14, 13, 12]:
                # suit 0 stands in for whichever suit the room designates
                seen["mini royal suited" if hand[0] % 4 == 0
                     else "mini royal other"] += 1
            else:
                seen["straight flush"] += 1
        elif c == 4:
            seen["three of a kind"] += 1
        elif c == 3:
            seen["straight"] += 1
        elif c == 2:
            seen["flush"] += 1
        elif c == 1:
            seen["pair"] += 1
    return {k: Fraction(v, TOTAL) for k, v in seen.items()}


# One real-shaped ladder on a $1 wager. Values are either a fixed dollar amount
# or a Fraction of the meter.
EXAMPLE = {
    "mini royal suited": Fraction(1),        # takes the whole meter
    "mini royal other":  Fraction(1, 10),    # a tenth of it
    "straight flush":    100,
    "three of a kind":   60,
    "straight":          6,
}


def fixed_return(table=None):
    """The part of the ladder that does not depend on the meter, per $1."""
    table = table or EXAMPLE
    return sum(FREQ[k] * v for k, v in table.items()
               if not isinstance(v, Fraction))


def meter_coefficient(table=None):
    """How much of the meter you collect per $1 wagered, per unit of meter."""
    table = table or EXAMPLE
    return sum(FREQ[k] * v for k, v in table.items()
               if isinstance(v, Fraction))


def value_at_meter(table, meter):
    """Exact return per $1 wagered at this meter. 1 is break-even."""
    return meter_coefficient(table) * meter + fixed_return(table)


def break_even_meter(table):
    """
    The meter above which the wager favours the player.

    Solve  coef * M + fixed = 1  for M.
    """
    coef = meter_coefficient(table)
    if coef == 0:
        return None                     # no meter component: never turns
    return (1 - fixed_return(table)) / coef


def main():
    print("FREQUENCIES                           proven enumeration")
    checked = verify_frequencies()
    for k in FREQ:
        ok = "ok" if checked[k] == FREQ[k] else "MISMATCH"
        print("  %-20s %s = 1 in %8.0f   %s" %
              (k, str(FREQ[k]), 1 / FREQ[k], ok))

    print("\nTHE EXAMPLE LADDER  ($1 wager)        proven enumeration")
    for k, v in EXAMPLE.items():
        print("  %-20s %s" % (k, ("%s of the meter" % v) if isinstance(v, Fraction)
                              else "$%d" % v))

    fixed = fixed_return()
    coef = meter_coefficient()
    be = break_even_meter(EXAMPLE)
    print("\n  fixed part returns    $%.4f per $1" % float(fixed))
    print("  meter coefficient      %s per $1 per $ of meter" % coef)
    print("  BREAK-EVEN METER      $%.2f" % float(be))

    print("\n  %-10s %14s" % ("meter", "return per $1"))
    for m in (1000, 5000, int(be), 10000, 20000, 30000):
        v = value_at_meter(EXAMPLE, m)
        print("  $%-9s %13.4f   %s" % (m, float(v),
              "player edge" if v > 1 else "house edge"))


if __name__ == "__main__":
    main()
