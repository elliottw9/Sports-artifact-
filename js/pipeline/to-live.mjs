// After the daily job has changed data/, copies the changed files to the live branch's folder, with a list the page reads.
//   node js/pipeline/to-live.mjs <folder of the live branch>
// `base` names the full build these files belong to. When a newer full build is pushed, the page ignores them until the daily job has run again.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
const ROOT = path.resolve(import.meta.dirname, '../..'), DIR = path.resolve(process.argv[2]), git = (...a) => execFileSync('git', a, { cwd: ROOT, encoding: 'utf8', maxBuffer: 1e8 }), base = JSON.parse(git('show', 'HEAD:data/index.json')).generated;
const files = [...git('diff', '--name-only', '--', 'data').split('\n'), ...git('ls-files', '--others', '--exclude-standard', '--', 'data').split('\n')].filter(f => f.endsWith('.json') && fs.existsSync(path.join(ROOT, f))).map(f => f.slice(5)).sort();
for (const d of ['games', 'leagues', 'more', 'index.json', 'extra.json', 'files.json']) fs.rmSync(path.join(DIR, d), { recursive: true, force: true });
for (const f of files) { const to = path.join(DIR, f); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(path.join(ROOT, 'data', f), to); }
fs.writeFileSync(path.join(DIR, 'files.json'), JSON.stringify({ generated: new Date().toISOString().slice(0, 19) + '+00:00', base, files: files.filter(f => f !== 'extra.json') })); console.log('files for the live branch', files.length);
