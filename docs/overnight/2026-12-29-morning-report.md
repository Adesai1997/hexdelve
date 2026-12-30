# Hexdelve, night of 2026-12-29: morning report

The game page didn't change overnight, so there's nothing to reload and nothing you need to do. I finished the bug-planting test I've been running for six nights. The game passed it: no faults found.

- **Every small bug the tool can plant in the rules has now been tried.** That's all 2,135 of them, over 27 rounds since 2026-12-24. Tonight's three rounds took the last 224.
- **The tests now catch 2 more kinds of mistake.** Both are now tests:
  - a floor could have more than one shrine;
  - party data with a hero whose gear slot is empty in an odd way (`null`) would be turned away, instead of loading with empty slots.

  I planted these bugs on purpose for the test. Neither one was in the game. Every other bug that got past the tests only changed a balance number (a skill, monster, upgrade or item value). You tune those yourself, so I leave them untested on purpose, or it made no difference in play.
- **I stopped at 02:20, five hours early.** Every other open item needs your word, so I kept the rest of the usage in reserve.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | Round 25 run whole, after last night's was cut short. 1 new test: a floor has one shrine at most | 738750d | unchanged |
| 2 | Round 26. 1 new test: a hero whose gear is `null` in party data loads with empty slots | 73b3d3d | unchanged |
| 3 | Round 27, the last 64 bugs. No new test needed; the sample is marked complete in the tools and notes | 9a20e7d | unchanged |

All three batches are on main. index.html is byte for byte what it was before the night. The live page (version 1798088464-352d) still has it, so I didn't republish.

## Pending on you

- [ ] **Decide what the nightly build does next.** With the sample done, a night has nothing left to do that doesn't need your word. Three choices:
  1. Pick some proposals from BACKLOG.md for it to build (15, 16, 23 to 61, 64 to 66, 68 to 82). Small, self-contained ones: 79 (a console error when the window is resized), 77 (a `<main>` landmark for screen readers), 60 (the "storage full" wording).
  2. Give it a new job.
  3. Pause it. Until you say, the next run will most likely find nothing to take and stop early.
- [ ] **Try online play with two real accounts.** Carried over: it has never been tried against the real party database.

## Decisions made for you

- **No pull request.** Your standing choice ships straight to main.
- **No republish.** Every batch changed only tests, notes and test tools. The live page already had main's game file.
- **Round 25 ran again in full.** Last night's partial results were gone with that session's scratch folder, and only a whole round can be recorded.
- **The last round took all 64 remaining bugs at once.** I added an option to the bug picker for that. It now says plainly when nothing is left.
- **Balance numbers stay untested,** as on earlier nights, so you can still tune the game freely.
- **I closed the night early,** at 02:20 instead of 07:30, since there was nothing more to take without you.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main fc298dd. The live page was the same version that last night confirmed holds main's game file.
- **Each new test:**
  - I planted its bug myself. The test failed with that bug in place and passed on the real game.
  - It adds one check and changes no existing one.
- **After each batch:** the touched suite, `sim.js 12` and the browser smoke test (`ui_smoke.py`, 42 sections, no page errors) all passed.
- **Full suite on the final commit:** all 9 suites passed in 184 s on an idle machine, including the online test and the browser smoke test. Afterwards the live page was still version 1798088464-352d.
- **Not checked:** real phones, real Safari, and the real party database.

## The run

- **Time:** 23:09 to 02:20. Batch 0 was the baseline.
  - Round 25: 80 bugs, 46 caught, 34 got through, 1 needed a test.
  - Round 26: 80 bugs, 49 caught, 31 got through, 1 needed a test.
  - Round 27: 64 bugs, 18 caught, 46 got through, none needed a test. They were all balance numbers.
- **Agents:** none. I sorted all 111 bugs that got through myself: 32 of them had already been sorted last night, and nearly all the rest were plain table numbers.
- **Usage:** I can't measure it from here. It was a light night: about 2.5 hours of two-core machine time for the planted-bug runs, plus the test runs.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again unless you pause it.

**To undo:** nothing went live on the page. To drop the two new tests, revert 738750d and 73b3d3d.
