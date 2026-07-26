/* The solve.  Everything the book quotes about ante-and-play comes from here.
 *
 * Method: suit isomorphism.  Only 1,755 of the 22,100 hands are distinct once you
 * notice that the suits have no names - what matters is the ranks plus which
 * cards share a suit.  Each class is solved once against every dealer hand that
 * can follow it, then weighted by how many real hands it stands for.
 *
 *     1,755 classes  x  C(49,3) = 18,424  =  32,334,120 confrontations
 *
 * Nothing is sampled.  Run it twice and it prints the same digits.
 
  ---------------------------------------------------------------------
  Part of the reference implementation for WIN AT 3 CARD POKER by Keith
  Adler. Book, free Simulator and errata: https://winat3cardpoker.com
  MIT licence. See README.md for what this does and does not prove.
*/
import { eval3, eval6, combinations, DECK, RANK, SUIT, CAT3, QUALIFY, RANK_CH } from './deck.mjs';

/** A COMPLETE suit-isomorphism key: ranks high to low, plus the pattern of which
 *  cards share a suit, with suits relabelled canonically.
 *
 *  This used to be `ranks + (all three same suit ? F : X)`, which is wrong, and
 *  wrong in the same way threecard.py was wrong until it was fixed. It merges
 *  four hands that are not the same hand:
 *
 *      Q-6-4, all three suits different    ev -0.99337820
 *      Q-6-4, the Q and the 6 sharing      ev -0.99392097
 *      Q-6-4, the Q and the 4 sharing      ev -0.99413808
 *      Q-6-4, the 6 and the 4 sharing      ev -0.99462657
 *
 *  They differ because which two of your cards share a suit decides which of the
 *  dealer's flushes you are blocking. 1,755 classes, not 741.
 *
 *  This file is the INDEPENDENT check on the Python. It stopped being independent
 *  the moment it carried the same mistake, which is the argument for actually
 *  running both rather than trusting that two implementations exist.
 */
export function classKey(c0, c1, c2) {
  const cards = [[RANK(c0), SUIT(c0)], [RANK(c1), SUIT(c1)], [RANK(c2), SUIT(c2)]];
  const perms = [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
  let best = null;
  for (const p of perms) {
    const o = p.map(i => cards[i]);
    if (!(o[0][0] >= o[1][0] && o[1][0] >= o[2][0])) continue;   // ranks high to low
    const seen = new Map();
    const pat = o.map(([, s]) => {
      if (!seen.has(s)) seen.set(s, seen.size);
      return seen.get(s);
    });
    // equal ranks can be ordered two ways; take the smaller key so it is unique
    const cand = o.map(([r]) => r).join('.') + '|' + pat.join('');
    if (best === null || cand < best) best = cand;
  }
  return best;
}

/** Group all 22,100 hands into suit-distinct classes. */
export function classes() {
  const map = new Map();
  for (const h of combinations(DECK, 3)) {
    const k = classKey(...h);
    const got = map.get(k);
    if (got) got.w++;
    else map.set(k, { key: k, w: 1, rep: h, score: eval3(...h) });
  }
  return [...map.values()];
}

/**
 * Solve one class against every dealer hand that can follow it.
 * qualify: the dealer's minimum qualifying score (default queen high).
 */
export function solveClass(rep, qualify = QUALIFY) {
  const ps = eval3(...rep);
  const gone = new Uint8Array(52);
  for (const c of rep) gone[c] = 1;
  const rest = DECK.filter(c => !gone[c]);

  let tot = 0, qual = 0, win = 0, lose = 0, tie = 0;
  const six = new Int32Array(11);

  const n = rest.length;
  for (let i = 0; i < n - 2; i++)
    for (let j = i + 1; j < n - 1; j++)
      for (let k = j + 1; k < n; k++) {
        const a = rest[i], b = rest[j], c = rest[k];
        const ds = eval3(a, b, c);
        tot++;
        if (ds >= qualify) {
          qual++;
          if (ps > ds) win++; else if (ps < ds) lose++; else tie++;
        }
        six[eval6([rep[0], rep[1], rep[2], a, b, c])]++;
      }
  return { ps, cat: ps >>> 20, tot, qual, win, lose, tie, six };
}

/** Expected value of playing, per unit of ante, given an ante-bonus schedule. */
export function evPlay(s, anteBonus) {
  const bonus = anteBonus[s.cat] || 0;
  return bonus + ((s.tot - s.qual) + s.win * 2 - s.lose * 2) / s.tot;
}

export const ANTE_1_4_5 = { 3: 1, 4: 4, 5: 5 };
export const EV_FOLD = -1;

/** The whole game, solved. */
export function solveGame({ anteBonus = ANTE_1_4_5, qualify = QUALIFY } = {}) {
  const cls = classes();
  let hands = 0, evOpt = 0, evAlways = 0, playW = 0, qualW = 0;
  const dist3 = new Array(6).fill(0);
  const dist6 = new Int32Array(11);
  const rows = [];

  for (const c of cls) {
    const s = solveClass(c.rep, qualify);
    const ev = evPlay(s, anteBonus);
    const best = Math.max(ev, EV_FOLD);
    hands += c.w;
    evOpt += c.w * best;
    evAlways += c.w * ev;
    if (ev >= EV_FOLD) playW += c.w;
    qualW += c.w * (s.qual / s.tot);
    dist3[s.cat] += c.w;
    for (let i = 1; i <= 10; i++) dist6[i] += c.w * s.six[i];
    rows.push({ key: c.key, w: c.w, cat: s.cat, ev, play: ev >= EV_FOLD });
  }

  return {
    hands, rows, dist3, dist6,
    evOptimal: evOpt / hands,
    evAlwaysPlay: evAlways / hands,
    playFrequency: playW / hands,
    qualifyRate: qualW / hands,
    houseEdge: -(evOpt / hands),
  };
}

/** "Q-6-4", "Q-6-4 suited", or "Q-6-4 (Q,6 share)" - the suit pattern matters to
 *  the expected value, so it has to survive into the label. */
export function prettyKey(key) {
  const [ranks, pat] = key.split('|');
  const r = ranks.split('.').map(Number);
  const label = r.map(x => RANK_CH[x]).join('-');
  if (pat === '000') return label + ' suited';
  if (new Set(pat).size === 3) return label;
  const shared = r.filter((_, i) => pat.split('').filter(c => c === pat[i]).length > 1);
  return `${label} (${shared.map(x => RANK_CH[x]).join(',')} share)`;
}
