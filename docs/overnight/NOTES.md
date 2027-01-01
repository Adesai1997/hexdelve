# Goodnight Alchemist: project notes for hexdelve

Cloud sessions do not share a home folder, so the notes and the profile live here in the repo.

## Profile (person-level answers, 2026-12-14)
- Name: Alan. Time zone America/New_York.
- Night window: 11:30 pm to 7:30 am Eastern. stop-at is 07:30 the next morning unless the user says otherwise that night.
- Spend: "push hard, keep a reserve". Run until the usage limit or stop-at, but start no new batch once the run has used most of what it can and leave room for the morning. No usage meter is available in cloud sessions, so pace blind: batches of 2 to 3 tasks, one reviewer.
- Money: no spending beyond the Claude subscription. No new accounts, no sign-ins.
- Tell me it's done by: push notification from the scheduled task, plus the morning report in the repo.

## Ship
- Default branch: main. Remote: github.com/Adesai1997/hexdelve (private).
- Deployable: the Claude artifact "Hexdelve", slug 76484d12-9a11-46c8-9a55-2b8939f54a75. Publishing = republishing index.html to that slug with publish_files (patch mode, `as: index.html`). Read get_artifact first for base_version and its `read` value; pass shared_live when it is not "owner".
- Default ceiling: L4 publish, granted by Alan on 2026-12-14 for the recurring nightly build ("Update the live page": every finished, tested batch is republished to the real Hexdelve page). Alan can lower it any time by saying so; a lowered ceiling is recorded here.
- Order per batch: gates green -> commit -> push run branch -> fast-forward main -> republish artifact from main's index.html -> live proof.
- Live proof: read_artifact on the slug, confirm the published HTML contains the batch's marker string (e.g. a new function or text added that night) and the `claude:search` meta tag.
- Undo: republish the previous main's index.html to the slug (artifact version history also keeps every version), and push a revert commit.
- Signals seen: single-file artifact, no package.json, no CI, no migrations, one human author.

## Production-state rules (never without tonight's own words)
- Never call declare_capabilities, db_write, db rules changes, or delete anything in the artifact's database. Parties live there.
- Saved game state must keep loading: never rename or drop fields of the state object or hero/foe records without a converter; bump `v` and migrate old states in code on load.
- Never change who the artifact is shared with.

## Publishing from a session with the built-in Artifact tool
- Some sessions have Artifact instead of get_artifact / publish_files. Publish with `url` and `file_path`, leave `capabilities` out (they carry over), and it keeps sharing as it is.
- The first publish of a night is refused until the live page has been read in full. If the live page equals main at the start of the night (check with cmp against the saved copy), publishing again after the refusal goes through. It may take two refusals: first the differences are shown, then the same content is refused once more.
- A read with `path: index.html` saves the live page wrapped in the platform's own html/head/body, so cmp with main always differs. Check that main's whole file is contained in it, plus the batch's markers.
- A second publish in the same session, after this session's own publish is still the live version, goes through at once (2026-12-20).

## Never touch
- Other repos. The user's other scheduled tasks.

## Review focus
- Determinism: map generation must stay seeded and identical on every client (getMap(seed, floor)).
- All state changes go through apply(); online play replays them under a lease. No DOM in rules.
- Values from other players (hero names) are text, never markup.
- Mobile width 375px must stay usable.

## Traps
- nb(), cellsWithin() and seenFrom() return shared cached lists, and sight is cached on the map object: never change a list in place, never change tiles after getMap.
- getMap must stay byte-for-byte the same for a seed. tests/floors.js holds a fingerprint of 600 maps; running saves depend on it.
- Skills: read a hero's skill through skOf(h,id), never SK[id], or previews and rules drift apart. Damage goes through foeTakes and heroTakes. A foe's intent is its real turn played on a copy (foeTurn).
- Anything that gets a hero up goes through rise(), or two units end up on one hex.
- Tests that set S.seed by hand must set S.lseed and S.useed too, or loading the state clears gear and upgrades as if an old tab had started the run.
- Old tabs stay open across a publish. New fields need a default in migrate(), and a way to notice that an old page went on without them (see lseed, useed, tf).
- The sim bot skips 25% of hero turns on purpose (LAPSE). Compare win rates only between runs of the same bot, at 150 runs per size or more: 12 runs per size say nothing about balance.
- The store has no conditional writes and no lease release. Late writes are found and undone (f, did, putBack), not prevented.
- Party codes are exactly five characters; a shorter one in a test just never opens.
- The online path (two browsers, lease, snapshot sync) has never been tested with real players. tests/online.py plays two or three browsers on a mock written from the contract file, so real delays, lease shortening and rate limits are unproven.
- migrate() must never decide by v: an old open tab keeps the v it finds and writes on without the newer fields. Before a batch that changes the saved state, run tests/make_saves.js on the revision that is live (812fdd7 has no saves yet, as its state has the same fields as version 3).
- okState refuses more than 6 heroes, floors above FLOORS and levels above 99. Raise those limits together with the game's.
- Only a new floor or a map that has just opened may scroll the page. Everything else scrolls the map box (bring, toView).
- Headless Chromium hides scrollbars. Layout loops show only with ignore_default_args=['--hide-scrollbars'].
- behind() runs before every solo action and may swap S for the newer run in storage. blank, kept and inStore tell it which run may be replaced.
- A log line whose k starts with h is a removed hero's id, not a colour. startRun keeps those lines, and roster() uses them to tell the player. No other log kind may start with h.
- S.solo is set by startSolo alone. It is what allows giving up a run, so party data must never bring it in (migrate drops it).
- enemyPhase and intent both play the round through foesAct, so a foe card can't drift from the real turn. Keep it that way.
- Double taps: twice() (same spot, any button), doubled() (party room), tapC (same hex on the map) and gaveWay() (the map came up under the finger). Keep them separate; one guard for the whole page broke five test sections.
- A button that panels rebuild needs a data-fk: focus and a press cut in two by an update are both found again by it.
- Online turns: after a few quick saves change() pauses so that others find a gap (streak, theirs, mates). Whoever waits stands back for up to 0.4 s at first, so a handover takes a little longer than a second.
- The page writes g/<code> and lk/<code> only. A new kind of document in the live database needs Alan's word.
- The mock in tests/online.py starts its random numbers over on a reload, so the page hands out old action ids again. Use some up after a reload, or actions count as already done.
- In UI tests, stop(pg) holds the page's clock, so a double tap does not depend on the machine's load.
- Read the clock for the ledger. Do not estimate times.
- Actions carry where they were made: tie() in act() adds k (seed:floor, from where(S)) to move, skill, end, force and lobby, and fc (the fight count) to end and force. step() refuses a k or fc that differs and takes actions without them, as old pages send none. A level-up pick carries of (the choices on screen) instead of k, so a choice left open over a descent still works.
- S.fc counts fights (save version 4). Only startCombat raises it; pages before ecd4b58 keep it through their writes but never raise it, so a fight an old tab starts shares the last fight's count.
- Every shipped migrate() starts from clone(o), so a field an older page doesn't know survives its writes.
- tests/odd.js counts the page's loadState( callers (5 since 2026-12-17) and asks whether a new one needs solo. Raise the count only for a caller that must leave solo off.
- Revive and Mend are refused on a body with nowhere to get up (liftable). rise(S,...,said) tells who really got up.
- MAPS keeps only the 8 most recently used maps (since 2026-12-18). A test that edits a map from getMap by hand (fight() in tests/rules.js and tests/floors.js) must use it before 8 other map keys come in, or the generated map comes back.
- The game script sits inside a `{}` block, so Playwright can't reach S and the other globals from evaluate. Add a probe inside the block on a copy of the page (tests/ui_smoke.py has its own ways in).
- Rune texts go through runeHit(S,h) and aiming texts through aimAt(S,h,id,f) and previewTxt(...,a): the card, the hint, the keyboard line and the map mark must all ask them, never heroTakes or validTarget alone (since 2026-12-18).
- Headless Chromium does not fire a `(resolution: …dppx)` media change when CDP changes the pixel ratio. ui_smoke's 'pixel ratio, no resize' section fires the listener itself.
- A class upgrade counts once a hero (since 2026-12-19): pickUp refuses one already taken, and migrate keeps the first copy and turns the rest into a choice in line. General upgrades may still repeat. A test that takes the same upgrade twice must take a general one.
- stow(S,it,quiet) returns what it left behind (the new item or an older one) or null; with quiet the caller writes the line. openChest stows before it writes the chest line.
- The focus lift above an open chest or level-up panel on a phone runs only within 300 ms of a key (keyAt). A panel rebuilt by another player's move puts the focus back without a key, and the page must not scroll then.
- Never import tests/ui_smoke.py from a hunting script: importing runs it and writes tests/__pycache__. Copy its helpers instead.
- The toast lets taps through (pointer-events:none) and is at most min(90vw,640px) wide (since 2026-12-20). Never put a control in it.
- After the last level-up choice (since 2026-12-20): after a key, the focus goes to the level-up button if one is left, else to the map through refocus(); without a key (a click, another player's move) to the picked hero's row ('p'+sel). Never to the first .side button: for a geared hero that is Take off. closePick runs inside refocus.
- Focusing #cv runs mapFocus -> go -> toView, which can scroll the page for a keyboard player. Don't hand the focus to the map on another player's move.
- foesAct walks a snapshot of every foe (since 2026-12-21): those awake at the round's start take their turn, the others doze(): poison, stun, root and Doom run on, and poison may kill them. A foe that loses track keeps its effects. In a fight intent() plays a sleeper's round too, and threat() lets a sleeper that poison kills first stop blocking the way. Between fights nothing runs.
- hitFoe returns the health the hit really took, not the blow (since 2026-12-21). Drain, lifesteal and vampiric heals count only that.
- Online, during its own save a page still holds the state from before the action (since 2026-12-21 this is covered three ways). `seen`: the last confirmed copy heard since the page last asked or wrote the store; act() looks into it when it is older than the store's answer. `hunch`: a `back` armed that way is never shown, the store is asked instead. `newest` in change(): the newest state this call has sent; when the store holds the action in an older state it is sent again as it was, with the same rev and f. Never give that a new f: a mate's move made on top meanwhile would be overwritten.
- `afloat`: this page's writes with no answer yet. One is taken off when the store answers (either way), when the store is seen to hold it (landed), or after two minutes. While one with a hero of the player is left, Leave says "may still be" and keeps the way back.
- tests/online.py fails when a listener in the page throws (since 2026-12-21). Its mock has the faults held and gate, and st.deaf (listeners silent, calls go through). A settle check in a stress harness must wait for slow writes still on their way, or it reports a divergence that is not one.
- The foe card stays inside the map box whatever the box's scroll (inBox, all in placeCard), and waits unseen while the map is scrolled off the screen (since 2026-12-21).
- ui_smoke's wide() compares scrollWidth with clientWidth: on is_mobile pages innerWidth grows when the page zooms out, which hid a page that had become too wide.
- Servant ids (mkFoe, uidStr) come from Math.random, in intent()'s copy as well. A test that shares its dice with the rules sees different play once foe cards are looked at.
- Many functions are one long line. A `//` comment in the middle of one swallows the rest of it: put the comment on the line above, or at the very end.
- A live session can run the night: it writes the night's ledger with busy-until in the future before 23:09, and the scheduled start and the resume task stand down (2026-12-21).
- Two implementers on index.html at once: give each a git worktree (`git worktree add <scratch>/wt-x HEAD --detach`) and one named part of the file, then apply both diffs to the run branch. Plain `git apply` per file; `--3way` refuses once the tree has changes.
- tools/stress/rules/fuzz.js prints one long JSON object: send it to a file and read `out.fail` from there. A `tail` of it cuts off the verdict (2026-12-22).
- A shell call here dies after 10 minutes and takes its children with it: start runq.sh, monkey or deep batches with nohup in the background and look in on their logs.
- An explosive foe that dies of poison while it rests bursts, and the burst wakes the group of a sleeper beside it, its own included: the dead body is marked awake until the round's end clears it. Harmless; the rules harness skips dead foes for that check since 2026-12-22.
- The live page read back with read_file paths is main's file inside the platform's wrapper (a doctype, a base style, closing tags). Check containment, not equality.
- Other engines (since 2026-12-23): Playwright's Firefox and WebKit download for free into a scratch PLAYWRIGHT_BROWSERS_PATH (`python3 -m playwright install firefox webkit`); leave the environment's own PLAYWRIGHT_BROWSERS_PATH (/opt/pw-browsers) for Chromium. ENGINE=firefox|webkit works for tests/ui_smoke.py, tools/stress/monkey, deep and coop/stress.py; tests/all.js strips ENGINE and HEXPAGE so they never reach a gate.
- Safari fires focusin before it scrolls the new focus into view, and Firefox leaves a half-hidden focused element as it is. Anything that measures the focused element in focusin must bring it into view first (the panel lift does, since 2026-12-23).
- Playwright's Firefox scrolls each click target to the middle of the viewport, so two quick scripted clicks on different elements can land on one spot and count as twice(). Put anew() between them. Pages that share one Firefox take the window's activation from each other and keys then do nothing: run Firefox sections one at a time.
- Playwright's WebKit delivers no storage events between file:// pages (serve over http for two tabs), and puts no "Error: msg" at the front of e.stack (Firefox neither). tests/online.py's "listener throws" check reads the stack text, so it fails outside Chromium.
- The map box's ResizeObserver raises "ResizeObserver loop completed with undelivered notifications" on resizes in every engine (BACKLOG 79). Chromium's Playwright pageerror never reports it; WebKit's does. The other-engine runs count it instead of failing.
- Cross-engine (since 2026-12-24): `tools/stress/engines/cross.py` runs the rules slice in Node, Chromium, Firefox and WebKit on one seeded PRNG; all identical so far. Firefox and WebKit come from `PW_OTHER` (a scratch PLAYWRIGHT_BROWSERS_PATH). Keep rules on exact Math (abs, floor, ceil, round, min, max, imul) and consistent sort comparators; a new Math.sin or a random comparator in the rules would let clients in different browsers disagree.
- tests/bot.js shuffles with `.sort(()=>Math.random()-.5)`, which is not a consistent comparator: the bot plays differently in each engine, even between two V8 versions. cross.py patches its own copy and stops if that line changes. Don't copy that shuffle into the rules.
- uidStr keeps 7 base-36 digits of Math.random; past them Firefox and WebKit write about 29% of fractions differently from V8. Harmless while ids come from the acting client and are stored; keep it that way, or build ids from integer draws.
- Mutation sampling (since 2026-12-24): `tools/stress/mutate/mutate.js` mutates a git worktree's index.html, never the repo's, and refuses the repo path. Use a separate OUT folder per round (ids restart at 1 in each). A surviving mutant costs about 150 s on two lanes. Rounds 1 to 7 covered 551 distinct mutants of about 2135 candidates (rounds 8 to 12 bring it to 951); the ledgers of 2026-12-24 and 2026-12-25 classify every survivor (balance and dice numbers are left unpinned on purpose).
- Earlier rounds' mutants are not stored (out/ is ignored). `gen` is deterministic for a given index.html and seed, and a larger N extends the same draw, so rebuild them: rounds 1 to 3 were `gen 75 1`, `gen 80 2`, `gen 90 3`; rounds 4 to 7 were the first 80 of seeds 4 to 7 not in any earlier round (gen 95, 97, 102 and 118). Only valid while index.html is unchanged since d91123f; once it changes, start over from seed 1 (2026-12-25).
- Rounds 8 to 12 (2026-12-26) were seeds 8 to 12, gen 117, 150, 169, 167 and 180; 951 distinct mutants tried, about 1180 never. `node tools/stress/mutate/pick.js <seed> [scratch]` rebuilds every earlier round and prints the next 80 as JSON (write `.mutants` to `<OUT>/mutants.json`, then `mutate.js run`); add each new round's `[N, seed]` to its ROUNDS. Round 13 would be seed 13, gen 193.
- Rounds 8 to 12 yielded 8, 10, 5, 1 and 5 real gaps; nearly every survivor left is a balance number or equivalent. The usual equivalents: `roll()` and `rng()` return k/2^32, so `<` against `<=` on a constant that is not a power-of-two fraction (.45, .03*c) never differs; hex 0 is never floor; `rev` is only compared relatively; every non-ally area skill deals damage; upgrades only add keys their base skill already has.
- Rounds 13 to 18 (2026-12-27) were seeds 13 to 18, gen 193, 232, 269, 317, 363 and 451; 1431 distinct mutants tried, about 700 never. They yielded 6, 7, 4, 7, 3 and 3 gaps. pick.js's ROUNDS holds every round. Later seeds draw more of the data tables at the top of the file (round 18: 22 of 33 survivors were data constants), and each survivor costs about 165 s, so a round takes 50 to 80 minutes with a triage agent running beside it.
- slain() leaves a dead foe at hp 0 in S.foes until the round ends. An `hp>0` check that runs inside foesAct matters (the Warden's call goes through occupied and foeAt); checks that run only after cleanup or enemyPhase's filter are equivalent (2026-12-27).
- Usual equivalents found 2026-12-27: newState and resetHero values that populate, startRun or combat start set before anything reads them (round, rc, vault, x, y, ap); S.haven is -1 or at least 1 (room 0 is skipped); every ail() dose and every sk.root is at least 1; vault chests sit 0 or 1 hexes from the room's centre; field()'s queue tolerates an extra pass and a duplicate start.
- Move the mutation lanes (`git -C <wt> checkout --detach <sha>`) to the commit with the newest tests before each round. Lanes left on an older commit let through mutants that tonight's tests already catch (2026-12-25: 3 of round 6's 17 survivors).
- A lone awake foe whose group is out of the heroes' sight rests on its turn and the fight ends. A test of a far foe's movement needs a second foe of its group in sight (tests/rules.js 'a foe far off ...').
- tests/all.js under heavy load (a mutation run in the background, load average near 4) can fail online.py's "leases" on timing; it passes alone. Don't run gates while a mutation run is going.
- Past seed 18 the cap of 4 mutants a function runs dry: a seed reaches at most 476 mutants, and seed 19 had only 63 untried among them. pick.js used to grow N for ever (n near 100,000 and 1.3 GB of scratch on 2026-12-28); since 1d97846 it stops with "raise CAP", CAP=n in the environment raises the cap, and ROUNDS entries carry it as a third value. Rounds 19 to 24 (2026-12-28) used caps 8, 8, 12, 12, 16 and 24 (gen 670, 758, 887, 1004, 1134, 1250); 1911 of 2135 candidates are tried. Round 25 (CAP=48, gen 1523) ran only in part and is not in ROUNDS: rerun it whole. The rest is mostly data tables (SK, UP, FO).
- The sample is complete (2026-12-29): round 25 in full (CAP=48), round 26 (CAP=96, gen 1868) and round 27 (ALL=1 in pick.js, the last 64) tried every one of the 2135 candidates of index.html blob ff84c72. A night with the same index.html has no mutants left to run; once index.html changes, start over from seed 1 with an empty ROUNDS (rounds then come out of a changed file).
- typeof null is 'object': a check like `x&&typeof x==='object'` must keep its `&&` (migrate's h.eq; tests/odd.js holds it since 2026-12-29).
- pick.js rebuilds every earlier round first, about 10 minutes on a fresh scratch folder: run it with nohup, or keep the same scratch folder for the night (it caches each gen).
- Usual equivalents found 2026-12-28: sk.r 0 acts as 1 through skRange's `(sk.r||1)`; S.f, like rev, is compared only relatively; `boss` and `sk.leech` are only tested for truthiness; a cap in ST above what any generated item reaches (poison: weapon only, affix at most 3; cdr: trinket only, cap 1; range: weapon only, cap 1) changes nothing in play. Not equivalent: room budgets come in steps of .25, so `>` against `>=` there changes populate.
- The floors.js fingerprint hashes getMap's terrain only (t, rooms, end), not populate's foes, loot, vault, haven or runes. Rooms always have 19 or 35 to 37 cells, so a populate threshold between 19 and 34 never matters. Rune placement, populate's elite give-up and room budgets are left free as balance.
- Since 2026-12-28 two tests hold that a hero with no AP left can't use any skill (rules.js: "no skill is free", and Revive). A skill made to cost 0 AP fails them on purpose: with no cooldown it could be used without limit. That is a design change for Alan, not a test to loosen.
- Triage helpers from 2026-12-28 lived in the session's scratch folder and are gone; they were small: hash populate's output (foes, loot, runes) over seeds 1 to 300, floors 1 to 3 and parties of 1, 2, 3, 4 and 6, and hash 160k items from genItem(rng(s*7+3), 1+s%10, {min:s%4}). Rebuild them when a populate or genItem survivor needs it.
- placeCard with no room (`all` 0, the map scrolled off the screen) puts the card with the map, at m.top+g, off the screen too (since 2026-12-30). An unfocused card is also hidden; one that holds the focus stays visible to keep it. Upright, the above/below branch already put such a card at the hint's edge; only the beside branch clamped it to the viewport top, a 22 px strip (padding and border at max-height 0) that took taps.
- The monkey's "fight without End turn ... covered by" flag: read what covers it. `#find`/`#findt` (the chest panel over the End turn question on a phone) is BACKLOG 83, a layout choice, not a defect; `#foe` was the focused-card strip fixed on 2026-12-30. A probe that wraps monkey.CHECK to add rects and document.activeElement to each failure (import monkey.py from a scratch script; it guards main) pins a flag down in one replay.
- monkey "covered by nothing" flags come from the check itself: elementFromPoint returns nothing at a fractional point on the window's last pixel row (End turn spanning y 678 to 722 in a 700 px window, centre 699.7) and during a flip or resize. Replay before reading anything into one (2026-12-30: 5313, 5541).
- Playwright's WebKit downloads into the session's scratch folder in about a minute (`PLAYWRIGHT_BROWSERS_PATH=<scratch>/pw python3 -m playwright install webkit`) and the monkey runs there with ENGINE=webkit (2026-12-30: 288 sessions, 166,773 inputs, one chest-panel flag that did not replay).
- Past the page's last tab stop, Chromium hands the focus to the browser (body, hasFocus false) and wraps to the first stop; headless Firefox keeps it on the last element. The monkey's "Tab does not leave" flag stands only when Shift+Tab can't leave either (since 2026-12-31: four Firefox flags, each on "Keep playing" of the give-up question). Firefox downloads like WebKit (`... playwright install firefox`, about a minute).
- The page's hit() toggles a pinned foe: a tap on the foe that is pinned already unpins it. deep.py's side pin checks that and taps again (since 2026-12-31, run d4 seed 3104).
- deep.py runs are not exactly repeatable under load (hexpt waits in real time): a self-test against a planted fault can take another path when the machine is busy. Judge them on an idle machine. A probe that calls into the page on every tap (s.ui() in Run.tap) changes the run from that point; put a probe only in the branch being studied (edit a copy in place, restore it from the copy).

## Git rules (Alan's standing rules, from his git-sync skill)
- Never commit on main. Each night works on `goodnight/<night-date>-hexdelve`, cut from origin/main; main only moves by fast-forward to a proven SHA (`git push origin <sha>:refs/heads/main`).
- No AI attribution in commits or PRs: no Co-Authored-By trailer, no "generated by" line. Substantive messages only.
- Linear history: if main moved, rebase the run branch onto origin/main, re-gate, then `git push --force-with-lease` the run branch only. Never force-push main.
- Stage explicit paths, never `git add -A`.
- Disable prompts: `GIT_TERMINAL_PROMPT=0`.

## Hooks and ledger
- Nightly start: scheduled task "Hexdelve nightly build", 11:09 pm Eastern (jittered off 11:30). stop-at 07:30 Eastern next morning.
- Safety net: scheduled task "Hexdelve nightly resume", 1:13, 3:13 and 5:13 am Eastern. It resumes only if the ledger shows the run stalled (busy-until passed, phase not DONE, before stop-at).
- Ledger: `docs/overnight/<night-date>-run.md` on the run branch, pushed after every phase change so the resume task can read it. `<night-date>` is the date the night started (for a run after midnight, the previous day).
- No usage meter in cloud sessions: paced blind. Usage limits end a session by themselves; the resume task continues after a reset.
