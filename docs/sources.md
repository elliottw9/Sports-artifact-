# Sources

Status of every source, checked January 1, 2027. Free sources only. A site that disallows automated reading is left alone.

| Source | Status | Notes |
|---|---|---|
| [SportsDataHQ sports-ratings on GitHub](https://github.com/sports-data-hq/sports-ratings) | Used | Ratings by SportsDataHQ (sportsdatahq.com), CC BY 4.0. An outside model, used only to check this desk’s team order on the Outside check page. Never an input. |
| [Hoops Nightly NBA tables on GitHub](https://github.com/nightlydata-official/nba-analytics-open-data) | Used | Hoops Nightly, hoopsnightly.com, CC BY 4.0, rounded. Lineups, pairs, on and off the floor, quarters, garbage time and travel, on the Lineups tab of NBA games. |
| [hoop2vec on GitHub](https://github.com/mkearney/hoop2vec) | Not used | Interesting player data, but the repository has no license, so it is left out. |
| [ESPN public scoreboard feed](https://www.espn.com) | Used | Schedules, scores, box scores, injuries. Keyless. The feed has no published license, so only numbers are used and nothing is resold. ESPN web pages are not read. |
| [sportsdataverse](https://github.com/sportsdataverse) | Used | Play-by-play and box score files for NBA, WNBA and college. Open release files. |
| [nflverse](https://github.com/nflverse/nflverse-data) | Used | NFL play-by-play, rosters, snaps, charting. Open release files, CC BY 4.0. |
| [open-matchday](https://github.com/oladeeayo/open-matchday) | Used | Named in the spec. Checked and working: 134 league folders read. Used for schedules, season averages and forecasts in 39 soccer leagues. Terms: non-commercial, credit required, no selling. Raw rows are not republished. Skipped inside it: rows from Soccerway and football-data.co.uk, plus odds and xG columns. |
| [Live2Sport](https://live2sport.com/sports-api.php) | Used | Named in the spec. Checked and working, no key, at most one request every five seconds. Used to see which rugby and cricket leagues have dates ahead, and to check NBA finals. It has schedules and scores but no team or player statistics. Its odds and predictions are thrown away on arrival. Terms: personal and non-commercial, raw feed not republished. |
| [Retrosheet game logs](https://www.retrosheet.org) | Used | MLB games 2012 to 2026: line scores, starters, lineups, umpires. The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org. |
| [TennisMyLife match files](https://github.com/Tennismylife/TML-Database) | Used | Men’s and women’s match statistics, newest seasons, and the daily file for coming matches. Raw rows are not republished. |
| [Tennis match archive built by Jeff Sackmann, kept on GitHub by Aneeshers](https://github.com/JeffSackmann) | Used | Older seasons, used to learn. CC BY-NC-SA 4.0: credit, no selling. |
| [MoneyPuck shot files](https://moneypuck.com/data.htm) | Used | Every NHL shot with its expected goal value, credit MoneyPuck.com. Chance quality is MoneyPuck’s own number, not one made here. |
| [UFC fight records](http://ufcstats.com) | Used | Fight statistics from open files on GitHub. Any odds columns in them were dropped before reading. |
| [OpenF1](https://openf1.org) | Used | Formula 1 results and sessions, free and keyless for past sessions. |
| [ESPN golf scoreboard](https://www.espn.com) | Used | Round scores on five tours, 2023 to 2026, from the same public feed as the other scores. |
| [National Weather Service](https://api.weather.gov) | Used | Stadium weather for outdoor football. |
| NCAA and league box scores | Used | College hockey, lacrosse and small-college season totals, each named in its league file. |
| [Premier League fantasy feed](https://fantasy.premierleague.com) | Used | Premier League injuries. |
| [Hoops Nightly and LUMA](https://hoopsnightly.com) | Used | NBA lineup and impact numbers, CC BY 4.0. https://lumahoops.org |
| NHL, NBA.com and NCAA.com pages, KenPom, Barttorvik, football-data.co.uk, OpenDota, Jolpica | Not used | Their robots.txt names Claude or limits automated reading. Left alone. |
| EuroLeague, PGA ShotLink, Opta, IMPECT, World Aquatics, EHF, PFF, World Athletics | Not used | Terms forbid this use, or the data is paid. Left alone. |
| [Cricsheet](https://cricsheet.org) | Not used | Its site now shows a bot check. It was not worked around. Older open files already here are kept, with their dates. |

Each statistic in a game file also names its own source.

## Older seasons used to teach forecast 3.0 (read December 30, 2026)

Used to learn weights and grade them. They are never shown as current numbers.

- NFL play-by-play, snap counts and injury reports, 2016 to 2025: nflverse, CC BY 4.0.
- NBA and college basketball box scores, 2018-19 to 2025-26; college football game logs 2018 to 2025 and play-by-play 2021 to 2025; NHL goalie and skater box scores, 2017-18 to 2024-25: sportsdataverse releases.
- NHL team games from 2015-16: MoneyPuck.com.
- Premier League player files, 2022-23 to 2025-26: the public Fantasy Premier League archive by vaastav. Shots, possession, corners and fouls for five leagues from 2020-21: the public ESPN scoreboard feed.
- Bowl quarterback news, December 28 to January 2: the Sports Betting Dime tracker, team sites, WOUB and the Bossier Press-Tribune. Only player status was read, no odds.
