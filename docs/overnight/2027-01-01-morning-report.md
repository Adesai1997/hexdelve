# Hexdelve, night of 2027-01-01: morning report

Nothing new went live, and the live page is exactly as it was. I hunted for bugs with fresh dice and found none: not in the game and not in the test tools. I didn't build any of the proposals, since you haven't picked any yet.

- **What the hunts covered:**
  - 4,153 made-up fights;
  - 2,650 whole bot runs with every round checked;
  - 334,000 random inputs: 165,000 in Chrome's engine and 123,000 in WebKit, the engine behind Safari, plus 5,300 from whole runs;
  - 8 whole runs played by real taps, clicks and keys;
  - 12 online co-op runs on the mock party database.
- **One co-op flag, already known:** a player was told "The party has moved on" for an End turn that in fact counted. That's the late-save case in backlog item 74(c). The party database can't close it. It didn't come back when I ran the same co-op run twice more and once on a calm connection.
- **No new proposal.**

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 0 | Baseline: all 9 test suites passed on yesterday's main | (none) | version 1798693544-ef73, unchanged since 2026-12-30 |
| 1 | Bug hunt in the rules and in Chrome: nothing found | (docs only) | unchanged |
| 2 | Bug hunt in WebKit, whole runs and online co-op: nothing new | (docs only) | unchanged |

## Pending on you

- [ ] **Decide what the nightly build does next.** This question has been open for four nights. Your choices:
  1. Pick proposals from BACKLOG.md for it to build (15, 16, 23 to 61, 64 to 66, 68 to 83). Small ones: 79 (a console error on resize, which WebKit counted 467 times tonight), 77 (a `<main>` landmark), 60 (the "storage full" wording) and 83 (the chest panel over "End turn anyway?" on a phone).
  2. Give it a new job.
  3. Pause it. The last two nights found nothing in the game, so the hunts have very little left to find.
- [ ] **Try online play with two real accounts.** Carried over: it has never been tried against the real party database.
- [ ] **Update the nightly prompt, if you like.** It still says to start with "item 1", which has been done since 2026-12-15. It also asks for `add_repo`, a tool cloud runs don't have. The run used the copy the session already had.

## Decisions made for you

- **I hunted for bugs instead of stopping at once.** None of the open items could be built without your word.
- **Item 1 wasn't rebuilt.** It has been done since 2026-12-15 (599b637).
- **The co-op flag wasn't chased further.** It matches 74(c) word for word, and three reruns came up clean.
- **I stopped at about 01:40**, six hours early, to keep the rest of the usage in reserve.
- **No new traps went into NOTES.md.** The night turned up nothing new.

## What was checked

- **Baseline:** all 9 suites passed on main f2796cd (171 s).
  - The live page's version is the one proved on 2026-12-30.
  - Main's game file hasn't changed since then (same blob, aee17b6).
- **Every flag was replayed:** the one co-op flag, twice and once calm. The random-input, whole-run, rules and checked-run hunts raised no flags.
- **Review:** no code changed tonight, so there was nothing to review.
- **Not checked:** real phones, real Safari or Firefox (only their engines, through Playwright), and the real party database.

## The run

- **Time:** 23:09 to about 01:40.
  - Batch 0: the baseline.
  - Batch 1: the rules fuzz, the checked bot runs and random input in Chrome.
  - Batch 2: random input in WebKit, whole runs by real input, and online co-op.
- **Flags:** 1 in all, the known late-save case (74(c)).
- **Agents:** none were needed, since nothing was built.
- **Usage:** I can't measure it from here. It was a light night, mostly machine time for the hunts.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.

**To undo:** nothing to undo. Only the night's notes changed.
