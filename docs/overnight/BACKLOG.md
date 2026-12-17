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
