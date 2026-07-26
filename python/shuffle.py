"""
shuffle.py - How much order survives a short riffle.

    Chapter 35 - When a Shuffle Is Not Random
    EXPERIMENTAL MODEL

The Gilbert-Shannon-Reeves riffle model. A deck needs about seven riffles
before the previous deal stops mattering; below that some of the last hand
survives into this one.

Measures what actually survives, and how little of it is exploitable in a
three-card game. Labelled experimental: the model is standard, its application
here is not.

Chapter 35's table comes out of this file.

This is the one module in the repository that SAMPLES rather than enumerates,
because the space of shuffles is far too large to walk. It is labelled
EXPERIMENTAL MODEL for that reason and for a second one: GSR is a good
description of a human riffle and it is still a model of a person, and people
are not that consistent.

Standard library only. Reproduce with:

    python3 shuffle.py

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""


import random
from collections import Counter

DECK_SIZE = 52


def riffle(deck, rng):
    """
    One Gilbert-Shannon-Reeves riffle.

    Cut at a Binomial(n, 1/2) point, then drop cards from whichever half is
    larger with probability proportional to how many remain in it. That second
    part is what makes GSR a good model rather than a naive one: a real riffle
    drops more cards from the thicker packet, and so does this.
    """
    n = len(deck)
    k = sum(rng.getrandbits(1) for _ in range(n))
    left, right = deck[:k], deck[k:]
    i = j = 0
    out = []
    while i < len(left) and j < len(right):
        if rng.random() < (len(left) - i) / (len(left) - i + len(right) - j):
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def rising_sequences(deck):
    """
    How many increasing runs the deck is made of. A fresh deck has 1; a
    perfectly shuffled one averages about 26.5. This is the standard measure of
    how far a shuffle has got.
    """
    pos = {c: i for i, c in enumerate(deck)}
    return 1 + sum(1 for c in range(len(deck) - 1) if pos[c + 1] < pos[c])


def surviving_adjacencies(deck):
    """
    Pairs still sitting in their old order, back to back. This is the quantity a
    player would have to exploit, so it is the one Chapter 35 prints.
    """
    pos = {c: i for i, c in enumerate(deck)}
    return sum(1 for c in range(len(deck) - 1) if pos[c + 1] == pos[c] + 1)


def measure(riffles, trials=4000, seed=20260725):
    """Mean rising sequences and surviving adjacencies after n riffles."""
    rng = random.Random(seed)
    rs = adj = 0
    for _ in range(trials):
        deck = list(range(DECK_SIZE))
        for _ in range(riffles):
            deck = riffle(deck, rng)
        rs += rising_sequences(deck)
        adj += surviving_adjacencies(deck)
    return rs / trials, adj / trials


def random_baseline(trials=4000, seed=1):
    rng = random.Random(seed)
    rs = adj = 0
    for _ in range(trials):
        deck = list(range(DECK_SIZE))
        rng.shuffle(deck)
        rs += rising_sequences(deck)
        adj += surviving_adjacencies(deck)
    return rs / trials, adj / trials


def main():
    print("HOW MUCH OF THE LAST DEAL SURVIVES     experimental model\n")
    print("  %-9s %22s %26s" % ("riffles", "rising sequences", "adjacent pairs of 51"))
    for r in range(1, 9):
        rs, adj = measure(r)
        print("  %-9d %22.2f %26.2f" % (r, rs, adj))
    rs, adj = random_baseline()
    print("  %-9s %22.2f %26.2f" % ("random", rs, adj))
    print("\n  Seven riffles is the usual answer and this is where it comes from.")
    print("  Below that there is real structure left. Chapter 35 is about why")
    print("  none of it reaches a three-card game.")


if __name__ == "__main__":
    main()
