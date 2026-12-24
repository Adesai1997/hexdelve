# Hexdelve, night of 2026-12-23: morning report

One fix went live on the Hexdelve page overnight, so there's nothing for you to do. It's for keyboard players in Safari and Firefox: the focus no longer ends up hidden behind an open chest or level-up panel. To find it, I ran the game in Firefox and in WebKit (the engine behind Safari) for the first time. After the fix, two more rounds in both found no defect in the game.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **The keyboard focus stays in sight above an open panel in Safari and Firefox.** On a narrow screen, a chest or level-up panel covers the bottom of the page. Chrome already lifted whatever Tab reached above that panel. In Safari, the page checked the focus too early, before Safari had scrolled to it, so a button could end up hidden under the panel. In Firefox, an element could stay half cut off at the top of the screen. Both are fixed. In Chrome nothing changes. | 78d34a2 | 1798088464-352d |

The test tools also got a switch to run in Firefox and WebKit (see below). They are on main as well. The page has not changed since batch 1.

## Pending on you

- [ ] **Try online play with two real accounts.** Carried over. It has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 79). Until you choose, a night can only hunt for defects. New tonight, small and optional:
  - 79: resizing the window makes the map raise a harmless "ResizeObserver loop" error. It does this in every browser, but only Safari's console shows it. Nothing on screen goes wrong. The fix would refit the map one frame later.
- [ ] Reload any Hexdelve tab left open so it picks up batch 1. An old tab plays on as before, so this is not urgent.

## Decisions made for you

- **The focus defect was fixed without asking.** Chrome already does what the page promises, and the fix needs no new saved data and no new database document.
- **The ResizeObserver error became proposal 79, not a fix.** It is harmless, and fixing it changes when the map refits.
- **I downloaded Firefox and WebKit for testing.** They came from Playwright's own download server into this session's scratch folder. It was free, needed no sign-in, and nothing was installed on your machines.
- **I stopped at 01:32 with most of the night left.** After the fix, two rounds across both browsers found nothing in the game. More of the same would mostly spend your usage.

## What the hunting showed

**Round 1: the browser smoke test in Firefox 155 and WebKit 26.6**
- The first runs failed 23 of 42 sections in Firefox and 9 in WebKit.
- Two agents sorted every failure. All but one came from the test, not the game:
  - Several Firefox pages in one browser take the keyboard from each other.
  - Some sections use tricks only Chrome has.
  - WebKit scrolls in whole pixels, which put one element 0.4 px off.
  - WebKit sends no storage events between local files.
  - In Firefox, two quick scripted clicks landed on the same spot and counted as a double tap.
- The one real defect is batch 1.
- After the fix:
  - Chrome passes all 42 sections.
  - Firefox passes 36 and skips 6 that need Chrome.
  - WebKit passes 35 and skips 7.

**Round 2: random input and whole runs in both browsers**
- 84 random-input sessions with about 39,000 taps, clicks, keys, scrolls and resizes.
- 27 whole runs to the boss by touch and keyboard: about 7,700 game actions from about 17,000 inputs.
- One flag. The test's own tap raced a late scroll in Firefox. It did not happen again in two Firefox replays or in Chrome or WebKit.

**Round 3: online co-op on the stand-in database in both browsers**
- The 44 online cases.
- 8 soaks with 3 and 5 players, failed and late saves.
- No violations. Three test failures:
  - One reads error text that only Chrome writes.
  - Two were timing under load. Each passed twice when run alone.

## What was checked

- **Review:** batch 1 had one reviewer, who found nothing that had to be fixed and said it would ship.
  - The one should-fix was done: the new browser switch could have slipped into the full test run. It can't now, and I proved that by setting the switch while running every suite.
  - The comment that overstated "nothing changes in Chrome" was corrected.
- **Tests:** all nine suites passed before the update. So did the browser smoke test in Chrome, Firefox and WebKit, and `sim.js 12`.
- **After the update:** I read the live page back. It held the whole of main's index.html and the fix's code. A copy opened at desktop and phone width without page errors.
- **Not checked:** real phones, real Safari (WebKit here is Playwright's build on Linux), a real screen reader, and the real party database.

## The run

- **Time:** 23:09 to 01:32. One batch and three hunt rounds. Agents: 2 triage, 1 implementer, 1 reviewer, 1 more triage, 2 hunters.
- **Usage:** it can't be measured from here. A light to medium night.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Without new picks from the proposals, it will only hunt.

**To undo batch 1:** ask for 78d34a2 to be reverted. The page also keeps its older versions; the one from before the night is 1797999953-3138.
