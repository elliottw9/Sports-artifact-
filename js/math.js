// All of the desk's arithmetic. Used by the page, the pipeline and the tests, so there is one copy of every rule.
export const MISSING = 'missing';
export const has = v => typeof v === 'number' && Number.isFinite(v);
export const num = v => (has(v) ? v : null);

// ---------- seasons, always worked out from a date
// Leagues that run inside one calendar year return one year, such as 2026. Leagues that cross New Year return two, such as 2026-27.
export const seasonFor = (date = new Date(), { startMonth = 1, crosses = false } = {}) => {
  const y = date.getFullYear(), m = date.getMonth() + 1, first = m >= startMonth ? y : y - 1;
  return crosses ? `${first}-${String((first + 1) % 100).padStart(2, '0')}` : String(first);
};
export const localDay = (date = new Date(), zone = 'America/New_York') =>
  new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(date);
// In season means the league's own schedule still holds a date from today on.
export const inSeason = (dates, today = localDay()) => (dates || []).some(d => d >= today);
export const hoursOld = (iso, now = Date.now()) => { const t = Date.parse(iso); return Number.isNaN(t) ? null : Math.max(0, (now - t) / 36e5); };

// ---------- one stat, one offense, one defense
// Plus always favors the team with the ball. Minus always favors the defense. Zero is even.
export const sign = good => (good === 'high' ? 1 : good === 'low' ? -1 : 0);
// "Vs their usual": what this defense allows minus what this offense averages, turned over when low is good.
export const vsUsual = (offense, defenseAllows, good = 'high') => {
  if (!has(offense) || !has(defenseAllows)) return null;
  const d = defenseAllows - offense, s = sign(good);
  return s ? d * s : d;
};
// A stat only one number describes, such as pace. First team minus second team, same sign rule.
export const teamDifference = (a, b, good = 'high') => { if (!has(a) || !has(b)) return null; const s = sign(good); return s ? (a - b) * s : a - b; };
// What to expect: league average + offense + the defense it faces + home court.
export const expected = e => (e && [e.league_average, e.offense, e.opponent_defense].every(has) ? e.league_average + e.offense + e.opponent_defense + (has(e.home_court) ? e.home_court : 0) : null);
// "Matchup": how far that is from a normal game, home court left out, in the direction that helps the offense.
export const matchup = (e, good = 'high') => (e && has(e.offense) && has(e.opponent_defense) ? (e.offense + e.opponent_defense) * (sign(good) || 1) : null);

// One row with everything the page shows. Missing in, null out. Nothing becomes zero.
export const row = (meta, offenseSide, defenseSide) => {
  const o = num(offenseSide?.offense?.value), a = num(meta.team_wide ? defenseSide?.offense?.value : defenseSide?.defense?.value), e = offenseSide?.effect, s = sign(meta.good), w = meta.weight;
  const usual = meta.team_wide ? teamDifference(o, a, meta.good) : vsUsual(o, a, meta.good), ex = expected(e), m = matchup(e, meta.good);
  const weight = s && w && has(w.value) ? w.value : 0, share = (v, spread) => (weight && has(v) && has(spread) && spread > 0 ? (weight * v) / spread : 0);
  return {
    offense: o, allows: a, usual, expected: ex, matchup: m, weight, good: meta.good,
    counts: Boolean(weight && m !== null && w.matchup_spread > 0),
    usualShare: share(usual, w?.usual_spread), matchupShare: share(m, w?.matchup_spread),
    offenseShare: share(e ? e.offense * s : null, w?.matchup_spread), defenseShare: share(e ? e.opponent_defense * s : null, w?.matchup_spread),
  };
};
// Add a list of rows. 1.00 is one normal difference between teams. Offense + defense = matchup, by construction.
// Forecast 3.0 for two teams, from the league's file in data/forecast/. The same sum the full build does, before rest and missing players.
// matchup of one stat = (home offense + road defense) - (road offense + home defense), turned round when low is good, in normal differences, times its weight.
export const forecastPieces = (m, home, away, { neutral = false, edge = null } = {}) => {
  if (!m?.teams?.[home] || !m.teams[away] || !m.base[home] || !m.base[away]) return null;
  const [oh, dh] = m.teams[home], [oa, da] = m.teams[away], T = m.total, results = m.share * (m.base[home][0] - m.base[away][0]); let total = T.league + T.base + T.share * ((T.team[home] || 0) + (T.team[away] || 0)), told = 0;
  const stats = m.stats.map((s, i) => { const x = oh[i] + da[i], y = oa[i] + dh[i], z = sign(s.good) ? sign(s.good) / s.spread : 0, u = m.share * s.c + s.w; told += z * (x - y) * m.share * s.c; if (s.wt) total += (s.wt * (x + y)) / s.us; return [z * x * u, -z * y * u, x, y]; });
  const at = neutral ? 0 : m.home + (edge === null ? 0 : edge - m.hfa), other = results - told, before = at + other + stats.reduce((t, s) => t + s[0] + s[1], 0), [kink, slope] = m.stretch || [0, 0], lopsided = slope * Math.max(Math.abs(before) - kink, 0) * Math.sign(before);
  return { home: at, other, lopsided, stats, margin: before + lopsided, total, errors: [m.base[away][1] * m.test.fac, m.base[home][1] * m.test.fac] };
};
export const totals = rows => rows.filter(r => r.counts).reduce((t, r) => ({
  count: t.count + 1, offense: t.offense + r.offenseShare, defense: t.defense + r.defenseShare, matchup: t.matchup + r.matchupShare, usual: t.usual + r.usualShare,
}), { count: 0, offense: 0, defense: 0, matchup: 0, usual: 0 });

// Percentages are pooled from makes and tries, never averaged as percentages.
export const pooledRate = parts => { const n = parts.reduce((s, p) => s + p.tries, 0); return n > 0 ? parts.reduce((s, p) => s + p.made, 0) / n : null; };

// ---------- the matchup model
// value = league average + home court + offense + defense + noise, solved for every team at once.
// `pull` is how many average games are mixed in: a team with few games is pulled harder toward average.
// With `groups` (team -> conference) each team is pulled toward its own conference's level instead.
export const solve = (A, b) => {
  const n = b.length, M = A.map((r, i) => [...r, b[i]]);
  for (let i = 0; i < n; i++) {
    let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(M[r][i]) > Math.abs(M[p][i])) p = r;
    if (Math.abs(M[p][i]) < 1e-12) throw new Error('the games do not connect these teams');
    [M[i], M[p]] = [M[p], M[i]];
    for (let r = i + 1; r < n; r++) { const f = M[r][i] / M[i][i]; if (f) for (let c = i; c <= n; c++) M[r][c] -= f * M[i][c]; }
  }
  const x = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) { let s = M[i][n]; for (let c = i + 1; c < n; c++) s -= M[i][c] * x[c]; x[i] = s / M[i][i]; }
  return x;
};
export const fitMatchup = (games, { pull = 6, groupPull = 20, groups = null } = {}) => {
  const rows = [];
  for (const g of games) {
    if (has(g.homeValue)) rows.push([g.home, g.away, g.neutral ? 0 : 1, g.homeValue]);
    if (has(g.awayValue)) rows.push([g.away, g.home, g.neutral ? 0 : -1, g.awayValue]);
  }
  if (!rows.length) return null;
  const T = [...new Set(rows.flatMap(r => [r[0], r[1]]))].sort(), n = T.length, at = new Map(T.map((t, i) => [t, i]));
  const Q = groups ? [...new Set(T.map(t => groups[t]).filter(Boolean))].sort() : [], q = Q.length, gat = new Map(Q.map((t, i) => [t, i])), P = 2 + 2 * n + 2 * q;
  const A = Array.from({ length: P }, () => new Array(P).fill(0)), b = new Array(P).fill(0), played = {};
  for (const [o, d, h, y] of rows) {
    const x = [[0, 1], [1, h], [2 + at.get(o), 1], [2 + n + at.get(d), 1]];
    if (q) { const go = gat.get(groups[o]), gd = gat.get(groups[d]); if (go !== undefined) x.push([2 + 2 * n + go, 1]); if (gd !== undefined) x.push([2 + 2 * n + q + gd, 1]); }
    for (const [i, v] of x) { b[i] += v * y; for (const [j, u] of x) A[i][j] += v * u; }
    played[o] = (played[o] || 0) + 1;
  }
  A[1][1] += 1e-6;
  for (let i = 0; i < 2 * n; i++) A[2 + i][2 + i] += pull;
  for (let i = 0; i < 2 * q; i++) A[2 + 2 * n + i][2 + 2 * n + i] += groupPull;
  const x = solve(A, b), g = (t, k) => { const i = q ? gat.get(groups[t]) : undefined; return i === undefined ? 0 : x[2 + 2 * n + k * q + i]; };
  return {
    average: x[0], homeCourt: x[1], games: played,
    offense: Object.fromEntries(T.map((t, i) => [t, x[2 + i] + g(t, 0)])), defense: Object.fromEntries(T.map((t, i) => [t, x[2 + n + i] + g(t, 1)])),
  };
};
export const predict = (fit, home, away, neutral = false) => {
  if (!fit || !(home in fit.offense) || !(away in fit.offense)) return null;
  const h = neutral ? 0 : fit.homeCourt;
  return { home: fit.average + h + fit.offense[home] + fit.defense[away], away: fit.average - h + fit.offense[away] + fit.defense[home] };
};

// ---------- chances
export const normalCdf = z => { const t = 1 / (1 + 0.2316419 * Math.abs(z)), d = 0.3989422804 * Math.exp((-z * z) / 2) * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return z > 0 ? 1 - d : d; };
export const winChance = (margin, spread) => (has(margin) && spread > 0 ? normalCdf(margin / spread) : null);
// Low-scoring sports: two goal counts, every score up to 12 added up.
export const goalChances = (home, away) => {
  const p = l => { const o = [Math.exp(-l)]; for (let i = 1; i <= 12; i++) o.push((o[i - 1] * l) / i); return o; }, H = p(Math.max(0.05, home)), W = p(Math.max(0.05, away));
  let h = 0, d = 0, a = 0; H.forEach((x, i) => W.forEach((y, j) => { if (i > j) h += x * y; else if (i === j) d += x * y; else a += x * y; }));
  const s = h + d + a; return { home: h / s, draw: d / s, away: a / s };
};

// ---------- writing numbers
export const LABELS = ['OBSERVED', 'CALCULATED', 'ESTIMATED', 'UNKNOWN'];
const tidy = s => s.replace('-', '\u2212');
export const show = (v, unit = '1') => {
  if (!has(v)) return MISSING;
  if (unit === 'p') return tidy((100 * v).toFixed(1)) + '%';
  if (unit === 'e') return (v >= 0 ? '+' : '') + tidy(v.toFixed(3));
  const n = parseInt(String(unit).replace('+', ''), 10) || 0, t = v.toLocaleString('en-US', { minimumFractionDigits: n, maximumFractionDigits: n });
  return (String(unit).startsWith('+') && v > 0 ? '+' : '') + tidy(t);
};
export const showChange = (v, unit = '1') => {
  if (!has(v)) return MISSING;
  const n = unit === 'p' ? 1 : unit === 'e' ? 3 : parseInt(String(unit).replace('+', ''), 10) || 0, t = (unit === 'p' ? 100 * v : v).toFixed(n);
  return +t === 0 ? '0' : (v > 0 ? '+' : '') + tidy(t);
};
export const side = v => { const x = has(v) ? +v.toFixed(3) : 0; return x > 0 ? 'offense' : x < 0 ? 'defense' : 'even'; };
export const ordinal = n => n + ((n % 100 > 10 && n % 100 < 14) ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
