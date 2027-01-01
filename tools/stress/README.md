# Stress harnesses

Long, random hunts for defects, kept from the night of 2026-12-21. They are not gates: `tests/all.js` does not run them, and a flag from one is a lead, not a verdict.

- Every script finds the repo from its own place and reads `index.html` there. `PAGE=<file>` tests another page.
- Everything they write (logs, failing runs, pictures, prepared saves, the hooked copy of the page) goes to `out/` next to the script, or to `OUT=<dir>`. `out/` is ignored by git.
- `load.js` is shared by the node scripts: the rules of the page, a file or a revision in a vm of their own, as `tests/logic.js` does for the repo's page.
- Needs node, python3 with playwright and its Chromium. Run one browser job at a time on two cores.
- An old page comes from git when asked for, never from a stored copy: wherever a page is named, a revision works (`4abf59e`).
- Other engines (monkey, deep and `coop/stress.py`): `ENGINE=webkit` or `ENGINE=firefox` before the command plays in Playwright's WebKit (Safari's engine) or Firefox; the default is chromium. Point `PLAYWRIGHT_BROWSERS_PATH` at the folder holding those browsers (`python3 -m playwright install webkit firefox`). Output then goes to `out/<engine>/`, so a replay names that folder (`ENGINE=webkit python3 tools/stress/monkey/monkey.py replay tools/stress/monkey/out/webkit/fail-23.json`). What differs, as in `tests/ui_smoke.py`: Firefox has no `is_mobile`, so touch sizes there are touch without the mobile viewport; pages sharing one Firefox take the window's activation from each other and keys then do nothing, so run one job at a time there (both scripts open one page at a time); Firefox scrolls a locator's target to the middle of the viewport, so two quick clicks can count as the page's double tap (monkey waits after Play solo); WebKit's harmless `ResizeObserver loop` on desktop resizes (BACKLOG 79) is counted (`resizeobserver_loop` in `TOTAL` and in the deep result), not failed. None of them uses CDP, so nothing is skipped. `coop/stress.py` writes no per-engine folder (only a refused state goes to `out/`); it drops `is_mobile` in Firefox too and counts the ResizeObserver loop in its `stats` line instead of a `page error` violation.

## coop/ : online co-op on a mock store

`lib.py` holds the mock (copied from `tests/online.py` on 2026-12-22, never imported; bring later changes over by hand) and a world of players in one browser.

```
python3 tools/stress/coop/stress.py --n 3 --profile fast --fault 0.05 --late 0.12 --burst 3 --secs 60 --settle 10 --seed 202   # smoke, 75 s
bash tools/stress/coop/runq.sh                                    # long: the 12 runs of queue.txt, two at a time, 20 minutes, logs in out/q<n>.log
python3 tools/stress/coop/stress.py --n 4 --secs 150 --fault 0.03 --chaos 0.03 --pages new,4abf59e,517ad8a --seed 12    # three page versions in one party
python3 tools/stress/coop/lobby.py --profile fast --fault 0.03 --seed 2        # party-room races, six players, four scenes, 60 s
python3 tools/stress/coop/det.py wipe 8        # scripted late writes: wipe wipe2 mimic ackrace. 30 s each
python3 tools/stress/coop/det2.py gap 8        # scripted: gap gapre gapctl leave_late leave_late_alone rm_late rm_start tabs2 reloadwin fightsleep sleep_get sleep_set sleep_acq sleep_idle sleep_perf
python3 tools/stress/coop/away.py              # a player closes the tab in a fight: what it costs the others each round, 80 s
```

`stress.py`: N players, one hero each, play through the page's own `act()` with `tests/bot.js` as the brain, while the store is slow, fails, answers late and lands writes 4 to 7 s late; tabs reload and close. Every few seconds play stops and every page must show what the store holds. Its options are listed at the top of the file.

Reading it: the `DONE` line counts actions, writes and `forks` (writes that are not part of the final history: late writes that were put right), and ends in `violations <n>`. Each `VIOLATION <kind>` line is printed when found:
`diverged` a page differs from the store with nobody mending it; `stuck`; `lost` a move was called saved and is not in the final history; `misinformed` a move was called refused and is in it; `doubled` an action counted twice; `rev`, `fc` a counter went back; `state`, `rules` an invariant; `refused state` some page version cannot load a state another wrote (kept in `out/refused_*.json`); `stalled`; `page error`; `harness` the harness's own trouble.
`det.py` and `det2.py` print a time line and one `RESULT` line; the comment above each case says what it sets up.

Replaying: a seed fixes the dice, not the timing, so a run does not repeat exactly. Run the same line twice more, then once calm (no `--fault`, `--late`, `--chaos`). To pin a sighting down, script its order of events as a case in `det2.py` with `st.fault(who,'set','gate',ev=...)` (a write that lands when you say) and `'ack'` (an answer that waits): that is how all three defects below were proven.

## monkey/ : random input on the solo page

```
python3 tools/stress/monkey/monkey.py run 1 1 300 2 375x667      # smoke: session 1, 300 events, phone size, 20 s (7 s more the first time, for the prepared saves)
python3 tools/stress/monkey/monkey.py run 0 300 500 60           # long: up to 300 sessions of 500 events at all three sizes, one hour at most
python3 tools/stress/monkey/monkey.py replay tools/stress/monkey/out/fail-23.json 2     # play a failing session again, twice
python3 tools/stress/monkey/monkey.py reduce tools/stress/monkey/out/fail-23.json 4     # cut it down for up to 4 minutes, writes fail-23.json.min.json
python3 tools/stress/monkey/card.py                               # where the foe card sits while the map is scrolled, four sizes
```

Seeded taps, clicks, keys, held keys, scrolls, resizes, flips, reloads and typed names at 1280x860, 375x667 and 844x390, starting from a fresh party or from prepared saves (a fight, a chest, a level-up, the boss, nearly won, nearly lost; `gen.js` makes them from the page's rules). After every event: page errors, the state against `okState` and `loadState`, the stored run against memory, units and limits, focus on something hidden, a screen with no way on, sideways scroll, `undefined` or `NaN` in any text, growth of nodes and listeners.

Reading it: one JSON line a session (`ev` inputs, `floor`, `scr` screens seen, `fail`) and a `TOTAL` line with `fails`, the session numbers that failed. `fail` starts with the kind: `hscroll:`, `stuck:`, `save:`, `focus:` and so on.
A session number alone names its size, start and seed, so `run 23 1 500 5` plays session 23 again. `replay` prints the step and the failure each time: `3 None` means all 3 events passed. A `focus: Tab does not leave` flag needs Shift+Tab to be held too: at the page's last tab stop headless Firefox keeps the focus where Chromium wraps (2026-12-31).
`foe-card.min.json` is the night's find, reduced: it passes on the current page and fails on the one before the fix:
`git show 517ad8a:index.html > tools/stress/monkey/out/old.html; PAGE=tools/stress/monkey/out/old.html python3 tools/stress/monkey/monkey.py replay tools/stress/monkey/foe-card.min.json`

## deep/ : whole solo runs by real input

```
python3 tools/stress/deep/deep.py run s1 375x667 touch 2 202 60      # smoke: name, size, mouse|touch|kb, heroes, seed, seconds. 55 s
python3 tools/stress/deep/deep.py batch tools/stress/deep/batch.txt  # long: eight runs, 27 minutes
python3 tools/stress/deep/deep.py sum                                 # a line a run and totals, from out/res-*.json
python3 tools/stress/deep/poison.py                                   # what a player is told about a poisoned foe that sleeps, five staged scenes, 10 s
```

The repo's bot picks each action and the harness carries it out as a player would: taps or clicks on hexes and buttons, or keys alone, from the party room to the boss, the end screen and a new run. On the side it reloads, turns the phone, opens and pins foe cards and lets a monkey loose for a few inputs. After every action the page's state must equal the rules played on a copy, and the floor, the party rows, the hero card, the foe card and the log must say what the state holds. Foe cards are held against the round that follows.

Reading it: the `RESULT` line has `res` (won, lost, unfinished when the time ran out), `deep` (the deepest floor), `fails` and `notes`. A fail starts with its kind (`state:`, `intent:`, `card:`, `show:`, `stuck:`, `reload:`, `flow:`) and is kept in `out/fail-<name>-<n>.json` with the last inputs (`trace`), the state before (`pre`) and the action. A note (`carry: ...`, `covered: ...`) says the harness could not press something; it is a defect only if a player could not either.
Replaying: the same command plays the same run (the page's clock is held) on an idle machine; under load a run can take another path, as `hexpt` waits in real time. There is no reducer: add the number of actions after the seconds to stop just after the failing step (the `step` in the failure file). `LAPSE=0.5` makes the bot blunder, so runs are lost and that end screen is played too.

## rules/ : the rules alone, in node

```
node tools/stress/rules/fuzz.js 1 40                    # smoke: 40 fuzzed fights, 5 s
SECS=600 node tools/stress/rules/fuzz.js 1 5000         # long: as many as fit in 10 minutes
node tools/stress/rules/runs.js 3 0 2                   # smoke: 3 whole bot runs with 3 heroes, every round checked
node tools/stress/rules/balance.js 3 3 70138d9          # smoke: 3 pairs, old rules against new (says nothing yet about balance)
node tools/stress/rules/balance.js 150 1,2,3,4,6 70138d9      # long: 150 pairs a size, 12 minutes
for n in 1 2 3 4 6; do node tools/stress/rules/runs.js $n 0 149 70138d9; done; node tools/stress/rules/sum.js     # long: checked runs, and the same table from them
node tools/stress/rules/size.js                         # the biggest party document in 30 six-hero runs, against the store's 256 KiB
```

`fuzz.js` builds fights from a seed: 1 to 6 heroes, awake and sleeping foes in several groups, effects on any of them, elites, the boss, runes. `harness.js` wraps the rules so that every real enemy round is traced and held against the foe cards taken just before it; it also checks every blow, vampiric healing, loot, bursts, poison clocks and that a sleeper poisoned to death ends like an awake one. Two seeds in three play each action a second time on a copy of the state (a JSON copy or a loaded one) and compare.
`runs.js` plays whole runs with the same checks and appends a line a run to `out/runs_<heroes>.jsonl`; delete that file before a new comparison.

Reading it: `fuzz.js` prints one JSON object. `out.fail` must be `{}`; otherwise it names each failure with seeds, and `ONLY=<seed> node tools/stress/rules/fuzz.js` plays one and prints it in full. `stalled` counts fights that pass 300 rounds (3 in 425 on 2026-12-21, none traced to the rules; `STALLONLY=1` prints them with the party and the foes). `stats` says how often each thing happened: a zero there means the run did not cover it. `runs.js` must print `"fails":[]`; a failure carries its seed.
`balance.js` and `sum.js` give old -> new with the difference and its standard error. Under two standard errors is noise, and under 150 pairs a size nothing is known.

## engines/ : the rules in V8, SpiderMonkey and JavaScriptCore

```
python3 tools/stress/engines/cross.py --runs 5 --maps 30                    # smoke: node, chromium, firefox, webkit, 20 s
python3 tools/stress/engines/cross.py --runs 100                            # long: 3600 maps, 3600 floors, 100 runs, 2.5 minutes
python3 tools/stress/engines/cross.py --runs 5 --maps 30 --selftest webkit  # a tile, a hit point and a foe card changed in webkit: exits 0 only if all three are reported where planted
python3 tools/stress/engines/cross.py --runs 10 --maps 0 --no-pops --raw-bot   # tests/bot.js as it is: its shuffle parts the engines (see below)
```

Every client in a party builds the maps from the seed and works out foe cards and previews itself, so the rules must give the same bytes in every engine. `cross.py` puts the page's rules slice, `tests/bot.js` and `probe.js` into `out/bundle/`; Node (`driver.js`) and each browser (`worker.py`, a page of that bundle) evaluate the same text and answer the same jobs: `uidStr`'s seven base-36 characters for 100000 numbers, the 600 maps of `tests/floors.js` (held against its sha1) and `--maps` more seeds over all floors, `populate` for 200 seeds, 3 floors and 1 to 6 heroes, and `--runs` whole bot runs over 1, 2, 3, 4 and 6 heroes, the state as JSON hashed after every action and, in fights, every foe card (`intent`, `intentTxt`, `threat`) and every damage preview. Math.random is one seeded PRNG in every engine and Date.now is held. Node is the reference. Chromium comes from `PLAYWRIGHT_BROWSERS_PATH`, Firefox and WebKit from `PW_OTHER` (else the same folder): `PLAYWRIGHT_BROWSERS_PATH=<dir> python3 -m playwright install firefox webkit`, then `PW_OTHER=<dir>`.

Reading it: a table of engines with versions, counts and seconds, then `VERDICT: IDENTICAL ...` (exit 0) or `VERDICT: DIVERGENT` (exit 1, 2 when an engine could not finish) with a line for each finding: the map, floor or run seed, the first action where the engines part, the fields that differ and the line of the page that handles them. `out/report.json` keeps every hash. `--perturb <engine>` plants the same three changes without the self-test's check, to see a plain exit 1.
- The bot's shuffle, `.sort(()=>Math.random()-.5)`, gives each engine's sort a comparator that is not consistent: the order and the number of dice thrown differ (even between Node 22 and Chromium 159, both V8), so the bot picks other skills from the first fight on. `cross.py` swaps it for a shuffle by sorted throws when it builds the bundle and stops if the line has changed. The rules sort only with consistent comparators.
- Past the digits `uidStr` keeps, Firefox and WebKit write about 29% of fractions in base 36 differently from V8 (shortest round trip against more digits). That is printed as a note; the seven characters kept agreed for all 400000 numbers tried, 32-bit and 53-bit.

## mutate/ : which small faults in the rules the suites let through

```
node tools/stress/mutate/mutate.js gen 75 1                       # the 75 mutants sampled on 2026-12-24 (seed 1)
node tools/stress/mutate/mutate.js run <scratch>/mut,<scratch>/mut2   # one lane per git worktree, about 45 minutes on two cores
node tools/stress/mutate/mutate.js report                         # out/results.md: killed by which suite, and the survivors
```

Mutants go into a worktree's index.html only, never this repo's own file. Each runs the node suites cheapest first and stops at the first failure (sim is left out). A survivor costs about 150 s on two lanes. 2026-12-24: 75 mutants, 58 killed, 1 timeout, 16 survived; 7 were real gaps and got tests (upgrades, loot, rules), the rest were equivalent or balance numbers that are left free on purpose (see that night's ledger). Round 2 (`OUT=tools/stress/mutate/out/r2`, `gen 80 2`): 80 mutants, 55 killed, 25 survived; 7 real gaps got tests (rules, floors, upgrades), among them a removal from the page (`rm` with `o`) that no test sent. Round 3 (`out/r3`, `gen 90 3` less the mutants of rounds 1 and 2): 80 mutants, 61 killed, 19 survived; 7 real gaps got tests (rules, odd), among them going down stairs from anywhere. 2026-12-25, rounds 4 to 7 (seeds 4 to 7, 80 mutants each that no earlier round tried; how to rebuild them is in docs/overnight/NOTES.md): 56, 57, 63 and 56 killed, 23, 23, 17 and 24 survived; 8, 9, 5 and 5 real gaps got 25 tests, among them a stranger's move that threw instead of being refused, End turn running foes after the Warden fell, and random loot that could never be legendary. 2026-12-26, rounds 8 to 12 (seeds 8 to 12, built with `pick.js`): 55, 59, 60, 63 and 57 killed (one more timed out), 25, 21, 20, 16 and 23 survived; 8, 10, 5, 1 and 5 real gaps got 26 tests, among them going down the stairs in a fight, a heal past full health on the way down, and skills used after ending the turn. 2026-12-27, rounds 13 to 18 (seeds 13 to 18): 63, 57, 61, 53, 56 and 47 killed (one more timed out), 16, 23, 19, 26, 24 and 33 survived; 6, 7, 4, 7, 3 and 3 real gaps got 28 tests, among them a fight's end that could forget to heal the living, a walk in a fight that cost no move, ranged foes that stopped behind a wall, and Shadowstep onto a chest that left it shut. 2026-12-28, rounds 19 to 24 (seeds 19 to 24; past seed 18 the cap of 4 mutants a function runs dry, so they used CAP=8, 8, 12, 12, 16 and 24) and the first 69 mutants of round 25 (CAP=48): 48, 49, 40, 39, 34, 45 and 34 killed (three more timed out), 31, 31, 40, 40, 45, 35 and 35 survived; 3, 1, 4, 6, 6, 1 and 3 real gaps or cheap hand-made-data cases got 24 tests, among them a second Start that would restart a running party, a hero using another class's skill, Revive with no AP left, and rare and magic item names. 1911 of 2135 candidates are tried; what is left is mostly skill, upgrade and foe numbers. 2026-12-29, round 25 again in full (CAP=48), round 26 (seed 26, CAP=96) and round 27 (`ALL=1`, the last 64 candidates): 46, 49 and 18 killed, 34, 31 and 46 survived; 1, 1 and 0 real gaps got 2 tests (a floor with more than one shrine, and a hero whose gear is null in party data), and every other survivor was a balance number or equivalent. **All 2135 candidates of this index.html (blob ff84c72) are now tried**: the sample is complete. Once index.html changes, the candidates change: start over from seed 1 with an empty ROUNDS.

## What the runs of 2026-12-21 found

See `docs/overnight/2026-12-21-morning-report.md` and that night's ledger.

- coop: three defects, all fixed that night. A put-back forgot a second late write that landed during its own save, so the only member online could lose a move on reload (d7bf372; `det.py wipe`). An older copy heard during the page's own save was taken as news, so a mate's move could stay missing (4abf59e). A first write landing late on top of the same save's second try lost the move that try was built on (4fd9bc5). `det2.py gap`, `gapre` and `gapctl` script these two. Each is now a case in `tests/online.py`.
- monkey: the foe card followed its foe out of the map box and widened the page (d7bf372), in 48,165 inputs over 91 sessions. Nothing else.
- deep: nothing, in 21 finished runs, 9,828 actions by 24,984 inputs.
- rules: nothing, in about 990 fuzzed fights and 438 checked runs; no shift in balance outside noise.

## What the runs of 2026-12-22 found

Nothing in the game. monkey: 432 sessions, about 250,000 inputs; four `stuck: ... is covered` flags on four screens (1017, 2032, 2185, 3007 in that night's out/), each passed three replays; the last said `covered by nothing`, so elementFromPoint found no element at the button's centre, which points at the check during a scroll or resize on a phone-sized page. The flag now names what covers the button. deep: 8 runs, nothing. coop: 12 runs, one harness flag, clean on reruns. rules: one harness flag (a dead explosive foe woken by its own burst), check loosened.

## Traps

- All browser harnesses get noisy when the machine is busy: `stuck`, `stalled`, timeouts and `harness` lines appear. Before calling something a defect, see it twice and then not at all in a calm run on an idle machine.
- A `misinformed` flag for "The party has moved on, so that is no longer possible", where the move's earlier write then landed late and stayed, is the known limit of late writes (backlog 74c), not a new find. So is a reload by the only page open within a second of a late write landing (backlog 71): `stress.py` counts those as "lost: the only page open was reloaded".
- A settle check must wait for slow writes still on their way (`st.flying` in `stress.py`). Without that it reports a divergence that is not one.
- A page that is ahead of the store by `f` only, with the same content, is counted ("F ONLY") and not flagged.
- The monkey seldom gets past floor 1. Use `deep/` for depth, and the prepared saves for the boss and the end screens.
- `deep.py` notes are the harness's own misses more often than the page's. Read the failure file before believing one.
- Never import `tests/online.py` or `tests/ui_smoke.py` from a harness: importing runs them. The game script sits in a `{}` block, so each harness adds one probe line to a copy of the page; old revisions need the line `lib.py` calls `mark`.
- `stress.py --pages` gives each player a page in turn. Revisions before 9eb7129 were not tried.
- The mock shows what the contract allows, not how the platform behaves. Real delays, lease shortening (`SHORTEN=0` turns it off) and rate limits are unproven.
- A `stuck: ... is covered` flag is checked right after one input. Before calling it a defect, replay it and see what covers the button; `covered by nothing` is the check, not the page.
