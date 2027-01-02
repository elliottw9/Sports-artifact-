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
  const [oh, dh] = m.teams[home], [oa, da] = m.teams[away], T = m.total, results = m.share * (m.base[home][0] - m.base[away][0]); let total = T.league + T.base + T.share * ((T.team[home] || 0) + (T.team[away] || 0)), told = 0; if (!neutral && T.altitude?.[home]) total += T.altitude[home];
  const stats = m.stats.map((s, i) => { const x = oh[i] + da[i], y = oa[i] + dh[i], z = sign(s.good) ? sign(s.good) / s.spread : 0, u = m.share * s.c + s.w; told += z * (x - y) * m.share * s.c; if (s.wt) total += (s.wt * (x + y)) / s.us; return [z * x * u, -z * y * u, x, y]; });
  const at = neutral ? 0 : m.home + (edge === null ? 0 : edge - m.hfa), other = results - told, before = at + other + stats.reduce((t, s) => t + s[0] + s[1], 0), [kink, slope] = m.stretch || [0, 0], lopsided = slope * Math.max(Math.abs(before) - kink, 0) * Math.sign(before);
  const y = m.lately, lately = y ? { away_form: y.form[away] || 0, home_form: y.form[home] || 0, home_own: neutral ? 0 : y.own[home] || 0 } : null;
  return { home: at, other, lopsided, ...(y ? { lately } : {}), stats, margin: before + lopsided + (y ? lately.home_form - lately.away_form + lately.home_own : 0), total, errors: [m.base[away][1] * m.test.fac * (m.wide?.now || 1), m.base[home][1] * m.test.fac * (m.wide?.now || 1)] };
};
// ---------- the game called in advance
// A box score before the game, built only from what each side is expected to do in this matchup. v: stat id -> expected value for one side. Counts come from the definitions of the rates, nothing is tuned to make them add up.
export const boxLine = (sport, v) => {
  if (sport === 'Basketball') {
    if ([v.pace, v.tov, v.a3, v.p2, v.p3, v.ftr, v.ftp, v.orb].some(x => x === undefined)) return null;
    const a3 = v.a3 / 100, fg = (1 - a3) * v.p2 / 100 + a3 * v.p3 / 100, to = v.pace * v.tov / 100, fga = (v.pace - to) / (1 + 0.44 * v.ftr / 100 - (v.orb / 100) * (1 - fg)), t3 = a3 * fga, m3 = t3 * v.p3 / 100, m2 = (fga - t3) * v.p2 / 100, fta = fga * v.ftr / 100, ftm = fta * v.ftp / 100;
    return { poss: v.pace, fgm: m2 + m3, fga, m3, t3, ftm, fta, orb: (v.orb / 100) * (1 - fg) * fga, to, ast: v.ast === undefined ? null : (m2 + m3) * v.ast / 100, points: 2 * m2 + 3 * m3 + ftm };
  }
  if (sport === 'Football') {
    if ([v.plays, v.ypp].some(x => x === undefined)) return null;
    return { plays: v.plays, yards: v.plays * v.ypp, turnovers: v.to === undefined ? null : v.plays * v.to / 100 };
  }
  return null;
};
// Points by quarter: the league's usual split of a game's total and of its margin, applied to this forecast. split: [share of the total, share of the margin, home side's extra] for each part.
export const byQuarter = (split, margin, total, neutral) => { let h = 0, a = 0; return split.map(([t, m, e]) => { const T = t * total, D = m * margin + (neutral ? 0 : e), H = (T + D) / 2, A = (T - D) / 2; h += H; a += A; return { home: H, away: A, homeTotal: h, awayTotal: a }; }); };
// Small stats for one matchup. team: [season for, season against, adjusted offense, adjusted defense, games]; expected = league + offense + the other defense.
export const smallRow = (s, i, mine, theirs) => { const o = mine[2][i], d = theirs[3][i]; if (o === null || d === null || o === undefined || d === undefined) return null; const sg = s.good || 1; return { expected: s.avg + o + d, own: mine[0][i], allows: theirs[1][i], off: (sg * o) / s.sd, def: (sg * d) / s.sd, z: (sg * (o + d)) / s.sd }; };
export const placeOf = (teams, t, k, i, good) => { const v = teams[t]?.[k]?.[i]; if (v === null || v === undefined) return null; let n = 1; for (const q of Object.values(teams)) { const x = q[k][i]; if (x !== null && (good < 0 ? x < v : x > v)) n++; } return n; };
export const totals = rows => rows.filter(r => r.counts).reduce((t, r) => ({
  count: t.count + 1, offense: t.offense + r.offenseShare, defense: t.defense + r.defenseShare, matchup: t.matchup + r.matchupShare, usual: t.usual + r.usualShare,
}), { count: 0, offense: 0, defense: 0, matchup: 0, usual: 0 });

// Percentages are pooled from makes and tries, never averaged as percentages.
export const pooledRate = parts => { const n = parts.reduce((s, p) => s + p.tries, 0); return n > 0 ? parts.reduce((s, p) => s + p.made, 0) / n : null; };

// ---------- any two sides, for sports without games on the desk. Every weight was learned on earlier seasons and is in data/more/any.json.
export const logistic = x => 1 / (1 + Math.exp(-x));
const dot = (w, x) => w.reduce((t, v, i) => t + v * x[i], 0);
// One rating a team. gap = rating difference + home edge; the chance comes from gap and its size. Classes: 0 second side wins, 1 draw, 2 first side wins.
export const ratedChance = (s, gap) => { const x = [gap / s.sc, Math.abs(gap) / s.sc]; if (s.c.length === 2) { const p = logistic(dot(s.W[0], x) + s.b[0]); return { first: p, draw: 0, second: 1 - p }; } const z = s.W.map((w, i) => Math.exp(dot(w, x) + s.b[i])), t = z.reduce((a, b) => a + b, 0), P = Object.fromEntries(s.c.map((c, i) => [c, z[i] / t])); return { first: P[2], draw: P[1], second: P[0] }; };
// Baseball: home field + (bats − arms) of both teams + the two starters + regulars missing from each lineup. A starter's number is the runs he moves the margin against his own side.
export const baseball = (s, home, away, { hs = 0, as = 0, ht = 0, at = 0, hm = 0, am = 0 } = {}) => { const margin = s.c0 + home[2] - away[2] + as - hs + s.miss * (am - hm), total = s.t0 + home[3] + away[3] + home[4] + ht + at; return { margin, total, home: logistic(s.a + s.b * margin) }; };
// Tennis: [name, rating, hard, clay, grass, serve, return, points, age, matches]. base: usual share of points won on serve, by surface.
export const tennisChance = (s, p, q, surface, bestOf, met = 0) => { const five = bestOf === 5 ? 1 : 0, elo = p[1] - q[1], on = p[2 + surface] - q[2 + surface], sa = s.base[surface] + p[5] - q[6], sb = s.base[surface] + q[5] - p[6], off = a => Math.abs(a - 25.5), x = [Math.log(p[7] + 20) - Math.log(q[7] + 20), elo, on, on * five, sa - sb, (sa - sb) * five, off(p[8]) - off(q[8]), 0, 0, met]; return { first: logistic(dot(s.w, x)), serve: [sa, sb], x }; };
// how often the winner needs no extra set, by how likely that winner was. t: fitted curve for best of three or five
export const straightSets = (t, p) => { const l = Math.log(p / (1 - p)), f = z => logistic(t[0] + t[1] * z + t[2] * z * z); return { firstStraight: p * f(l), firstLong: p * (1 - f(l)), secondStraight: (1 - p) * f(-l), secondLong: (1 - p) * (1 - f(-l)) }; };
export const fightChance = (s, a, b) => { const x = s.cols.map((c, i) => (a[3 + i] === null || b[3 + i] === null ? 0 : a[3 + i] - b[3 + i])), of = (f, c) => f[3 + s.cols.indexOf(c)], d = `${a[1]}`, F = { fin: of(a, 'fin') + of(b, 'fin'), finl: of(a, 'finl') + of(b, 'finl'), five: 0, heavy: /heavy/.test(d) && !/light/.test(d) ? 1 : 0, lh: d === 'light heavyweight' ? 1 : 0, fly: ['flyweight', 'strawweight', 'bantamweight'].includes(d) ? 1 : 0, wom: /women/.test(d) ? 1 : 0, kd: of(a, 'kd') + of(b, 'kd'), sb: of(a, 'sb') + of(b, 'sb'), n: Math.min(Math.expm1(of(a, 'exp')), Math.expm1(of(b, 'exp'))) }; return { first: logistic(dot(s.w, x)), parts: s.cols.map((c, i) => [c, s.w[i] * x[i]]), early: five => logistic(s.finish.b + Object.entries(s.finish.w).reduce((t, [k, w]) => t + w * (k === 'five' ? +five : F[k]), 0)) }; };
// Golf: level in strokes a round better than the field. sd: the usual spread of one player's round around his or her level
export const golfChance = (s, a, b, rounds) => normalCdf(((a - b) * rounds) / (s.sd * Math.sqrt(2 * rounds)));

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

// ---------- what if: the same forecast with something changed. With nothing changed it gives back the forecast exactly.
// Players: the usual rotation is rebuilt without whoever is out, and his time goes to the rest, five at a time, nobody above 80% of the game.
const rebuild = (on, share) => {
  let w = Object.fromEntries(on.map(p => [p, share[p] ?? 0.05])), full = new Set(), n = {};
  for (let i = 0; i < 8; i++) { const free = 5 - 0.8 * full.size, open = Object.entries(w).filter(([p]) => !full.has(p)), sum = open.reduce((t, [, v]) => t + v, 0) || 1; n = Object.fromEntries(open.map(([p, v]) => [p, (v * free) / sum])); const over = Object.keys(n).filter(p => n[p] > 0.8); if (!over.length) break; over.forEach(p => full.add(p)); }
  return { ...Object.fromEntries([...full].map(p => [p, 0.8])), ...n };
};
const moved = (P, out) => { const on = Object.keys(P).filter(p => P[p][4] && !out.has(p) && P[p][1] >= 0.05); if (on.length < 5) return 0; const w = rebuild(on, Object.fromEntries(on.map(p => [p, P[p][2]]))); return Object.entries(P).reduce((t, [p, v]) => t + ((w[p] || 0) - v[1]) * v[3], 0); };
// out: listed out. sat: did not play last game and is on no list, which past games say counts for less.
export const lineupPoints = (file, team, out, sat = new Set()) => { const P = file.teams[team]; if (!P) return 0; const a = moved(P, out); return file.effect * a + (sat.size ? file.sat_out * (moved(P, new Set([...out, ...sat])) - a) : 0); };
export const spreadOf = f => (has(f.low) && has(f.high) ? (f.high - f.low) / 2 / 1.2816 : null);
// Where a home win and an away win begin on the margin scale, worked back from the forecast's own chances. The space between them is the draw.
const inverse = p => { let lo = -6, hi = 6; for (let i = 0; i < 44; i++) { const z = (lo + hi) / 2; if (normalCdf(z) < p) lo = z; else hi = z; } return (lo + hi) / 2; }, firm = p => p > 0.002 && p < 0.998;
export const cuts = f => { const sd = spreadOf(f), mu = f.margin_exact ?? f.expectedMargin; if (!f.draw_chance) { const c = firm(f.winChance) ? mu - sd * inverse(f.winChance) : 0; return [c, -c]; } return [firm(f.winChance) ? mu - sd * inverse(f.winChance) : 0.5, firm(f.win_chance_away) ? -mu - sd * inverse(f.win_chance_away) : 0.5]; };
// change: home (points of home edge), stats {index: [change for the away side, change for the home side]}, rest and lineup in points toward the home team
export const whatIf = (f, m, change = {}) => {
  const p = f.pieces, [kink, slope] = m.stretch || [0, 0], big = v => slope * Math.max(Math.abs(v) - kink, 0) * Math.sign(v), before = p.home + p.other + p.stats.reduce((t, s) => t + s[0] + s[1], 0); let now = before + ((change.home ?? p.home) - p.home), total = f.expected_total;
  for (const [i, [a, h]] of Object.entries(change.stats || {})) { const s = m.stats[i], z = sign(s.good) ? sign(s.good) / s.spread : 0; now += z * (h - a) * (m.share * s.c + s.w); if (s.wt) total += (s.wt * (a + h)) / s.us; }
  const own = p.lately && (change.home ?? p.home) !== p.home ? -p.lately.home_own : 0, margin = f.margin_exact + own + (now + big(now)) - (before + big(before)) + (change.rest || 0) + (change.lineup || 0), sd = spreadOf(f), [ch, ca] = cuts(f);
  return { margin, total, home: (total + margin) / 2, away: (total - margin) / 2, winHome: normalCdf((margin - ch) / sd), winAway: normalCdf((-margin - ca) / sd), sd };
};
// Chance of each size of result, from the forecast margin and its spread. cut: the first margin that counts as a wide win.
export const sizes = (margin, sd, cut, [ch, ca] = [0, 0]) => { const at = x => normalCdf((x - margin) / sd), far = cut - 0.5; return [at(-far), Math.max(0, at(-ca) - at(-far)), Math.max(0, at(ch) - at(-ca)), Math.max(0, at(far) - at(ch)), 1 - at(far)]; };
// Exact scores when goals come one at a time at a steady rate. Used for soccer only.
export const scoreGrid = (home, away, top = 6) => { const p = (l, k) => { let v = Math.exp(-l); for (let i = 1; i <= k; i++) v *= l / i; return v; }, L = []; for (let h = 0; h < 9; h++) for (let a = 0; a < 9; a++) L.push([a, h, p(Math.max(home, 0.05), h) * p(Math.max(away, 0.05), a)]); return L.sort((x, y) => y[2] - x[2]).slice(0, top); };
// ---------- the record: forecasts written before the game against the result
export const grade = L => { if (!L.length) return null; const R = L.filter(g => g.diff !== 0), right = R.filter(g => g.home > g.away === g.diff > 0).length, mean = f => L.reduce((t, g) => t + f(g), 0) / L.length; return { games: L.length, decided: R.length, right, share: R.length ? right / R.length : null, said: R.length ? R.reduce((t, g) => t + Math.max(g.home, g.away) / (g.home + g.away), 0) / R.length : null, miss: mean(g => Math.abs(g.diff - g.margin)), lean: mean(g => g.diff - g.margin) }; };
export const buckets = (L, cuts = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0001]) => cuts.slice(1).map((hi, i) => { const lo = cuts[i], X = L.filter(g => g.diff !== 0).map(g => { const p = Math.max(g.home, g.away) / (g.home + g.away); return { p, won: g.home > g.away === g.diff > 0 }; }).filter(x => x.p >= lo && x.p < hi); return { lo, hi: Math.min(hi, 1), games: X.length, said: X.length ? X.reduce((t, x) => t + x.p, 0) / X.length : null, won: X.filter(x => x.won).length }; });
export const eloChance = (home, away) => 1 / (1 + 10 ** ((away - home) / 400));

export const homeName = sport => (sport === 'Basketball' ? 'Home court' : sport === 'Hockey' ? 'Home ice' : 'Home field');
