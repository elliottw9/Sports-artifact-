// Reads the JSON files under data/. Every file is read once and kept for the visit.
// On GitHub Pages each path is its own file. A host that limits the number of files can use packs instead: the page then says so in its <meta name="data-layout">.
import { inSeason, localDay } from './math.js';
const kept = new Map();
const layout = typeof document === 'undefined' ? 'files' : document.querySelector('meta[name="data-layout"]')?.content || 'files';
const packs = Object.fromEntries((layout.split(':')[1] || '').split(',').filter(Boolean).map(x => { const [k, n] = x.split('='); return [k, +n]; }));
export const packNumber = (path, count) => { let h = 2166136261; for (const c of path) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } return h % count; };
const read = async url => { const r = await fetch(url); if (!r.ok) throw new Error(`${url} did not load (${r.status})`); return r; };
const unpack = async name => {
  const raw = Uint8Array.from(atob((await (await read(`data/packs/${name}.txt`)).text()).trim()), c => c.charCodeAt(0));
  return JSON.parse(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
};
const once = (key, make) => { if (!kept.has(key)) kept.set(key, make().catch(e => { kept.delete(key); throw e; })); return kept.get(key); };
// ---------- what the unattended refresh has read since the last full build
// It lives on a branch of the repository, named in <meta name="data-live">. If it cannot be reached, or belongs to another build, the page shows its own files and their age.
const LIVE = typeof document === 'undefined' ? '' : document.querySelector('meta[name="data-live"]')?.content || '';
const fromLive = async (f, quick) => { const c = new AbortController(), t = setTimeout(() => c.abort(), quick ? 5000 : 20000); try { const r = await fetch(`${LIVE}${f}?t=${Math.floor(Date.now() / 3e5)}`, { signal: c.signal }); if (!r.ok) throw new Error(`${f} (${r.status})`); return await r.json(); } finally { clearTimeout(t); } };
const liveFull = () => once('live overlay', async () => {
  if (!LIVE) return null; const base = (await (await read('data/index.json')).json()).generated, [now, list] = await Promise.all(['now.json', 'files.json'].map(f => fromLive(f, true).catch(() => null)));
  const N = now?.base === base ? now : null, L = list?.base === base ? list : null; return N || L ? { now: N, files: new Set(L?.files), listed: L?.generated } : null;
});
// A slow connection must not hold the page back: after a moment it shows its own files, and draws again when the overlay arrives.
let late = null, waited = false; export const whenLate = f => { late = f; };
export const live = async () => { if (!LIVE) return null; const full = liveFull(); if (waited) return Promise.race([full, null]); const got = await Promise.race([full, new Promise(r => setTimeout(r, 1200, 'slow'))]); if (got !== 'slow') return got; if (!waited) { waited = true; full.then(l => { if (!l) return; for (const k of [...kept.keys()]) if (k !== 'live overlay' && !k.includes('pack') && !k.startsWith('own deep/')) kept.delete(k); late?.(); }); } return Promise.race([full, null]); };
const lay = (g, o) => (o ? { ...g, ...o, forecast: o.forecast ? { ...g.forecast, ...o.forecast } : g.forecast } : g);
export const getJSON = path => once(path, async () => {
  if (path !== 'index.json' && !path.startsWith('players/')) { const l = await live(); if (l?.files.has(path)) try { return await fromLive(path); } catch { /* the page's own copy is next */ } }
  const group = path.split('/')[0];
  if (!packs[group] || /^(games|leagues)\/index\.json$/.test(path)) return (await read(`data/${path}`)).json();
  const pack = await once(`pack ${group} ${packNumber(path, packs[group])}`, () => unpack(`${group}-${packNumber(path, packs[group])}`));
  if (!(path in pack)) throw new Error(`${path} is not in the data`);
  return pack[path];
});
export const getText = path => once(path, async () => (await read(path)).text());
// The deeper views keep their own files under data/deep/.
export const getDeep = path => once('deep/' + path, async () => { const own = await ownDeep(path); if (path !== 'live.json') return own; const l = await live(); if (!l?.now) return own; try { const d = await fromLive('deep-live.json'), games = { ...own.games }; for (const i of new Set([...Object.keys(d.av), ...Object.keys(d.g)])) if (games[i]) games[i] = { ...games[i], ...(d.av[i] ? { av: d.av[i] } : {}), ...(d.g[i] ? { g: { ...games[i].g, ...d.g[i] } } : {}) }; return { ...own, at: d.at, games }; } catch { return own; } });
const ownDeep = path => once('own deep/' + path, async () => { if (!packs.deep) return (await read(`data/deep/${path}`)).json(); const where = (await once('deep map', async () => (await read('data/packs/deep.json')).json()))[path]; if (where === undefined) throw new Error(`${path} is not in the data`); return (await once(`deep pack ${where}`, () => unpack(`deep-${where}`)))[path]; });
export const forget = () => { kept.clear(); waited = false; };
export const refreshes = Boolean(LIVE);
export const index = () => getJSON('index.json');
export const leagueList = () => getJSON('leagues/index.json');
export const gameList = () => once('games with the overlay', async () => { const [G, l] = await Promise.all([getJSON('games/index.json'), live()]), n = l?.now; if (!n) return G; return { ...G, scores_read: n.generated, injuries_read: n.injuries_read === 'missing' ? G.injuries_read : n.injuries_read, refreshed: true, games: G.games.map(g => { const { injuries, ...o } = n.games[g.id] || {}; return lay(g, n.games[g.id] ? o : null); }).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.minute - b.minute)) }; });
export const league = id => getJSON(`leagues/${id}.json`);
export const game = id => once(`game ${id}`, async () => { const [g, l] = await Promise.all([getJSON(`games/${id}.json`), live()]), o = l?.now?.games[id]; return o ? { ...lay(g, o), score_read: l.now.generated } : g; });
export const playerList = id => getJSON(`players/${id}/index.json`);
export const forecastFile = id => getJSON(`forecast/${id}.json`);
export const player = (lg, id) => getJSON(`players/${lg}/${id}.json`);
// Only leagues whose own schedule still has games from today on. Checked again here, so an old file cannot keep a finished league open.
export const seasonNow = async (today = localDay()) => { const [i, d] = await Promise.all([index(), leagueList()]), by = Object.fromEntries(d.leagues.map(l => [l.id, l])), coming = {}; (await gameList()).games.forEach(g => (coming[g.league] ??= []).push(g.date)); return i.leagues.filter(l => l.inSeason && inSeason([...(coming[l.id] || []), by[l.id]?.next_game].filter(x => x && x !== 'missing'), today)).map(l => by[l.id]); };
