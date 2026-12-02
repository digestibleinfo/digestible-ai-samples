/* Reference chess rules (0x88, copy-make). Used (1) by the checker as an independent oracle for "is this reply a legal
   move" and (2) as the engine inside the known-good chess reference page. Never part of a prompt.
   Flags in MUT exist only so the broken variants of the reference can be built; the checker's copy has none set. */
const MUT = {};
const FILES = 'abcdefgh';
const sqName = s => FILES[s & 7] + ((s >> 4) + 1);
const sqIdx = n => (parseInt(n[1]) - 1) * 16 + FILES.indexOf(n[0]);
const isW = p => p !== '' && p === p.toUpperCase();
const KN = [33, 31, 18, 14, -33, -31, -18, -14], KG = [1, -1, 16, -16, 15, 17, -15, -17];
const BD = [15, 17, -15, -17], RD = [1, -1, 16, -16];
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

function parseFen(fen) {
  const f = fen.trim().split(/\s+/);
  const b = new Array(128).fill('');
  const rows = f[0].split('/');
  for (let r = 0; r < 8; r++) {
    let c = 0;
    for (const ch of rows[r]) {
      if (/\d/.test(ch)) c += +ch; else { b[(7 - r) * 16 + c] = ch; c++; }
    }
  }
  const cs = f[2] || '-';
  return { b, side: f[1] || 'w', K: cs.includes('K'), Q: cs.includes('Q'), k: cs.includes('k'), q: cs.includes('q'),
           ep: f[3] && f[3] !== '-' ? sqIdx(f[3]) : -1, half: +(f[4] || 0), full: +(f[5] || 1) };
}
function toFen(p) {
  let s = '';
  for (let r = 7; r >= 0; r--) {
    let e = 0;
    for (let c = 0; c < 8; c++) {
      const x = p.b[r * 16 + c];
      if (!x) e++; else { if (e) s += e; e = 0; s += x; }
    }
    if (e) s += e;
    if (r) s += '/';
  }
  const cs = (p.K ? 'K' : '') + (p.Q ? 'Q' : '') + (p.k ? 'k' : '') + (p.q ? 'q' : '');
  return `${s} ${p.side} ${cs || '-'} ${p.ep >= 0 ? sqName(p.ep) : '-'} ${p.half} ${p.full}`;
}
function attacked(p, sq, byWhite) {
  const b = p.b, own = c => c !== '' && (c === c.toUpperCase()) === byWhite;
  const pw = byWhite ? [-15, -17] : [15, 17];
  for (const d of pw) { const s = sq + d; if (!(s & 0x88) && b[s] === (byWhite ? 'P' : 'p')) return true; }
  for (const d of KN) { const s = sq + d; if (!(s & 0x88) && b[s] === (byWhite ? 'N' : 'n')) return true; }
  for (const d of KG) { const s = sq + d; if (!(s & 0x88) && b[s] === (byWhite ? 'K' : 'k')) return true; }
  for (const d of BD) { let s = sq + d; while (!(s & 0x88)) { const c = b[s]; if (c) { if (own(c) && 'bq'.includes(c.toLowerCase())) return true; break; } s += d; } }
  for (const d of RD) { let s = sq + d; while (!(s & 0x88)) { const c = b[s]; if (c) { if (own(c) && 'rq'.includes(c.toLowerCase())) return true; break; } s += d; } }
  return false;
}
function kingSq(p, white) { const k = white ? 'K' : 'k'; for (let s = 0; s < 128; s++) if (!(s & 0x88) && p.b[s] === k) return s; return -1; }
function inCheck(p, white) { const k = kingSq(p, white); return k >= 0 && attacked(p, k, !white); }

function pseudo(p) {
  const out = [], w = p.side === 'w', b = p.b;
  const add = (f, t, promo, flag) => out.push({ f, t, promo: promo || '', flag: flag || '' });
  for (let s = 0; s < 128; s++) {
    if (s & 0x88) { s += 7; continue; }
    const c = b[s]; if (!c || isW(c) !== w) continue;
    const t = c.toLowerCase();
    if (t === 'p') {
      const dir = w ? 16 : -16, startR = w ? 1 : 6, lastR = w ? 7 : 0;
      const one = s + dir;
      if (!(one & 0x88) && !b[one]) {
        if ((one >> 4) === lastR) { for (const q of (MUT.promoQ ? ['q'] : ['q', 'r', 'b', 'n'])) add(s, one, q); }
        else {
          add(s, one);
          const two = s + 2 * dir;
          if ((s >> 4) === startR && !b[two]) add(s, two, '', 'dbl');
        }
      }
      for (const d of [dir + 1, dir - 1]) {
        const to = s + d; if (to & 0x88) continue;
        if (b[to] && isW(b[to]) !== w) {
          if ((to >> 4) === lastR) { for (const q of (MUT.promoQ ? ['q'] : ['q', 'r', 'b', 'n'])) add(s, to, q); } else add(s, to);
        } else if (to === p.ep && !MUT.noEp) add(s, to, '', 'ep');
      }
    } else if (t === 'n' || t === 'k') {
      for (const d of (t === 'n' ? KN : KG)) { const to = s + d; if (to & 0x88) continue; if (!b[to] || isW(b[to]) !== w) add(s, to); }
    } else {
      const dirs = t === 'b' ? BD : t === 'r' ? RD : BD.concat(RD);
      for (const d of dirs) { let to = s + d; while (!(to & 0x88)) { if (b[to]) { if (isW(b[to]) !== w) add(s, to); break; } add(s, to); to += d; } }
    }
  }
  const r0 = w ? 0 : 112;
  const ksq = r0 + 4;
  if (b[ksq] === (w ? 'K' : 'k') && (MUT.castleInCheck || !attacked(p, ksq, !w))) {
    const ok = sq => MUT.castleThrough || !attacked(p, sq, !w);
    if ((w ? p.K : p.k) && !b[r0 + 5] && !b[r0 + 6] && b[r0 + 7] === (w ? 'R' : 'r') && ok(r0 + 5) && ok(r0 + 6)) add(ksq, r0 + 6, '', 'oo');
    if ((w ? p.Q : p.q) && !b[r0 + 3] && !b[r0 + 2] && !b[r0 + 1] && b[r0] === (w ? 'R' : 'r') && ok(r0 + 3) && ok(r0 + 2)) add(ksq, r0 + 2, '', 'ooo');
  }
  return out;
}
function make(p, m) {
  const n = { b: p.b.slice(), side: p.side === 'w' ? 'b' : 'w', K: p.K, Q: p.Q, k: p.k, q: p.q, ep: -1, half: p.half + 1, full: p.full + (p.side === 'b' ? 1 : 0) };
  const c = n.b[m.f], w = p.side === 'w';
  if (n.b[m.t] || c.toLowerCase() === 'p') n.half = 0;
  n.b[m.t] = m.promo ? (w ? m.promo.toUpperCase() : m.promo) : c;
  n.b[m.f] = '';
  if (m.flag === 'ep') n.b[m.t + (w ? -16 : 16)] = '';
  if (m.flag === 'dbl') n.ep = m.f + (w ? 16 : -16);
  if (m.flag === 'oo') { n.b[m.t - 1] = n.b[m.t + 1]; n.b[m.t + 1] = ''; }
  if (m.flag === 'ooo') { n.b[m.t + 1] = n.b[m.t - 2]; n.b[m.t - 2] = ''; }
  if (c === 'K') { n.K = n.Q = false; } if (c === 'k') { n.k = n.q = false; }
  for (const s of [m.f, m.t]) { if (s === 0) n.Q = false; if (s === 7) n.K = false; if (s === 112) n.q = false; if (s === 119) n.k = false; }
  return n;
}
function legal(p) {
  const w = p.side === 'w', out = [];
  for (const m of pseudo(p)) { const n = make(p, m); if (!inCheck(n, w)) out.push(m); }
  return out;
}
const uci = m => sqName(m.f) + sqName(m.t) + m.promo;
function perftNodes(p, d) {
  if (d === 0) return 1;
  const ms = legal(p);
  if (d === 1) return ms.length;
  let n = 0;
  for (const m of ms) n += perftNodes(make(p, m), d - 1);
  return n;
}
function material(p) {
  const left = []; for (let s = 0; s < 128; s++) if (!(s & 0x88) && p.b[s] && p.b[s].toLowerCase() !== 'k') left.push(p.b[s].toLowerCase());
  return left;
}
function statusOf(p) {
  const ms = legal(p);
  if (!ms.length) return inCheck(p, p.side === 'w') ? (MUT.noMate ? 'playing' : 'checkmate') : (MUT.noStale ? 'playing' : 'stalemate');
  const m = material(p);
  if (p.half >= 100 || m.length === 0 || (m.length === 1 && 'nb'.includes(m[0]))) return 'draw';
  return 'playing';
}
/* same-position test used by the checker: placement, side, castling rights (the en passant field is ignored) */
function samePos(a, b) { return a.split(/\s+/).slice(0, 3).join(' ') === b.split(/\s+/).slice(0, 3).join(' '); }
function reachable(fenA, fenB) {
  const p = parseFen(fenA);
  return legal(p).some(m => samePos(toFen(make(p, m)), fenB));
}

