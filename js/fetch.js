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
export const getJSON = path => once(path, async () => {
  const group = path.split('/')[0];
  if (!packs[group] || /^(games|leagues)\/index\.json$/.test(path)) return (await read(`data/${path}`)).json();
  const pack = await once(`pack ${group} ${packNumber(path, packs[group])}`, () => unpack(`${group}-${packNumber(path, packs[group])}`));
  if (!(path in pack)) throw new Error(`${path} is not in the data`);
  return pack[path];
});
export const getText = path => once(path, async () => (await read(path)).text());
// The deeper views keep their own files under data/deep/.
export const getDeep = path => once('deep/' + path, async () => { if (!packs.deep) return (await read(`data/deep/${path}`)).json(); const where = (await once('deep map', async () => (await read('data/packs/deep.json')).json()))[path]; if (where === undefined) throw new Error(`${path} is not in the data`); return (await once(`deep pack ${where}`, () => unpack(`deep-${where}`)))[path]; });
export const forget = () => kept.clear();
export const index = () => getJSON('index.json');
export const leagueList = () => getJSON('leagues/index.json');
export const gameList = () => getJSON('games/index.json');
export const league = id => getJSON(`leagues/${id}.json`);
export const game = id => getJSON(`games/${id}.json`);
export const playerList = id => getJSON(`players/${id}/index.json`);
export const player = (lg, id) => getJSON(`players/${lg}/${id}.json`);
// Only leagues whose own schedule still has games from today on. Checked again here, so an old file cannot keep a finished league open.
export const seasonNow = async (today = localDay()) => { const [i, d] = await Promise.all([index(), leagueList()]), by = Object.fromEntries(d.leagues.map(l => [l.id, l])), coming = {}; (await gameList()).games.forEach(g => (coming[g.league] ??= []).push(g.date)); return i.leagues.filter(l => l.inSeason && inSeason([...(coming[l.id] || []), by[l.id]?.next_game].filter(x => x && x !== 'missing'), today)).map(l => by[l.id]); };
