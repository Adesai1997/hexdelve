# Hexdelve, night of 2026-12-31: morning report

Nothing new went live, and the live page is exactly as it was yesterday. I hunted for bugs all night with fresh dice and found none in the game. Both things that looked like bugs were blind spots in my own test tools. I fixed the tools; the page itself didn't change. I didn't build any of the proposals, since you haven't picked any yet.

- **What the hunts covered:** 5,000 made-up fights, 2,650 whole bot runs with every round checked, 8 whole runs played by real taps, clicks and keys, 12 online co-op runs on the mock party database, and 335,000 random inputs. The random inputs ran in Chrome's engine and, for the first time on a long hunt, in Firefox's engine.
- **Two test-tool fixes (the page didn't change):**
  1. In Firefox, pressing Tab on the page's last button ("Keep playing" in the give-up question) keeps the focus there, where Chrome wraps around to the top. The random-input tool took that for a keyboard trap. It now also tries Shift+Tab and flags only a real trap.
  2. Tapping a foe whose card is already pinned unpins it. That's how the page is meant to work. The whole-run tool expected the card to stay pinned. It now checks that the tap unpins, then pins it again.
- **No new proposal.**

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 0 | Baseline: all 9 test suites passed on yesterday's main | (none) | version 1798693544-ef73, the one proved yesterday |
| 1 | Bug hunt in the rules and in Chrome: nothing found | (docs only) | unchanged |
| 2 | Bug hunt in Firefox, whole runs and online co-op. Two test-tool fixes, no game bug | eacd39e, e1f1d37 (test tools only) | unchanged |

## Pending on you

- [ ] **Decide what the nightly build does next.** This is the third night this question has been open. Your choices:
  1. Pick proposals from BACKLOG.md for it to build (15, 16, 23 to 61, 64 to 66, 68 to 83). Small ones: 79 (a console error on resize), 77 (a `<main>` landmark), 60 (the "storage full" wording), 83 (the chest panel over "End turn anyway?" on a phone).
  2. Give it a new job.
  3. Pause it. The last three nights found one real bug between them, so the hunts are giving less each night.
- [ ] **Try online play with two real accounts.** Carried over: it has never been tried against the real party database.
- [ ] **Update the nightly prompt, if you like.** It still says to start with "item 1, procedurally generated items and weapons", which has been done since 2026-12-15. It also asks for `add_repo`, a tool cloud runs don't have; the run used the copy the session already had.

## Decisions made for you

- **I hunted for bugs instead of stopping at once.** None of the open items could be built without your word.
- **Item 1 wasn't rebuilt.** It has been done since 2026-12-15 (599b637).
- **The two test-tool fixes went to main** with the night's notes. They change test tools only, so nothing was republished.
- **One online co-op flag wasn't chased further.** One run reported a confirmed "End turn" missing from the party's history. That run had ten late saves and four reloads. It didn't come back in two reruns of the same run or in a calm rerun. It fits the known late-save gaps in backlog item 74, which the party database can't close.
- **I stopped at about 02:25**, five hours early, to keep the rest of the usage in reserve.

## What was checked

- **Baseline:** all 9 suites passed on main 38ba437 (167 s). The live page's version is the one proved yesterday, and main's game file hasn't changed since.
- **Each tool fix:**
  - it replays its flags clean (the 4 Firefox sessions; whole run d4, 246 actions);
  - it still catches a planted fault: a page that blocks Tab, and a page that never unpins.
- **Review:** a separate reviewer read each tool fix and found no defect. I took both small wording and logic suggestions.
- **Gates on the final branch:** `sim.js 12` passed, and the browser test passed (42 sections, no page errors). The game file is byte for byte main's.
- **Not checked:** real phones, real Safari or Firefox (only their engines, through Playwright), and the real party database.

## The run

- **Time:** 23:09 to about 02:25.
  - Batch 0: the baseline.
  - Batch 1: the rules fuzz, checked bot runs and the monkey in Chrome.
  - Batch 2: the monkey in Firefox (twice, the second time with the fixed check), whole runs by real input, and online co-op.
- **Flags:** 8 in all.
  - 4 in Firefox and 1 in whole runs were the tools' blind spots, now fixed.
  - 1 in Chrome was the known "covered by nothing" check during a scroll.
  - 2 in co-op were the known late-save family.
- **Agents:** 2 reviewers.
- **Usage:** I can't measure it from here. It was a light night, mostly machine time for the hunts.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.

**To undo:** nothing on the page changed. The tool fixes can be reverted with `git revert e1f1d37 eacd39e`.
