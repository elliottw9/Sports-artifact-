# Build Spec v2, line by line

## Overview and seasons

- **Dark, phone-first site for games, teams and players**: done
- **Season worked out from the date, never typed in**: done, and a test looks for typed-in seasons
- **Only leagues in season are loaded, from each league's own schedule**: done, the count is at the top of this page
- **Every file carries its own generated time, shown on this page**: done

## Tech

- **HTML and vanilla JavaScript only, no build step**: done
- **JSON in data/, plus js/ and docs/, with CLAUDE.md at the root**: done
- **Fixed shapes for index, league, game and player files**: done. Extra fields sit beside the ones in the spec
- **snake_case field names**: partly. The spec's own shapes use inSeason, expectedMargin and winChance, so those three are spelled as shown and new fields use snake_case
- **robots.txt at the root, and a source list**: done, docs/sources.md
- **GitHub Pages**: pushed to main. The owner turns Pages on once in the repository settings

## Sources

- **Live2Sport**: done, for schedules and score checks. It has no team or player stats
- **open-matchday**: done, 39 soccer leagues
- **Only free, no-key sources that allow it**: done. Sites that say no are listed and left alone

## Math

- **Vs their usual, with the spec's examples**: done and tested: +0.58, -0.58, -5
- **Average + home court + offense + defense, solved together, pulled toward average**: done and tested, and matched against a second solver
- **College teams start from conference level**: done in the engine that makes the college numbers, and tested here
- **Style stats without color and never added**: done
- **Each stat's direction checked against scoring in its own league**: done

## Labels and honesty

- **A label on every number, missing never shown as 0**: done and tested
- **Not listed is not the same as healthy, projected is not confirmed**: done, said on the pages
- **No mixed seasons**: partly. PWHL and NLL show last season in separate, named sections because this season is only a few games old. Tennis, some cricket and Dota tables also cover more than one season and say so

## Upkeep

- **Finals read again for two days, then left alone**: done, js/pipeline/scores.mjs
- **Dated .bak copy before each change**: done, docs/changelog/
- **The refresh runs by itself**: partly. On GitHub, scores, injuries, small soccer leagues and new games do. The deep stats need the larger Python engine

## Tests

- **node --test js/tests/ and math.test.js alone**: done
- **Served with python3 -m http.server 8000**: done
- **JSDOM**: not needed. Pages were checked in a real browser

## One artifact

- **Everything in one place**: done. The main desk and this build are one page with one menu

## Artifact ID in the footer

- **daacb23a-7a45-4590-b85c-6d595fd7ce3f**: not found. No page with that ID opens from this account

