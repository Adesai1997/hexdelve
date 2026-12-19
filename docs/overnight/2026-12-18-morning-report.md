# Hexdelve, night of 2026-12-18: morning report

Both batches are on the live Hexdelve page, and nothing is half done. Nothing is waiting on you before you can play. The backlog still held only proposals that need your word, so the night went to two bug hunts and to fixing the clear defects they found.

## What went live

| Batch | What you get | Commit | Live version |
|---|---|---|---|
| 1 | **Area skills tell the truth on the foe card.** Fireball, Volley and Bat swarm no longer say "can't reach it" when the blast would reach the foe; the card says to aim at a hex beside it. Previews count an exploding foe's burst from the same cast, and at 100% crit the card gives the crit damage, not an "or". Between fights, runes show the damage you really take, which never fells. On a phone held sideways, the foe card goes beside the foe and shows its whole text, not 90 px on top of the foe. The map sharpens again when a window moves to a screen with a different pixel ratio. Behind the scenes, odd saves can't crash a descent or push a level past 99, and the page keeps 8 maps in memory instead of all of them | f7b9632 | 1797656351-4499 |
| 2 | **The card no longer covers the hex it tells you to aim at**, so one click there casts. In a fight, the rune hint, the keyboard line and the map mark (red "-6 · falls") warn when a step would bring the hero down. Keyboard and screen-reader players now hear what an area skill would do to each foe, and at a foe out of reach they hear the same aiming advice as the card | 6c17aa8 | 1797658705-bd89 |

## Pending on you

- [ ] **Try online play with two accounts.** It still hasn't been tried on the real party database. Tonight, two and three players on a mock database, mixing tonight's page with yesterday's, played whole runs with no errors and no disagreement.
- [ ] **Reload any Hexdelve tab left open**, so it gets tonight's changes.
- [ ] **Pick from the proposals in BACKLOG.md** (15, 16, 23 to 56). New tonight: 51 to 56. I would look at 55 first: which hex the card should advise. 51 and 52 are balance, 53 and 54 are layout. The nightly run has no listed work until you choose or add something.

## Decisions made for you

- **The rune warning is words only.** It says a step would bring the hero down; it doesn't ask first or refuse the step. Asking would be a new rule.
- **"Aim at a hex beside it" takes the first hex that works**, not the best one. Choosing which hex to advise is proposal 55.
- **Spoken area previews stop at three foes**, nearest first, then "And N more."
- **No pull request.** As on every night, main moves only by fast-forward, after the tests pass.
- **I stopped at 00:45** with time left, to keep part of your usage in reserve; it can't be measured from here. The second hunt found less than the first, and the online part found nothing.

## What was checked

- **Two bug hunts, five hunters.**
  - **Maps:** 4,500 maps and 27,000 floors came back clean.
  - **Bot play:** 600 runs with checks after every action came back clean.
  - **Browser play:** 8 whole solo runs by clicking came back clean.
  - **Layout:** seven screen sizes came back clean.
  - **Taps and clicks:** five pixel ratios, with 0 misses in 400 taps.
  - **Online:** old and new pages playing together came back clean.
  - **Defects found:** 11, none severe. Eight are fixed; three are now proposals, together with three taste calls.
- **Review:** each batch had a separate reviewer and a fix round. Nothing was must-fix. All three should-fix points are fixed, and two of the four nits.
- **Previews against real casts:** about 65,000 area previews were compared with the real cast. They match, except chains of two bursts, which are rare and left as they were.
- **Tests:** all nine test suites passed before each publish.
- **After each publish:** the live page was read back. It held the whole of main's index.html and that batch's new code, and a copy of it started a solo run at desktop and phone width without errors.

**Not checked:** the real party database, real phones, Safari or Firefox, and a real screen reader. Headless Chromium doesn't send the pixel-ratio change by itself, so that fix is tested by firing the event in the test.

## The run

- **Time:** two batches, 23:09 to 00:45, one reviewer each.
- **Usage:** it can't be measured from here, so I paced by feel.
- **What I didn't do:** spend money, sign in, write to the party database, or change sharing. Every publish kept the page's permissions as they were.

**To undo:** ask for a batch to be reverted by its commit. The page also keeps its older versions.
