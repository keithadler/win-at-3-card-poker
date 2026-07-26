"""
variance.py - Standard deviation and risk of ruin for every wager.

    Chapters 38, 41, 43, 45 - The Martingale / Standard Deviation / Bankroll /
                              Dividing Your Money
    Appendix D - Variance, Standard Deviation and Risk of Ruin
    PROVEN ENUMERATION

Two bets with similar house edges can feel nothing alike. Ante and play
grinds; the 6 Card Bonus does not.

Per-hand and per-hundred-hand standard deviation for each wager, and risk of ruin
by bankroll, bet size and session length. This is the number that decides what a
bankroll needs to be and it is almost never published.

Chapters 41, 43 and 45 come out of this file. Standard deviation is quoted per
unit of ANTE for the base game and per unit of STAKE for the side bets, because
that is what a player is actually deciding when they place chips.

Standard library only. Reproduce with:

    python3 variance.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""


import math
from itertools import combinations
from fractions import Fraction
from collections import defaultdict

from threecard import (DECK, QUALIFY, RANKS, eval3, category, hand_classes,
                       solve_game, distribution, ANTE_BONUS_1_4_5, EV_FOLD)
import paytables


def ante_play_outcomes(ante_bonus=ANTE_BONUS_1_4_5, qualify=QUALIFY):
    """
    The exact distribution of results for one hand of ante-and-play under
    correct strategy, in units of the ante.

    Folding is a flat -1. Playing is -2, 0 or +2 against the dealer, plus the
    ante bonus if the hand earned one. Returns {outcome: probability}.
    """
    solved = solve_game(ante_bonus, qualify)
    play = {key for key, w, cat, ev in solved["rows"] if ev > EV_FOLD}

    dist = defaultdict(Fraction)
    total = 0
    for cls in hand_classes():
        w = cls["weight"]
        rep = cls["rep"]
        player = eval3(*rep)
        bonus = Fraction(ante_bonus.get(category(player), 0))
        rest = [c for c in DECK if c not in rep]
        if cls["key"] not in play:
            dist[Fraction(-1)] += w * 18424
            total += w * 18424
            continue
        sub = defaultdict(int)
        for a, b, c in combinations(rest, 3):
            dealer = eval3(a, b, c)
            if dealer < qualify:
                sub[Fraction(1) + bonus] += 1        # play wager pushes
            elif player > dealer:
                sub[Fraction(2) + bonus] += 1
            elif player < dealer:
                sub[Fraction(-2) + bonus] += 1
            else:
                sub[Fraction(0) + bonus] += 1
        for k, v in sub.items():
            dist[k] += w * v
            total += w * v
    return {k: v / total for k, v in dist.items()}


def side_bet_outcomes(paytable, dist=None):
    """{outcome: probability} for a Pair Plus style sign, per unit staked."""
    d = dist or distribution()
    out = defaultdict(Fraction)
    for cat in range(6):
        odds = paytable.get(cat)
        value = Fraction(odds) if odds is not None else Fraction(-1)
        out[value] += Fraction(d[cat], 22100)
    return dict(out)


def moments(outcomes):
    """(expected value, standard deviation) of a {outcome: probability} map."""
    ev = sum(v * p for v, p in outcomes.items())
    var = sum((v - ev) ** 2 * p for v, p in outcomes.items())
    return ev, math.sqrt(float(var))


def six_card_outcomes(paytable=None):
    """
    {outcome: probability} for the 6 Card Bonus, per unit staked.

    Worth having separately from the Pair Plus signs because its shape is the
    argument of Chapter 41: it pays something only 7.3% of the time and carries a
    standard deviation over three times the base game's, so its house edge is a
    much poorer description of an evening than the same figure would be for a
    low-variance bet.
    """
    import sixcard
    paytable = paytable or sixcard.CATALOGUE["1000-200-100-20-15-10-7"]
    tot, counts, royals = (sixcard.KNOWN_TOTAL, sixcard.KNOWN_COUNTS,
                           sixcard.KNOWN_ROYALS)
    out = defaultdict(Fraction)
    out[Fraction(paytable["royal"])] += Fraction(royals, tot)
    for idx, label in ((8, "straight flush"), (7, "four of a kind"),
                       (6, "full house"), (5, "flush"), (4, "straight"),
                       (3, "three of a kind")):
        n = counts[idx] - (royals if idx == 8 else 0)
        out[Fraction(paytable[label])] += Fraction(n, tot)
    out[Fraction(-1)] += 1 - sum(out.values())
    return dict(out)


def summary():
    """Every wager, priced and measured, per unit staked on it."""
    d = distribution()
    rows = []
    ap = ante_play_outcomes()
    ev, sd = moments(ap)
    rows.append(("ante and play (per ante)", ev, sd))
    for name, table in paytables.CATALOGUE["pair plus"].items():
        ev, sd = moments(side_bet_outcomes(table, d))
        rows.append(("pair plus %s" % name, ev, sd))
    ev, sd = moments(six_card_outcomes())
    rows.append(("6 card bonus (best sign)", ev, sd))
    return rows


# Everything below is SIMULATED rather than enumerated, and every one of these
# functions takes a seed. That is not fussiness. The book printed its risk-of-ruin
# and session-swing tables twice - once in a chapter and once in Appendix D - from
# two separate unseeded runs, and the two disagreed: 83.0% against 83.5%, 40.7%
# against 40.5%. Nobody could tell which was right because neither could be
# reproduced. A simulated figure that cannot be reproduced cannot be checked, and
# a figure that cannot be checked does not belong in this book.
SEED = 20260725
TRIALS = 40000


def _sampler(outcomes, rng):
    """Turn {outcome: probability} into a callable that draws from it."""
    vals = sorted(outcomes)
    cum, acc = [], 0.0
    for v in vals:
        acc += float(outcomes[v])
        cum.append(acc)

    def draw():
        r = rng.random()
        for v, c in zip(vals, cum):
            if r <= c:
                return float(v)
        return float(vals[-1])
    return draw


def ruin_simulated(units, hands=200, outcomes=None, trials=TRIALS, seed=SEED):
    """
    Chance of going broke inside `hands`, by direct simulation. Seeded, so it
    returns the same figure every time anybody runs it.
    """
    import random
    rng = random.Random(seed)
    draw = _sampler(outcomes or ante_play_outcomes(), rng)
    bust = 0
    for _ in range(trials):
        bank = float(units)
        for _ in range(hands):
            bank += draw()
            if bank <= 0:
                bust += 1
                break
    return bust / trials


def session_simulated(hands, outcomes=None, trials=TRIALS, seed=SEED):
    """
    (share of sessions finishing ahead, mean result, standard deviation) over
    `hands`, in units of the ante. Seeded.
    """
    import random
    import statistics
    rng = random.Random(seed)
    draw = _sampler(outcomes or ante_play_outcomes(), rng)
    res = [sum(draw() for _ in range(hands)) for _ in range(trials)]
    ahead = sum(1 for r in res if r > 0) / trials
    return ahead, statistics.mean(res), statistics.pstdev(res)


def martingale_simulated(trials=20000, hands=200, base=10.0, bank=1000.0,
                         outcomes=None, seed=SEED):
    """
    Chapter 38's demonstration, seeded.

    A player flat-betting `base` against one doubling after every losing hand,
    both with `bank` to start and both stopping after `hands`. Returns
    (flat, martingale) as dicts of {ahead, busted, mean}.

    Doubling is applied to the ANTE, and the play wager matches it, so a
    doubled bet risks double. The martingale stops when the next required bet
    exceeds the bankroll, which is what busting actually means here - not
    reaching zero, but being unable to make the bet the system demands.
    """
    import random
    rng = random.Random(seed)
    draw = _sampler(outcomes or ante_play_outcomes(), rng)

    def run(martingale):
        ahead = busted = 0
        results = []
        for _ in range(trials):
            b, bet = bank, base
            for _ in range(hands):
                # You must be able to cover the ante AND the play wager, which
                # matches it. Checking only the ante let a $1,000 bankroll post
                # a worst result of -$3,560, which is not a thing that can
                # happen at a table.
                if 2 * bet > b:
                    busted += 1
                    break
                # draw() is in units of the ANTE, so a $bet ante returns
                # draw() * bet dollars. Scaling by bet/base instead made a flat
                # 200-hand session lose $7 where the arithmetic says $67.
                r = draw() * bet
                b += r
                # A martingale doubles after a LOSING HAND and resets after a
                # win - not whenever the bankroll happens to be above where it
                # started, which is a different and much gentler system.
                if martingale:
                    bet = base if r > 0 else (bet * 2 if r < 0 else bet)
            results.append(b - bank)
            if b > bank:
                ahead += 1
        results.sort()
        return {"ahead": ahead / trials, "busted": busted / trials,
                "mean": sum(results) / trials,
                "median": results[trials // 2],
                "worst": results[0]}

    return run(False), run(True)


def risk_of_ruin(bankroll_units, ev, sd, hands):
    """
    Chance of ever being down `bankroll_units` within `hands`, by the normal
    random-walk approximation.

    EXPERIMENTAL MODEL, and labelled so in the book: the per-hand distribution
    is not normal - it is a handful of lumps, and the side bets are extremely
    skewed - so this is a good guide for ante-and-play and an optimistic one for
    anything with a long tail. The exact answer needs a full random walk, which
    Chapter 42 does separately.
    """
    mu = float(ev) * hands
    sigma = sd * math.sqrt(hands)
    if sigma == 0:
        return 0.0
    z = (-bankroll_units - mu) / sigma
    return 0.5 * math.erfc(-z / math.sqrt(2))


# ---------------------------------------------------------------------------
# Session shape, risk of ruin, and two spots.
#
# These three need a random walk rather than a closed form, so they SAMPLE.
# Everything above this line is exact. Chapters 40, 42 and 46 quote these.
# ---------------------------------------------------------------------------

def _sampler(outcomes, rng):
    vals = sorted(outcomes)
    cum, acc = [], 0.0
    for v in vals:
        acc += float(outcomes[v])
        cum.append(acc)

    def draw():
        r = rng.random()
        for v, c in zip(vals, cum):
            if r <= c:
                return float(v)
        return float(vals[-1])
    return draw


def session_shape(hands, outcomes=None, trials=40000, seed=20260725):
    """
    How a correctly played session of this length actually turns out.

    Chapter 40 is built on this, and on the fact that an hour of play finishes
    ahead more than two times in five while a year of weekends finishes ahead
    seven times in a hundred - with the edge unchanged throughout.
    """
    import random
    import statistics
    rng = random.Random(seed)
    draw = _sampler(outcomes or ante_play_outcomes(), rng)
    res = [sum(draw() for _ in range(hands)) for _ in range(trials)]
    return dict(ahead=sum(1 for r in res if r > 0) / trials,
                mean=statistics.mean(res),
                sd=statistics.pstdev(res))


def ruin_by_simulation(units, hands, outcomes=None, trials=20000, seed=20260725):
    """
    Chance of running out inside a session of this length, bankroll measured in
    betting units. This is the honest version of risk_of_ruin() above, which
    uses a normal approximation the per-hand distribution does not deserve.
    """
    import random
    rng = random.Random(seed)
    draw = _sampler(outcomes or ante_play_outcomes(), rng)
    bust = 0
    for _ in range(trials):
        bank = float(units)
        for _ in range(hands):
            bank += draw()
            if bank <= 0:
                bust += 1
                break
    return bust / trials


def two_spot_correlation(trials=200000, seed=20260725):
    """
    Two boxes at the same table are not independent: they are two different
    hands measured against ONE dealer hand, so a dealer who fails to qualify
    pays both and a dealer who makes a straight beats both.

    Returns (correlation, sd of one spot, sd of two half-size spots combined).
    Chapter 46 turns this into the only free improvement in the book.
    """
    import random
    import statistics
    from threecard import (DECK, QUALIFY, class_key, eval3, category,
                           solve_game, EV_FOLD)
    rng = random.Random(seed)
    play = {k for k, w, c, ev in solve_game()["rows"] if ev > EV_FOLD}

    def spot(mine, dealer):
        if class_key(*mine) not in play:
            return -1.0
        ps, ds = eval3(*mine), eval3(*dealer)
        b = ANTE_BONUS_1_4_5.get(category(ps), 0)
        if ds < QUALIFY:
            return 1.0 + b
        return (2.0 + b) if ps > ds else ((-2.0 + b) if ps < ds else 0.0 + b)

    deck = list(DECK)
    a, b = [], []
    for _ in range(trials):
        rng.shuffle(deck)
        a.append(spot(deck[0:3], deck[6:9]))
        b.append(spot(deck[3:6], deck[6:9]))
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa, sb = statistics.pstdev(a), statistics.pstdev(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / trials
    combined = statistics.pstdev([x + y for x, y in zip(a, b)])
    return cov / (sa * sb), sa, combined


def main():
    print("STANDARD DEVIATION PER HAND           proven enumeration")
    print("  %-30s %10s %10s" % ("wager", "EV", "SD"))
    for name, ev, sd in summary():
        print("  %-30s %+9.4f%% %9.3f" % (name, float(ev) * 100, sd))

    print("\n  A high SD is not a worse bet. It is a different bet: the same")
    print("  expected cost delivered in fewer, larger pieces.")

    ap = ante_play_outcomes()
    print("\nWHERE THE BASE GAME'S RESULTS LAND     proven enumeration")
    for v in sorted(ap, reverse=True):
        print("  %+6s  %7.4f%%" % (v, float(ap[v]) * 100))

    print("\nHOW A SESSION TURNS OUT               sampled")
    print("  %-8s %10s %10s %8s" % ("hands", "ahead", "mean", "sd"))
    for n in (40, 100, 200, 500, 1000, 5000):
        r = session_shape(n, ap, trials=8000 if n > 1000 else 40000)
        print("  %-8d %9.1f%% %+10.2f %8.2f"
              % (n, r["ahead"] * 100, r["mean"], r["sd"]))

    print("\nRISK OF RUIN, 200 hands               sampled")
    for u in (10, 20, 30, 40, 50, 80, 100):
        print("  %-4d units   %6.1f%%" % (u, ruin_by_simulation(u, 200, ap) * 100))

    print("\nTWO SPOTS                             sampled")
    r, sd1, sd2 = two_spot_correlation(trials=40000)
    print("  correlation between two boxes      %.4f" % r)
    print("  one spot of 2 units, SD            %.4f" % (sd1 * 2))
    print("  two spots of 1 unit, SD            %.4f" % sd2)
    print("  ratio                              %.4f" % (sd2 / (sd1 * 2)))


if __name__ == "__main__":
    main()
