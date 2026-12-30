# All sports scouting desk

**The site: https://elliottw9.github.io/Sports-artifact-/**

Every coming game, team and player broken down: forecast, each offense against the exact defense it faces, every stat with its math, player projections and injury reports. Pro and college, 119 leagues. Every number is labeled OBSERVED, CALCULATED, ESTIMATED or UNKNOWN, and a missing number is never shown as 0. No betting picks, and no odds go into any forecast.

## What refreshes by itself

| What | How often | Job |
|---|---|---|
| Scores, start times, injuries for NBA, NFL, NHL and Premier League, and the forecasts those injuries change | About every half hour. GitHub can run a job late. | `refresh.yml` |
| 39 smaller soccer leagues, and pages for newly scheduled games | Once a day | `daily.yml` |
| Season statistics, player projections, other injury reports | Only when the full build is run and pushed | none |

The jobs write to a branch called `live`, and the page reads it from there. If that branch cannot be reached, the page shows its own files and says how old they are. It is not a live feed.

## Run it yourself

```
python3 -m http.server 8000
node --test js/tests/
```

Node 22 or later. Nothing to install and no build step. `CLAUDE.md` explains every file and rule. `docs/sources.md` lists each source and its terms, `docs/proof.md` shows the tests and checks, and `docs/spec-checklist.md` goes through the build spec line by line.

The data comes from the sources in `docs/sources.md` under their own terms. Several allow non-commercial use with credit only.
