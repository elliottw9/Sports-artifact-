// One core's share of the work. It is sent the game model once, then one chunk number at a time.
import { buildModel, runChunk } from './sim.js';
let M = null; onmessage = e => { const d = e.data; try { if (d.build) { M = buildModel(d.build); postMessage({ ready: true }); } else { const r = runChunk(M, d.seed, d.chunk, d.n); postMessage({ chunk: d.chunk, r }, [...r.cells.map(c => c.buffer), ...r.ps.flatMap(h => Object.values(h).map(x => x.buffer))]); } } catch (x) { postMessage({ failed: String(x?.message || x), chunk: d.chunk }); } };
