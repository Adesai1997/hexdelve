# Hexdelve nightly backlog

Ranked by value / risk of needing Alan. Take from the top. Mark done items with the date and commit.

## Asked for
1. DONE 2026-12-15 (599b637). Procedurally generated items and weapons (asked 2026-12-14). Replace the fixed ITEMS list with generated loot:
   - weapon families that fit classes (blade, bow, staff, mace, dagger, focus) with a base damage bonus and range tweak where it fits;
   - rarity tiers (common, magic, rare, legendary) rolled from a seeded RNG, with tier-coloured names;
   - random affixes from a pool (e.g. +power, +max HP, +armor, +move, lifesteal %, crit chance, poison on hit, cooldown reduction), counts by rarity;
   - generated names from affix + base ("Searing Yew Longbow of the Fox"); item level scales with floor;
   - an equipment slot model (weapon, armor, trinket) with swap/compare UI on chest open; chests and elite foes drop loot;
   - all rolls seeded from state so every client agrees; old saved heroes with `items: [name strings]` must still load.
2. DONE 2026-12-15 (f7d432f, tested on a mocked database only; the two-account click-through is in the 2026-12-14 morning report). Verify online co-op in two browsers if any test path allows it; otherwise harden the lease loop (timeouts, clearer "another player is acting" UI) and list a morning click-through for Alan.

## Roadmap
3. DONE 2026-12-15 (c9bedef). Fallen-hero chokepoint deadlock: let units end a move on a fallen hero's hex (body drawn underneath), or push the body aside; then tighten the stall limit in tests/sim.js.
4. DONE 2026-12-15 (c9bedef). Solo balance: a single hero rarely wins. Tune scale() for n=1 (fewer foes, or a free companion), re-run the sim, record win rates.
5. DONE 2026-12-15 (1d90542). Floor themes: per-floor palette and enemy roster (crypt, fungal caves, forge), procedural room types (shrine room, treasure vault, trap corridor).
6. DONE 2026-12-15 (b9a673e). Elite foes with a random modifier (fast, armored, vampiric, explosive), dropping better loot.
7. DONE 2026-12-15 (1d90542). Character progression between floors: pick one of three upgrades per level instead of fixed +5 HP +1 power.
8. DONE 2026-12-15 (b9a673e). Status-effect icons and tooltips on the map; hover a foe to see its stats and intent.

## Quality (no product decision needed)
9. DONE 2026-12-15 (c9bedef). Undo-safe input: confirm before End turn when a hero still has unused AP.
10. DONE 2026-12-15 (7dc51af, not tried with a real screen reader). Accessibility: keyboard hex cursor (arrow keys + Enter), focus order, aria-live log.
11. DONE 2026-12-15 (f7d432f). Performance: cache vis() per state rev; avoid recomputing paths on every mouse move.
12. DONE 2026-12-15 (c9bedef). tests/ui_smoke.py: assert on DOM state (floor reached, no page errors) rather than screenshots.

## Found on the night of 2026-12-14 (proposals, not asked for by Alan)
Items 15 and 16 are taste or scope calls: wait for Alan's word. The rest are quality work a nightly run may take.
13. DONE 2026-12-16 (d91ab62). Bump the save version when fields are added (it stayed at 2 through batches 3 and 5) and keep a set of real saves from each shipped version as a test.
14. DONE 2026-12-16 (d91ab62). Fleeing while a fallen hero lies next to the foes can restart the fight at once, with a 30% heal each time.
15. Solo finds many items (about 9 a run) and wins about half its bot runs. Retune chests or elites for one hero if it feels too generous.
16. Touch screen readers have no way to explore the map. The keyboard cursor covers desktop only.
17. DONE 2026-12-16 (b971a1c). The outermost pixels of the map darken a little with each repaint.
18. DONE 2026-12-16 (b971a1c, the test bot was at fault and no rule changed). One fight in about 13,000 tuning runs never ended (2 heroes, a variant that did not ship). Not traced.
19. DONE 2026-12-16 (b971a1c, about 80 s for everything with tests/all.js). Tests take about 4 minutes in all. tests/ui_smoke.py alone is 76 s.

## Found on the night of 2026-12-15 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (0e3482f, 812fdd7). These are new features, balance or taste: wait for Alan's word.
20. DONE 2026-12-16 (89b5a9c, online parts tested on a mocked database only). A solo run can't be given up. There is no restart or leave control, so the only way out is to win or lose.
21. DONE 2026-12-16 (89b5a9c, online parts tested on a mocked database only). A player who leaves the lobby leaves their heroes behind, and nobody else can remove them. They can fill the six places.
22. DONE 2026-12-16 (89b5a9c, online parts tested on a mocked database only). After closing the tab, a player needs the party code to get back into a running online party. The page could remember it.
23. Where online play is unavailable, "Start a new party" replaces a saved solo run without asking.
24. A tap with an area skill fires at once, without a preview of the area. On a mouse, hovering shows it.
25. Foes can wait for ever if the heroes only end their turns: one that stands next to a hero may hold out for a wounded one behind, and a weak foe that won't cross a rune can block those behind it. Attacking always ends the fight. Fixing it changes balance.
26. A foe standing unseen on explored floor leaves a gap in the lit hexes, which gives it away.
27. On very slow connections (over a second per call) with three players acting at once, about a quarter to a third of the clicks end in "nothing was saved, try again". Waiting longer before giving up would help.
28. Once the player who started a party is gone for good, nobody can remove the heroes others left behind there. Starting a new party is the way round it.

## Found on the night of 2026-12-16 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (c285fc0, 1f22e80). These are product choices: wait for Alan's word.
29. Fairer turns for three or more busy players. Waiting players would ask for a turn with a short note in a new document of the party database, `lk/<code>-w`. Built and tested on the mock on branch goodnight/2026-12-16-turn-notes, not shipped, as it makes the page write a new kind of document. A plain pause is live instead, with nearly the same numbers, so it is only worth it if online play still feels unfair.
30. Skills that can do nothing still cost AP and cooldown: Prayer with everyone healthy, Frost nova with no foe in reach, Mend on a healthy hero. Grey them out, refuse them, or leave it?
31. An area skill fires at an empty hex when a partner kills the target first. Refuse it when no foe is left there?
32. Cooldowns stand still while a hero is down. Let them run on?
33. A hero revived in the middle of a round has no AP, yet the round waits for that player to end their turn.
34. Going home from a finished online run takes the party off "Your parties", though the heroes stay in it and may be in the next run.
35. Above about 1.1 seconds a call, every online action asks for the lease twice, so it takes about 7 seconds. Remembering the longer lease would halve that, but a page closed halfway would then hold the others up for longer. Goes with 27.
36. The log says who was hit, not for how much. Screen readers now hear the health that is left.

## Found on the night of 2026-12-17 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (bf2ab81, 2a9c7ef, ecd4b58). These are product choices: wait for Alan's word.
37. After a reload, a level-up choice that is waiting shows only its badge and button. Open the choice by itself once per page load?
38. Gear with "poison on hit" quietly replaces a weaker poison from a skill (Bat swarm's 2 becomes 3), but the skill text still says 2. Show the dose that will land?
39. Heal numbers float at their full size even when little or nothing is healed (Drain at full health, Mend on a slightly hurt ally). Show what was really healed?
40. Doom mark says "+50% from hits, but not from poison", yet runes and bursts get the +50% too. Change the rule or the text?
41. A chest opened in a fight puts the item on at once, though Equip is otherwise locked in a fight.
42. A taunted Goblin shaman still mends instead of coming for the hero who taunts. Let taunt win, or say "foes that attack"?
43. A walk that ends on a rune and starts a fight there still gets the between-fights rule (a rune never fells), which favours the player. Pick one rule.
44. A move or skill sent just before a forced round counts in the next round, as only End turn and a forced round carry the round number.
45. "Away" players are forgotten at the start of each run, so the first fight of every run waits two minutes again for a player who left in the last one.
46. An open chest shows its panel in both tabs of one player, and a reload closes it; with a full bag, what was left behind is then only in the log.
47. "Play solo on this device" doesn't say that it continues a saved run when there is one.
48. On a desktop, the chest and level-up panels can cover the hero. "Back to the party room" says nothing to screen readers, and buttons say "Tap again" to keyboard users too.
49. A party with a "created" time far in the future stays at the top of the open-party list for good. Ignore times more than a day ahead?
50. A vault's guards and an elite are announced again each time their group wakes. Since 2026-12-17 the vault line only comes while a chest is left; the elite line needs a new saved field to stop repeating.

## Found on the night of 2026-12-18 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (f7b9632, 6c17aa8). These are product choices: wait for Alan's word.
51. The party room says foes hit "×1.06" harder for two heroes, but damage is rounded on small numbers, so for two heroes only 2 of 33 foe kinds hit harder, and for four a goblin goes from 3 to 4 (+33%). Change the text to the real numbers, or round by chance? (2026-12-20: measured over floor 1, the real factor is ×1.00 for two and three heroes, shown ×1.06 and ×1.12; ×1.24 for four, shown ×1.18; ×1.38 for six, shown ×1.30.)
52. Total crit has no cap: gear stops at 50%, but Keen eye can be offered again, so two of them and full gear reach 100% or more. The text is right since tonight; should crit stop at, say, 75%?
53. Between 901 and about 1060 px wide the map scrolls sideways, while at 900 px it fits (two columns start at 901). Raise the two-column width to about 1080 px, or narrow the side panel there?
54. Status icons and their turn counts are small (about 8 px tall on a phone) and a little blurred at pixel ratio 1. Draw them at whole pixels with a larger floor?
55. "Aim at a hex beside it" picks the first hex that works, not the best: another hex beside the foe can do more or less, as when an exploding foe is in one area and not the other. Name the hex ("to its east") or pick the one that does most?
56. On very small phones held sideways (568x320) the foe card above or below a foe can be as short as 45 px. It no longer covers the foe, as it did in about half the positions. Scroll the map so the foe sits nearer an edge?

## Found on the night of 2026-12-19 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (9eb7129). These are product choices: wait for Alan's word.
57. A chest opened with a full bag puts the find in the bag and throws out the least valuable older item. The log names it, but the chest panel shows only the new item. Name the item that was pushed out in the panel?
58. Party data from another page can hold a unit standing in a wall, two living units on one hex, a hero "down" with health left, or negative health. Loading accepts it and play goes on without errors. Refuse such a party, or put it right on load?
59. If odd saved data holds a class upgrade twice, the copy becomes a choice in line. That choice shows at the next descent, so on the last floor it is never offered. Normal play can't produce this. Offer it at once instead?
60. When saving fails (storage full), the warning says the run "is lost when you close or reload the page", but a reload brings back the last point that was saved, without saying so. Reword the warning ("progress since the last save is lost"), or say on reload that the run went back?

## Found on the night of 2026-12-20 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (c2b02fd, 70138d9). 61 to 66 are product choices: wait for Alan's word. 67 is quality work a nightly run may take.
61. The party room says a lone hero meets "~2 foes" a room, but over 400 seeds it is about 2.5. The estimate (roomFoes) runs 0.1 to 0.28 under the real average for every party size, which only shows when the rounding tips, as it does for one hero. Refit the estimate, or show one decimal?
62. DONE 2026-12-21 (517ad8a, Alan chose it). Poison and Doom on a foe vanish when its group loses track of the party: a group that goes back to rest has its effects cleared, and resting foes take no poison ticks. Venom blade, Bat swarm and gear poison then do less than their text says. Let effects run on while foes rest?
63. DONE 2026-12-21 (517ad8a, Alan chose it). Overkill counts towards healing. Drain, gear lifesteal and a vampiric elite heal from the whole hit, not from the health that was there: a Drain of 6 on a foe with 1 HP heals 3. The texts say "the damage dealt". Count only what was taken? Goes with 39.
64. On a small phone held sideways (568x320), an open chest or level-up panel covers the whole map below the top bar. Its content scrolls, so it can be used, but no part of the map shows until it is closed. Goes with 48 and 56.
65. Text ignores the browser's own font-size setting, as every size is in pixels (page zoom works, so this meets WCAG). With text at 200%, the home heading's last word runs off the right edge at 1280 px, and at 375 px "Defeated" widens the end card so its text and button are cut off. Move to rem, or cap those two headings?
66. A full repaint after every action redraws the whole floor. In headless Chromium at 4x CPU throttling it takes 48 ms (1280 px, pixel ratio 2) to 87 ms (375 px, pixel ratio 3), mostly the browser rasterising the canvas, not the game's own drawing (about 4 ms). Worth measuring on a real phone before changing anything.
67. DONE 2026-12-22 (055ef91). Hovering a foe plays its turn on a copy twice (once for the card, once for the threat area): about 3 ms extra at 4x throttling. Remember intent per state and foe. Low value; mind the cache traps in NOTES.

## Found on the night of 2026-12-21 (proposals, not asked for by Alan)
Clear defects found that night were fixed at once (d7bf372, 4abf59e, 4fd9bc5). These are product choices or need a bigger change: wait for Alan's word. 75 and 76 are for information.
68. A player who closes the tab costs the others 20 seconds every round, for the rest of the run. "End the round now" opens after 20 s and works, but pressing it never marks the leaver away: only 120 s without any action from anyone does, and the others' End turns keep resetting that. Mark a player away the first time a round is ended for them? Goes with 45.
69. Poison numbers float over hexes nobody sees, and follow the unseen foe from round to round, which gives its place away. Since 2026-12-21 resting foes tick too. Hide numbers on hexes out of sight? Goes with 26.
70. On a phone, a pinned foe card can lie over another foe. With a skill picked, a tap on that foe closes the card and casts nothing; the skill stays picked. Keep the card clear of every foe in reach, or let the tap through?
71. Online and alone, a reload within about a second of a late write landing loses the newer move without a word: the page waits 0.5 to 1.4 s before it puts its state back. Put it back at once when no other member is there, or warn on leaving the page?
72. When the starter takes a hero out while its owner's late write is on its way, the end state is right, but the owner can be left without the "your hero was taken out" line.
73. Six players on a link of 100 to 400 ms a call take 17 to 40 s a round (about 26 s), and 8% of presses end in "Other players kept the party busy" after a 15 s wait. Goes with 27, 29 and 35.
74. What is left of the late-write holes after 2026-12-21, all needing a write that lands late and nobody else looking: (a) if a player who never heard a save's second try builds on its late first write, the move the second try was built on is lost; (b) the ordinary put-back gives the state a new lease number, so a teammate's move made on top of it meanwhile and then covered can be overwritten. (c) a player can be told "The party has moved on, so that is no longer possible" for a move whose earlier write then lands late and stays (once in a soak of 6 runs with a late write on every fifth save). All three would need the store to refuse stale writes, which it can't, or one more field in the party document.
75. For information: rules 62 and 63 against the rules before them, same bot and seeds, 150 runs a party size. Won: 1 hero 53.3% to 53.3%, 2 heroes 43.3% to 44.0%, 3 heroes 58.7% to 55.3%, 4 heroes 72.0% to 68.0%, 6 heroes 84.0% to 82.7%. Each row is within about 1.5 standard errors; pooled it is about -1.6 +- 1.1 points, so a small drop is possible and not proven. Rounds and hero deaths did not move.
76. For information: rule 62 almost never comes up in play. In 438 bot runs a foe settled down in the middle of a fight 10 times, once with an effect on it; over 400 seeds of "poison, then run", foes always kept up. It matters in hand-made cases and for a party that really flees.

## Found on the night of 2026-12-22 (proposals, not asked for by Alan)
No clear defect was found that night. An automated accessibility audit (axe-core, WCAG 2.1 A and AA, 24 screens at 1280 and 375 px) found no colour-contrast failure, no nameless control and no invalid ARIA. These two are small and optional: wait for Alan's word.
77. The page has no `<main>` landmark, so screen-reader users can't jump straight to the game (axe best practice, not a WCAG A/AA failure). Wrap the screens in `<main>`?
78. A hero row's spoken name differs from its visible text: it shows "Brann · Knight / 38 HP" and is read as "Brann, knight, 38 of 40 HP" (on level-up the badge order differs too). Voice control by the hero's name still works. Make the visible text and the name match word for word (WCAG 2.5.3, label in name)?

## Found on the night of 2026-12-23 (proposals, not asked for by Alan)
That night the page was first tried in Firefox and WebKit (the engine behind Safari). One clear defect was fixed at once (see the morning report). This one is small and optional: wait for Alan's word.
79. Resizing the window (seen on desktops, and once on a phone held sideways in a whole run) makes the map box raise "ResizeObserver loop completed with undelivered notifications" as an error event, in Chromium as well as Safari: the box's observer resizes the map canvas, which changes the box's own height inside the same callback. Nothing visible goes wrong (the skipped notice comes a frame later), but Safari's console shows an error each time. Doing the refit in the next animation frame would stop it, at the cost of one frame with the old map size.

## Found on the night of 2026-12-24 (proposals, not asked for by Alan)
No defect was found that night. The rules give identical results in Chrome's, Firefox's and Safari's engines, and three mutation samples closed 21 test gaps (no rule changed). For information only:
80. In a dead-end corridor with a rune and no way round, a foe that could reach the rune this turn stops beside it and crosses only on its next turn (row of floor 2,8 to 16,8, knight at 2,8, goblin at 12,8, rune at 8,8: the goblin goes to 9,8, then 8,8 taking the rune, then 4,8). The foe card tells the truth each turn. Cross at once, or keep the pause?

## Found on the night of 2026-12-25 (proposals, not asked for by Alan)
No defect was found that night. Four more mutation samples closed 27 test gaps (no rule changed). For information only, all about hand-made saves or party data that normal play never produces:
81. Loading doesn't check that a worn weapon suits the hero's class (a knight could load wearing a bow), and accepts foes with 0 HP or less. Play never makes either. Refuse such data on load, or leave it?
82. The rules let a fallen hero lying on the stairs take the party down; the page shows no Descend button for them. Out of a fight a hero stays down only with no free hex anywhere, so a living hero would be on the stairs too and could go down anyway. Nothing changes for players.

## Found on the night of 2026-12-26 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. Five more mutation samples (rounds 8 to 12) closed 29 test gaps with 26 tests (no rule changed). For information only: nothing a player would notice.

## Found on the night of 2026-12-27 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. Six more mutation samples (rounds 13 to 18) closed 30 test gaps with 28 tests (no rule changed). For information only: nothing a player would notice.

## Found on the night of 2026-12-28 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. Six and a bit more mutation samples (rounds 19 to 24, and 69 mutants of round 25) closed 24 test gaps with 24 tests (no rule changed). For information only: nothing a player would notice. Two of the tests hold that a hero with no AP left can use no skill, so a skill made to cost 0 AP would now fail them (see NOTES).

## Found on the night of 2026-12-29 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. The last three mutation samples (round 25 in full, rounds 26 and 27) closed 2 test gaps with 2 tests (no rule changed), and finished the sample: every one of the 2135 small faults the tool can plant in the rules has now been tried. For information only: nothing a player would notice. Every item a night may take without Alan's word is done.

## Found on the night of 2026-12-30 (proposals, not asked for by Alan)
One clear defect found that night was fixed at once (0e79a59: a foe card holding the keyboard focus left a strip over End turn once the map was scrolled off the screen). This one is a layout choice: wait for Alan's word.
83. On a phone, a chest opened in a fight puts its panel over the bottom of the screen. Pressing End turn with AP left then asks "End turn anyway?", and its buttons can fall under the chest panel (seen at 320x568). Close is on the panel and the page scrolls, so nobody is stuck. Scroll the question above the panel, close the panel when End turn is pressed, or leave it? Goes with 48 and 64.

## Found on the night of 2026-12-31 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. The hunts used fresh dice: 5000 fuzzed fights, 2650 checked bot runs, the monkey in Chrome's engine and, for the first time on a long hunt, in Firefox, 8 whole runs by real input and 12 online co-op runs on the mock store. Two test tools had blind spots, fixed in the tools only (the page did not change): Firefox keeps the keyboard focus on the page's last button when Tab is pressed, and a second tap on a pinned foe card unpins it. For information only: nothing a player would notice.

## Found on the night of 2027-01-01 (proposals, not asked for by Alan)
No defect was found that night, and no new proposal. The hunts used fresh dice: 4153 fuzzed fights, 2650 checked bot runs, the monkey in Chrome's engine and in WebKit (Safari's engine), 8 whole runs by real input and 12 online co-op runs on the mock store. One co-op run showed the known late-write case of item 74(c) once; it did not come back on reruns. For information only: nothing a player would notice.
