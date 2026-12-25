# Hexdelve, night of 2026-12-24: morning report

The game page didn't change overnight, so there is nothing to reload and nothing for you to do. The night was spent checking the game rather than changing it, and found no defect in it:

- **Chrome, Firefox and Safari now run the rules the same way, proven.** In a co-op party every player's browser builds the maps and works out the foes' turns on its own. If Safari and Chrome ever disagreed, a mixed party would quietly split apart. A new check ran the rules in all three browser engines and in Node. Thousands of maps and 150 whole games came out the same, action by action.
- **The tests now catch 21 more kinds of mistake.** I planted 235 small, deliberate bugs in the rules, one at a time, to see which ones the tests would miss. Of the missed ones, 21 changed something a player could see. Each now has a test. The most serious three:
  - a hero could go down the stairs from anywhere;
  - removing a hero from the party room would have stopped working;
  - a walk that wakes a monster sent the hero back to where they started.

  These were planted bugs, not real ones: the game itself was right every time.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | A check that the rules give the same results in Chrome's, Firefox's and Safari's engines (test tools only) | c040ea3 | unchanged |
| 2 | 7 new tests: a fallen hero can't take a level-up, the first bag item can be dropped, lifesteal heals only from real damage, a sleeping foe on its last hit point still sees, a shaman heals only hurt foes, which hero a foe goes for, a lost run takes no more rounds | 20d856e | unchanged |
| 3 | 7 new tests: walls are never a target for Shadowstep or area skills; one step left counts for the End turn question; removing a hero the way the page does it; stun, root and poison land on a foe left on 1 HP; a sleeping foe killed by its last poison tick dies properly; foes walk round runes; level-up texts keep their units | 8f27e20 | unchanged |
| 4 | 7 new tests: stairs only from the stairs; a walk that wakes a foe stops where it first sees it; Prayer reaches as far as it says; Hold the line pulls foes from as far as it says; a blast that leaves a foe on 1 HP doesn't kill it; an unhurt vampire shows no "+0"; odd saved action lists load safely | ec3c4c7 | unchanged |

All four are on main. The page's index.html is the same file as before the night, and the live page (version 1798088464-352d) still holds it.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over. It has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 80). Until you choose, a night can only check the game, not change it. New tonight, for information:
  - 80: in a dead-end corridor, a foe that could reach a rune this turn stops beside it and crosses only on its next turn. Its card tells the truth each turn. Cross at once, or keep the pause?

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main, so the run branch had no pull request.
- **No republish.** Every batch changed only tests and test tools. The live page already held main's game file, so publishing it again would have changed nothing.
- **Balance numbers stay unpinned.** 18 of the planted bugs only changed a number: a cooldown, damage, loot odds, rune counts. I wrote no tests for those, so tuning stays free.
- **I downloaded Firefox and WebKit for testing.** They came from Playwright's own download server into this session's scratch folder. It was free, needed no sign-in, and nothing was installed on your machines.
- **I stopped at about 03:00 with time left.** Three rounds of planted bugs each found about seven gaps. A fourth would likely find more, but at a real cost in usage. About 1,900 possible bugs were never tried, so later nights can go on with the same tool.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main d91123f, and the live page matched main.
- **Cross-engine check:**
  - the agent ran 100 games, then a 500-game soak, all identical;
  - I re-ran it on a seed it hadn't used: 6,600 maps, 3,600 populated floors and 150 games (66,314 actions), plus 53,052 foe cards and damage previews, identical in Node, Chromium 159, Firefox 155 and WebKit 26.6;
  - a self-test plants three differences in one browser, and all three are caught.
- **Tests from the planted-bug rounds:**
  - each round's new tests passed on the real game;
  - I re-planted 12 of the 21 bugs myself, and each made its new test fail at that test.
- **Review:** I read every added test. They check the game as it plays now and pin no balance numbers. No existing test was changed.
- **Full suite on the final main (ec3c4c7):** all 9 suites passed in 217 s. That includes the browser smoke test, the online test and `sim.js`. Afterwards the live page was still version 1798088464-352d.
- **Two small findings, both outside the game:**
  - the test bot shuffles skills in a way that differs between browsers; it only affects the bot;
  - the long ids the game makes differ between browsers past the digits the game keeps, which is harmless.
- **Not checked:** real phones, real Safari (WebKit here is Playwright's build on Linux), the real party database.

## The run

- **Time:** 23:09 to about 03:15.
  - Batch 0 was the baseline.
  - Batch 1 was the cross-engine check.
  - Batches 2 to 4 were three rounds of planted bugs: 75, 80 and 80 bugs, 16, 25 and 19 missed, 7 real gaps closed each round.
- **Agents:** 1 for the cross-engine check, 3 for the planted-bug rounds. I ran rounds 2 and 3 of the planted bugs myself and gave only the sorting and test-writing to agents.
- **Usage:** it can't be measured from here. A heavy night: four agents, and about 2 hours 15 minutes of two-core machine time for the planted-bug runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Without new picks from the proposals, it will only check the game.

**To undo:** nothing went live on the page. To drop the new tests or tools, revert c040ea3, 20d856e, 8f27e20 or ec3c4c7.
