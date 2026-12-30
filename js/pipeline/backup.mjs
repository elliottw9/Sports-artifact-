// Copies files to docs/changelog/<date>-<file>.bak before they are changed. Nothing in that folder is ever overwritten: a second copy on one day gets -2.
//   node js/pipeline/backup.mjs index.html js/render.js
import fs from 'node:fs'; import path from 'node:path'; import { localDay } from '../math.js';
const ROOT = path.resolve(import.meta.dirname, '../..');
export const backup = (files, root = ROOT) => files.filter(f => fs.existsSync(path.join(root, f))).map(f => { const dir = path.join(root, 'docs/changelog'), name = `${localDay()}-${f.replace(/^data\//, 'data-').replaceAll('/', '-')}`, now = fs.readFileSync(path.join(root, f)); fs.mkdirSync(dir, { recursive: true }); let n = 1, to; do { to = path.join(dir, `${name}${n > 1 ? '-' + n : ''}.bak`); if (fs.existsSync(to) && fs.readFileSync(to).equals(now)) return path.basename(to); n++; } while (fs.existsSync(to)); fs.copyFileSync(path.join(root, f), to); return path.basename(to); });
if (process.argv[1] && import.meta.filename === path.resolve(process.argv[1])) console.log(backup(process.argv.slice(2)).join('\n') || 'nothing to copy');
