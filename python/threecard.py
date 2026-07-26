"""
threecard.py - the reference implementation.

Everything the book states about Three Card Poker can be reproduced from this
file with the Python 3 standard library and nothing else. No numpy, no pandas,
no framework. It is written to be read in print, so it is slower and plainer
than it needs to be, and every step is spelled out.

This is deliberately a SECOND implementation. The Simulator on the website runs
its own solver in JavaScript; the numbers in the book are only quoted where the
two agree exactly. Two independent programs arriving at the same digits is worth
more than one program being confident.

Cards are 0..51.   rank = card // 4 + 2  (2..14)     suit = card % 4
Hand strength packs into one integer:  category * 2**20 + tiebreak
so that comparing two hands is a single integer comparison.

    5 straight flush   4 trips   3 straight   2 flush   1 pair   0 high card

A straight beats a flush in the three-card game. That is not a house rule - it
falls out of the counting, 720 straights against 1,096 flushes.

    python3 threecard.py            reproduce every headline figure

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

# Indexed BY RANK VALUE, which runs 2..14 - so the string needs two dead
# entries at the front, not one. Getting this wrong does not affect a single
# calculation, because the arithmetic never touches it; it silently renames
# every hand one rank too high, which is worse. It printed the play/fold
# boundary as K-7-5 rather than Q-6-4 while computing the identical numbers.
RANKS = "  23456789TJQKA"         # index by rank value: RANKS[12] == "Q"
SUITS = "shdc"

CATEGORY = ["High Card", "Pair", "Flush", "Straight", "Three of a Kind", "Straight Flush"]

DECK = list(range(52))
rank = lambda c: c // 4 + 2
suit = lambda c: c % 4
name = lambda c: RANKS[rank(c)] + SUITS[suit(c)]

# Queen high, no pair: category 0, top card a queen. The dealer needs at least
# this to qualify.
QUALIFY = (0 << 20) | (12 << 8)


def eval3(c0, c1, c2):
    """Strength of a three-card hand, as one integer."""
    a, b, c = sorted((rank(c0), rank(c1), rank(c2)), reverse=True)
    flush = suit(c0) == suit(c1) == suit(c2)

    straight = 0
    if a != b != c and a != c:
        if a - c == 2:
            straight = a
        elif (a, b, c) == (14, 3, 2):     # the wheel: A-2-3 counts as three high
            straight = 3

    if straight and flush:
        return (5 << 20) | straight
    if a == b == c:
        return (4 << 20) | a
    if straight:
        return (3 << 20) | straight
    if flush:
        return (2 << 20) | (a << 8) | (b << 4) | c
    if a == b:
        return (1 << 20) | (a << 8) | c
    if b == c:
        return (1 << 20) | (b << 8) | a
    return (a << 8) | (b << 4) | c


def category(score):
    return score >> 20


# --------------------------------------------------------------------------
# The distribution.  22,100 hands, in six kinds.
# --------------------------------------------------------------------------

def distribution():
    """Exact counts of each three-card category. Proven enumeration."""
    counts = [0] * 6
    for hand in combinations(DECK, 3):
        counts[category(eval3(*hand))] += 1
    return counts


# --------------------------------------------------------------------------
# Suit isomorphism.  Only 1,755 of the 22,100 hands are actually distinct: the
# suits have no names, so all that matters is which cards share one.
# --------------------------------------------------------------------------

def class_key(c0, c1, c2):
    """
    A COMPLETE suit-isomorphism invariant: ranks in descending order, plus the
    pattern of which cards share a suit, with suits relabelled canonically.

    This used to return (ranks, all_three_same_suit), which is wrong, and wrong
    in a way that is very hard to see. It merges four genuinely different hands:

        Q-6-4 with all three suits different   ev -0.99337820
        Q-6-4 with the Q and 6 sharing a suit  ev -0.99392097
        Q-6-4 with the Q and 4 sharing a suit  ev -0.99413808
        Q-6-4 with the 6 and 4 sharing a suit  ev -0.99462657

    They differ because the suits you are holding change how many flushes the
    dealer can still make, and WHICH cards share the suit decides which of his
    flushes you are blocking. Collapsing them into one class and solving a
    single representative meant every hand of that shape was priced at whichever
    arrangement combinations() happened to reach first.

    The tell was that wins did not equal losses when the qualifier was removed.
    They must: dealing six cards and giving the first three to the player is
    symmetric, so every (player, dealer) pair also occurs the other way round.
    The old key made them differ by 183,912 out of 407 million - a 0.09% skew
    that looks like nothing and is a broken invariant.

    Correct count: 3 distinct ranks give 5 patterns (all one suit; each of the
    three pairs of cards sharing; all different), a pair gives 2, trips give 1.

        286 x 5  +  156 x 2  +  13  =  1,755 classes

    not the 741 this returned before.
    """
    cards = ((rank(c0), suit(c0)), (rank(c1), suit(c1)), (rank(c2), suit(c2)))
    best = None
    for p in _PERMS:
        ordered = [cards[i] for i in p]
        if not (ordered[0][0] >= ordered[1][0] >= ordered[2][0]):
            continue                      # ranks must read high to low
        seen, pattern = {}, []
        for _, s in ordered:              # relabel suits by first appearance
            if s not in seen:
                seen[s] = len(seen)
            pattern.append(seen[s])
        cand = (tuple(r for r, _ in ordered), tuple(pattern))
        if best is None or cand < best:   # equal ranks can be ordered two ways;
            best = cand                   # take the smaller so the key is unique
    return best


_PERMS = ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))


def hand_classes():
    """Every distinct hand, with how many real hands it stands for."""
    seen = {}
    for hand in combinations(DECK, 3):
        k = class_key(*hand)
        if k in seen:
            seen[k]["weight"] += 1
        else:
            seen[k] = {"key": k, "weight": 1, "rep": hand}
    return list(seen.values())


# --------------------------------------------------------------------------
# The solve.  Each class against every dealer hand that can follow it.
# 1,755 x C(49,3) = 1,755 x 18,424 = 32,334,120 confrontations.
# --------------------------------------------------------------------------

def solve_class(rep, qualify=QUALIFY):
    """Outcomes for one hand against every hand the dealer can hold behind it."""
    player = eval3(*rep)
    rest = [c for c in DECK if c not in rep]

    total = qualified = win = lose = tie = 0
    for a, b, c in combinations(rest, 3):
        dealer = eval3(a, b, c)
        total += 1
        if dealer >= qualify:
            qualified += 1
            if player > dealer:
                win += 1
            elif player < dealer:
                lose += 1
            else:
                tie += 1
    return dict(player=player, cat=category(player), total=total,
                qualified=qualified, win=win, lose=lose, tie=tie)


ANTE_BONUS_1_4_5 = {3: 1, 4: 4, 5: 5}      # straight, trips, straight flush
EV_FOLD = Fraction(-1)


def ev_play(s, ante_bonus=ANTE_BONUS_1_4_5):
    """
    Expected value of playing, per unit of ante, as an exact fraction.

    Dealer does not qualify : ante pays 1, play pushes        -> +1
    Dealer qualifies, you win : ante and play both pay        -> +2
    Dealer qualifies, you lose: both lost                     -> -2
    Tie                                                        ->  0

    The ante bonus is paid on a played hand whether it wins or loses.
    """
    bonus = Fraction(ante_bonus.get(s["cat"], 0))
    not_qualified = s["total"] - s["qualified"]
    return bonus + Fraction(not_qualified + 2 * s["win"] - 2 * s["lose"], s["total"])


def solve_game(ante_bonus=ANTE_BONUS_1_4_5, qualify=QUALIFY):
    """The whole game. Returns exact fractions, not floats."""
    hands = 0
    ev_optimal = Fraction(0)
    ev_always = Fraction(0)
    play_weight = 0
    rows = []

    for cls in hand_classes():
        s = solve_class(cls["rep"], qualify)
        ev = ev_play(s, ante_bonus)
        w = cls["weight"]
        hands += w
        ev_optimal += w * max(ev, EV_FOLD)
        ev_always += w * ev
        if ev >= EV_FOLD:
            play_weight += w
        rows.append((cls["key"], w, s["cat"], ev))

    return dict(
        hands=hands,
        rows=rows,
        ev_optimal=ev_optimal / hands,
        ev_always_play=ev_always / hands,
        play_frequency=Fraction(play_weight, hands),
        house_edge=-(ev_optimal / hands),
    )


FLUSH_PATTERN = (0, 0, 0)


def is_flush_pattern(pattern):
    """The second half of a class_key is a suit pattern, not a boolean.
    (0,0,0) is all one suit; anything else is not."""
    return pattern == FLUSH_PATTERN


def pretty(key):
    """
    Q-6-4, Q-6-4 suited, or Q-6-4 (Q,6 share) - the suit pattern matters to the
    expected value, so it has to survive into the label. Printing all four
    arrangements of Q-6-4 as the same string is what hid the class_key bug.
    """
    ranks, pattern = key
    label = "-".join(RANKS[r] for r in ranks)
    if is_flush_pattern(pattern):
        return label + " suited"
    if len(set(pattern)) == 3:
        return label
    shared = [RANKS[r] for r, g in zip(ranks, pattern)
              if list(pattern).count(g) > 1]
    return "%s (%s share)" % (label, ",".join(shared))


# --------------------------------------------------------------------------

def main():
    print("THE DISTRIBUTION            proven enumeration")
    d = distribution()
    for c in range(5, -1, -1):
        p = Fraction(d[c], 22100)
        print(f"  {CATEGORY[c]:<17} {d[c]:>6}   {p}   {float(p)*100:8.4f}%")
    print(f"  {'total':<17} {sum(d):>6}")

    print("\nQUALIFICATION               proven enumeration")
    q = sum(1 for h in combinations(DECK, 3) if eval3(*h) >= QUALIFY)
    print(f"  dealer qualifies unconditionally  {Fraction(q,22100)}  "
          f"= {float(q)/22100*100:.4f}%")

    print("\nTHE SOLVE                   proven enumeration, 13,652,184 confrontations")
    g = solve_game()
    print(f"  hands                  {g['hands']}")
    print(f"  you should play        {float(g['play_frequency'])*100:.4f}%")
    print(f"  EV playing correctly   {float(g['ev_optimal']):.6f}")
    print(f"  EV never folding       {float(g['ev_always_play']):.6f}")
    print(f"  house edge on the ante {float(g['house_edge'])*100:.4f}%")

    print("\nTHE BOUNDARY                the last hand worth playing")
    high = sorted([r for r in g["rows"] if r[2] == 0], key=lambda r: r[3], reverse=True)
    play = [r for r in high if r[3] >= EV_FOLD]
    fold = [r for r in high if r[3] < EV_FOLD]
    for r in play[-2:]:
        print(f"  play  {pretty(r[0]):<16} {float(r[3]):.6f}   {r[3]}")
    for r in fold[:2]:
        print(f"  fold  {pretty(r[0]):<16} {float(r[3]):.6f}   {r[3]}")


if __name__ == "__main__":
    main()
