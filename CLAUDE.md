# All sports scouting desk

A dark, phone-first website that breaks down games, teams and players with real data, shown math and a label on every number. Plain HTML and JavaScript. No framework, no bundler, no build step, nothing to install.

## Layout

| Path | What it is |
|---|---|
| `index.html` | The single page. Styles are inside it. |
| `js/fetch.js` | Reads `data/`, once per file per visit. Loads only leagues in season. |
| `js/math.js` | All arithmetic: seasons, "Vs their usual", expected values, totals, the solver, chances, number writing. |
| `js/render.js` | Draws the pages. It does no math of its own. |
| `js/board.js` | The forecast board (home page), What if, How it could finish, NBA lineups, Outlook, Record and Outside check. Drawing only; its math is at the end of `math.js`. |
| `js/call.js` | The game called in advance on the Forecast tab (points by quarter, the stat line, who does what, offense against this defense), the Small things tab, small things on player pages and the What lasts page. |
| `js/any.js` | Any two: 27 more sports and leagues, each with its own tested model, plus the day's tennis. |
| `js/sim.js`, `js/sim-worker.js`, `js/trials.js` | The Trials tab. `sim.js` is the engine, shared by the worker, the page and the tests. Chunks are seeded by (seed, chunk number), so a seed gives the same answer on any device. Never show a count that was not run. `trials.js` also draws Model tests and Missing data. |
| `js/deep.js`, `js/deep.css` | The deeper views: advantages, player and team detail, tactics, who is missing, game center, stat workbook, report, film notes, team library, new metrics, matchup board, player v player, audits. Loaded only when one is opened, into `<section id="desk">`. Written by the engine's merge step, so change them there. |
| `js/pipeline/` | Node scripts that refresh `data/`. |
| `pipeline/live/` | The unattended injury refresh, in Python. Reads public feeds only. `state.pkl.gz` and `slate.json` come from the full build. |
| `.github/workflows/` | `refresh.yml` every half hour, `daily.yml` once a day, `tests.yml` on every push. |
| `js/tests/` | Tests, `node:test` and `node:assert` only. |
| `manifest.webmanifest`, `icon-*.png` | Let a phone add the site to its home screen. |
| `data/` | `index.json`, `leagues/`, `games/`, `forecast/`, `players/<league>/`, `more/` for the board, What if, Outlook, Record and Outside check, and `deep/` for the deeper views. |
| `docs/` | `sources.md`, `proof.md`, `proof.json`, `changelog/`, a copy of `robots.txt`. |

## Run it

```
python3 -m http.server 8000        # or: npx serve
node --test js/tests/              # everything
node --test js/tests/math.test.js  # the math only
```

Node 22 or later.

## Refresh the data

```
node js/pipeline/open-matchday.mjs   # smaller soccer leagues: schedules, averages, matchup effects, forecasts
node js/pipeline/slate.mjs           # pages for games scheduled since the last full build
node js/pipeline/scores.mjs          # start times, scores and finals, today, tomorrow and two days back
node --test js/tests/                # always, before a push
```

- Run `open-matchday.mjs` once a day at most. The set is rebuilt daily.
- A final is read again for two days, then left alone.
- Both scripts copy the index files to `docs/changelog/` first.
- The deep statistics, player projections, injuries and big-league forecasts come from the desk's Python engine, which is separate and takes about two hours. These two scripts do not refresh those, or anything in `data/deep/`. Each file keeps its own `generated` time, so old numbers show their age.

## The live branch

- `refresh.yml` and `daily.yml` never commit to `main`. They replace the `live` branch with one commit, so the repository does not grow.
- `now.json` holds scores, injuries and the forecasts those injuries change. `files.json` lists whole files that replace the ones in `data/`.
- Both carry `base`, the `generated` time of `data/index.json` they were made for. After a new full build is pushed, the page ignores the old overlay until the jobs have run again, which the push starts.
- The page finds the branch through `<meta name="data-live">` in `index.html`. If the repository is renamed, change that line.
- GitHub stops scheduled jobs in a repository with no activity for 60 days. Open Actions and turn them back on.

## Before changing any file

```
node js/pipeline/backup.mjs index.html js/render.js
```

It writes `docs/changelog/<date>-<file>.bak` and never overwrites one.

## Data shapes

- `data/index.json`: `{season, generated, age:"static", leagues:[{id, name, sport, inSeason}]}`. Nothing else goes in it.
- `data/leagues/<id>.json`: `{id, name, teams:[...], stats:{scoring:[], defense:[]}, ...}`. A team's `offense` and `defense` map a stat to `[value, rank, sample]`. The label for each stat sits on its entry in `stats`.
- `data/games/<date>-<league>-<away>-<home>.json`: `{id, date, sport, league, home, away, score, stats:{home, away}, forecast:{expectedMargin, winChance, ...}, injuries, ...}`.
- `data/forecast/<league>.json`: the forecast's own numbers: `stats` (name, group, weight `w`, share of past results `c`), team ratings `teams` as `[offense, defense]`, `test`, `missing`, `left_out`. A game's `forecast.pieces.stats` follows the same order: `[points from home offense, points from road offense, home value above average, road value above average]`.
- `data/more/`: `board.json` (expected total, range and main reasons per game), `who-<league>.json` (what each player is worth when out), `rest.json`, `outlook.json` (rest of season, played 10,000 times), `record.json` (forecasts logged before the start, with results), `outside.json` (SportsDataHQ ratings, CC BY 4.0, a check and never an input), `nba.json` (Hoops Nightly, CC BY 4.0), `sim-<league>.json` (real forecast errors on unseen games and the spread of real player results, which the trials draw from), `models.json` and `needed.json` (Model tests and Missing data). `board.json` is made by `js/pipeline/board.mjs`, which the daily job also runs after `slate.mjs`. The rest come from the desk's engine, not the scheduled jobs. With nothing changed, What if must give back the forecast exactly; `js/tests/board.test.js` checks every game.
- `data/more/small-<league>.json` (small stats per team, `keep` = how much lasts, league share by quarter, how often the predicted stat line beat the season average), `psmall-<league>.json` (the same for players), `any.json` (ratings and tests for the Any two page) and `tennis.json` (coming matches, made by `js/pipeline/tennis.mjs` in the daily job). The first three come from the desk's engine.
- `data/players/<league>/<id>.json`: `{id, league, name, position, team, season, games:[], projections:[], ...}`. `game_columns` names the columns of each row in `games`.
- `data/games/index.json`, `data/leagues/index.json` and `data/players/<league>/index.json` are short lists so the page does not open thousands of files.
- `inSeason`, `expectedMargin` and `winChance` are spelled as the spec's shapes show them. Every field added since is snake_case.

## Rules that must not change

- Every number has a label: OBSERVED, CALCULATED, ESTIMATED or UNKNOWN. A missing value is the word `"missing"` with UNKNOWN, never 0.
- "Vs their usual" is what the defense allows minus what the offense averages, times -1 when low is good. Plus favors the ball, minus the defense.
- Expected = league average + home court + offense + defense, solved for all teams together. Fewer games means more pull toward average. College teams are pulled toward their conference.
- Forecast margin = home + every stat's matchup times its weight + past results no stat explains + lopsided step + rest + missing players. Weights are learned on earlier seasons with all stats in at once and graded on later ones. No weight may point the wrong way. A league whose stat weights do clearly worse than results keeps the results rating (`mode: "results"`).
- A missing-player effect moves a forecast only after passing on several seasons. "Did not play last game" is what the box score shows, not an injury claim. A college quarterback counts only when a named source says he is out, and the line says "press report, not confirmed".
- `rest_on_total`, `wind_on_total` and `late_on_total` (NBA playoffs, March on a neutral college floor) sit on top of the summed total in a game's `pieces`. `slate.mjs` does not add them, the next full build does.
- Style stats get no color and are never added.
- Team ratings are centered on the league as it is now. Never leave league-wide change inside them, or it is counted twice. `js/tests/call.test.js` checks it.
- A small stat is shown with the share of it that lasts. It enters a forecast only if it helps later seasons with its settings picked on earlier ones. So far none has.
- Seasons come from the date and each league's schedule. A league is in season when its own schedule has a date ahead and its season has begun, or its next match is within 45 days. Never type a season into the code.
- Betting lines, odds and public betting numbers are never an input to any forecast. The files under `data/games/` hold none. The game center shows a closing line only once a game is over. No picks.
- Two records are the same team or player only when league, date and both teams agree, or the source shares an ID. Never by name alone.
- Not being on an injury list is not the same as healthy. A projected lineup is not a confirmed one.
- Free sources only. If a site's robots.txt or terms say no, leave it and write that in `docs/sources.md`.
- No keys, passwords or tokens in this repository or in the page.
- Never call the desk live.

## Put it on GitHub Pages

Push to `main`. In the repository open Settings, Pages, choose "Deploy from a branch", `main`, folder `/ (root)`. There is no build step.
