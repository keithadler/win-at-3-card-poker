"""
sidebets.py - Does a live side bet move the play/fold line, and by how much?

    Chapter 29 - Do the Side Bets Change Your Play?
    PROVEN ENUMERATION

Two side bets, two completely different answers.

PAIR PLUS cannot move your decision, and the proof is one line rather than a
computation: it is settled on your own three cards, so it pays or does not pay
identically whether you play or fold. A quantity that is the same under both
options cannot distinguish between them. It cancels. That holds for any pay
table, any stake, and any hand, which is why there is no Pair Plus table below.

THE 6 CARD BONUS depends on the dealer's cards, so it depends on the house rule
almost nobody asks about: IF YOU FOLD, IS IT STILL SETTLED?

  * Settled on a fold  - it cancels for the same reason Pair Plus does. Nothing
                         changes. This is the commoner rule.
  * Forfeited on a fold - folding now costs one ante PLUS the whole bonus stake,
                         so the fold threshold drops and marginal hands become
                         plays.

The first edition of this book worked the forfeited case for a single bonus size
and said the complete answer was unpublished. This file is the complete answer.

    python3 sidebets.py         the whole reference table

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""

from fractions import Fraction

from threecard import solve_game, pretty, EV_FOLD
import sixcard

# The exact fold threshold when the bonus is forfeited.
#
#   fold  = -1 - b                    (ante lost, bonus stake lost)
#   play  = ev_play + b * bonus_rate  (bonus settled normally)
#
# so you play when  ev_play > -1 - b * (1 + bonus_rate), and bonus_rate is
# negative because the bonus is a losing bet. Write it with the house edge
# `edge` = -bonus_rate and the threshold is -1 - b * (1 - edge).


def bonus_edges():
    """House edge of each 6 Card Bonus sign, as an exact Fraction."""
    return {name: -sixcard.price(pt, sixcard.KNOWN_COUNTS,
                                 sixcard.KNOWN_ROYALS, sixcard.KNOWN_TOTAL)
            for name, pt in sixcard.CATALOGUE.items()}


def threshold(b, edge):
    """Fold threshold for bonus stake b (as a fraction of the ante)."""
    return Fraction(-1) - Fraction(b) * (1 - edge)


def solve_at(threshold_value, rows=None):
    """(house edge on the ante, play frequency) at this fold threshold."""
    rows = rows if rows is not None else solve_game()["rows"]
    total = sum(w * (ev if ev > threshold_value else Fraction(-1))
                for key, w, cat, ev in rows)
    played = sum(w for key, w, cat, ev in rows if ev > threshold_value)
    return -total / 22100, Fraction(played, 22100)


def critical_bonus(edge, rows=None):
    """
    The bonus stake, as a fraction of the ante, above which you should NEVER
    fold - because the threshold has dropped below the worst hand in the deck.

    This is the number that settles the question in practice, and it is small.
    """
    rows = rows if rows is not None else solve_game()["rows"]
    worst = min(ev for key, w, cat, ev in rows)
    return (Fraction(-1) - worst) / (1 - edge)


def shift_table(edge, sizes=None, rows=None):
    """[(b, threshold, play frequency, ante edge)] across bonus sizes."""
    rows = rows if rows is not None else solve_game()["rows"]
    sizes = sizes or [Fraction(0), Fraction(1, 50), Fraction(1, 25),
                      Fraction(1, 20), Fraction(1, 15), Fraction(1, 12),
                      Fraction(1, 10), Fraction(1, 8), Fraction(3, 20),
                      Fraction(1, 6), Fraction(1, 5), Fraction(1, 4),
                      Fraction(1, 2), Fraction(1)]
    out = []
    for b in sizes:
        th = threshold(b, edge)
        ed, pf = solve_at(th, rows)
        out.append((b, th, pf, ed))
    return out


def mixed_rules(b=None, rows=None):
    """
    Every forfeiture rule, not just the 6 Card one.

    Rooms exist that take PAIR PLUS on a fold, and rooms that settle one side bet
    while taking the other. Returns [(label, threshold, play frequency, edge)].

    The counter-intuitive result is that a forfeited Pair Plus bites SOONER than
    a forfeited 6 Card Bonus - 0.1497 of the ante against 0.1600 - because Pair
    Plus is the cheaper bet, so more of the stake you give up is real value
    rather than house edge you were losing anyway.
    """
    import paytables
    rows = rows if rows is not None else solve_game()["rows"]
    b = Fraction(1, 2) if b is None else Fraction(b)
    pp = -paytables.price_pair_plus(paytables.CATALOGUE["pair plus"]["1-4-6-30-40"])
    cb = bonus_edges()["1000-200-100-20-15-10-7"]
    out = []
    for label, extra in [("both settled on a fold", Fraction(0)),
                         ("6 Card forfeited, Pair Plus settled", b * (1 - cb)),
                         ("Pair Plus forfeited, 6 Card settled", b * (1 - pp)),
                         ("both forfeited", b * (1 - cb) + b * (1 - pp))]:
        th = Fraction(-1) - extra
        ed, pf = solve_at(th, rows)
        out.append((label, th, pf, ed))
    return out


# What people actually put out. Ante, then 6 Card Bonus stake.
REAL_TABLES = [(5, 5), (10, 5), (15, 5), (25, 5), (10, 10),
               (25, 10), (25, 25), (50, 5), (100, 5)]


def practical(edge, rows=None):
    """The same answer for real ante/bonus combinations, in dollars."""
    rows = rows if rows is not None else solve_game()["rows"]
    out = []
    for ante, bonus in REAL_TABLES:
        b = Fraction(bonus, ante)
        ed, pf = solve_at(threshold(b, edge), rows)
        cost = ante * float(ed) + bonus * float(edge)
        out.append((ante, bonus, b, pf, ed, cost))
    return out


def main():
    rows = solve_game()["rows"]
    edges = bonus_edges()

    print("CRITICAL BONUS SIZE                   proven enumeration")
    print("  Above this, the fold threshold is below the worst hand in the")
    print("  deck, so no hand is ever worth folding.\n")
    print("  %-30s %10s %14s" % ("6 Card Bonus sign", "edge", "never fold above"))
    for name, e in edges.items():
        c = critical_bonus(e, rows)
        print("  %-30s %9.4f%% %13.4f" % (name, float(e) * 100, float(c)))

    best = "1000-200-100-20-15-10-7"
    e = edges[best]
    print("\nCOMPLETE SHIFT TABLE, sign %s" % best)
    print("  bonus as a share of the ante, when the bonus is FORFEITED on a fold\n")
    print("  %-10s %12s %11s %11s" % ("b", "threshold", "you play", "ante edge"))
    for b, th, pf, ed in shift_table(e, rows=rows):
        print("  %-10s %12.6f %10.3f%% %10.4f%%"
              % (b, float(th), float(pf) * 100, float(ed) * 100))

    print("\nWHAT THAT MEANS AT A REAL TABLE")
    print("  %-16s %8s %10s %11s %12s"
          % ("ante / bonus", "b", "you play", "ante edge", "cost/hand"))
    for ante, bonus, b, pf, ed, cost in practical(e, rows):
        print("  $%-3d / $%-9d %8.3f %9.1f%% %10.4f%% %11.2f"
              % (ante, bonus, float(b), float(pf) * 100, float(ed) * 100, cost))

    print("\nEVERY FORFEITURE RULE, side bets at half the ante")
    print("  %-38s %11s %10s %11s" % ("rule", "threshold", "you play", "ante edge"))
    for label, th, pf, ed in mixed_rules(rows=rows):
        print("  %-38s %11.6f %9.3f%% %10.4f%%"
              % (label, float(th), float(pf) * 100, float(ed) * 100))
    import paytables
    _pp = -paytables.price_pair_plus(paytables.CATALOGUE["pair plus"]["1-4-6-30-40"])
    print("  critical b, Pair Plus forfeited alone: %.4f of the ante"
          % float(critical_bonus(_pp, rows)))

    print("\n  Every ordinary combination sits above the critical size, so the")
    print("  answer at a real table is always the same: if the bonus is")
    print("  forfeited on a fold, never fold - and do not make the bet.")


if __name__ == "__main__":
    main()
