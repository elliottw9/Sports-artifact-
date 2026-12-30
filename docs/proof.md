# Proof

Made 2026-12-30T06:16:55+00:00 by `check.py`. The test results, comparisons and records are what that run counted.

## Tests

- Math, js/tests/math.test.js: 17 passed, 0 failed
- Data files, js/tests/data.test.js: 18 passed, 0 failed
- Page files, js/tests/ui.test.js: 8 passed, 0 failed

## Checks between sources

- **Copied numbers against the engine’s own files.** 375,600 numbers in 1,004 games compared, 0 differ.
- **Soccer goals per match, open-matchday against the engine’s own files.** 96 of 96 teams in the five big leagues have the same goals average in both.
- **NBA final scores of December 28, Live2Sport against player box scores.** 4 of 4 finals add up to the same score from the players’ points.
- **Forecasts against the engine’s own files.** 1,004 forecasts worked out again, 0 differ.
- **Matchup totals, worked out again from the raw files.** 2,008 sides added up a second way, 0 differ.
- **League averages, worked out again.** 7,014 averages checked, 0 wrong.

## Record

Finished games from December 24 to December 29, each forecast saved before the start. These are small samples.

| League | Games | Matchup total | Forecast | Home team |
|---|---|---|---|---|
| College women's basketball | 31 | 94% | 94% | 77% |
| NBA | 29 | 66% | 72% | 55% |
| NHL | 25 | 56% | 60% | 72% |
| College men's basketball | 16 | 94% | 88% | 81% |
| NFL | 16 | 62% | 75% | 50% |
| College football | 10 | 70% | 70% | 50% |
| Premier League | 8 | 62% | 88% | 38% |
| All leagues | 138 | 72% | 77% | 64% |

Smaller soccer leagues use a goals model solved in this site’s own JavaScript. On 3,336 later matches it picked the right result 50% of the time, against 46% for always taking the home team. Its error was 1.016, against 1.066 for the league’s usual home, draw and away rates.

## Known limits

- The files refresh only when the pipeline is run. Nothing here is live.
- PWHL and NLL sections include last season next to this one, because this season is only a few games old. The page says so on every such game.
- Lineups are never confirmed here, and a missing name on an injury report is not a clean bill of health.
- Leagues without an open statistics file show results and goals only, or player numbers only.
- Defender assignments, coverage calls, referee tendencies in small leagues and player tracking are not published free. They are left out, not guessed.
- Start times from the open-matchday file have no time zone, so those games say the time is not listed until the scoreboard has it.
