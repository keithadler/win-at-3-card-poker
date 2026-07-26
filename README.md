# The reference implementation

**Win at 3 Card Poker** by Keith Adler
**Book, free Simulator and errata: https://winat3card.com**
MIT licensed - see `LICENSE`.

Every figure in *Win at 3 Card Poker* is produced by counting, not by simulation.
This is the code that does the counting, published so the numbers can be audited
rather than taken on trust.

**This is not the Simulator.** The Simulator is the website, it is not open
source, and none of it is here. What is here is a plain, standalone
reimplementation of the arithmetic, written to be read.

## Why it exists twice

The Simulator runs its own solver in JavaScript. This one is in Python, written
independently. **A figure only appears in the book when the two agree exactly** -
and you can check that claim yourself rather than taking it:

**Both are run from this `research/` directory**, not from the repository root:

    cd research
    node crosscheck.mjs             # the JavaScript solver
    python3 python/crosscheck.py    # the Python one

They must match to ten decimal places.

    classes            1755
    weightsSum         22100
    houseEdge          0.0337298094
    playFrequency      0.6742081448
    neverFolding       0.0765379409
    dealerQualifies    0.6959276018

**That claim was false for a while and nobody noticed.** `threecard.py` was fixed
when its class key turned out to merge hands that are not the same hand;
`solve.mjs` still carried the identical mistake, so the two disagreed and the
cross-check had never been run. Two implementations that are never compared are
one implementation and a comment. Hence the two scripts above.

That is not belt and braces for its own sake. It has already caught a real
mistake: this implementation printed the play/fold boundary as `K-7-5` while
computing the identical expected values, because a rank-lookup string was one
character short and silently renamed every hand one rank too high. The arithmetic
was right and the labels were wrong - which is precisely the kind of error a
single implementation never reveals.

## Running it

Python 3, standard library only. No numpy, no dependencies, no install.

    cd python
    python3 threecard.py

About forty seconds, and it prints every headline figure in the book:

    distribution              48 / 52 / 720 / 1,096 / 3,744 / 16,440 of 22,100
    dealer qualifies          769/1105 = 69.5928%
    you should play           67.4208%
    EV playing correctly      -0.033730
    EV never folding          -0.076538
    house edge on the ante    3.3730%
    the boundary              Q-6-4 plays at -18325/18424
                              Q-6-3 folds at -18497/18424

Results are exact fractions throughout. `-18325/18424` is the answer;
`-0.994627` is that answer rounded for print.

**Which convention every figure uses.** House edge here is always quoted as a
percentage **of the ante posted**, with the 1-4-5 ante bonus included, under
correct play. That is the convention the book uses everywhere and it is stated on
every page that carries a figure. It is *not* the element of risk - the same game
measured against total money wagered, ante plus play - which is a smaller number
for the identical game because the denominator is larger. This repository does
not quote element-of-risk figures anywhere; if you are comparing against another
source, check which of the two it is using before concluding anybody is wrong.

**And two different confrontation counts appear, on purpose:**

    407,170,400   every (player hand, dealer hand) pairing that exists
    32,334,120    the pairings this program actually walks, after suit
                  isomorphism collapses 22,100 player hands to 1,755 classes

The first is the size of the problem. The second is the size of the computation.
They are both correct and they are not the same quantity.

## The method

Suit isomorphism. Only **1,755** of the 22,100 hands are distinct once you notice
the suits have no names - what matters is the ranks plus which cards share a
suit. Each class is solved against every dealer hand that can follow it, then
weighted:

    1,755 classes x C(49,3) = 1,755 x 18,424 = 32,334,120 confrontations

And an identity worth knowing, because it means one pass answers two questions:

    C(52,3) x C(49,3) = C(52,6) x 20 = 407,170,400

Dealing three to you and three to the dealer, and dealing six and splitting them
twenty ways, are the same thing counted differently. So the same enumeration that
solves ante-and-play also produces the entire 6 Card Bonus distribution, and the
two cannot disagree.

## The files

| file | what it settles | status |
|---|---|---|
| `threecard.py` | evaluators, the distribution, the solve, the boundary | **runs** |
| `sixcard.py` | the C(52,6) enumeration and the 6 Card Bonus | **runs** |
| `paytables.py` | every Pair Plus / ante bonus / 6 Card sign, priced | **runs** |
| `upcard.py` | strategy against each of the 13 exposed dealer cards | **runs** |
| `progressive.py` | the meter at which the dollar bet turns | **runs** |
| `census.py` | what actually happens, over all 407,170,400 confrontations | **runs** |
| `sidebets.py` | whether a live side bet moves the play/fold line | **runs** |
| `test_book.py` | every figure printed in the book, asserted | **runs** |
| `qualifier.py` | the game re-solved at every qualification threshold | **runs** |
| `variance.py` | standard deviation and risk of ruin per wager | **runs** |
| `removal.py` | card removal effects at a full table | **runs** |
| `shuffle.py` | what survives a short riffle | **runs** |

Every module is now implemented. Nothing in the book quotes a figure from a file
that has not been written and checked.

Two of them are labelled **experimental model** rather than proven enumeration.
`shuffle.py` samples, because the space of shuffles cannot be walked, and it
models a human riffle, which is a model of a person. `removal.py` enumerates
exactly, but the question it answers - what the cards imply - is not the useful
question, which is what a player can actually see and act on in time.

## Licence

**MIT.** See `LICENSE`. Use it, check it, lift it, argue with it.

## Running everything

Everything below is run from `research/python`, so start there:

    cd research/python
    python3 threecard.py          the headline figures, about 40 seconds
    python3 test_book.py fast     the assertions, skipping the two 20M-set walks
    python3 test_book.py          all of them, about 10 minutes
    python3 coverage_report.py    how much of the book this suite actually checks

Every module runs standalone and prints what it computes:

    threecard  sixcard  paytables  progressive  qualifier
    removal    shuffle  sidebets   census       variance   upcard

No arguments, no configuration, no network. `qualifier.py` re-solves the whole
game at ten thresholds and takes a few minutes; `upcard.py` is the long one.

## The book is under test

`test_book.py` is the file that matters. Every number printed in the book is
asserted there against the code that produces it, labelled with the chapter it
defends:

    python3 test_book.py           everything (~10 minutes)
    python3 test_book.py fast      skip the two 20M-set enumerations

    290 checks passed.

**Assertion count is not the same as coverage**, and conflating the two is exactly
the sort of thing this book is about. `coverage_report.py` answers the harder
question - of every distinct figure PRINTED in the book, how many does the suite
actually assert?

    distinct figures printed in the book : 216
    quoted from external sources         :   5  (excluded)
    in scope for this repository         : 211

    asserted exactly                     : 185
    a rounding of an asserted figure     :  26
    ---------------------------------------
    PINNED (cannot change without a test failing) : 211
    not pinned                           :   0
    coverage                             : 100.0%

### What that number does and does not mean

**Every figure in the book is computed by this code.** Nothing is quoted from
another source except the five comparison edges in Chapter 45, which the book
says plainly it does not vouch for. Those are excluded from the denominator
rather than counted as failures, and they are the only exclusions.

Coverage measures something narrower and more useful: **how many printed figures
are pinned by an explicit assertion**, so that changing the solver breaks a test
rather than quietly changing the book. It is now every one of them. Edit the
solver and the book's own numbers stop agreeing with it, loudly.

A **rounding** counts as pinned and is reported on its own line rather than
folded in silently: the book prints 3.4% where the test asserts 3.3730%, and
nobody can change the solver without that test failing. Counting it as a gap
would measure formatting rather than coverage; hiding it in the headline would
overstate the case. It gets its own line so a reader can judge.

The simulated figures - risk of ruin, session swing, the martingale run - are
pinned too, because they are **seeded**. That was not true until recently, and
the consequence was worse than a coverage number: the book printed the same
risk-of-ruin table in a chapter and in Appendix D from two separate unseeded
runs, and the two disagreed. Neither could be reproduced, so neither could be
checked. `variance.py` seeds everything now.

Getting the last stretch to 100% was worth the trouble mostly for what it turned
up on the way. Chapter 38's martingale table had been printed from a run nobody
could reproduce, and reproducing it exposed two errors in the simulation behind
it - a wrongly scaled result and a bankroll check that ignored the play wager,
which between them let a $1,000 bankroll report a worst session of -$3,560.
The unpinned figures were not the ones I was confident about. They rarely are.

**Run the slow suite before shipping.** `fast` skips the C(52,6) walk, the
exposed-card solve and the census, and it now says so at the end rather than
letting you assume everything ran. An assertion in one of those blocks failed
unnoticed for days because every routine run was a fast one.

If a chapter is edited and a figure drifts, this fails. If the solver is edited
and a figure drifts, this fails. Prose and arithmetic cannot come apart quietly,
which is the failure mode that worries me most in a book of this kind.

It has already earned its place twice.

**The strategy rule in Chapter 28 is checked, not asserted.** The chapter claims
that against an exposed queen, king or ace you should play any pair or better,
play if your top card beats his, and play a matching top card with a nine or
better. `upcard.simple_rule()` is that sentence written as code, and the test
runs it against all 22,815 hand/upcard pairs the solver produces. It agrees on
every one. Had the printed rule been an approximation, this would say so.

**And the exposed-card solve was wrong the first time.** Suit-isomorphic class
representatives are safe for the blind game and are not safe here: a
representative holding the queen of spades leaves a different set of queens
available to the dealer than one holding the queen of hearts. The first version
picked one representative and produced boundary values off in the third decimal
place - small enough to look right, large enough to move marginal hands across
the line. `upcard.py` now averages over every specific card of that rank, and
says so at the top of the file.

## Proven enumeration, or experimental model

Every module says which it is, at the top.

**Proven enumeration** means the whole state space was counted. The answer is not
an estimate and running it again returns the same digits.

**Experimental model** means assumptions were made - about how a shuffle behaves,
or what a player can observe and act on. The arithmetic is still exact; what it
is arithmetic *about* is a model, and models can be wrong.

Keeping those apart is the whole point. A book that presents both with equal
confidence cannot be trusted on either.

---

## What this is not

**Nothing here beats the house edge, and nothing here claims to.** This is an
enumeration of a casino game, not a system. The whole point of the exercise is
that the edge is real, permanent, and survives every correct decision - what
correct decisions change is how much of it you pay.

It is not gambling advice. It is arithmetic about a game, published so the
arithmetic can be checked.

If gambling has stopped being entertainment, help is free and confidential. In
the United States, call or text **1-800-GAMBLER** or visit
[ncpgambling.org](https://www.ncpgambling.org). Most other jurisdictions have an
equivalent.

## Trademarks

Three Card Poker(R) (U.S. Reg. No. 4,109,825) and Pair Plus(R) (U.S. Reg. No.
4,478,465) are registered trademarks of Light & Wonder, Inc. This repository
and the book it belongs to are independent work: not affiliated with, endorsed
by, sponsored by or licensed by Light & Wonder, Inc. or by any casino. The
marks appear here only to name the game whose mathematics this code computes,
and the mathematics belongs to nobody.

## Contributing

Corrections are more welcome than compliments. If a figure here disagrees with
one you have computed, that is worth an issue - and if you are right, it is worth
a correction in the next printing of the book.

The one thing to know before opening a pull request: **every figure in the book
is asserted in `python/test_book.py`.** Changing a result without changing its
assertion will fail the suite, which is the intended behaviour.
