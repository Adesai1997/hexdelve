# Hexdelve nightly backlog

Ranked by value / risk of needing Alan. Take from the top. Mark done items with the date and commit.

## Asked for
1. Procedurally generated items and weapons (asked 2026-12-14). Replace the fixed ITEMS list with generated loot:
   - weapon families that fit classes (blade, bow, staff, mace, dagger, focus) with a base damage bonus and range tweak where it fits;
   - rarity tiers (common, magic, rare, legendary) rolled from a seeded RNG, with tier-coloured names;
   - random affixes from a pool (e.g. +power, +max HP, +armor, +move, lifesteal %, crit chance, poison on hit, cooldown reduction), counts by rarity;
   - generated names from affix + base ("Searing Yew Longbow of the Fox"); item level scales with floor;
   - an equipment slot model (weapon, armor, trinket) with swap/compare UI on chest open; chests and elite foes drop loot;
   - all rolls seeded from state so every client agrees; old saved heroes with `items: [name strings]` must still load.
2. Verify online co-op in two browsers if any test path allows it; otherwise harden the lease loop (timeouts, clearer "another player is acting" UI) and list a morning click-through for Alan.

## Roadmap
3. Fallen-hero chokepoint deadlock: let units end a move on a fallen hero's hex (body drawn underneath), or push the body aside; then tighten the stall limit in tests/sim.js.
4. Solo balance: a single hero rarely wins. Tune scale() for n=1 (fewer foes, or a free companion), re-run the sim, record win rates.
5. Floor themes: per-floor palette and enemy roster (crypt, fungal caves, forge), procedural room types (shrine room, treasure vault, trap corridor).
6. Elite foes with a random modifier (fast, armored, vampiric, explosive), dropping better loot.
7. Character progression between floors: pick one of three upgrades per level instead of fixed +5 HP +1 power.
8. Status-effect icons and tooltips on the map; hover a foe to see its stats and intent.

## Quality (no product decision needed)
9. Undo-safe input: confirm before End turn when a hero still has unused AP.
10. Accessibility: keyboard hex cursor (arrow keys + Enter), focus order, aria-live log.
11. Performance: cache vis() per state rev; avoid recomputing paths on every mouse move.
12. tests/ui_smoke.py: assert on DOM state (floor reached, no page errors) rather than screenshots.
