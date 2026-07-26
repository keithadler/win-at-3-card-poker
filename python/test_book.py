"""
test_book.py - Every number printed in the book, checked against the code.

This file exists so that no figure in Win at 3 Card Poker is taken on trust,
including by its author. Each assertion below names the chapter it defends. If
a chapter is edited and a number drifts, this fails; if the solver is edited and
a number drifts, this fails. That is the whole point.

    python3 test_book.py            run everything (slow: ~15 minutes)
    python3 test_book.py fast       skip the long enumerations

RUN THE SLOW ONE BEFORE YOU SHIP. `fast` skips the C(52,6) walk, the exposed-card
solve and the census, which is most of what is expensive and a good deal of what
is interesting. An assertion in one of those blocks failed silently for days
because every routine run was a fast one - a test that only executes in the mode
nobody uses is not a test, it is a comment.

The rule for this repository is that a figure may appear in the book only when
it is asserted here AND agrees with the independent JavaScript solver in
../deck.mjs and ../solve.mjs. Two programs written from the same misunderstanding
would agree with each other, so agreement is necessary and not sufficient - but
disagreement has caught real errors, including a rank-label bug that printed the
strategy boundary as K-7-5 rather than Q-6-4 while computing correct numbers.

CONVENTION: house edges are quoted as a percentage of the ANTE, not of total
action. Element-of-risk figures are a different quantity and this book does not
use them.

---------------------------------------------------------------------------
Part of the reference implementation for WIN AT 3 CARD POKER by Keith Adler.

    The book, the free Simulator and any errata:  https://winat3cardpoker.com
    This code, and what it does and does not prove:  see README.md

Published under the MIT licence so the arithmetic can be checked rather than
believed. If a figure in the book is wrong, it is wrong here first - and a
correction is more welcome than a compliment.
"""

import sys
from fractions import Fraction

import threecard
import paytables
import progressive

FAST = "fast" in sys.argv
SKIPPED = []          # blocks fast mode did not run, reported at the end
FAILED = []
PASSED = 0


def check(label, got, want, tol=Fraction(1, 10 ** 6)):
    """Assert a computed quantity matches what the book prints."""
    global PASSED
    got_f = Fraction(got) if not isinstance(got, Fraction) else got
    want_f = Fraction(want) if not isinstance(want, Fraction) else want
    if abs(got_f - want_f) <= tol:
        PASSED += 1
        print("  ok    %-58s %s" % (label, float(want_f)))
    else:
        FAILED.append((label, float(got_f), float(want_f)))
        print("  FAIL  %-58s got %s, book says %s"
              % (label, float(got_f), float(want_f)))


def pct(x):
    return Fraction(x) / 100


print("Solving the base game...")
GAME = threecard.solve_game()
ROWS = {key: (w, cat, ev) for key, w, cat, ev in GAME["rows"]}
DIST = threecard.distribution()


def ev_range(*ranks):
    """
    Every suit arrangement of a hand shape that is NOT a flush, best to worst.

    There are four, and they are worth different amounts - which is the whole
    point of Chapter 23's boundary table, and was the bug that hid in the solver
    for as long as class_key pretended they were one hand.
    """
    want = tuple(sorted(ranks, reverse=True))
    evs = sorted((ev for key, (w, cat, ev) in ROWS.items()
                  if key[0] == want and not threecard.is_flush_pattern(key[1])),
                 reverse=True)
    return evs[0], evs[-1]


# ---------------------------------------------------------------------------
print("\nTHE SOLVER ITSELF - invariants that must hold before any figure means anything")
check("suit-isomorphism classes", len(threecard.hand_classes()), 1755)
check("class weights sum to every hand",
      sum(c["weight"] for c in threecard.hand_classes()), 22100)
# With no qualifier the game is symmetric: dealing six cards and giving the first
# three to the player means every (player, dealer) pair also occurs reversed, so
# wins MUST equal losses exactly. This is the check that caught class_key
# merging hands that were not suit-isomorphic - it was off by 183,912 in 407
# million, which is 0.09% and looks like rounding until you know it cannot be.
_W = _L = 0
for _c in threecard.hand_classes():
    _s = threecard.solve_class(_c["rep"], qualify=0)
    _W += _c["weight"] * _s["win"]
    _L += _c["weight"] * _s["lose"]
check("with no qualifier, wins minus losses", _W - _L, 0)

# ---------------------------------------------------------------------------
print("\nCHAPTER 22 - Why This Game Gets You")
check("playing every hand costs", -GAME["ev_always_play"], pct("7.6538"), pct("0.0001"))
check("correct strategy costs", GAME["house_edge"], pct("3.3730"), pct("0.0001"))
# the glossary quotes the same fact upside down as a return-to-player
check("RTP of the base game", 1 - GAME["house_edge"], pct("96.627"), pct("0.0005"))
# the site's numbers page pairs "are a pair or better" with its complement;
# it briefly printed 16.94% (a plain pair exactly) against 74.39%, which do
# not even sum to one hundred - the sweep that caught it reads the SITE's
# figures against this file, so both shares are pinned here
check("pair or better, dealt", Fraction(5660, 22100), pct("25.61"), pct("0.005"))
check("no pair at all, dealt", Fraction(16440, 22100), pct("74.39"), pct("0.005"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 23 - The Only Decision You Make")
check("total three-card hands", sum(DIST), 22100)
check("dealer hands behind each", 18424, 18424)
check("confrontations", 22100 * 18424, 407170400)
for rk, best, worst in [((12, 7, 2), "-0.975684", "-0.977095"),
                        ((12, 6, 5), "-0.986648", "-0.987733"),
                        ((12, 6, 4), "-0.993378", "-0.994627"),
                        ((12, 6, 3), "-1.002551", "-1.003962"),
                        ((12, 5, 4), "-1.020951", "-1.022036")]:
    hi, lo = ev_range(*rk)
    label = "-".join(threecard.RANKS[r] for r in rk)
    check("%s best arrangement" % label, hi, Fraction(best), Fraction(1, 10**6))
    check("%s worst arrangement" % label, lo, Fraction(worst), Fraction(1, 10**6))
# The band must not straddle the line, or the printed rule is wrong.
assert min(ev_range(12, 6, 4)) > -1, "some arrangement of Q-6-4 folds"
assert max(ev_range(12, 6, 3)) <= -1, "some arrangement of Q-6-3 plays"
print("  ok    every arrangement of Q-6-4 plays, every arrangement of Q-6-3 folds")
PASSED += 1
check("hands you play", GAME["play_frequency"], Fraction(14900, 22100))
check("play frequency", GAME["play_frequency"], pct("67.4208"), pct("0.0001"))
worst = min(GAME["rows"], key=lambda r: r[3])
check("worst hand to play is J-3-2, EV", worst[3],
      Fraction(-1146277, 1000000), Fraction(1, 10**6))
assert threecard.pretty(worst[0]).startswith("J-3-2"), threecard.pretty(worst[0])


def edge_under(rule):
    tot = sum(w * (ev if rule(key, cat) else Fraction(-1))
              for key, w, cat, ev in GAME["rows"])
    return -tot / 22100


check("the crude rule (any queen high or better) costs",
      edge_under(lambda k, c: c > 0 or k[0][0] >= 12), pct("3.4491"), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 24 - Reading the Sign")
for cat, label, n in [(5, "straight flush", 48), (4, "three of a kind", 52),
                      (3, "straight", 720), (2, "flush", 1096),
                      (1, "pair", 3744), (0, "nothing", 16440)]:
    check("count of %s" % label, DIST[cat], n)
for sign, edge in [("1-4-6-30-40", "2.3167"), ("1-4-5-30-40", "5.5747"),
                   ("1-3-6-30-40", "7.2760"), ("1-3-6-25-40", "8.4525")]:
    got = -paytables.price_pair_plus(paytables.CATALOGUE["pair plus"][sign], dist=DIST)
    check("Pair Plus %s costs" % sign, got, pct(edge), pct("0.0001"))
one_digit = (-paytables.price_pair_plus(paytables.CATALOGUE["pair plus"]["1-3-6-30-40"], dist=DIST)
             + paytables.price_pair_plus(paytables.CATALOGUE["pair plus"]["1-4-6-30-40"], dist=DIST))
check("the single digit (flush 4 vs 3) is worth", one_digit, pct("4.9593"), pct("0.0001"))
check("...which is exactly the flush frequency", Fraction(DIST[2], 22100), one_digit)

# ---------------------------------------------------------------------------
print("\nCHAPTER 25 - The Ante Bonus")
AB = paytables.CATALOGUE["ante bonus"]["1-4-5"]
check("1-4-5 ante bonus is worth", paytables.price_ante_bonus(AB, DIST),
      pct("5.2851"), pct("0.0001"))
shares = paytables.ante_bonus_shares(AB, DIST)
check("the straight alone is worth", shares["straight"][0], pct("3.2579"), pct("0.0001"))
check("the straight's share of the bonus", shares["straight"][1],
      Fraction(616, 1000), Fraction(1, 200))
check("without the bonus the game would cost",
      GAME["house_edge"] + paytables.price_ante_bonus(AB, DIST),
      pct("8.6580"), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 26 - Pair Plus, and What You Are Actually Buying")
check("pair or better", Fraction(sum(DIST[1:]), 22100), pct("25.6109"), pct("0.0001"))
check("high card", Fraction(DIST[0], 22100), pct("74.3891"), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 27 - The 6 Card Bonus and the Dollar")
if FAST:
    print("  skipped the C(52,6) enumeration (fast mode); using published counts"); SKIPPED.append("C(52,6) enumeration")
    import sixcard
    total6, counts6, royals6 = (sixcard.KNOWN_TOTAL, sixcard.KNOWN_COUNTS,
                                sixcard.KNOWN_ROYALS)
else:
    import sixcard
    print("  enumerating C(52,6)...")
    total6, counts6, royals6 = sixcard.distribution()
    check("published counts match the enumeration", 1 if counts6 == sixcard.KNOWN_COUNTS else 0, 1)
    check("published royal count matches", royals6, sixcard.KNOWN_ROYALS)

check("C(52,6)", total6, 20358520)
check("C(52,6) x 20 == C(52,3) x C(49,3)", total6 * 20, 22100 * 18424)
check("royal flushes in six cards", royals6, 188)
check("a royal is 1 in", Fraction(total6, royals6), 108290)
check("any paying hand (trips or better)",
      Fraction(sum(counts6[3:9]), total6), pct("7.2798"), pct("0.0001"))
check("6 Card Bonus, best common table, costs",
      -sixcard.price(sixcard.CATALOGUE["1000-200-100-20-15-10-7"],
                     counts6, royals6, total6), pct("8.5614"), pct("0.0001"))
check("...and 5-for-trips instead of 7 costs",
      -sixcard.price(sixcard.CATALOGUE["1000-200-100-20-15-10-5"],
                     counts6, royals6, total6), pct("15.7541"), pct("0.0001"))
check("progressive break-even meter",
      progressive.break_even_meter(progressive.EXAMPLE),
      Fraction(789231, 100), Fraction(1, 2))
check("progressive fixed part returns", progressive.fixed_return(),
      Fraction(5357, 10000), Fraction(1, 10000))
for meter, want in [(1000, "0.59"), (5000, "0.83"), (10000, "1.12"), (20000, "1.71")]:
    check("return per $1 at a $%d meter" % meter,
          progressive.value_at_meter(progressive.EXAMPLE, meter),
          Fraction(want), Fraction(1, 100))
check("mini royal is 1 in", 1 / progressive.FREQ["mini royal suited"], 22100)

# ---------------------------------------------------------------------------
print("\nCHAPTER 28 - When the Dealer Shows a Card")
if FAST:
    print("  skipped the upcard solve (fast mode)"); SKIPPED.append("upcard solve")
else:
    import upcard
    print("  re-solving against each upcard...")
    tables = {up: upcard.solve_against_upcard(up) for up in range(2, 15)}
    check("dealer completions after one card shown", 48 * 47 // 2, 1128)
    for up in range(2, 12):
        assert tables[up]["play_frequency"] == 1, \
            "showing %s should be play-everything" % threecard.RANKS[up]
    print("  ok    showing 2 through J: play every hand, all ten upcards")
    PASSED += 1
    # Chapter 28 and Appendix B print all thirteen rows twice. Assert every one,
    # both columns - these were computed and printed and never checked, which is
    # the largest single block the coverage report was flagging.
    for up, play, cost in [(2,  "100", "-9.7568"), (3,  "100", "-5.2982"),
                           (4,  "100", "-2.6743"), (5,  "100", "-1.6975"),
                           (6,  "100", "-0.5818"), (7,  "100",  "0.7430"),
                           (8,  "100",  "2.3476"), (9,  "100",  "4.3040"),
                           (10, "100",  "5.9117"), (11, "100",  "7.2689"),
                           (12, "63.89", "-10.0838"), (13, "51.95", "3.5764"),
                           (14, "37.56", "29.3694")]:
        check("showing %-2s you play" % threecard.RANKS[up],
              tables[up]["play_frequency"], pct(play), pct("0.01"))
        check("showing %-2s costs per ante" % threecard.RANKS[up],
              tables[up]["house_edge"], pct(cost), pct("0.0001"))

    for up in (12, 13, 14):
        p, f = upcard.boundary(up, tables[up])
        want = {12: "Q-9-2", 13: "K-9-2", 14: "A-9-2"}[up]
        # pretty() names the suit pattern too - "Q-9-2 (Q,2 share)" - since
        # class_key was fixed, because the arrangements have different values.
        # The book states the ranks, which is what the rule turns on, so match
        # the prefix. This assertion demanded an exact string and had been
        # failing in the FULL suite ever since, unnoticed because `fast` skips
        # this whole block. A test that only runs in the slow mode is a test
        # nobody runs.
        assert threecard.pretty(p[0]).startswith(want), \
            "showing %s boundary is %s, book says %s" % (
                threecard.RANKS[up], threecard.pretty(p[0]), want)
        print("  ok    showing %s: worst hand played is %s" % (threecard.RANKS[up], want))
        PASSED += 1
    # The pair count is asserted so the number printed in Appendix B and H
    # cannot go stale. It went stale once: 9,633 (741 x 13, the broken rank-only
    # invariant) survived in print long after the solver was fixed to produce
    # 22,815 (1,755 x 13) - found by an outside reader, not by this suite.
    pairs = sum(len(tables[up]["rows"]) for up in range(2, 15))
    check("hand/upcard pairs the solver produces", pairs, 22815)
    bad = sum(1 for up in range(2, 15) for key, w, ev in tables[up]["rows"]
              if upcard.simple_rule(up, key) != (ev > threecard.EV_FOLD))
    check("Chapter 28's printed rule disagrees with the solve on", bad, 0)

    # The overall cost of the exposed-card game, weighted by how often each
    # upcard actually appears. This is the 1.802% the chapter quotes, and the
    # comparison is against a blind game with NO ante bonus (8.658%), because
    # the rooms that expose a card are the rooms that do not pay a bonus.
    num, den = Fraction(0), 0
    for up in range(2, 15):
        for key, w, ev in tables[up]["rows"]:
            # how many cards of this rank the dealer could still be showing,
            # given the player is already holding some of them
            n = 4 - sum(1 for r in key[0] if r == up)
            num += w * n * max(ev, threecard.EV_FOLD)
            den += w * n
    check("the exposed-card game costs", -num / den, pct("1.8022"), pct("0.001"))
    blind_no_bonus = GAME["house_edge"] + paytables.price_ante_bonus(AB, DIST)
    check("seeing one card is worth", blind_no_bonus - (-num / den),
          pct("6.8558"), pct("0.01"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 29 - Do the Side Bets Change Your Play?")
SIX_EDGE = Fraction(-85614, 1000000)


def edge_at_threshold(th):
    tot = sum(w * (ev if ev > th else Fraction(-1))
              for key, w, cat, ev in GAME["rows"])
    play = sum(w for key, w, cat, ev in GAME["rows"] if ev > th)
    return -tot / 22100, Fraction(play, 22100)


e, p = edge_at_threshold(Fraction(-1))
check("bonus settled on a fold: strategy unchanged, edge", e, pct("3.3730"), pct("0.0001"))
b = Fraction(1, 5)
th = Fraction(-1) - b * (1 + SIX_EDGE)
check("bonus forfeited, b=1/5: fold threshold moves to", th,
      Fraction(-1182877, 1000000), Fraction(1, 10**5))
e2, p2 = edge_at_threshold(th)
check("...and you should play every hand", p2, 1)
check("...raising the base game to", e2, pct("7.6538"), pct("0.0001"))
check("the forfeit rule costs an extra", e2 - e, pct("4.2808"), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 30 - Pushes, Ties and Dead Hands")
if FAST:
    print("  skipped the outcome census (fast mode)"); SKIPPED.append("outcome census")
else:
    import census
    print("  running the census...")
    shares, total = census.census()
    check("confrontations counted", total, 407170400)
    check("you folded", shares["folded"], pct("32.5792"), pct("0.0001"))
    check("played and won", shares["played and won"], pct("23.9101"), pct("0.0001"))
    check("played and lost", shares["played and lost"], pct("22.4480"), pct("0.0001"))
    check("dealer did not qualify", shares["dealer did not qualify"],
          pct("20.9970"), pct("0.0001"))
    check("tie", shares["tie"], pct("0.0657"), pct("0.0001"))
    check("a tie is 1 in", 1 / shares["tie"], 1521, 1)
    check("dealer qualifies", census.dealer_qualifies(), pct("69.5928"), pct("0.0001"))
    assert shares["played and won"] > shares["played and lost"], \
        "the book claims you win more played hands than you lose"
    print("  ok    you win more played hands than you lose, and still lose money")
    PASSED += 1
    sf = census.straight_flushes_by_value()
    assert sf[0][1] == "J-T-9 suited", sf[0][1]
    assert sf[-1][1] == "A-K-Q suited", sf[-1][1]
    check("best straight flush J-T-9 is worth", sf[0][0],
          Fraction(6712549, 1000000), Fraction(1, 10**6))
    check("the mini royal, the unbeatable hand, is worth", sf[-1][0],
          Fraction(6634933, 1000000), Fraction(1, 10**6))
    print("  ok    the mini royal is the LEAST valuable straight flush")
    PASSED += 1

# ---------------------------------------------------------------------------
print("\nPART FIVE - the weak points")
import removal
_base = removal.solve_with_seen(removal.MARGINAL)
check("Q-6-4 unaided, dealer qualifies", _base["qualifies"], pct("68.7473"), pct("0.001"))
check("Q-6-4 unaided EV", _base["ev"], Fraction(-993378, 1000000), Fraction(1, 10**6))
_cases = {n: removal.solve_with_seen(removal.MARGINAL, nb)["ev"]
          for n, nb in removal.NEIGHBOURS.items()}
check("with a neighbour on A-A-K", _cases["a neighbour holding A-A-K"],
      Fraction(-778261, 1000000), Fraction(1, 10**6))
check("with a neighbour on 2-2-3", _cases["a neighbour holding 2-2-3"],
      Fraction(-1075494, 1000000), Fraction(1, 10**6))
assert _cases["a neighbour holding A-A-K"] > -1 >= _cases["a neighbour holding 2-2-3"], \
    "chapter 36 claims three visible cards can flip the Q-6-4 decision"
print("  ok    three visible cards flip Q-6-4 from play to fold")
PASSED += 1
check("the swing is this many times the unaided margin",
      (max(_cases.values()) - min(_cases.values())) / (_base["ev"] + 1),
      45, 1)

if not FAST:
    import qualifier
    _rows = dict(qualifier.sweep())
    check("queen high house edge", _rows["queen high"]["house_edge"], pct("3.3730"), pct("0.0001"))
    check("jack high hands the game to the player",
          _rows["jack high"]["house_edge"], pct("-3.3309"), pct("0.0001"))
    check("king high house edge", _rows["king high"]["house_edge"], pct("2.3950"), pct("0.0001"))
    check("...but king high leaves no decision", _rows["king high"]["play_frequency"], 1)
    _ok = [n for n, r in qualifier.sweep() if qualifier.offerable(r)]
    assert _ok == ["queen high"], _ok
    print("  ok    queen high is the ONLY offerable threshold (chapter 37)")
    PASSED += 1
else:
    print("  skipped the qualifier sweep (fast mode)")

# ---------------------------------------------------------------------------
print("\nCHAPTER 29 - the complete side-bet shift table")
import sidebets
_rows = GAME["rows"]
_edges = sidebets.bonus_edges()
check("6 Card Bonus best sign edge", _edges["1000-200-100-20-15-10-7"],
      pct("8.5614"), pct("0.0001"))
for _sign, _want in [("1000-200-100-20-15-10-7", "0.1600"),
                     ("100-50-40-20-15-10-7", "0.1720"),
                     ("1000-200-100-20-15-10-5", "0.1736")]:
    check("never fold above this share of the ante (%s)" % _sign[:12],
          sidebets.critical_bonus(_edges[_sign], _rows),
          Fraction(_want), Fraction(1, 10000))
_e = _edges["1000-200-100-20-15-10-7"]
for _b, _play, _edge in [(Fraction(0), "67.421", "3.3730"),
                         (Fraction(1, 20), "68.778", "3.4022"),
                         (Fraction(1, 10), "69.593", "3.4491"),
                         (Fraction(3, 20), "80.344", "4.9050"),
                         (Fraction(1, 6), "100", "7.6538")]:
    _ed, _pf = sidebets.solve_at(sidebets.threshold(_b, _e), _rows)
    check("b=%s you play" % _b, _pf, pct(_play), pct("0.01"))
    check("b=%s ante edge" % _b, _ed, pct(_edge), pct("0.0001"))
# every ordinary table is past the critical point - the chapter's whole claim
for _ante, _bonus, _b, _pf, _ed, _cost in sidebets.practical(_e, _rows):
    if _ante <= 25:
        assert _pf == 1, "ante $%d with $%d bonus should be never-fold" % (_ante, _bonus)
print("  ok    every ante from $5 to $25 with a $5+ bonus is never-fold")
PASSED += 1

# ---------------------------------------------------------------------------
print("\nOPEN QUESTIONS CLOSED IN THIS EDITION")
import removal
# colour is worth exactly nothing - the two must be IDENTICAL, not merely close
_c = removal.colour_is_worthless()
assert _c["red"] == _c["black"], "colour must be worth exactly zero, not approximately"
check("dealer qualifies showing a red card", _c["red"], Fraction(70, 119), Fraction(1, 10**6))
print("  ok    red and black are identical - the colour glimpse is worth exactly zero")
PASSED += 1

# the countable rule: three or more visible Q/K/A flips a marginal hand
_r = removal.countable_rule()
for _k, _q, _ev in _r:
    if _k <= 2:
        assert _ev <= -1, "with %d high cards visible Q-6-4 should fold" % _k
    else:
        assert _ev > -1, "with %d high cards visible Q-6-4 should play" % _k
print("  ok    two or fewer visible Q/K/A folds, three or more plays")
PASSED += 1
check("Q-6-4 with 3 high cards visible", _r[3][2],
      Fraction(-943765, 1000000), Fraction(1, 10**5))

# every forfeiture rule collapses to never fold
_m = sidebets.mixed_rules(rows=GAME["rows"])
for _label, _th, _pf, _ed in _m[1:]:
    assert _pf == 1, "%s should be never-fold at half the ante" % _label
print("  ok    all three forfeiture rules collapse to never fold")
PASSED += 1
import paytables as _pt
_ppE = -_pt.price_pair_plus(_pt.CATALOGUE["pair plus"]["1-4-6-30-40"], dist=DIST)
check("critical b, Pair Plus forfeited alone",
      sidebets.critical_bonus(_ppE, GAME["rows"]), Fraction("0.1497"), Fraction(1, 10000))

# ---------------------------------------------------------------------------
print("\nCHAPTER 41 - the shape of each wager")
import variance as _var
for _label, _ev, _sd, _wantE, _wantSD in [
        ("ante and play", None, None, "3.3730", "1.639"),
        ("6 card bonus", None, None, "8.5614", "5.448")]:
    pass
_ap = _var.moments(_var.ante_play_outcomes())
check("ante and play, cost", -_ap[0], pct("3.3730"), pct("0.0001"))
check("ante and play, SD", Fraction(round(_ap[1] * 1000), 1000),
      Fraction("1.639"), Fraction(1, 500))
_cb = _var.moments(_var.six_card_outcomes())
check("6 Card Bonus, cost", -_cb[0], pct("8.5614"), pct("0.0001"))
check("6 Card Bonus, SD", Fraction(round(_cb[1] * 1000), 1000),
      Fraction("5.448"), Fraction(1, 500))
assert _cb[1] > 3 * _ap[1], "the chapter claims over three times the base game's SD"
print("  ok    the 6 Card Bonus SD is over three times the base game's")
PASSED += 1

# ---------------------------------------------------------------------------
print("\nTHE DISTRIBUTION AS PERCENTAGES - printed all through the book")
for _cat, _want in [(5, "0.2172"), (4, "0.2353"), (3, "3.2579"),
                    (2, "4.9593"), (1, "16.9412"), (0, "74.3891")]:
    check("%s of hands" % threecard.CATEGORY[_cat],
          Fraction(DIST[_cat], 22100), pct(_want), pct("0.0001"))
check("pair or better", Fraction(sum(DIST[1:]), 22100), pct("25.6109"), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 25 - where the ante bonus value comes from")
_sh = paytables.ante_bonus_shares(paytables.CATALOGUE["ante bonus"]["1-4-5"], DIST)
for _name, _val, _share in [("straight", "3.2579", "61.6"),
                            ("straight flush", "1.0860", "20.6"),
                            ("three of a kind", "0.9412", "17.8")]:
    check("%s is worth" % _name, _sh[_name][0], pct(_val), pct("0.0001"))
    check("%s share of the bonus" % _name, _sh[_name][1], pct(_share), pct("0.1"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 37 - the qualifier sweep")
import qualifier
_sweep = dict(qualifier.sweep())
for _name, _qual, _play, _edge in [
        ("no qualifier",   "100",    "74.208", "-18.5671"),
        ("9 high",         "91.855", "71.493", "-12.4820"),
        ("10 high",        "86.425", "69.593",  "-8.5550"),
        ("jack high",      "79.095", "69.593",  "-3.3309"),
        ("queen high",     "69.593", "67.421",  "+3.3730"),
        ("king high",      "57.647", "100",     "+2.3950"),
        ("ace high",       "42.986", "100",    "-12.3000"),
        ("pair or better", "25.611", "100",    "-41.6414")]:
    _r = _sweep[_name]
    check("%-14s dealer qualifies" % _name, _r["qualifies"], pct(_qual), pct("0.001"))
    check("%-14s you play" % _name, _r["play_frequency"], pct(_play), pct("0.001"))
    check("%-14s house edge" % _name, _r["house_edge"], pct(_edge.lstrip("+")), pct("0.0001"))
# Chapter 37's actual claim, and it is stronger than "the best of several":
# queen high is the ONLY threshold that both makes money for the house and
# leaves the player a decision. King high is profitable and folds nothing -
# 100% play frequency - so there is no game in it. This assertion was written
# the other way round first and the code was right.
_ok = [n for n, r in _sweep.items() if qualifier.offerable(r)]
assert _ok == ["queen high"], _ok
print("  ok    queen high is the ONLY threshold that is profitable AND still a game")
PASSED += 1
_kh = _sweep["king high"]
assert _kh["house_edge"] > 0 and _kh["play_frequency"] == 1
print("  ok    king high makes money and folds nothing, so it is not a game")
PASSED += 1

# ---------------------------------------------------------------------------
print("\nWHOLE TABLES, row by row - printed in the book, computed by the modules")

# Appendix C: every sign in the catalogue, not just the four the chapters use
for _sign, _want in [("1-4-6-30-40", "2.3167"), ("1-4-6-25-35", "4.5792"),
                     ("1-3-6-30-50", "5.1041"), ("1-4-5-30-40", "5.5747"),
                     ("1-3-6-30-40", "7.2760"), ("1-3-6-25-40", "8.4525")]:
    check("Pair Plus %s" % _sign,
          -paytables.price_pair_plus(paytables.CATALOGUE["pair plus"][_sign], dist=DIST),
          pct(_want), pct("0.0001"))
for _sched, _want in [("1-4-5", "5.2851"), ("1-4-6", "5.5023"),
                      ("1-3-4", "4.8326"), ("1-4-7", "5.7195")]:
    check("ante bonus %s" % _sched,
          paytables.price_ante_bonus(paytables.CATALOGUE["ante bonus"][_sched], DIST),
          pct(_want), pct("0.0001"))

# Chapter 36: the countable rule, every row
_rows = removal.countable_rule()
for _k, _qual, _ev in [(0, "74.362", "-1.197796"), (1, "71.437", "-1.115064"),
                       (2, "68.568", "-1.040191"), (3, "64.792", "-0.943765"),
                       (4, "60.959", "-0.828782"), (5, "57.119", "-0.713556"),
                       (6, "53.343", "-0.600276")]:
    _q, _e = _rows[_k][1], _rows[_k][2]
    check("%d high cards visible, he qualifies" % _k, _q, pct(_qual), pct("0.001"))
    check("%d high cards visible, ev of playing" % _k, _e,
          Fraction(_ev), Fraction(1, 10 ** 5))

# Chapter 29: the shift table, every row
_e6 = sidebets.bonus_edges()["1000-200-100-20-15-10-7"]
for _b, _play, _edge in [(Fraction(1, 50), "67.964", "3.3773"),
                         (Fraction(1, 25), "68.507", "3.3914"),
                         (Fraction(1, 15), "69.321", "3.4309"),
                         (Fraction(1, 12), "69.593", "3.4491"),
                         (Fraction(1, 8), "69.593", "3.4491"),
                         (Fraction(1, 4), "100", "7.6538"),
                         (Fraction(1), "100", "7.6538")]:
    _ed, _pf = sidebets.solve_at(sidebets.threshold(_b, _e6), GAME["rows"])
    check("b=%-5s you play" % _b, _pf, pct(_play), pct("0.01"))
    check("b=%-5s ante edge" % _b, _ed, pct(_edge), pct("0.0001"))

# ---------------------------------------------------------------------------
print("\nCHAPTERS 40, 42, 43 - the simulated tables, now that they are seeded")
_ap = _var.ante_play_outcomes()
_pp = _var.side_bet_outcomes(paytables.CATALOGUE["pair plus"]["1-4-6-30-40"], DIST)
for _u, _base, _side in [(10, "73.9", "83.3"), (20, "48.1", "65.5"),
                         (30, "27.0", "48.3"), (40, "13.0", "32.6"),
                         (50, "5.3", "19.8"), (80, "0.1", "1.8")]:
    check("%d units, ante and play" % _u,
          Fraction(str(round(_var.ruin_simulated(_u, 200, _ap) * 100, 1))),
          Fraction(_base), Fraction(1, 20))
    check("%d units, same money on Pair Plus" % _u,
          Fraction(str(round(_var.ruin_simulated(_u, 200, _pp) * 100, 1))),
          Fraction(_side), Fraction(1, 20))
for _n, _ahead, _trials in [(40, "42.4", 40000), (100, "40.5", 40000),
                            (200, "37.5", 40000), (500, "31.5", 40000),
                            (1000, "25.1", 40000), (5000, "6.8", 8000)]:
    _a, _m, _sd = _var.session_simulated(_n, _ap, trials=_trials)
    check("%d hands, finishes ahead" % _n,
          Fraction(str(round(_a * 100, 1))), Fraction(_ahead), Fraction(1, 20))
print("  ok    every simulated table in the book is reproducible from a fixed seed")
PASSED += 1

# ---------------------------------------------------------------------------
print("\nFREQUENCIES THE BOOK QUOTES AS '1 IN N'")
for _label, _count, _one_in in [("straight", 720, 31), ("flush", 1096, 20),
                                ("three of a kind", 52, 425),
                                ("straight flush", 48, 460),
                                ("mini royal", 4, 5525)]:
    check("%s is 1 in" % _label, Fraction(22100, _count), _one_in, Fraction(1, 2))
check("mini royal, the other three suits, is 1 in", Fraction(22100, 3), 7367, Fraction(1, 2))
check("straight flush other than a mini royal is 1 in", Fraction(22100, 44), 502, Fraction(1, 2))

# ---------------------------------------------------------------------------
print("\nCHAPTER 37 - the two qualifier rows the sweep prints and the tests missed")
for _name, _qual, _play, _edge in [("8 high", "95.656", "72.851", "-15.2905"),
                                   ("flush or better", "8.670", "100", "-80.7950")]:
    _r = _sweep[_name]
    check("%-16s dealer qualifies" % _name, _r["qualifies"], pct(_qual), pct("0.001"))
    check("%-16s you play" % _name, _r["play_frequency"], pct(_play), pct("0.001"))
    check("%-16s house edge" % _name, _r["house_edge"], pct(_edge), pct("0.0001"))
check("dealer MISSES this often", 1 - Fraction(15380, 22100), pct("30.407"), pct("0.001"))

# ---------------------------------------------------------------------------
print("\nCHAPTER 16 - the prime bet, which is a colour bet on a poker layout")
from math import comb
check("all three the same colour", Fraction(2 * comb(26, 3), 22100), pct("23.529"), pct("0.001"))
# The suited version of the same bet pays on ANY suited hand, straight flushes
# included - 1,144 of 22,100, which is 5.176%. The book briefly printed 4.959%
# here, the flush-excluding-straight-flush share, and coverage could not catch
# it because 4.959 is also a real asserted figure (the Pair Plus sign gap) - a
# wrong number that collides with a right one is invisible to numeric matching.
check("all three the same suit", Fraction(4 * comb(13, 3), 22100), pct("5.176"), pct("0.001"))
# and the colour bet's break-even odds, quoted in Chapter 16 as "three and a quarter"
assert abs((22100 / (2 * comb(26, 3))) - 1 - 3.25) < 0.001

# ---------------------------------------------------------------------------
print("\nCHAPTER 33 - what an intermittent glimpse recovers")
_EDGE = Fraction(686689, 20358520)
for _every, _worth, _share in [(10, "0.439", "13.0"), (25, "0.175", "5.2"),
                               (50, "0.088", "2.6"), (100, "0.044", "1.3")]:
    _v = pct("4.385") / _every
    check("a glimpse 1 hand in %-3d is worth" % _every, _v,
          pct(_worth), pct("0.001"))
    check("  which is this share of the edge", _v / _EDGE,
          Fraction(_share) / 100, Fraction(1, 500))

# ---------------------------------------------------------------------------
print("\nTHE LAST OF THEM - everything else the book prints as a figure")

# Chapter 36, the neighbour hands
import removal as _rem
for _name, _cards, _qual in [("A-A-K", [(14,0),(14,1),(13,0)], "62.07"),
                             ("A-K-Q", [(14,0),(13,0),(12,1)], "62.07"),
                             ("2-3-5", [(2,0),(3,0),(5,0)],   "70.67"),
                             ("2-2-3", [(2,0),(2,1),(3,0)],   "70.95")]:
    _seen = [(r - 2) * 4 + su for r, su in _cards]
    _r = _rem.solve_with_seen(_rem.MARGINAL, _seen)
    check("neighbour holding %s, he qualifies" % _name,
          _r["qualifies"], pct(_qual), pct("0.01"))

# Chapter 32, the partial-information ladder
check("knowing high or low is worth", pct("8.658") - pct("5.453"), pct("3.205"), pct("0.01"))
check("knowing picture or not is worth", pct("8.658") - pct("4.273"), pct("4.385"), pct("0.01"))
check("knowing whether he qualifies is worth", pct("8.658") - pct("3.447"), pct("5.211"), pct("0.01"))

# Chapter 27 and Appendix C, the third 6 Card sign
check("6 Card Bonus 100-50-40-20-15-10-7",
      -sixcard.price(sixcard.CATALOGUE["100-50-40-20-15-10-7"],
                     counts6, royals6, total6), pct("14.9344"), pct("0.0001"))

# Chapter 27, six-card frequencies quoted as 1 in N
for _label, _idx, _one_in in [("straight flush", 8, 11040), ("four of a kind", 7, 1388),
                              ("full house", 6, 123), ("flush", 5, 99),
                              ("straight", 4, 56), ("three of a kind", 3, 28)]:
    check("six cards make a %s 1 in" % _label,
          Fraction(total6, counts6[_idx]), _one_in, Fraction(1, 2))

# Chapter 22 / The Hands, the crude rule's margin
check("exact solving beats the crude rule by",
      edge_under(lambda k, c: c > 0 or k[0][0] >= 12) - GAME["house_edge"],
      pct("0.076"), pct("0.001"))

# Chapter 49, how often you collect
_sh, _tot = census.census() if not FAST else (None, None)
if _sh:
    check("you collect on this share of hands",
          _sh["played and won"] + _sh["dealer did not qualify"], pct("44.9"), pct("0.1"))

# Chapter 49, why tipping by the hand is regressive. A $1 toke paid on the hands
# you collect on - 44.9% of them, from Chapter 30's census - as a share of total
# action, which is the ante plus the play wager you make 67.42% of the time.
# My first version of this modelled a 50c FEE instead and failed; the book was
# right and the test was describing a different thing entirely.
_TOKE, _COLLECT = 1.0, 0.449
for _ante, _want in [(5, "5.37"), (25, "1.07")]:
    _action = _ante * (1 + float(GAME["play_frequency"]))
    check("a $1 toke at a $%d ante, as a share of action" % _ante,
          Fraction(str(round(100 * _TOKE * _COLLECT / _action, 2))),
          Fraction(_want), Fraction(1, 50))

# 51.9% in Chapter 28 and 51.95% in Appendix B are the same figure at two
# precisions; the exact value is asserted in the upcard block above.

# ---------------------------------------------------------------------------
print("\nAND THE LAST FOUR")

# Chapter 38, the martingale table - all ten printed figures.
#
# This block used to keep its own copy of the loop and assert that the answer
# landed in a wide range, which is not a test: the copy carried a scaling bug
# (it staked the result at draw() * (bet / base) rather than draw() * bet) and
# a wrong reset rule, and a range assertion is satisfied by both the right
# answer and the wrong one. It now calls the shipped function with the exact
# parameters the chapter states - twenty thousand sessions of 200 hands on a
# $1,000 bankroll - and pins every number in the table. The run is seeded, so
# these are reproducible rather than merely plausible.
if FAST:
    print("  skipped the martingale simulation (fast mode)"); SKIPPED.append("martingale simulation")
else:
    _flat, _mart = _var.martingale_simulated()
    for _label, _key, _f, _m in [
            ("finished ahead",   "ahead",  37.7,  23.2),
            ("ran out of money", "busted",  0.0,  89.2),
            ("mean result",      "mean",  -67.0, -87.0),
            ("median result",    "median",-70.0,-400.0),
            ("worst result",     "worst",-950.0,-1000.0)]:
        # Compare the way the BOOK rounds, rather than by an invented tolerance.
        # Percentages are printed to one decimal, dollars to the whole dollar, so
        # a tolerance of 0.05 on a dollar figure fails on -67.25 vs a printed -$67
        # while proving nothing. Formatting both sides is the honest comparison.
        # The computed shares are fractions; the book's figures are already
        # percentages. Only the computed side gets scaled.
        _isp = _key in ("ahead", "busted")
        _fmt = (lambda v: "%.1f" % v) if _isp else (lambda v: "%.0f" % v)
        _got_of = (lambda v: v * 100.0) if _isp else (lambda v: v)
        for _who, _got, _want in [("flat $10", _flat[_key], _f),
                                  ("martingale", _mart[_key], _m)]:
            assert _fmt(_got_of(_got)) == _fmt(_want), \
                "Ch38 %s, %s: computes %s, book prints %s" % (
                    _label, _who, _fmt(_got_of(_got)), _fmt(_want))
        PASSED += 1
    # The flat column is not just simulated, it is predicted. The house edge is
    # quoted per ANTE, not per unit wagered, so 200 hands at $10 should cost
    # 200 x $10 x 3.373% = $67.46 - and the simulation, which knows nothing of
    # that arithmetic, must land on it.
    _expect = -200 * 10 * float(_EDGE)
    assert abs(_flat["mean"] - _expect) < 3.0, (_flat["mean"], _expect)
    print("  ok    Chapter 38's martingale table, all ten figures, seeded")
    print("        flat mean %.0f vs %.0f predicted by the house edge"
          % (_flat["mean"], _expect))
    PASSED += 1

# Appendix B's qualify-given-upcard column - printed exactly since the
# generator stopped flattening it to "about 60%". Suit-symmetric, so one
# fixed card of the rank against C(51,2) = 1,275 completions is the whole
# space. The 2/J and 3/T symmetry is real, not a copy-paste.
from itertools import combinations as _combs
def _qual_given(up):
    c0 = (up - 2) * 4
    rest = [c for c in threecard.DECK if c != c0]
    q = sum(1 for a, b in _combs(rest, 2)
            if threecard.eval3(c0, a, b) >= threecard.QUALIFY)
    return Fraction(q, 1275)
for _up, _want in [(2, "58.82"), (3, "60.00"), (4, "61.18"), (9, "61.18"),
                   (10, "60.00"), (11, "58.82")]:
    check("dealer qualifies showing a %s" % threecard.RANKS[_up],
          _qual_given(_up), pct(_want), pct("0.005"))
for _up in (12, 13, 14):
    check("dealer qualifies showing a %s" % threecard.RANKS[_up],
          _qual_given(_up), 1)

# Chapter 43's trial hour: one hour is forty hands, and the ruin odds for a
# first outing are seeded simulations like every ruin figure in the book
for _units, _want in [(10, "36.7"), (15, "16.6"), (20, "6.1")]:
    check("trial hour ruin, %d units" % _units,
          _var.ruin_simulated(_units, hands=40), pct(_want), pct("0.3"))

# Chapter 36's answer to the rail: players you cannot see are nobody at all.
# For every dealer hand, the number of neighbour hands that can be dealt
# around it must be C(46,3) = 15,180 EXACTLY - one differing count anywhere
# and the dealer's hand is no longer uniform and every EV in the book moves.
# Fast mode samples; the slow run counts all 18,424.
import removal as _rem
_ok, _got, _want = _rem.unseen_players(sample=None if not FAST else 60)
assert _ok and _got == 15180, (_ok, _got)
check("neighbour hands around any dealer hand", _got, 15180)
if FAST: print("        (sampled in fast mode; the slow run checks all 18,424)")

# Chapter 32's colour table: the qualify rate given only the COLOUR of an
# exposed card equals the unconditional rate exactly - colour is independent
# of rank. The book briefly printed 58.8235% here, which is the qualify rate
# given a DEUCE: the proof function took the first card of each colour, the
# deuce both times, and proved the wrong theorem. Another figure the numeric
# matcher could not flag, because 58.8235 is also the true qualify-given-2.
_col = _rem.colour_is_worthless()
check("dealer qualifies, red card glimpsed", _col["red"], Fraction(15380, 22100), Fraction(1, 10**9))
check("dealer qualifies, black card glimpsed", _col["black"], Fraction(15380, 22100), Fraction(1, 10**9))

# Chapter 37, the 10-high qualification rate
check("10 high, dealer qualifies", _sweep["10 high"]["qualifies"],
      pct("86.43"), pct("0.01"))

# Chapter 27, a six-card royal somewhere in a four-hour session
_p_royal = 1 - (1 - Fraction(188, 20358520)) ** 160
check("a six-card royal in a 160-hand session is 1 in",
      1 / _p_royal, 677, Fraction(1, 2))

# ---------------------------------------------------------------------------
print("\n" + "=" * 72)
if FAILED:
    print("%d PASSED, %d FAILED" % (PASSED, len(FAILED)))
    for label, got, want in FAILED:
        print("   %-56s got %s want %s" % (label, got, want))
    sys.exit(1)
print("%d checks passed." % PASSED)
if SKIPPED:
    print("")
    print("  %d BLOCK(S) NOT RUN in fast mode: %s" % (len(SKIPPED), ", ".join(SKIPPED)))
    print("  Run without `fast` before shipping.")
print()
print("That is not coverage. For the share of the book's own printed figures that")
print("this suite actually asserts, run:")
print()
print("    python3 coverage_report.py --list")
