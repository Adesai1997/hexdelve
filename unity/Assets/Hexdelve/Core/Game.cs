// The game state and every rule that changes it: pure functions over a plain object, as in index.html
using System;
using System.Collections.Generic;
using System.Linq;

namespace Hexdelve.Core
{
    public static partial class Rules
    {
        // Ids and run seeds come from the page's Math.random in index.html. Replace these to make them predictable
        static readonly Random Dice = new Random();
        public static Func<string> NewId = () =>
        {
            const string a = "0123456789abcdefghijklmnopqrstuvwxyz"; var c = new char[7];
            lock (Dice) for (int i = 0; i < 7; i++) c[i] = a[Dice.Next(36)];
            return new string(c);
        };
        public static Func<long> NextSeed = () => { lock (Dice) return Dice.Next(1000000000); };

        // ===== small helpers
        public static string Where(State S) { return Js.Num(S.Seed) + ":" + Js.Num(S.Floor); }
        public static Map MapOf(State S) { return GetMap(S.Seed, S.Floor); }
        public static List<Hero> Live(State S) { return S.Heroes.Where(h => !h.Down).ToList(); }
        public static Hero DownAt(State S, int x, int y) { return S.Heroes.FirstOrDefault(h => h.Down && h.X == x && h.Y == y); }
        public static Hero HeroAt(State S, int x, int y) { return S.Heroes.FirstOrDefault(h => !h.Down && h.X == x && h.Y == y) ?? DownAt(S, x, y); }
        public static Foe FoeAt(State S, int x, int y) { return S.Foes.FirstOrDefault(f => f.Hp > 0 && f.X == x && f.Y == y); }
        public static bool Occupied(State S, int x, int y) { return FoeAt(S, x, y) != null || S.Heroes.Any(h => !h.Down && h.X == x && h.Y == y); }
        // Who Mend reaches on a shared hex: a wounded living hero first, otherwise the body below
        public static Hero MendAt(State S, int x, int y) { var a = HeroAt(S, x, y); return a != null && !a.Down && a.Hp >= a.Mhp ? (DownAt(S, x, y) ?? a) : a; }
        public static Hero Own(State S, string uid, string id) { return S.Heroes.FirstOrDefault(h => h.Id == id && h.Owner == uid); }
        public static bool CanAct(State S, string uid) { return S.Phase == "play" && !(S.Mode == "combat" && S.IsReady(uid)); }
        public static bool Idle(State S) { return S.Phase == "play" && S.Mode == "explore"; }

        public static EliteDef Elite(Foe f) { EliteDef e; return f.El != null && EL.TryGetValue(f.El, out e) ? e : null; }
        public static string FoeName(Foe f) { var e = Elite(f); return e != null ? e.N + " " + FO[f.Kind].N.ToLowerInvariant() : FO[f.Kind].N; }
        public static string TheFoe(Foe f) { return FO[f.Kind].Boss ? FO[f.Kind].N : "the " + FoeName(f).ToLowerInvariant(); }
        public static int FoeMv(Foe f) { var e = Elite(f); return FO[f.Kind].Mv + (e != null ? e.Mv : 0); }
        public static int ThemeOf(int f) { return Js.Clamp(f, 1, FLOORS) - 1; }
        public static string ListN(IList<string> a) { return a.Count < 2 ? string.Join("", a) : string.Join(", ", a.Take(a.Count - 1)) + " and " + a[a.Count - 1]; }

        // Party-size scaling: more foes per room, more health and a little more damage per hero
        public struct Scale { public double Hp, Dmg, Bud; }
        public static Scale ScaleOf(int n) { return new Scale { Hp = 1 + .12 * (n - 1), Dmg = 1 + .06 * (n - 1), Bud = 1.1 + .95 * n }; }
        public static double RoomFoes(int n) { return (ScaleOf(n).Bud + .06) / .87; }
        public static double ElP(int n, int f) { return (.13 + .08 * n) * (.6 + .2 * f); }
        public static int ApMax(int n) { return n == 1 ? 3 : 2; }

        public static void Log(State S, string t, string k = null)
        {
            S.Log.Add(new LogLine { T = t, K = k ?? "" });
            if (S.Log.Count > 40) S.Log.RemoveRange(0, S.Log.Count - 40);
        }

        public static void AddFx(State S, int x, int y, string s, string c) { S.Fx.Add(new Fx { X = x, Y = y, S = s, C = c }); }

        // ===== state
        public static State NewState(string code, string by, double created)
        {
            return new State { Code = code, By = by, Created = created };
        }

        public static Hero MkHero(string owner, string name, string cls) { var h = new Hero { Id = "h" + NewId(), Owner = owner, Name = name, Cls = cls }; ResetHero(h); return h; }

        public static void ResetHero(Hero h)
        {
            var c = CL[h.Cls];
            h.Lvl = 1; h.Hp = c.Hp; h.Mhp = c.Hp; h.Pow = c.Pow; h.Arm = c.Arm; h.Mv = c.Mv; h.X = 0; h.Y = 0; h.Ap = 0; h.Mp = 0;
            h.Cd = new Dictionary<string, int>(); h.St = new Dictionary<string, int>(); h.Down = false; h.Up = new List<string>(); h.Pick = new List<string>(); h.Due = 0;
            h.Items = new List<string>(); h.Eq = new Dictionary<string, Item> { { "weapon", null }, { "armor", null }, { "trinket", null } };
        }

        public static string HeroName(string x, string cls) { var s = Js.Tidy(x, 16); return s.Length > 0 ? s : CL[cls].N; }

        // ===== sight and waking
        public static HashSet<int> Vis(State S)
        {
            var m = MapOf(S); var v = new HashSet<int>();
            foreach (var h in S.Heroes) { if (h.Down) continue; foreach (var i in SeenFrom(m, h.X, h.Y, Sight(h))) v.Add(i); }
            return v;
        }

        public static HashSet<int> Reveal(State S)
        {
            var v = Vis(S); var a = S.Seen.ToCharArray(); foreach (var i in v) a[i] = '1'; S.Seen = new string(a); return v;
        }

        public static bool Wake(State S, ICollection<int> v)
        {
            var g = new HashSet<int>();
            foreach (var f in S.Foes) if (!f.Awake && v.Contains(I(f.X, f.Y))) g.Add(f.G);
            bool w = false; var up = new List<Foe>();
            foreach (var f in S.Foes) if (!f.Awake && g.Contains(f.G)) { f.Awake = true; w = true; if (Elite(f) != null && v.Contains(I(f.X, f.Y))) up.Add(f); }
            if (w && S.Mode == "explore") StartCombat(S);
            if (w && g.Contains(S.Vault)) { int n = VaultChests(S); if (n != 0) Log(S, "A treasure vault. " + (n > 1 ? "Two chests" : "One chest is left") + ", and guards to match.", "loot"); }
            foreach (var f in up) Log(S, FoeName(f) + ", an elite: " + Elite(f).D, "warn");
            return w;
        }

        // Unopened chests in the vault room
        static int VaultChests(State S)
        {
            var rooms = MapOf(S).Rooms; if (S.Vault < 0 || S.Vault >= rooms.Count) return 0; var rm = rooms[S.Vault];
            return S.Loot.Count(l => l.K == "chest" && !l.Used && Hd(l.X, l.Y, rm.X, rm.Y) <= rm.R);
        }

        public static void StartCombat(State S)
        {
            S.Mode = "combat"; S.Round = 1; S.Fc = S.Fc + 1; S.Ready = new Dictionary<string, bool>();
            foreach (var h in S.Heroes) { h.Ap = h.Down ? 0 : ApMax(S.Heroes.Count); h.Mp = h.Down ? 0 : h.Mv; h.Cd = new Dictionary<string, int>(); }
            Log(S, "Foes spotted. Combat begins.", "warn");
        }

        public static void EndCombat(State S)
        {
            S.Mode = "explore"; S.Ready = new Dictionary<string, bool>();
            foreach (var h in S.Heroes) { if (!h.Down) h.Hp = Math.Min(h.Mhp, h.Hp + Js.CeilI(h.Mhp * .3)); h.Cd = new Dictionary<string, int>(); h.St = new Dictionary<string, int>(); }
            Log(S, "The chamber falls silent. The party catches its breath.", "good");
            Rise(S, S.Heroes.Where(h => h.Down).ToList(), h => h.Mhp * .25, true);
        }

        // ===== floors
        public static void MkFoe(State S, string kind, (int x, int y) c, int g, bool awake = false, string el = null)
        {
            var b = FO[kind]; var sc = ScaleOf(S.Heroes.Count); double fl = 1 + .3 * (S.Floor - 1);
            EliteDef e = null; if (el != null) EL.TryGetValue(el, out e);
            int hp = Js.RoundI(b.Hp * sc.Hp * fl * (e != null ? ELHP : 1));
            S.Foes.Add(new Foe { Id = "f" + NewId(), Kind = kind, X = c.x, Y = c.y, Hp = hp, Mhp = hp, Dmg = Js.RoundI((b.Dmg + (e != null ? ELDMG : 0) + S.Floor - 1) * sc.Dmg), Arm = b.Arm + (e != null ? e.Arm : 0), Awake = awake, G = g, El = e != null ? el : null });
        }

        public static void Populate(State S)
        {
            var m = MapOf(S); var R = Rng((double)S.Seed * 13 + S.Floor * 101); int f = S.Floor; var sc = ScaleOf(S.Heroes.Count);
            S.Foes = new List<Foe>(); S.Loot = new List<Loot>(); S.Seen = new string('0', W * H); S.Mode = "explore"; S.Round = 0; S.Ready = new Dictionary<string, bool>(); S.Found = null;
            var taken = new HashSet<int>();
            Func<Room, (int x, int y)?> put = rm => { foreach (var c in rm.Cells) { int k = I(c.x, c.y); if (taken.Add(k)) return c; } return null; };
            foreach (var h in S.Heroes) { var c = put(m.Rooms[0]).Value; h.X = c.x; h.Y = c.y; }
            // The vault: two chests behind a bigger group, with an elite whenever one fits. The haven: a shrine and no foes at all
            var V = Rng((double)S.Seed * 17 + f * 977);
            var big = Enumerable.Range(0, m.Rooms.Count).Where(i => i != 0 && i != m.End && m.Rooms[i].Cells.Count > 14).ToList();
            S.Tf = Js.Num(S.Seed) + ":" + Js.Num(f); S.Vault = big.Count > 0 && V() < .5 ? Pk(V, big) : -1; S.Haven = -1;
            for (int i = 1; i < m.Rooms.Count; i++)
            {
                var rm = m.Rooms[i];
                if (i == m.End) { var c = put(rm).Value; if (f < FLOORS) S.Loot.Add(new Loot { K = "stairs", X = c.x, Y = c.y }); else MkFoe(S, "warden", c, i); }
                else if (i == S.Vault) for (int k = 0; k < 2; k++) { var c = put(rm).Value; S.Loot.Add(new Loot { K = "chest", X = c.x, Y = c.y }); }
                else if (R() < .45) { var c = put(rm).Value; S.Loot.Add(new Loot { K = "chest", X = c.x, Y = c.y }); }
                else if (S.Haven < 0 && R() < .6) { S.Haven = i; var c = put(rm).Value; S.Loot.Add(new Loot { K = "shrine", X = c.x, Y = c.y }); }
                if (i == m.End || i == S.Vault || i != S.Haven && R() < .85)
                {
                    double b = sc.Bud * (1 + .2 * (f - 1)) * (i == m.End && f == FLOORS ? .6 : i == S.Vault ? 1.25 : 1); int guard = 0;
                    bool el = R() < ElP(S.Heroes.Count, f) || i == S.Vault;
                    // An elite comes first and at most once a room. If none fits the budget after a few tries, the room goes without
                    while (b > .25 && guard++ < 14)
                    {
                        string k = Pk(R, POOL[f]); double cost = FO[k].C * (el ? ELC : 1);
                        if (cost > b + .5) { if (guard > 6) el = false; continue; }
                        var c = put(rm); if (c == null) break;
                        MkFoe(S, k, c.Value, i, false, el ? Pk(R, ELITE_IDS) : null); b -= cost; el = false;
                    }
                }
            }
            S.Traps = LayTraps(m, V);
        }

        // Runes on one stretch of corridor, on about half the floors. Every place can still be reached without touching one
        public static List<int> LayTraps(Map m, Func<double> R)
        {
            if (R() < .35) return new List<int>();
            var halls = new List<int>();
            for (int k = 0; k < W * H; k++) if (m.T[k] != 0 && m.Rooms.All(o => Hd(k % W, k / W, o.X, o.Y) > o.R)) halls.Add(k);
            int all = m.T.Sum(x => x); var s = m.Rooms[0];
            for (int n = 0; n < 12 && halls.Count > 0; n++)
            {
                int c = Pk(R, halls); var t = (byte[])m.T.Clone(); var o = new List<int>();
                foreach (int k in halls)
                {
                    if (o.Count > 3) break;
                    if (Hd(k % W, k / W, c % W, c / W) > 2) continue;
                    t[k] = 0;
                    if (BfsAll(t, s.X, s.Y).Count(d => d >= 0) == all - o.Count - 1) o.Add(k); else t[k] = 1;
                }
                if (o.Count > 1) return o;
            }
            return new List<int>();
        }

        // A rune goes off once, under the first hero or foe to step on it
        public static bool TrapAt(State S, int x, int y) { return S.Traps.Contains(I(x, y)); }
        public static int RuneDmg(State S) { return 4 + 2 * S.Floor; }

        public static int Spring(State S, Unit u, bool safe = false)
        {
            if (!TrapAt(S, u.X, u.Y)) return 0;
            int at = I(u.X, u.Y); S.Traps = S.Traps.Where(k => k != at).ToList(); AddFx(S, u.X, u.Y, "rune", "#f08a3c");
            var f = u as Foe;
            if (f != null) { int fd = FoeTakes(f, RuneDmg(S)); f.Hp -= fd; AddFx(S, f.X, f.Y, "-" + fd, "#ff4f6d"); Log(S, FoeName(f) + " crosses a rune.", "good"); return fd; }
            var h = (Hero)u;
            // Between fights a rune hurts but never fells
            int d = safe ? Math.Min(h.Hp - 1, HeroTakes(h, RuneDmg(S))) : HeroTakes(h, RuneDmg(S));
            Log(S, d != 0 ? h.Name + " steps on a rune and takes " + d + " damage." : h.Name + " steps on a rune, but it can\u2019t hurt them any further.", "warn");
            if (d != 0) Hurt(S, h, d);
            return d;
        }

        public static int RuneHit(State S, Hero h) { int d = HeroTakes(h, RuneDmg(S)); return S.Mode == "combat" ? d : Math.Max(0, Math.Min(h.Hp - 1, d)); }

        public static void StartRun(State S)
        {
            S.Phase = "play"; S.Floor = 1; S.Seed = NextSeed(); S.Lseed = S.Seed; S.Useed = S.Seed;
            S.Log = S.Log.Where(l => l.K != null && l.K.StartsWith("h", StringComparison.Ordinal)).ToList();
            S.Bag = new List<Item>(); S.Rc = 0; S.Away = new Dictionary<string, bool>();
            foreach (var h in S.Heroes) ResetHero(h);
            Populate(S);
            Log(S, "The party descends into the Hollow Depths. Floor 1, the crypt.", "big");
            if (S.Heroes.Count == 1) Log(S, "Alone, " + S.Heroes[0].Name + " gets " + ApMax(1) + " AP a round instead of " + ApMax(2) + ".", "good");
            var v = Reveal(S); Wake(S, v);
        }

        public static void ToLobby(State S)
        {
            S.Phase = "lobby"; S.Foes = new List<Foe>(); S.Loot = new List<Loot>(); S.Log = new List<LogLine>(); S.Mode = "explore"; S.Ready = new Dictionary<string, bool>();
            S.Bag = new List<Item>(); S.Found = null; S.Traps = new List<int>();
            foreach (var h in S.Heroes) ResetHero(h);
        }

        // ===== getting up
        // Where a hero gets up: the nearest free hex, on the party's side of the foes if there is one. Ties go to the lowest index
        static int FreeHex(State S, Hero h)
        {
            var foes = new HashSet<int>(S.Foes.Where(f => f.Hp > 0).Select(f => I(f.X, f.Y)));
            var d = Field(S, new[] { I(h.X, h.Y) }); var side = Field(S, Live(S).Select(o => I(o.X, o.Y)).ToList(), foes);
            int best = -1; double bs = 1e9;
            for (int k = 0; k < W * H; k++)
                if (d[k] >= 0 && !Occupied(S, k % W, k / W))
                {
                    double s = d[k] + (side[k] < 0 ? 1e4 : 0) + (S.Traps.Contains(k) ? 1e5 : 0);
                    if (s < bs) { bs = s; best = k; }
                }
            return best;
        }

        // Would a hero on hex k see a living foe, and so wake it?
        static bool Stirs(State S, Hero h, int k)
        {
            var v = SeenFrom(MapOf(S), k % W, k / W, Sight(h));
            return S.Foes.Any(f => f.Hp > 0 && v.Contains(I(f.X, f.Y)));
        }

        // Where a hero is set down by those who carried them (by: their hexes). Out of sight of every foe within 12 steps, not on a rune, not on loot, fewest steps, lowest index
        static int SetDown(State S, Hero h, List<int> by)
        {
            var no = new HashSet<int>(S.Foes.Where(f => f.Hp > 0).Select(f => I(f.X, f.Y)));
            for (int k = 0; k < W * H; k++) if (S.Seen[k] != '1') no.Add(k);
            var d = Field(S, by, no); int best = -1; double bs = 1e9;
            for (int k = 0; k < W * H; k++)
                if (d[k] >= 0 && !Occupied(S, k % W, k / W))
                {
                    double s = d[k] + (S.Traps.Contains(k) ? 1e5 : 0) + (S.Loot.Any(l => !l.Used && I(l.X, l.Y) == k) ? 1e4 : 0);
                    if (s < bs && (d[k] > 12 || Stirs(S, h, k))) s += 1e6;
                    if (s < bs) { bs = s; best = k; }
                }
            return best;
        }

        // The one way back up. hp: health each hero wakes with. over: the fight has just ended, so those who would get up in sight of a sleeping foe are carried along
        // said(up): called with those who got up, before pickups and waking, so its line comes first
        public static void Rise(State S, List<Hero> hs, Func<Hero, double> hp, bool over = false, Action<List<Hero>> said = null)
        {
            var moved = new List<Hero>(); var left = new List<Hero>(); var by = Live(S).Select(h => I(h.X, h.Y)).ToList();
            Action<Hero, int> stand = (h, k) =>
            {
                if (k != I(h.X, h.Y)) { h.X = k % W; h.Y = k / W; moved.Add(h); }
                h.Down = false; h.Hp = Js.Clamp(Js.CeilI(hp(h)), 1, h.Mhp);
            };
            Func<Hero, int> spot = h => Occupied(S, h.X, h.Y) ? FreeHex(S, h) : I(h.X, h.Y);
            foreach (var h in hs) { int k = spot(h); if (k < 0) continue; if (over && Stirs(S, h, k)) left.Add(h); else stand(h, k); }
            // With no free known floor near the party they get up where they fell, and whoever is still in sight of a foe wakes it
            var safe = left.Where(h => { int k = SetDown(S, h, by); if (k < 0) k = spot(h); if (k < 0) return false; stand(h, k); return !Stirs(S, h, k); }).ToList();
            if (safe.Count > 0) Log(S, "The party carried " + ListN(safe.Select(h => h.Name).ToList()) + " along, away from the sleeping foes.", "good");
            if (said != null) said(hs.Where(h => !h.Down).ToList());
            if (hs.Count == 0) return;
            foreach (var h in moved) Pickup(S, h);
            Wake(S, Reveal(S));
        }

        static void Heal(State S, Hero t, int n)
        {
            if (t.Down) { Rise(S, new List<Hero> { t }, _ => n); if (t.Down) return; Log(S, t.Name + " is back on their feet.", "good"); }
            else t.Hp = Math.Min(t.Mhp, t.Hp + n);
            AddFx(S, t.X, t.Y, "+" + n, "#4fd1c5");
        }

        // Can a body get up at all?
        public static bool Liftable(State S, Hero a) { return !Occupied(S, a.X, a.Y) || FreeHex(S, a) >= 0; }

        // Every in-run roll (loot, crits) gets its own seeded generator from the state, so each client agrees
        public static Func<double> Roll(State S)
        {
            int a = Js.Imul(Js.ToInt32(S.Seed), 31); double b = S.Floor * 7919.0; int c = Js.Imul(++S.Rc, unchecked((int)0x9E3779B1));
            return Rng((double)a + b + c);
        }

        // ===== loot
        public static Item NewItem(State S, ItemOpts o = null)
        {
            var R = Roll(S); int lvl = Math.Max(S.Floor, S.Heroes.Count > 0 ? S.Heroes.Max(h => h.Lvl) : int.MinValue);
            string id = "i" + S.Rc; string cls = Pk(R, S.Heroes).Cls;
            return GenItem(R, lvl, new ItemOpts { Q = o != null ? o.Q : 0, Min = o != null ? o.Min : 0, Slot = o != null ? o.Slot : null, Id = id, Cls = cls });
        }

        // Swaps what a hero wears in a slot and returns the old item. Health is only ever clamped, so swapping cannot heal or kill
        public static Item Wear(Hero h, string slot, Item it)
        {
            var old = h.EqAt(slot);
            foreach (var k in FLAT) h.AddFlat(k, (it != null ? it.S(k) : 0) - (old != null ? old.S(k) : 0));
            h.Eq[slot] = it; h.Hp = Js.Clamp(h.Hp, 1, h.Mhp); return old;
        }

        // Returns what was left behind for want of room, it or an older item, or null. quiet: the caller says so itself
        public static Item Stow(State S, Item it, bool quiet = false)
        {
            S.Bag.Add(it); if (S.Bag.Count <= BAG) return null;
            int k = 0; for (int i = 0; i < S.Bag.Count; i++) if (Worth(S.Bag[i]) < Worth(S.Bag[k])) k = i;
            var o = S.Bag[k]; S.Bag.RemoveAt(k);
            if (!quiet) Log(S, "The bag is full. " + o.N + " is left behind.", "loot");
            return o;
        }

        // A drop straight into the bag. p: chance (null: certain), q: quality bonus, min: lowest rarity
        public static Item DropLoot(State S, int x, int y, double? p = null, int q = 0, int min = 0)
        {
            if (p != null && Roll(S)() >= p.Value) return null;
            var it = NewItem(S, new ItemOpts { Q = q, Min = min });
            Log(S, "Loot for the bag: " + it.N + " (" + ItemKind(it).ToLowerInvariant() + ", " + ItemTxt(it) + ").", "loot");
            AddFx(S, x, y, it.Base, "#f4c542"); Stow(S, it); return it;
        }

        static void OpenChest(State S, Hero h)
        {
            int n = 1 + (Roll(S)() < .2 * (S.Heroes.Count - 3) ? 1 : 0);
            var f = new Found { N = S.Rc, H = h.Id };
            // Stowed before the line is written, so the line never puts in the bag what did not fit
            for (int i = 0; i < n; i++)
            {
                var it = NewItem(S); bool on = h.EqAt(it.Slot) == null && CanUse(h, it); f.Items.Add(it);
                if (on) { Wear(h, it.Slot, it); f.Eq.Add(it.Id); }
                var o = on ? null : Stow(S, it, true);
                Log(S, h.Name + " opens a chest: " + it.N + " (" + ItemKind(it).ToLowerInvariant() + ", " + ItemTxt(it) + "). " + (on ? "Equipped." : o == it ? "The bag is full, so it is left behind." : "It goes in the bag."), "loot");
                AddFx(S, h.X, h.Y, it.Base, "#f4c542");
                if (o != null && o != it) Log(S, "The bag is full. " + o.N + " is left behind.", "loot");
            }
            f.Lost = f.Items.Where(it => !f.Eq.Contains(it.Id) && !S.Bag.Any(b => b.Id == it.Id)).Select(it => it.Id).ToList();
            f.Items = f.Items.Select(it => it.Clone()).ToList();
            S.Found = f; Wake(S, Reveal(S));
        }

        public static bool Equip(State S, string uid, string hid, string id)
        {
            var h = Own(S, uid, hid); int i = S.Bag.FindIndex(b => b.Id == id);
            if (!Idle(S) || h == null || h.Down || i < 0 || !CanUse(h, S.Bag[i])) return false;
            var it = S.Bag[i]; S.Bag.RemoveAt(i); var old = Wear(h, it.Slot, it); if (old != null) S.Bag.Add(old);
            Log(S, h.Name + " equips " + it.N + ".", "loot"); Wake(S, Reveal(S)); return true;
        }

        public static bool Unequip(State S, string uid, string hid, string slot)
        {
            var h = Own(S, uid, hid);
            if (!Idle(S) || h == null || h.Down || Array.IndexOf(SLOTS, slot) < 0 || h.EqAt(slot) == null || S.Bag.Count >= BAG) return false;
            var it = Wear(h, slot, null); S.Bag.Add(it); Log(S, h.Name + " takes off " + it.N + ".", "loot"); return true;
        }

        public static bool DropItem(State S, string uid, string id)
        {
            int i = S.Bag.FindIndex(b => b.Id == id);
            if (!Idle(S) || i < 0 || !S.Heroes.Any(h => h.Owner == uid)) return false;
            var it = S.Bag[i]; S.Bag.RemoveAt(i); Log(S, it.N + " is left behind.", "loot"); return true;
        }

        // ===== damage. Every point goes through these two, so what the page foretells is what happens. n: damage before armor
        public static int FoeTakes(Foe f, int n) { double d = n - f.Arm; if (f.Has("vuln")) d = Math.Ceiling(d * 1.5); return (int)Math.Max(1, d); }
        public static int HeroTakes(Hero h, int n) { return Math.Max(1, n - h.Arm - (h.Has("guard") ? 2 : 0)); }

        static void Hurt(State S, Hero h, int d)
        {
            h.Hp -= d; AddFx(S, h.X, h.Y, "-" + d, "#ff4f6d");
            if (h.Hp <= 0) { h.Hp = 0; h.Down = true; h.Ap = 0; h.Mp = 0; h.St = new Dictionary<string, int>(); Log(S, h.Name + " falls!", "bad"); }
        }

        static void Slain(State S, Foe f, string how)
        {
            f.Hp = 0; Log(S, FoeName(f) + " " + how + ".", "good");
            if (FO[f.Kind].Boss) { S.Phase = "won"; Log(S, "The Bone Warden crumbles. The Depths are yours.", "big"); }
            else if (Elite(f) != null) DropLoot(S, f.X, f.Y, null, 1, 1);
            else DropLoot(S, f.X, f.Y, .03 * FO[f.Kind].C);
            if (f.El == "explosive") Burst(S, f);
        }

        // Foes first, then heroes. Each dies only once, so a chain always ends, and it stops at once when the boss falls
        public static int Blast(Foe f) { return Js.RoundI(f.Dmg * 1.5); }

        static void Burst(State S, Foe f)
        {
            if (S.Phase != "play") return;
            int n = Blast(f); Func<Unit, bool> by = u => Hd(u.X, u.Y, f.X, f.Y) == 1;
            AddFx(S, f.X, f.Y, "burst", "#f08a3c"); Log(S, FoeName(f) + " bursts.", "warn");
            foreach (var o in S.Foes.Where(o => o.Hp > 0 && by(o)).ToList())
            {
                if (S.Phase != "play") return;
                if (o.Hp <= 0) continue;
                if (!o.Awake) Wake(S, new HashSet<int> { I(o.X, o.Y) });
                int d = FoeTakes(o, n); o.Hp -= d; AddFx(S, o.X, o.Y, "-" + d, "#ff4f6d");
                if (o.Hp <= 0) Slain(S, o, "is caught in the blast");
            }
            if (S.Phase == "play") foreach (var h in Live(S).Where(h => by(h)).ToList()) if (!h.Down) Hurt(S, h, HeroTakes(h, n));
        }

        static int Flanks(State S, Hero h, Skill sk, Unit t)
        {
            return sk.Flank != 0 && (S.Heroes.Count == 1 || S.Heroes.Any(o => o != h && !o.Down && Hd(o.X, o.Y, t.X, t.Y) == 1)) ? sk.Flank : 0;
        }

        // What a skill would do to a foe. a: the hex it is aimed at, the foe's own by default
        public static Preview PreviewOf(State S, Hero h, string id, Foe f, (int x, int y)? a = null)
        {
            if (id == null || !SK.ContainsKey(id)) return null; var sk = SkOf(h, id); if (sk.Dmg == 0) return null;
            int crit = Math.Min(100, Gear(h, "crit")); bool sure = crit >= 100;
            Func<Foe, int> hit = o => FoeTakes(o, sk.Dmg + Flanks(S, h, sk, o) + h.Pow) * (sure ? 2 : 1);
            int flank = Flanks(S, h, sk, f), d = hit(f);
            int cx, cy; if (sk.Tg == "self") { cx = h.X; cy = h.Y; } else if (a != null) { cx = a.Value.x; cy = a.Value.y; } else { cx = f.X; cy = f.Y; }
            int b = 0;
            if (sk.Aoe != 0 && sk.Ally == 0 && d < f.Hp)
                foreach (var e in S.Foes) b += e != f && e.El == "explosive" && e.Hp > 0 && e.Hp <= hit(e) && Hd(e.X, e.Y, cx, cy) <= sk.Aoe && Hd(e.X, e.Y, f.X, f.Y) == 1 ? FoeTakes(f, Blast(e)) : 0;
            return new Preview { D = d + b, B = b, Flank = flank, Crit = crit, Sure = sure, Max = crit != 0 && !sure ? d * 2 + b : d + b, Kills = f.Hp <= d + b ? "yes" : crit != 0 && !sure && f.Hp <= d * 2 + b ? "crit" : "" };
        }

        static int HitFoe(State S, Hero h, Foe f, int b)
        {
            int d = FoeTakes(f, b + h.Pow); int c = Gear(h, "crit");
            if (c != 0 && Roll(S)() * 100 < c) { d *= 2; AddFx(S, f.X, f.Y, "crit", "#f4c542"); }
            f.Hp -= d; AddFx(S, f.X, f.Y, "-" + d, "#ff4f6d");
            if (f.Hp <= 0) Slain(S, f, "falls to " + h.Name);
            return d;
        }

        // What gnaws at a unit turn by turn: turns left under its name, damage a turn beside it. The stronger dose and the longer clock win
        public static void Ail(Unit u, string k, int n, int turns)
        {
            string d = AIL[k]; u.St[d] = u.Has(k) ? Math.Max(u.S(d), n) : n; u.St[k] = Math.Max(u.S(k), turns);
        }

        static void Cure(Unit h) { foreach (var k in AIL_KEYS) { h.St.Remove(k); h.St.Remove(AIL[k]); } }

        // Heroes suffer first thing on the enemy turn, before any foe acts. Armor is no help
        static void Ailing(State S)
        {
            foreach (var h in Live(S))
                foreach (var k in AIL_KEYS)
                    if (h.Has(k) && !h.Down)
                    {
                        int d = h.S(AIL[k]); h.St[k] = h.S(k) - 1;
                        if (h.St[k] <= 0) { h.St.Remove(k); h.St.Remove(AIL[k]); }
                        if (d != 0) { Log(S, h.Name + " " + (k == "burn" ? "burns" : "suffers from poison") + ".", "warn"); Hurt(S, h, d); }
                    }
        }

        // Is the run over? With nobody left standing it is lost, even if the last foe went down in the same blast
        static bool Ended(State S)
        {
            if (S.Phase == "play" && Live(S).Count == 0) { S.Phase = "lost"; Log(S, "The party has fallen.", "bad"); }
            return S.Phase != "play";
        }

        static void Cleanup(State S)
        {
            S.Foes = S.Foes.Where(f => f.Hp > 0).ToList();
            if (!Ended(S) && S.Mode == "combat" && !S.Foes.Any(f => f.Awake)) EndCombat(S);
        }

        static void Pickup(State S, Hero h)
        {
            var l = S.Loot.FirstOrDefault(o => o.X == h.X && o.Y == h.Y && !o.Used && o.K != "stairs"); if (l == null) return;
            l.Used = true;
            if (l.K == "chest") { OpenChest(S, h); return; }
            // A body with no free floor anywhere stays down, so the line names only those who got up
            var hs = S.Heroes.Where(o => o.Down).ToList();
            foreach (var o in S.Heroes) if (!o.Down) o.Hp = Math.Min(o.Mhp, o.Hp + Js.CeilI(o.Mhp * .5));
            Rise(S, hs, o => o.Mhp * .3, false, up =>
            {
                Log(S, h.Name + " touches the shrine. It heals the party for half of max HP" + (up.Count == 0 ? "" : up.Count == hs.Count ? " and lifts the fallen to 30%" : " and lifts " + ListN(up.Select(o => o.Name).ToList()) + " to 30%") + ".", "loot");
                AddFx(S, h.X, h.Y, "healed", "#4fd1c5");
            });
        }

        // ===== moving. Ways lead around runes: one can be the end of a walk, never a step on it
        public static PathResult Paths(State S, Hero h)
        {
            var m = MapOf(S); int lim = S.Mode == "combat" ? h.Mp : 999; var d = Fill16(-1); var p = Fill16(-1); int s = I(h.X, h.Y); var q = new List<int> { s }; d[s] = 0;
            for (int i = 0; i < q.Count; i++)
            {
                int c = q[i]; if (d[c] >= lim) continue;
                foreach (var n in Nb(c % W, c / W))
                {
                    int k = I(n.x, n.y);
                    if (d[k] >= 0 || m.T[k] == 0 || S.Seen[k] != '1' || FoeAt(S, n.x, n.y) != null) continue;
                    d[k] = d[c] + 1; p[k] = c; if (!S.Traps.Contains(k)) q.Add(k);
                }
            }
            return new PathResult { D = d, P = p };
        }

        static int[] Fill16(int v) { return FillInt(v); }

        public static bool CanEnd(State S, int x, int y, Hero h) { return !Occupied(S, x, y) || h.X == x && h.Y == y; }

        static bool DoMove(State S, string uid, string hid, int x, int y)
        {
            var h = Own(S, uid, hid); if (h == null || h.Down || !CanAct(S, uid)) return false;
            var P = Paths(S, h); int k = I(x, y); if (P.D[k] <= 0 || !CanEnd(S, x, y, h)) return false;
            var path = new List<int>(); for (int c = k; c != I(h.X, h.Y); c = P.P[c]) path.Insert(0, c);
            bool combat = S.Mode == "combat"; int lx = h.X, ly = h.Y;
            foreach (int c in path)
            {
                int x2 = c % W, y2 = c / W; h.X = x2; h.Y = y2; if (combat) h.Mp--;
                bool other = S.Heroes.Any(o => o != h && !o.Down && o.X == x2 && o.Y == y2); if (!other) { lx = x2; ly = y2; }
                var v = Reveal(S);
                if (Wake(S, v) && !combat) { if (other) { h.X = lx; h.Y = ly; Reveal(S); } h.Mp = h.Mv; break; }
            }
            Spring(S, h, !combat); if (h.Down) { Settle(S, uid); return true; }
            Pickup(S, h); return true;
        }

        // ===== skills
        public static bool InRange(State S, Hero h, Skill sk, int x, int y)
        {
            if (sk.Tg == "self") return x == h.X && y == h.Y;
            var m = MapOf(S); int d = Hd(h.X, h.Y, x, y);
            if (!Inb(x, y) || d > SkRange(h, sk) || m.T[I(x, y)] == 0 || S.Seen[I(x, y)] != '1') return false;
            return d <= 1 || Sees(m, h.X, h.Y, x, y);
        }

        public static bool ValidTarget(State S, Hero h, string id, int x, int y)
        {
            var sk = SkOf(h, id); if (!InRange(S, h, sk, x, y)) return false;
            if (sk.Tg == "foe") return FoeAt(S, x, y) != null;
            if (sk.Tg == "ally") { var a = MendAt(S, x, y); return a != null && (!a.Down || Liftable(S, a)); }
            if (sk.Tg == "down") { var a = DownAt(S, x, y); return a != null && Liftable(S, a); }
            if (sk.Tg == "hex") return sk.Tp == 0 || !Occupied(S, x, y);
            return true;
        }

        // Where to aim a skill to hit a foe: its own hex, else for a skill that hurts an area the nearest target whose area holds it, else null
        public static (int x, int y)? AimAt(State S, Hero h, string id, Foe f)
        {
            if (id == null || !SK.ContainsKey(id)) return null; var sk = SkOf(h, id);
            if (ValidTarget(S, h, id, f.X, f.Y)) return (f.X, f.Y);
            if (sk.Aoe == 0 || sk.Dmg == 0 || sk.Ally != 0) return null;
            for (int r = 1; r <= sk.Aoe; r++) foreach (var c in CellsWithin(f.X, f.Y, r, true)) if (ValidTarget(S, h, id, c.x, c.y)) return c;
            return null;
        }

        public static bool SkillOk(State S, Hero h, string id)
        {
            int cd; return S.Mode == "combat" && !h.Down && h.Ap >= SkOf(h, id).Ap && !(h.Cd.TryGetValue(id, out cd) && cd != 0);
        }

        // Would this skill do anything right now? Asked before a turn is ended
        public static bool Useful(State S, Hero h, string id)
        {
            if (!SkillOk(S, h, id)) return false;
            var sk = SkOf(h, id);
            Func<Hero, bool> hurt = a => a.Down ? Liftable(S, a) : a.Hp < a.Mhp || sk.Ally != 0 && (a.Has("poison") || a.Has("burn"));
            Func<int, int, int, bool> foe = (x, y, r) => S.Foes.Any(f => f.Hp > 0 && Hd(f.X, f.Y, x, y) <= r);
            if (sk.Tg == "self") return sk.Ally != 0 ? S.Heroes.Any(a => hurt(a) && Hd(a.X, a.Y, h.X, h.Y) <= sk.Aoe) : foe(h.X, h.Y, sk.Aoe != 0 ? sk.Aoe : 5);
            return CellsWithin(h.X, h.Y, SkRange(h, sk)).Any(c => ValidTarget(S, h, id, c.x, c.y) && (sk.Tg == "ally" ? hurt(MendAt(S, c.x, c.y)) : sk.Aoe != 0 ? foe(c.x, c.y, sk.Aoe) : true));
        }

        public static bool CanStill(State S, Hero h)
        {
            if (!(S.Mode == "combat" && !h.Down && h.Ap > 0)) return false;
            if (CL[h.Cls].Sk.Concat(new[] { "revive" }).Any(id => Useful(S, h, id))) return true;
            if (h.Mp <= 0) return false;
            var d = Paths(S, h).D; for (int k = 0; k < d.Length; k++) if (d[k] > 0 && CanEnd(S, k % W, k / W, h)) return true;
            return false;
        }

        // After anything that can kill. A blast or a rune can fell the last hero the round was waiting for
        static void Settle(State S, string uid)
        {
            Cleanup(S);
            if (S.Phase == "play" && S.Mode == "combat" && !Live(S).Any(o => o.Owner == uid) && Waiting(S).Count == 0) EnemyPhase(S);
        }

        static bool UseSkill(State S, string uid, string hid, string id, int x, int y)
        {
            var h = Own(S, uid, hid); if (h == null || id == null || !SK.ContainsKey(id)) return false; var sk = SkOf(h, id);
            if (!CanAct(S, uid) || !SkillOk(S, h, id)) return false;
            if (id != "revive" && !CL[h.Cls].Sk.Contains(id)) return false;
            if (!ValidTarget(S, h, id, x, y)) return false;
            h.Ap -= sk.Ap; if (sk.Cd != 0) h.Cd[id] = Cool(h, sk); Log(S, h.Name + " uses " + sk.N + ".");
            if (sk.Tp != 0) { h.X = x; h.Y = y; AddFx(S, x, y, "step", "#9b6bd6"); Wake(S, Reveal(S)); Spring(S, h); if (h.Down) { Settle(S, uid); return true; } Pickup(S, h); return true; }
            if (sk.Tg == "down") { var a = DownAt(S, x, y); Rise(S, new List<Hero> { a }, o => o.Mhp * .3); if (!a.Down) { AddFx(S, a.X, a.Y, "revived", "#4fd1c5"); Log(S, a.Name + " is back on their feet.", "good"); } return true; }
            if (sk.Guard != 0) { h.St["guard"] = 1; h.St["taunt"] = 1; AddFx(S, h.X, h.Y, "guard", "#c9d3e0"); }
            int cx = sk.Tg == "self" ? h.X : x, cy = sk.Tg == "self" ? h.Y : y; var tg = new List<Unit>();
            if (sk.Aoe != 0) tg = sk.Ally != 0 ? S.Heroes.Where(a => Hd(a.X, a.Y, cx, cy) <= sk.Aoe).Cast<Unit>().ToList() : S.Foes.Where(f => f.Hp > 0 && Hd(f.X, f.Y, cx, cy) <= sk.Aoe).Cast<Unit>().ToList();
            else if (sk.Tg == "foe") tg = new List<Unit> { FoeAt(S, x, y) };
            else if (sk.Tg == "ally") tg = new List<Unit> { MendAt(S, x, y) };
            int dealt = 0, venom = Gear(h, "poison"), thirst = Gear(h, "leech");
            foreach (var t in tg)
            {
                if (S.Phase != "play") break; // the Bone Warden fell: the run is won, and nothing after it happens
                var tf = t as Foe; bool foe = tf != null && S.Foes.Contains(tf);
                if (foe && t.Hp <= 0) continue; // already gone in somebody's blast
                if (foe && !tf.Awake) Wake(S, new HashSet<int> { I(t.X, t.Y) }); // a wide area can reach round a corner
                if (sk.Heal != 0) { Heal(S, (Hero)t, sk.Heal); if (sk.Ally != 0) Cure(t); }
                if (sk.Dmg != 0)
                {
                    int b = Flanks(S, h, sk, t); if (b != 0) AddFx(S, t.X, t.Y, "flank", "#f4c542");
                    int d = HitFoe(S, h, (Foe)t, sk.Dmg + b); dealt += d; if (sk.Leech != 0 && !h.Down) Heal(S, h, Js.CeilI(d / 2.0));
                }
                // The longer clock wins: a second, shorter stun or Doom mark never cuts the first one short
                if (foe && t.Hp > 0)
                {
                    if (sk.Stun != 0) t.St["stun"] = Math.Max(t.S("stun"), sk.Stun);
                    if (sk.Root != 0) t.St["root"] = Math.Max(t.S("root"), sk.Root);
                    if (sk.Poison != 0) Ail(t, "poison", sk.Poison, 3);
                    if (sk.Dmg != 0 && venom != 0) Ail(t, "poison", venom, 3);
                    if (sk.Vuln != 0) { t.St["vuln"] = Math.Max(t.S("vuln"), sk.Vuln); AddFx(S, t.X, t.Y, "doomed", "#d94fa0"); }
                }
            }
            // Fractions of a point are rolled, so a small percentage stays small
            if (dealt != 0 && thirst != 0 && S.Phase == "play" && !h.Down && h.Hp < h.Mhp) { int n = Js.FloorI(dealt * thirst / 100.0 + Roll(S)()); if (n != 0) Heal(S, h, n); }
            Settle(S, uid); return true;
        }

        // ===== rounds
        public static List<string> Owners(State S) { return Live(S).Select(h => h.Owner).Distinct().ToList(); }
        // The players a round still waits for. Those marked away are passed over until they act again
        public static List<string> Waiting(State S) { return Owners(S).Where(o => !S.IsReady(o) && !S.IsAway(o)).ToList(); }

        static bool EndTurn(State S, string uid)
        {
            if (S.Phase != "play" || S.Mode != "combat" || S.IsReady(uid) || !Owners(S).Contains(uid)) return false;
            S.Ready[State.Key(uid)] = true; if (Waiting(S).Count == 0) EnemyPhase(S); return true;
        }

        // Ends the round without the others: for a player who has ended their turn, or a member whose heroes have all fallen once nothing happened for IDLE ms
        static bool ForceRound(State S, string uid, double? now)
        {
            if (S.Phase != "play" || S.Mode != "combat" || !S.Heroes.Any(h => h.Owner == uid)) return false;
            var o = Owners(S).Where(x => !S.IsReady(x)).ToList();
            bool idle = now != null && !double.IsNaN(now.Value) && !double.IsInfinity(now.Value) && S.At > 0 && now.Value - S.At >= IDLE;
            if (!S.IsReady(uid) && (o.Contains(uid) || !idle && Waiting(S).Count > 0)) return false;
            Log(S, "The round is called early.");
            if (idle)
            {
                var gone = Waiting(S); foreach (var g in gone) S.Away[State.Key(g)] = true;
                if (gone.Count > 0) Log(S, string.Join(", ", Live(S).Where(h => gone.Contains(h.Owner)).Select(h => h.Name)) + ": away. Rounds no longer wait for them until their player acts.");
            }
            EnemyPhase(S); return true;
        }

        // There is no way down from the last floor, and levels stop at 99
        static bool Descend(State S, string uid, string hid)
        {
            var h = Own(S, uid, hid); if (h == null || S.Phase != "play" || S.Mode != "explore" || S.Floor >= FLOORS) return false;
            var st = S.Loot.FirstOrDefault(l => l.K == "stairs"); if (st == null || h.X != st.X || h.Y != st.Y) return false;
            S.Floor++;
            foreach (var x in S.Heroes)
            {
                x.Lvl = Math.Min(99, x.Lvl + 1); x.Mhp += LVHP;
                if (x.Down) { x.Down = false; x.Hp = Js.CeilI(x.Mhp * .5); } else x.Hp = Math.Min(x.Mhp, x.Hp + Js.CeilI(x.Mhp * .5));
                x.Cd = new Dictionary<string, int>(); x.St = new Dictionary<string, int>(); Offer(S, x);
            }
            Populate(S);
            Log(S, "Floor " + S.Floor + (S.Floor == FLOORS ? ", the last" : "") + ": " + THEME[ThemeOf(S.Floor)].ToLowerInvariant() + ". Every hero reaches level " + h.Lvl + ": +" + LVHP + " max HP and an upgrade to choose.", "big");
            Wake(S, Reveal(S)); return true;
        }

        // One more level. The choice stays open as long as its player likes; further ones wait in line as h.Due
        static void Offer(State S, Hero h) { if (h.Pick.Count > 0) h.Due++; else h.Pick = RollUps(Roll(S), h); }

        // of: the choices the player was looking at, so a late press can't take one of the next. A class upgrade counts once a hero
        static bool PickUp(State S, string uid, string hid, string u, string of)
        {
            var h = Own(S, uid, hid);
            if (!Idle(S) || h == null || h.Down || u == null || !h.Pick.Contains(u) || !UP.ContainsKey(u) || UP[u].Cls != null && h.Up.Contains(u) || of != null && of != string.Join(",", h.Pick)) return false;
            var st = UP[u].St ?? new Kv();
            Log(S, h.Name + " chooses " + UP[u].N + ". " + UpTxt(h, u), "good");
            foreach (var k in FLAT) h.AddFlat(k, st.Get(k));
            h.Hp += st.Get("mhp"); h.Up.Add(u); h.Pick = new List<string>();
            if (h.Due != 0) { h.Due--; Offer(S, h); }
            AddFx(S, h.X, h.Y, UP[u].N, "#f4c542"); Wake(S, Reveal(S)); return true;
        }

        // ===== enemy AI
        static bool FcanHit(State S, Foe f, int x, int y, Unit t) { int r = FO[f.Kind].R, d = Hd(x, y, t.X, t.Y); return d <= r && (d <= 1 || Sees(MapOf(S), x, y, t.X, t.Y)); }

        static Hero ChooseTarget(State S, Foe f)
        {
            var hs = Live(S); if (hs.Count == 0) return null;
            var tn = hs.Where(h => h.Has("taunt") && Hd(h.X, h.Y, f.X, f.Y) <= 5).ToList(); var pool = tn.Count > 0 ? tn : hs;
            Hero best = null; double bs = 1e9;
            foreach (var h in pool) { double s = Hd(h.X, h.Y, f.X, f.Y) + 2.0 * h.Hp / h.Mhp; if (s < bs) { bs = s; best = h; } }
            return best;
        }

        // Where a foe can walk this turn, nearest first. runes: those it could end on, if it lives through it. foes: who stands in the way
        public static FoeStepResult FoeSteps(State S, Foe f, List<Foe> foes = null)
        {
            var m = MapOf(S); int mv = FoeMv(f), s = I(f.X, f.Y);
            var block = new HashSet<int>(Live(S).Select(u => I(u.X, u.Y)).Concat((foes ?? S.Foes).Where(o => o != f && o.Hp > 0).Select(u => I(u.X, u.Y))));
            var d = FillInt(-1); var q = new List<int> { s }; var runes = new List<int>(); bool bold = f.Hp > FoeTakes(f, RuneDmg(S)); d[s] = 0;
            for (int i = 0; i < q.Count; i++)
            {
                int c = q[i]; if (d[c] >= mv) continue;
                foreach (var n in Nb(c % W, c / W))
                {
                    int k = I(n.x, n.y); if (d[k] >= 0 || m.T[k] == 0 || block.Contains(k)) continue;
                    d[k] = d[c] + 1; if (!S.Traps.Contains(k)) q.Add(k); else if (bold) runes.Add(k);
                }
            }
            return new FoeStepResult { D = d, Q = q, Runes = runes, Bold = bold };
        }

        static void StepToward(State S, Foe f, Hero t)
        {
            var m = MapOf(S); int s = I(f.X, f.Y);
            var src = CellsWithin(t.X, t.Y, FO[f.Kind].R).Where(c => m.T[I(c.x, c.y)] != 0 && FcanHit(S, f, c.x, c.y, t)).Select(c => I(c.x, c.y)).ToList();
            var w = FoeSteps(S, f); var dg = Field(S, src);
            var df = Field(S, src.Where(k => !S.Traps.Contains(k)).ToList(), new HashSet<int>(S.Traps));
            if (df[s] < 0 || w.Bold && df[s] > dg[s] + 4) df = dg;
            int best = s; double bs = df[s] < 0 ? 1e9 : df[s] * 10;
            foreach (int c in w.Q) if (df[c] >= 0 && df[c] * 10 + w.D[c] < bs) { bs = df[c] * 10 + w.D[c]; best = c; }
            if (df[best] != 0)
            {
                int? k = null; foreach (int r in w.Runes) if (src.Contains(r)) { k = r; break; }
                if (k == null && best == s) foreach (int r in w.Runes) if (dg[r] >= 0 && dg[r] < dg[s]) { k = r; break; }
                if (k != null) best = k.Value;
            }
            f.X = best % W; f.Y = best / W;
        }

        static List<HitInfo> Attack(State S, Foe f, Hero t)
        {
            var b = FO[f.Kind];
            var hits = (b.Boss ? Live(S).Where(h => Hd(h.X, h.Y, f.X, f.Y) == 1).ToList() : new List<Hero> { t }).Select(h => new { h, d = HeroTakes(h, f.Dmg) }).ToList();
            Log(S, FoeName(f) + " " + (b.Ail != null ? b.Ail == "burn" ? "throws embers at" : "puffs spores at" : b.R > 1 ? "shoots" : b.Boss ? "cleaves" : "hits") + " " + string.Join(", ", hits.Select(x => x.h.Name)) + ".");
            foreach (var x in hits) { Hurt(S, x.h, x.d); if (b.Ail != null && !x.h.Down) Ail(x.h, b.Ail, b.Ad, b.At); }
            if (f.El == "vampiric") { int n = Math.Min(f.Mhp - f.Hp, hits.Sum(x => x.d)); if (n > 0) { f.Hp += n; AddFx(S, f.X, f.Y, "+" + n, "#57b85a"); } }
            return hits.Select(x => new HitInfo { Id = x.h.Id, N = x.h.Name, D = x.d, Down = x.h.Down }).ToList();
        }

        static void Tick(Foe f) { if (f.Has("root")) f.St["root"]--; if (f.Has("vuln")) f.St["vuln"]--; }

        // A group nods off together, once every one of them is out of sight and over 12 steps away. The boss never does
        static HashSet<int> OnGuard(State S)
        {
            var V0 = Vis(S); var hf = Field(S, Live(S).Select(h => I(h.X, h.Y)).ToList());
            return new HashSet<int>(S.Foes.Where(f => { int k = I(f.X, f.Y); return f.Awake && (FO[f.Kind].Boss || V0.Contains(k) || hf[k] >= 0 && hf[k] <= 12); }).Select(f => f.G));
        }

        // One foe's turn. k: rest, poison (it died of it), stun, mend, go or none. calls: servants called up first
        static FoeTurn FoeTurnOf(State S, Foe f, HashSet<int> near)
        {
            var m = MapOf(S); var b = FO[f.Kind]; var o = new FoeTurn();
            if (!near.Contains(f.G)) { f.Awake = false; f.St = new Dictionary<string, int>(); o.K = "rest"; return o; }
            if (f.Has("poison")) { int pd = f.S("pd"); f.Hp -= pd; f.St["poison"]--; AddFx(S, f.X, f.Y, "-" + pd, "#9be15d"); if (f.Hp <= 0) { Slain(S, f, "succumbs to poison"); o.K = "poison"; return o; } }
            if (f.Has("stun")) { f.St["stun"]--; AddFx(S, f.X, f.Y, "stunned", "#f4c542"); Tick(f); o.K = "stun"; return o; }
            if (b.Boss && S.Round % 3 == 0)
            {
                var free = Nb(f.X, f.Y).Where(c => m.T[I(c.x, c.y)] != 0 && !Occupied(S, c.x, c.y) && !TrapAt(S, c.x, c.y)).Take(2).ToList();
                foreach (var c in free) MkFoe(S, "goblin", c, f.G, true);
                o.Calls = free.Count; if (free.Count > 0) Log(S, "The Bone Warden calls up its servants.", "warn");
            }
            int mend = b.Healer != 0 ? b.Healer + S.Floor - (S.Round >> 3) : 0; // mending wears thin as a fight drags on
            if (mend > 0)
            {
                var w = S.Foes.FirstOrDefault(x => x != f && x.Hp > 0 && x.Awake && x.Hp < x.Mhp && Hd(x.X, x.Y, f.X, f.Y) <= b.R && Sees(m, f.X, f.Y, x.X, x.Y));
                if (w != null)
                {
                    int n = Math.Min(w.Mhp - w.Hp, mend); w.Hp += n; AddFx(S, w.X, w.Y, "+" + n, "#57b85a"); Log(S, FoeName(f) + " mends " + TheFoe(w) + ".");
                    Tick(f); o.K = "mend"; o.Who = TheFoe(w); o.W = w.Id; o.N = n; return o;
                }
            }
            var t = ChooseTarget(S, f);
            if (t != null)
            {
                o.K = "go"; o.AtId = t.Id; o.AtN = t.Name;
                if (!FcanHit(S, f, f.X, f.Y, t) && !f.Has("root")) { StepToward(S, f, t); o.Rune = Spring(S, f); }
                if (FcanHit(S, f, f.X, f.Y, t)) o.Hits = Attack(S, f, t);
            }
            Tick(f); return o;
        }

        // What the heroes suffer and then the foes' turns, in the order of S.Foes. last: stop after this foe and return what it did
        static FoeTurn FoesAct(State S, Foe last = null)
        {
            Ailing(S); if (Ended(S)) return null;
            var near = OnGuard(S);
            foreach (var f in S.Foes.Where(x => x.Awake).ToList())
            {
                var o = f.Hp > 0 ? FoeTurnOf(S, f, near) : null;
                if (f == last) return o;
                if (Ended(S)) return null;
            }
            return null;
        }

        // What a foe would do if the round ended now: its real turn, played on a copy. X, Y: where it would end up
        public static FoeTurn Intent(State S, Foe f)
        {
            if (!f.Awake) return new FoeTurn { K = "asleep", X = f.X, Y = f.Y };
            var T = Clone(S); var g = T.Foes[S.Foes.IndexOf(f)];
            var o = FoesAct(T, g) ?? new FoeTurn { K = f.Hp > 0 && g.Hp <= 0 ? "blast" : "none" };
            o.X = g.X; o.Y = g.Y; return o;
        }

        // Hexes a foe can walk to this coming turn, and those it could then hit
        public static Threat ThreatOf(State S, Foe f)
        {
            if (!f.Awake || f.Has("stun")) return new Threat();
            var m = MapOf(S); int i = S.Foes.IndexOf(f);
            var stays = S.Foes.Where((o, k) => k >= i || !o.Awake || (o.Has("root") || o.Has("stun")) && !(o.Has("poison") && o.Hp <= o.S("pd"))).ToList();
            var w = FoeSteps(S, f, stays); var it = Intent(S, f);
            var go = new List<int>();
            if (f.Has("root")) go.Add(I(f.X, f.Y));
            else { var seen = new HashSet<int>(); foreach (int k in w.Q.Concat(w.Runes).Concat(new[] { I(it.X, it.Y) })) if (seen.Add(k)) go.Add(k); }
            var hit = new List<int>(); var hs = new HashSet<int>();
            foreach (int c in go) foreach (int k in SeenFrom(m, c % W, c / W, FO[f.Kind].R)) if (m.T[k] != 0 && hs.Add(k)) hit.Add(k);
            return new Threat { Go = go, Hit = hit };
        }

        static void EnemyPhase(State S)
        {
            Log(S, "Enemy turn, round " + S.Round + ".", "warn");
            FoesAct(S); S.Foes = S.Foes.Where(f => f.Hp > 0).ToList(); if (S.Phase != "play") return;
            if (!S.Foes.Any(f => f.Awake)) { EndCombat(S); return; }
            S.Round++; S.Ready = new Dictionary<string, bool>();
            foreach (var h in S.Heroes)
            {
                if (h.Down) { h.Ap = 0; h.Mp = 0; continue; }
                h.Ap = ApMax(S.Heroes.Count); h.Mp = h.Mv;
                foreach (var k in h.Cd.Keys.ToList()) { h.Cd[k]--; if (h.Cd[k] <= 0) h.Cd.Remove(k); }
                if (h.Has("guard")) h.St["guard"]--;
                if (h.Has("taunt")) h.St["taunt"]--;
            }
            Wake(S, Reveal(S)); Log(S, "Round " + S.Round + ". Your move.");
        }

        // ===== one entry point for every change, so solo and online play run the same rules
        // Returns false and leaves the state alone when the action is not allowed. Other clients can send anything, so check everything
        public static bool Apply(State S, string uid, GameAction a)
        {
            if (a == null) return false;
            var fx0 = S.Fx; S.Fx = new List<Fx>(); bool ok = Step(S, uid, a);
            if (!ok) S.Fx = fx0; else if (S.Away != null) S.Away.Remove(State.Key(uid));
            return ok;
        }

        // A hero in the party room can be removed by their own player, and by the one who started the party
        static bool MayRemove(State S, string uid, Hero h) { return h.Owner == uid || !string.IsNullOrEmpty(uid) && S.By == uid; }
        static bool Spot(GameAction a) { return a.X != null && a.Y != null && Inb(a.X.Value, a.Y.Value); }
        static bool Is(double? v, int n) { return v == null || v.Value == n; }

        static bool Step(State S, string uid, GameAction a)
        {
            if (a.K != null && a.K != Where(S)) return false;
            switch (a.T)
            {
                case "add":
                    if (S.Phase != "lobby" || S.Heroes.Count >= 6 || a.Cls == null || !CL.ContainsKey(a.Cls)) return false;
                    S.Heroes.Add(MkHero(uid, HeroName(a.Name, a.Cls), a.Cls)); return true;
                case "rm":
                    {
                        if (S.Phase != "lobby") return false;
                        int i = S.Heroes.FindIndex(h => h.Id == a.Id && (a.O == null || h.Owner == a.O) && MayRemove(S, uid, h)); if (i < 0) return false;
                        var h0 = S.Heroes[i]; S.Heroes.RemoveAt(i);
                        // The line tells the page of the hero's player that it was somebody else. It carries the hero's id
                        if (h0.Owner != uid) Log(S, h0.Name + " was taken out of the party.", h0.Id);
                        return true;
                    }
                case "leave":
                    if (S.Phase != "lobby" || !S.Heroes.Any(h => h.Owner == uid)) return false;
                    S.Heroes = S.Heroes.Where(h => h.Owner != uid).ToList(); return true;
                case "start":
                    if (S.Phase != "lobby" || !S.Heroes.Any(h => h.Owner == uid)) return false;
                    StartRun(S); return true;
                case "move": return S.Phase == "play" && Spot(a) && DoMove(S, uid, a.H, a.X.Value, a.Y.Value);
                case "skill": return S.Phase == "play" && Spot(a) && UseSkill(S, uid, a.H, a.S, a.X.Value, a.Y.Value);
                // r: the round the player was looking at; fc: the fight. Older pages send neither
                case "end": return Is(a.R, S.Round) && Is(a.Fc, S.Fc) && EndTurn(S, uid);
                case "force": return Is(a.R, S.Round) && Is(a.Fc, S.Fc) && Is(a.Rev, S.Rev) && ForceRound(S, uid, a.Now);
                case "descend": return Descend(S, uid, a.H);
                case "equip": return Equip(S, uid, a.H, a.Id);
                case "unequip": return Unequip(S, uid, a.H, a.Slot);
                case "drop": return DropItem(S, uid, a.Id);
                case "pick": return PickUp(S, uid, a.H, a.Id, a.Of);
                // A party goes back only by the word of a member, and only once
                case "lobby":
                    if (S.Phase == "lobby" || !S.Solo && (S.Phase == "play" || !S.Heroes.Any(h => h.Owner == uid))) return false;
                    ToLobby(S); return true;
            }
            return false;
        }
    }
}
