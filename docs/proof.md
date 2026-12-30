# Proof

Made 2026-12-30T21:37:51+00:00 by `check.py`. The test results, comparisons and records are what that run counted.

## Tests

- Math, js/tests/math.test.js: 17 passed, 0 failed
- Data files, js/tests/data.test.js: 20 passed, 0 failed
- Page files, js/tests/ui.test.js: 9 passed, 0 failed
- New games, js/tests/slate.test.js: 1 passed, 0 failed

## Checks between sources

- **Copied numbers against the engine’s own files.** 346,278 numbers in 931 games compared, 0 differ.
- **Soccer goals per match, open-matchday against the engine’s own files.** 88 of 96 teams in the five big leagues have the same goals average in both. The rest (Premier League 8) differ because one source holds a match the other does not have yet, or credits an own goal differently.
- **NBA final scores of December 28, Live2Sport against player box scores.** 4 of 4 finals add up to the same score from the players’ points.
- **Forecasts against the engine’s own files.** 931 forecasts worked out again, 0 differ.
- **Matchup totals, worked out again from the raw files.** 1,862 sides added up a second way, 0 differ.
- **League averages, worked out again.** 7,013 averages checked, 0 wrong.

## Record

Finished games from December 24 to December 30, each forecast saved before the start. These are small samples.

| League | Games | Matchup total | Forecast | Home team |
|---|---|---|---|---|
| College men's basketball | 73 | 82% | 86% | 82% |
| College women's basketball | 57 | 84% | 81% | 65% |
| NBA | 38 | 68% | 74% | 61% |
| NHL | 36 | 50% | 61% | 67% |
| NFL | 16 | 62% | 75% | 50% |
| College football | 13 | 69% | 69% | 54% |
| Premier League | 12 | 75% | 92% | 33% |
| All leagues | 252 | 73% | 77% | 66% |

Smaller soccer leagues use a goals model solved in this site’s own JavaScript. On 3,336 later matches it picked the right result 50% of the time, against 46% for always taking the home team. Its error was 1.016, against 1.066 for the league’s usual home, draw and away rates.

## Known limits

- On GitHub, scores and some injury reports are read about every half hour, and smaller soccer leagues and new games once a day. Season statistics and player projections change only when the full build is run. Nothing here is live.
- Forecast 3.0 puts every stat both teams have into the margin and the total. Against the forecast it replaced, on later games neither had seen, its chances were better in ten of eleven leagues, clearly so (t of 2 or more) in six: NBA, both college basketball leagues and Bundesliga on the chances, NHL and college football on the margin. In the Premier League the stat weights did slightly worse, so the results rating stays in charge there.
- Missing players were tested again on far more seasons than before. The effect is now in use for the NBA, NHL (skaters and goalie), NFL (quarterback and other regulars), both college basketball leagues and the Premier League. The same sum also runs in 36 more soccer leagues on shared weights, better than the old chances on 6,579 later matches (t 5.9). In college hockey the stat weights did worse on 430 later games, so results stay in charge there and the stats only show what those results are made of. College football has no open injury list, so only quarterbacks that a named source says are out count.
- The engine behind this build has 459 checks of its own. On the afternoon of December 30 455 passed. The other four: two compare with outside season files that are a night or more behind ours, one hit a box score its source has since corrected, and one found a single Premier League player whose season expected goals the source changed by 0.16 without changing his match lines.
- PWHL and NLL sections include last season next to this one, because this season is only a few games old. The page says so on every such game.
- Lineups are never confirmed here, and a missing name on an injury report is not a clean bill of health.
- Leagues without an open statistics file show results and goals only, or player numbers only.
- Defender assignments, coverage calls, referee tendencies in small leagues and player tracking are not published free. They are left out, not guessed.
- Start times from the open-matchday file have no time zone, so those games say the time is not listed until the scoreboard has it.
