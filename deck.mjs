/* Cards, and the two evaluators everything else is built on.
 *
 * A card is 0..51.  rank = (id >> 2) + 2  ->  2..14        suit = id & 3
 * Suits are ordered spade, heart, diamond, club; only equality ever matters.
 *
 * A hand's strength is packed into one integer as  category << 20 | tiebreak
 * so that two hands can be compared with a single <, which matters when you are
 * doing it four hundred million times.
 *
 *   5 straight flush   4 trips   3 straight   2 flush   1 pair   0 high card
 *
 * Note the order: a straight outranks a flush in the three-card game. That is not
 * a house rule, it falls out of the counting - 720 straights against 1,096
 * flushes.
 
  ---------------------------------------------------------------------
  Part of the reference implementation for WIN AT 3 CARD POKER by Keith
  Adler. Book, free Simulator and errata: https://winat3cardpoker.com
  MIT licence. See README.md for what this does and does not prove.
*/

export const RANK = id => (id >> 2) + 2;
export const SUIT = id => id & 3;
export const RANK_CH = ['','','2','3','4','5','6','7','8','9','10','J','Q','K','A'];
export const SUIT_CH = ['s','h','d','c'];
export const cardName = id => RANK_CH[RANK(id)] + SUIT_CH[SUIT(id)];

export const CAT3 = ['High Card','Pair','Flush','Straight','Three of a Kind','Straight Flush'];

/** Three-card hand strength. */
export function eval3(c0, c1, c2) {
  let a = RANK(c0), b = RANK(c1), c = RANK(c2), t;
  if (a < b) { t = a; a = b; b = t; }
  if (b < c) { t = b; b = c; c = t; }
  if (a < b) { t = a; a = b; b = t; }
  const s0 = SUIT(c0);
  const flush = s0 === SUIT(c1) && s0 === SUIT(c2);
  let st = 0;
  if (a !== b && b !== c) {
    if (a - c === 2) st = a;                    // ordinary run
    else if (a === 14 && b === 3 && c === 2) st = 3;   // the wheel, A-2-3, three high
  }
  if (st && flush) return (5 << 20) | st;
  if (a === b && b === c) return (4 << 20) | a;
  if (st) return (3 << 20) | st;
  if (flush) return (2 << 20) | (a << 8) | (b << 4) | c;
  if (a === b) return (1 << 20) | (a << 8) | c;
  if (b === c) return (1 << 20) | (b << 8) | a;
  return (a << 8) | (b << 4) | c;
}

/* Best five-card category out of six, for the 6 Card Bonus.
   10 royal flush  9 straight flush  8 quads  7 full house  6 flush
    5 straight      4 trips           3 two pair 2 pair      1 high card */
export const CAT6 = ['','High Card','One Pair','Two Pair','Three of a Kind','Straight',
                     'Flush','Full House','Four of a Kind','Straight Flush','Royal Flush'];

function straightHigh(mask) {
  if (mask & (1 << 14)) mask |= (1 << 1);       // ace plays low
  for (let h = 14; h >= 5; h--) {
    let run = true;
    for (let k = 0; k < 5; k++) if (!(mask & (1 << (h - k)))) { run = false; break; }
    if (run) return h;
  }
  return 0;
}

export function eval6(cards) {
  const cnt = new Int32Array(15), suits = new Int32Array(4);
  const bySuit = [0, 0, 0, 0];
  let mask = 0;
  for (const c of cards) {
    const r = RANK(c), s = SUIT(c);
    cnt[r]++; suits[s]++; bySuit[s] |= (1 << r); mask |= (1 << r);
  }
  let flushSuit = -1;
  for (let s = 0; s < 4; s++) if (suits[s] >= 5) flushSuit = s;

  if (flushSuit >= 0) {
    const sh = straightHigh(bySuit[flushSuit]);
    if (sh === 14) return 10;
    if (sh) return 9;
  }
  let pairs = 0, trips = 0, quads = 0;
  for (let r = 2; r <= 14; r++) {
    if (cnt[r] === 4) quads++;
    else if (cnt[r] === 3) trips++;
    else if (cnt[r] === 2) pairs++;
  }
  if (quads) return 8;
  if (trips >= 2 || (trips === 1 && pairs >= 1)) return 7;
  if (flushSuit >= 0) return 6;
  if (straightHigh(mask)) return 5;
  if (trips === 1) return 4;
  if (pairs >= 2) return 3;
  if (pairs === 1) return 2;
  return 1;
}

/** Every C(n,k) combination of an array, as an iterator. */
export function* combinations(arr, k) {
  const n = arr.length, idx = Array.from({ length: k }, (_, i) => i);
  while (true) {
    yield idx.map(i => arr[i]);
    let i = k - 1;
    while (i >= 0 && idx[i] === n - k + i) i--;
    if (i < 0) return;
    idx[i]++;
    for (let j = i + 1; j < k; j++) idx[j] = idx[j - 1] + 1;
  }
}

export const DECK = Array.from({ length: 52 }, (_, i) => i);
export const QUALIFY = (12 << 8);          // queen high
