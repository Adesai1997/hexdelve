# Hexdelve, night of 2026-12-22: morning report

One small speed-up went live on the Hexdelve page overnight (backlog 67): it's on the page now, so there's nothing for you to do. The rest of the night went to hunting for defects in four rounds, one of them new (an accessibility audit). None found a defect in the game.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **Foe cards cost less.** Pointing at a foe used to play its coming turn on a copy two or three times: once for the card's text, once for the red area it can reach, and once more for the line a screen reader speaks when the keyboard cursor lands on it. Now it plays once per foe and state, and all three share the result. Nothing you see changes. | 055ef91 | 1797999953-3138 |

Everything else tonight is notes, tests and test tools, on main as well. The page has not changed since batch 1.

## Pending on you

- [ ] **Try online play with two real accounts.** This is carried over. It has never been tried against the real party database.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 61, 64 to 66, 68 to 78). Until you choose, a night has no listed work left beyond hunting. New tonight, both small and optional:
  - 77: the page has no "main" landmark, so screen-reader users can't jump straight to the game.
  - 78: a hero row is read out as "Brann, knight, 38 of 40 HP" while it shows "Brann · Knight / 38 HP". Voice control by the hero's name still works.
- [ ] Reload any Hexdelve tab left open, so it picks up batch 1. An old tab plays on as before, so this is not urgent.

## Decisions made for you

- **No proposal was taken without your word.** Item 67 was the only backlog item a night may take, so it went first. The rest of the night went to hunting.
- **The two accessibility findings became proposals.** Neither is a WCAG A or AA failure, and they change what screen readers hear.
- **Three "button covered" flags were left as leads, not treated as defects.** See below.
- **I stopped at 01:47 with most of the night left.** Four rounds with the existing tools found nothing in the game. More of the same would mostly spend your usage.

## What the hunting showed

- **The page by random input:** 432 sessions, about 250,000 taps, clicks, keys, scrolls, resizes and reloads at three screen sizes.
  - Four flags, all of one kind: a button that the check found covered. It happened on a different screen each time (End turn in a fight, Leave and Start in the party room twice, Play solo on the home screen).
  - Every one passed three replays, and one also passed a fresh run.
  - On the last flag, the check found nothing at all over the button. That points to the check itself, run in the middle of a scroll or resize on a phone-sized page, not to anything lying over the button.
  - The harness now names whatever it finds over a button, so a real one would show what covers it.
- **Whole runs by real input:** 8 runs to the boss by mouse, touch and keyboard at three sizes, with 36 reloads. 7 won, 1 lost, no defect.
- **Online co-op on the stand-in database:** 12 runs with 2 to 6 players, failed and late saves, reloads and closed tabs. One flag (a page closed during the check) came with a harness error and was clean on two reruns.
- **Rules:** two fuzz runs of random fights with foe cards checked against the real round (the one whose result was kept: 3,773 fights in 2,159 scenes), plus whole bot runs for 2 and 5 heroes with every round checked.
  - One flag, which was the harness being too strict. A poisoned explosive foe that settled down died and burst, and the burst woke its group, so the dead body counted as "awake" until the end of the round. The harness now skips dead foes there.
- **Accessibility audit, a first:** axe-core against WCAG 2.1 A and AA, on 24 screens at desktop and phone width (home, party room, play, a fight with a foe card, a chest, a level-up, the end screen).
  - No colour-contrast failure, no button or field without a name, no invalid ARIA, no duplicate ids.
  - Only proposals 77 and 78 came out of it.

## What was checked

- **Review:** batch 1 had one reviewer. Nothing was must-fix or should-fix, and the verdict was "would ship". One nit was fixed: the new test now proves the card really uses the turn it is handed, and it fails on the page from before.
- **Tests:** all nine suites passed before the page was updated. sim.js, rules.js and the browser smoke test passed again after the fix round.
- **After the update:** I read the live page back. It held the whole of main's index.html plus the batch's new code, and a copy opened at desktop and phone width without page errors.
- **Not checked:** real phones, Safari or Firefox, a real screen reader, and the real party database.

## The run

- **Time:** 23:09 to 01:47, with one batch and four hunt rounds. Agents: one implementer, one reviewer, one auditor.
- **Usage:** it can't be measured from here. This was a light night.
- **Spending:** none. No sign-ins, no writes to the party database, and no change to sharing or the page's permissions.
- **Tonight:** the 23:09 run starts on its own again. Without new picks from the proposals, it will only hunt.

**To undo batch 1:** ask for 055ef91 to be reverted. The page also keeps its older versions; the one from before the night is 1797931100-0b5f.
