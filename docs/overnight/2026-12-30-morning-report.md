# Hexdelve, night of 2026-12-30: morning report

One small fix is live: on a phone, the foe card no longer leaves a thin strip over the End turn button. Nothing for you to do; the page reloads to it by itself. I didn't build any of the proposals, since you haven't picked any yet.

- **The fix:** if you tapped or tabbed to a foe card's close button and then scrolled the page so the map went off the screen, a 22 px sliver of the card stayed at the top. On a phone held sideways it sat over End turn and took the tap meant for it. The card now scrolls away with the map.
- **How it was found:** I hunted for bugs with dice no night had used before. The tools played 2,650 whole bot runs, fought 5,000 made-up fights, played 8 whole runs by real taps, clicks and keys, and gave the page 464,000 random inputs. That last part ran in Chrome's engine and, for the first time on a long hunt, in Safari's engine too. The strip was the only real bug.
- **One new proposal (83):** on a phone, a chest opened mid-fight puts its panel at the bottom of the screen. If you then press End turn with AP left, the "End turn anyway?" buttons can end up under that panel. Nobody gets stuck (Close is right there, and the page scrolls), but where the question should go is your call.

## What went live

| Batch | What you get | Commit | Live page |
|---|---|---|---|
| 1 | The foe card scrolls away with the map, even when it holds the keyboard focus. Before, a strip of it stayed over the page and took taps. 1 new check in the browser test | 0e79a59 | version 1798693544-ef73, read back and confirmed |
| 2 | Bug hunt on the fixed page: whole runs by real input, the monkey in Chrome's and Safari's engines. Nothing new found | (docs only) | unchanged since batch 1 |

## Pending on you

- [ ] **Decide what the nightly build does next.** This is the same question as yesterday, still open. Your choices:
  1. Pick proposals from BACKLOG.md for it to build (15, 16, 23 to 61, 64 to 66, 68 to 83). Small ones: 79 (a console error on resize), 77 (a `<main>` landmark), 60 (the "storage full" wording), 83 (tonight's).
  2. Give it a new job.
  3. Pause it. Until you say, it will keep hunting with fresh dice and fix only clear bugs.
- [ ] **Try online play with two real accounts.** Carried over: it has never been tried against the real party database.

## Decisions made for you

- **I ran a bug hunt instead of stopping at once.** None of the open items could be built without your word. A hunt needs no product decision, and it found a real bug.
- **The fix went live without asking you,** under your standing "Update the live page" choice. It does what the page's own code and the 2026-12-21 fix already promised. No rule and no saved game changed.
- **The chest panel finding became proposal 83, not a fix.** It's a layout choice.
- **No pull request.** Your standing choice ships straight to main.
- **I stopped at 01:45,** almost six hours early. Nothing else could be taken without you, so I kept the rest of the usage in reserve.

## What was checked

- **Baseline before any change:** all 9 test suites passed on main 86df05b. The live page held exactly main's game file.
- **The new check:**
  - it fails on the page before the fix (a phone held sideways, the card strip visible and in the way);
  - it passes on the fixed page.
  - The random input that found the bug replays clean 4 times out of 4 on the fix; before, it failed 2 times out of 3.
- **Review:** a separate reviewer read the change and found no defect. It checked that nothing changes for a card without the focus or on a desktop, and that the game rules are byte for byte untouched.
- **Gates on the fix:** all 9 suites passed (152 s, idle machine), and `sim.js 12` passed.
- **Live proof:** I read the live page back. It holds main's whole file, the fix and the search description. The browser test passed against the page as read back.
- **Not checked:** real phones, real Safari (only its engine, through Playwright), and the real party database.

## The run

- **Time:** 23:09 to 01:45.
  - Batch 0: the baseline.
  - Batch 1: the hunt that found the bug, then the fix.
  - Batch 2: the hunt again on the fixed page.
- **What the hunts found:** 5 flags in all. 1 was the real bug, 1 is proposal 83, and 3 were the test tool's own blind spots. Two of those come from checking a button that sits on the window's last pixel row or mid-resize; the third, in Safari's engine, didn't replay. They're written down in NOTES so the next night spends no time on them.
- **Agents:** 2 (one wrote the fix and its check, one reviewed it).
- **Usage:** I can't measure it from here. It was a light night, mostly machine time for the hunts.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.

**To undo:** republish 86df05b's index.html to the page (the page's version history also keeps 1798088464-352d), then revert 0e79a59.
