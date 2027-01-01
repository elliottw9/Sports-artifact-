# Proof

Made 2027-01-01T18:57:17+00:00 by `check.py`. The test results, comparisons and records are what that run counted.

## Tests

- Math, js/tests/math.test.js: 17 passed, 0 failed
- Data files, js/tests/data.test.js: 20 passed, 0 failed
- Page files, js/tests/ui.test.js: 9 passed, 0 failed
- Board, What if, Outlook and Record, js/tests/board.test.js: 8 passed, 0 failed
- Trial engine, js/tests/trials.test.js, js/tests/trials.test.js: 9 passed, 0 failed
- New games, js/tests/slate.test.js: 1 passed, 0 failed

## Checks between sources

- **Copied numbers against the engine’s own files.** 358,324 numbers in 966 games compared, 0 differ.
- **Soccer goals per match, open-matchday against the engine’s own files.** 96 of 96 teams in the five big leagues have the same goals average in both.
- **NBA final scores of December 28, Live2Sport against player box scores.** 4 of 4 finals add up to the same score from the players’ points.
- **Forecasts against the engine’s own files.** 966 forecasts worked out again, 0 differ.
- **Matchup totals, worked out again from the raw files.** 1,932 sides added up a second way, 0 differ.
- **League averages, worked out again.** 7,014 averages checked, 0 wrong.

## Record

Finished games from December 24 to December 31, each forecast saved before the start. These are small samples.

| League | Games | Matchup total | Forecast | Home team |
|---|---|---|---|---|
| College women's basketball | 169 | 73% | 76% | 60% |
| College men's basketball | 149 | 74% | 77% | 66% |
| NBA | 53 | 72% | 75% | 58% |
| NHL | 49 | 51% | 59% | 61% |
| College football | 19 | 68% | 79% | 63% |
| NFL | 17 | 65% | 76% | 53% |
| Premier League | 14 | 79% | 93% | 29% |
| All leagues | 479 | 70% | 74% | 61% |

Smaller soccer leagues use a goals model solved in this site’s own JavaScript. On 3,352 later matches it picked the right result 50% of the time, against 46% for always taking the home team. Its error was 1.017, against 1.066 for the league’s usual home, draw and away rates.

## Known limits

- On GitHub, scores and some injury reports are read about every half hour, and smaller soccer leagues and new games once a day. Season statistics and player projections change only when the full build is run. Nothing here is live.
- Forecast 3.0 puts every stat both teams have into the margin and the total. Against the forecast it replaced, on later games neither had seen, its chances were better in ten of eleven leagues, clearly so (t of 2 or more) in six: NBA, both college basketball leagues and Bundesliga on the chances, NHL and college football on the margin. In the Premier League the stat weights did slightly worse, so the results rating stays in charge there.
- Missing players were tested again on far more seasons than before. The effect is now in use for the NBA, NHL (skaters and goalie), NFL (quarterback and other regulars), both college basketball leagues and the Premier League. The same sum also runs in 36 more soccer leagues on shared weights, better than the old chances on 6,579 later matches (t 5.9). In college hockey the stat weights did worse on 430 later games, so results stay in charge there and the stats only show what those results are made of. College football has no open injury list, so only quarterbacks that a named source says are out count.
- The engine behind this build has 459 checks of its own. On the afternoon of January 1, 457 passed. The other two compare with outside season files that are behind ours, so too few teams line up to check. Three others failed first and were fixed: the Any matchup tool read player ranges on an old scale, the NBA shot zones were a day behind, and one check named the older player model.
- On December 31 more than ten new ideas were tried on later seasons they had not seen. One got in: in women’s college basketball, a team’s last five games against the forecast and its own home edge (29,824 games, better in all six seasons, t 2.9, and small: the average miss goes from 9.73 to 9.72). A stronger home edge in November also passed there (t 3.0). It has faded by late December, so it is not in yet. Everything else failed or did nothing, including player ratings built from eight seasons of box scores, and each is listed under “Tested and left out” on the Forecast tab.
- No public forecast is close to perfect. The scores of single games carry too much luck. Judge it by the Record page.
- Trials draw from the same forecast. 100 million of them settle the random error, not the error in the forecast itself, which is far larger.
- Trials cover 11 leagues: the ones with a record of forecast errors to draw from. Player lines need a tested projection, which exists for games in the next four days.
- In the trials, rebounds and assists follow a player’s points only as closely as they do in real games, and are not forced to add up to a team total.
- On January 1, 2027 the player ranges were found to stop at the best 1 game in 100, and big NBA scorers were about 3% low. Both are fixed. Team margins were not squeezed: see Model tests.
- What if changes the forecast with the same math. It does not know how a coach would really change the minutes, and only the NBA, NHL and college basketball have a value for every player.
- Season outlook leaves out injuries now and trades to come.
- PWHL and NLL sections include last season next to this one, because this season is only a few games old. The page says so on every such game.
- Lineups are never confirmed here, and a missing name on an injury report is not a clean bill of health.
- Leagues without an open statistics file show results and goals only, or player numbers only.
- Defender assignments, coverage calls, referee tendencies in small leagues and player tracking are not published free. They are left out, not guessed.
- Start times from the open-matchday file have no time zone, so those games say the time is not listed until the scoreboard has it.
