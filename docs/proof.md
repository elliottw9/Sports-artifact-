# Proof

Made 2027-01-02T09:12:12+00:00 by `check.py`. The test results, comparisons and records are what that run counted.

## Tests

- Math, js/tests/math.test.js: 17 passed, 0 failed
- Data files, js/tests/data.test.js: 20 passed, 0 failed
- Page files, js/tests/ui.test.js: 9 passed, 0 failed
- Board, What if, Outlook and Record, js/tests/board.test.js: 8 passed, 0 failed
- Trial engine, js/tests/trials.test.js, js/tests/trials.test.js: 9 passed, 0 failed
- Called in advance, small things and Any two, js/tests/call.test.js: 11 passed, 0 failed
- New games, js/tests/slate.test.js: 1 passed, 0 failed

## Checks between sources

- **Copied numbers against the engine’s own files.** 359,758 numbers in 995 games compared, 0 differ.
- **Soccer goals per match, open-matchday against the engine’s own files.** 96 of 96 teams in the five big leagues have the same goals average in both.
- **NBA final scores of December 28, Live2Sport against player box scores.** 4 of 4 finals add up to the same score from the players’ points.
- **Forecasts against the engine’s own files.** 995 forecasts worked out again, 0 differ.
- **Matchup totals, worked out again from the raw files.** 1,990 sides added up a second way, 0 differ.
- **League averages, worked out again.** 7,014 averages checked, 0 wrong.

## Record

Finished games from December 24 to January 1, each forecast saved before the start. These are small samples.

| League | Games | Matchup total | Forecast | Home team |
|---|---|---|---|---|
| College women's basketball | 187 | 74% | 77% | 58% |
| College men's basketball | 161 | 74% | 77% | 67% |
| NBA | 59 | 73% | 76% | 56% |
| NHL | 54 | 50% | 59% | 61% |
| College football | 21 | 71% | 81% | 67% |
| NFL | 17 | 65% | 76% | 53% |
| College men's hockey | 17 | 65% | 65% | 47% |
| Premier League | 15 | 80% | 93% | 33% |
| College women's hockey | 9 | 78% | 78% | 33% |
| All leagues | 542 | 71% | 75% | 60% |

Smaller soccer leagues use a goals model solved in this site’s own JavaScript. On 3,359 later matches it picked the right result 50% of the time, against 46% for always taking the home team. Its error was 1.017, against 1.067 for the league’s usual home, draw and away rates.

## Known limits

- On GitHub, scores and some injury reports are read about every half hour, and smaller soccer leagues and new games once a day. Season statistics and player projections change only when the full build is run. Nothing here is live.
- Forecast 3.0 puts every stat both teams have into the margin and the total. Against the forecast it replaced, on later games neither had seen, its chances were better in ten of eleven leagues, clearly so (t of 2 or more) in six: NBA, both college basketball leagues and Bundesliga on the chances, NHL and college football on the margin. In the Premier League the stat weights did slightly worse, so the results rating stays in charge there.
- Missing players were tested again on far more seasons than before. The effect is now in use for the NBA, NHL (skaters and goalie), NFL (quarterback and other regulars), both college basketball leagues and the Premier League. The same sum also runs in 36 more soccer leagues on shared weights, better than the old chances on 6,579 later matches (t 5.9). In college hockey the stat weights did worse on 430 later games, so results stay in charge there and the stats only show what those results are made of. College football has no open injury list, so only quarterbacks that a named source says are out count.
- The engine behind this build has 459 checks of its own. Early on January 2, 457 passed. The other two compare with outside season files that are behind ours, so too few teams line up to check. Fixed on the way: in the smaller leagues a few margins pointed one way while the chances pointed the other, and the Any matchup files were a day old.
- On January 1 a fault in the totals was found. Team ratings are measured from the league average at the start of a season, and scoring that rose all year was then counted twice. NBA totals leaned 1.7 points high this season and 3.3 last season. It is fixed in every predicted stat line too, and totals were rebuilt in four leagues where that was closer on later games: NBA (average miss 15.36 to 15.03, t 3.8), men’s college basketball (13.55 to 13.39, t 5.8), women’s (12.72 to 12.66, t 4.3) and NFL (10.57 to 10.52, t 2.6). NHL and college football did not pass and keep the old one. Margins did not change.
- Small things: 347 small stats were counted play by play in six leagues and tested on top of the forecast. None added to the margin when settings had to be picked on earlier seasons. They are shown with how much of each one lasts, because most of the famous ones (close games, clutch shooting, red zone, third and short) mostly do not. Another 49 are counted in the five big soccer leagues from every pass, tackle and throw-in. Those files cover this season only, so they are shown and not tested in the forecast.
- The same was tried for players in the NBA on 9,341 later player games: hot and cold shooting, the last four games, fouls drawn and where the defense gives up shots. None made the player numbers closer, so none is in them.
- Fifty-nine odd spots were checked too: bowls, short weeks, second meetings, exam week, students away for the winter, the days after a break. Only scoring late in a season held up, in the NBA playoffs and in March on neutral college floors. It is in the total and switches on by itself when those games come.
- College bowl games used to be dated as week 1 in the player files, so they counted as the oldest games. They now carry their real day.
- Bowl teams lose players to the draft and the transfer portal. Only a quarterback out moves the margin, because only that was tested. Others reported out are named on the Forecast tab and left out of the player lines.
- The Any two page covers 27 more sports and leagues. Each beat its simple guess on later contests it had not seen, and the test is printed on the page. The Big Bash and four other cricket leagues did not and are left out. So did a model of how many games a tennis match lasts.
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
