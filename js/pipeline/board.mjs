// Makes data/more/board.json from the finished game files: expected total, range and the main reasons for each forecast. No number is worked out here except sums of the pieces.
//   node js/pipeline/board.mjs        run it after open-matchday.mjs and slate.mjs
import fs from 'node:fs'; import path from 'node:path'; import { homeName } from '../math.js';
const D = path.resolve(import.meta.dirname, '../../data'), J = f => JSON.parse(fs.readFileSync(path.join(D, f), 'utf8')), kept = {}, has = v => typeof v === 'number', r2 = v => Math.round(v * 100) / 100, games = {};
for (const g of J('games/index.json').games) {
  if (!has(g.forecast?.expectedMargin)) continue;
  const f = J(`games/${g.id}.json`).forecast, o = games[g.id] = { t: f.expected_total ?? null, lo: f.low ?? null, hi: f.high ?? null, u: f.unit ?? null, m: f.margin_exact ?? null }, p = f.pieces; if (!p || !fs.existsSync(path.join(D, `forecast/${g.league}.json`))) continue;
  const m = (kept[g.league] ??= J(`forecast/${g.league}.json`)), by = {}, y = p.lately; p.stats.forEach((s, i) => { const n = m.stats[i].group; by[n] = (by[n] || 0) + s[0] + s[1]; });
  o.r = [...(y ? [['Last five games', y.home_form - y.away_form]] : []), ...Object.entries(by), [homeName(g.sport), p.home], ['Rest', p.rest.points], ['Past results', p.other + (p.lopsided || 0)]].map(([n, v]) => [n, r2(v)]).filter(x => Math.abs(x[1]) >= 0.005).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 5);
  o.x = f.missing && typeof f.missing === 'object' ? ['away', 'home'].map(s => f.missing[s]?.points ?? null) : null;
}
fs.mkdirSync(path.join(D, 'more'), { recursive: true }); fs.writeFileSync(path.join(D, 'more/board.json'), JSON.stringify({ generated: new Date().toISOString().slice(0, 19) + '+00:00', base: J('index.json').generated, label: 'ESTIMATED', games })); console.log('board', Object.keys(games).length, 'games');
