/* crosscheck.mjs - run the JavaScript solver and print the figures the Python
 * one asserts, so the two can be compared without either being trusted.
 *
 * The book says a figure only appears when the two implementations agree. That
 * claim was FALSE for a while and nobody noticed: solve.mjs still carried the
 * incomplete class key that threecard.py had already been fixed for, so the two
 * disagreed and the cross-check was never run. Two implementations that are
 * never compared are one implementation and a comment.
 *
 *  Run BOTH from the research/ directory - not from the repository root:
 *
 *     cd research
 *     node crosscheck.mjs
 *     python3 python/crosscheck.py
 *
 * ---------------------------------------------------------------------
 * Part of the reference implementation for WIN AT 3 CARD POKER by Keith
 * Adler. Book, free Simulator and errata: https://winat3cardpoker.com
 * MIT licence. See README.md for what this does and does not prove.
 */
import { classes, solveGame } from './solve.mjs';

const cls = classes();
const r = solveGame();
const out = {
  classes: cls.length,
  weightsSum: cls.reduce((a, c) => a + c.w, 0),
  houseEdge: r.houseEdge,
  playFrequency: r.playFrequency,
  neverFolding: -r.evAlwaysPlay,
  dealerQualifies: r.qualifyRate,
};
for (const [k, v] of Object.entries(out)) {
  console.log(k.padEnd(18), typeof v === 'number' && !Number.isInteger(v) ? v.toFixed(10) : v);
}
