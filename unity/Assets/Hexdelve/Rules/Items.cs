// Loot rolls, gear, skills as a hero has them, and level-up choices
using System;
using System.Collections.Generic;
using System.Linq;

namespace Hexdelve.Rules
{
    public class ItemOpts { public string Id, Slot, Cls; public int Q, Min; }

    public static partial class Rules
    {
        // Pure: the same generator, level and options always give the same item
        public static Item GenItem(Func<double> R, int ilvl, ItemOpts o = null)
        {
            o = o ?? new ItemOpts();
            int l = Js.Clamp(ilvl, 1, 10); double s = R();
            string slot = Array.IndexOf(SLOTS, o.Slot) >= 0 ? o.Slot : s < .4 ? "weapon" : s < .7 ? "armor" : "trinket";
            int k = Js.Clamp(l - 1 + 2 * o.Q, 0, 4); double c = R() * 100;
            int rar = Math.Max(Js.Clamp(o.Min, 0, 3), c < 1 + 2 * k ? 3 : c < 9 + 8 * k ? 2 : c < 40 + 13 * k ? 1 : 0);
            bool leg = rar == 3;
            var it = new Item { Id = string.IsNullOrEmpty(o.Id) ? "i0" : o.Id, Slot = slot, Base = "", Rar = rar, Ilvl = l, N = "" };
            Action<string, int> add = (a, v) => { it.St[a] = Math.Min(ST[a].Cap, it.S(a) + v); };
            if (slot == "weapon")
            {
                var fit = WEAPONS.Where(w => string.IsNullOrEmpty(o.Cls) || w.Cls.Contains(o.Cls)).Select(w => w.Id).ToList();
                it.W = Pk(R, fit.Count > 0 ? fit : WEAPONS.Select(w => w.Id).ToList());
                var f = WF[it.W]; it.Base = Pk(R, f.B);
                foreach (var p in f.St) add(p.Key, p.Value);
                add("pow", (l - 1) >> 2);
                if (f.Rng > 0 && R() < f.Rng) add("rng", 1);
            }
            else
            {
                var b = Pk(R, GB[slot]); it.Base = b.Key;
                foreach (var p in b.Value) add(p.Key, p.Value + (p.Key == "mhp" ? l - 1 : 0));
            }
            var pool = AFFIXES.Where(a => a.On.Any(x => x == slot || x == it.W) && !(a.Id == "rng" && it.S("rng") != 0)).Select(a => a.Id).ToList();
            for (int n = 0; n < rar && pool.Count > 0; n++)
            {
                int j = (int)Math.Floor(R() * pool.Count); string a = pool[j]; pool.RemoveAt(j);
                int v = AF[a].V(l, R); it.Af.Add(a);
                add(a, leg ? (v < 3 ? v + 1 : Js.CeilI(v * 1.5)) : v);
            }
            if (leg) { string p1 = Pk(R, LN_A), p2 = Pk(R, LN_SLOT[slot]), p3 = Pk(R, LN_T); it.N = p1 + p2 + ", " + it.Base + " of " + p3; }
            else if (rar == 2) { string p = Pk(R, AF[it.Af[0]].P); it.N = p + " " + it.Base + " " + Pk(R, AF[it.Af[1]].S); }
            else if (rar == 1) it.N = R() < .5 ? Pk(R, AF[it.Af[0]].P) + " " + it.Base : it.Base + " " + Pk(R, AF[it.Af[0]].S);
            else it.N = it.Base;
            return it;
        }

        public static string StatTxt(string k, int v) { return (v > 0 ? "+" : "-") + Js.Num(Math.Abs(v)) + (ST[k].U ?? "") + " " + ST[k].N; }
        public static string ItemTxt(Item it) { return string.Join(", ", STATS.Where(s => it.S(s.Id) != 0).Select(s => StatTxt(s.Id, it.S(s.Id)))); }
        public static string ItemKind(Item it) { return RAR[it.Rar] + " " + (it.W ?? it.Slot); }
        public static double Worth(Item it) { if (it == null) return 0; double a = 0; foreach (var s in STATS) a += it.S(s.Id) * s.W; return a; }
        public static bool CanUse(Hero h, Item it) { WeaponFamily w; return it.Slot != "weapon" || it.W != null && WF.TryGetValue(it.W, out w) && w.Cls.Contains(h.Cls); }

        // What gear (up to its cap across slots) and upgrades add to a stat that is not baked in
        public static int Gear(Hero h, string k)
        {
            int g = 0; foreach (var s in SLOTS) { var it = h.EqAt(s); if (it != null) g += it.S(k); }
            int u = 0; foreach (var id in h.Up) { Upgrade U; if (UP.TryGetValue(id, out U) && U.St != null) u += U.St.Get(k); }
            return Math.Min(ST[k].All, g) + u;
        }

        // Range from gear helps attack skills that already reach past 1
        public static int SkRange(Hero h, Skill sk) { return (sk.R != 0 ? sk.R : 1) + (sk.R > 1 && (sk.Dmg != 0 || sk.Vuln != 0) ? Gear(h, "rng") : 0); }
        public static int Sight(Hero h) { int m = SIGHT; foreach (var id in CL[h.Cls].Sk) m = Math.Max(m, SkRange(h, SkOf(h, id))); return m; }

        // A skill as this hero has it, upgrades counted in. The result is never changed
        public static Skill SkOf(Hero h, string id) { return SkOf(h.Up, id); }
        static Skill SkOf(IEnumerable<string> ups, string id)
        {
            var k = SK[id];
            foreach (var u in ups)
            {
                Upgrade U;
                if (UP.TryGetValue(u, out U) && U.Sk == id) { k = k.Clone(); foreach (var p in U.AddTo) k.Add(p.Key, p.Value); }
            }
            return k;
        }

        public static int Cool(Hero h, Skill sk) { return sk.Cd != 0 ? Math.Max(1, sk.Cd - Gear(h, "cdr")) : 0; }
        public static string TurnsN(int n) { return n == 1 ? "1 turn" : Js.Num(n) + " turns"; }
        public static int Hexes(int r) { return 1 + 3 * r * (r + 1); }

        public static string SkTxt(Hero h, string id)
        {
            var k = SkOf(h, id); int cd = Cool(h, k);
            string d = System.Text.RegularExpressions.Regex.Replace(k.D, @"\{(\w+)\}", m =>
            {
                switch (m.Groups[1].Value)
                {
                    case "r": return Js.Num(SkRange(h, k));
                    case "hit": return Js.Num(k.Dmg + h.Pow);
                    case "area": return Js.Num(Hexes(k.Aoe));
                    case "near": return k.R > 1 ? "a foe within " + Js.Num(SkRange(h, k)) : "an adjacent foe";
                    case "stun": return TurnsN(k.Stun);
                    case "root": return TurnsN(k.Root);
                    case "vuln": return TurnsN(k.Vuln);
                    default: return Js.Num(k.Get(m.Groups[1].Value));
                }
            });
            return d + (cd > 1 ? " Cooldown " + Js.Num(cd) + " rounds." : cd != 0 ? " Once a round." : "");
        }

        // ===== level-up choices
        public static bool UpHas(Hero h, string u) { Upgrade U; return u != null && UP.TryGetValue(u, out U) && (U.Cls == null || U.Cls == h.Cls); }

        public class UpRow { public string N, Unit; public int A, B; }

        // The numbers an upgrade changes for a hero
        public static List<UpRow> UpDiff(Hero h, string u)
        {
            var U = UP[u];
            if (U.St != null)
                return U.St.Select(p => { int a = Array.IndexOf(FLAT, p.Key) >= 0 ? h.Flat(p.Key) : Gear(h, p.Key); return new UpRow { N = ST[p.Key].N, A = a, B = a + p.Value, Unit = ST[p.Key].U ?? "" }; }).ToList();
            var ka = SkOf(h, U.Sk); var kb = SkOf(h.Up.Concat(new[] { u }), U.Sk);
            return U.AddTo.Select(p =>
            {
                string n, unit = ""; Func<Skill, int> f;
                switch (p.Key)
                {
                    case "dmg": n = "damage"; f = k => k.Dmg + h.Pow; break;
                    case "r": n = "range"; f = k => SkRange(h, k); break;
                    case "aoe": if (U.Sk == "nova") { n = "radius"; f = k => k.Aoe; } else { n = "area"; f = k => Hexes(k.Aoe); unit = " hexes"; } break;
                    case "cd": n = "cooldown"; f = k => Cool(h, k); unit = " rounds"; break;
                    case "heal": n = "healing"; f = k => k.Heal; break;
                    case "flank": n = "flank bonus"; f = k => k.Flank; break;
                    case "poison": n = "poison"; f = k => k.Poison; unit = " a turn"; break;
                    case "vuln": n = "doom"; f = k => k.Vuln; unit = " turns"; break;
                    default: throw new ArgumentException(p.Key);
                }
                return new UpRow { N = n, A = f(ka), B = f(kb), Unit = unit };
            }).ToList();
        }

        static string Cap1(string s) { return s.Length == 0 ? s : char.ToUpperInvariant(s[0]) + s.Substring(1); }

        static readonly Dictionary<string, string> GAIN = new Dictionary<string, string>
        { { "dmg", "damage" }, { "r", "range" }, { "aoe", "radius" }, { "cd", "cooldown" }, { "heal", "healing" }, { "flank", "flank bonus" }, { "poison", "poison" }, { "vuln", "doom turns" } };

        // What it gave, for the list of those taken
        public static string UpGain(string u)
        {
            var U = UP[u];
            if (U.Sk != null) return SK[U.Sk].N + " " + string.Join(", ", U.AddTo.Select(p => (p.Value > 0 ? "+" : "") + Js.Num(p.Value) + " " + GAIN[p.Key])) + ".";
            return string.Join(", ", U.St.Select(p => StatTxt(p.Key, p.Value))) + ".";
        }

        public static string UpTxt(Hero h, string u)
        {
            var U = UP[u]; var rows = UpDiff(h, u);
            var parts = rows.Select((r, i) =>
            {
                string unitB = r.Unit == "%" || r.B != 1 ? r.Unit : (r.Unit.EndsWith("s") ? r.Unit.Substring(0, r.Unit.Length - 1) : r.Unit);
                return ((i != 0 || U.Sk != null) ? r.N : Cap1(r.N)) + " " + Js.Num(r.A) + (r.Unit == "%" ? r.Unit : "") + " to " + Js.Num(r.B) + unitB;
            });
            return (U.Sk != null ? SK[U.Sk].N + ": " : "") + string.Join(", ", parts) + (U.St != null && U.St.Get("mhp") != 0 ? ", and heals " + Js.Num(U.St.Get("mhp")) : "") + ".";
        }

        // Would change no number, as things stand
        public static bool UpVoid(Hero h, string u) { return !UpDiff(h, u).Any(x => x.A != x.B); }

        // Three to choose from: one that changes a skill, one general, and one of either. What was taken before or would do nothing now is left out
        public static List<string> RollUps(Func<double> R, Hero h)
        {
            var all = UPGRADES.Select(U => U.Id).Where(u => UpHas(h, u) && !(UP[u].Cls != null && h.Up.Contains(u)) && !UpVoid(h, u)).ToList();
            Func<Func<string, bool>, List<string>> take = f =>
            {
                var p = all.Where(f).ToList(); if (p.Count == 0) return new List<string>();
                string x = Pk(R, p); all.RemoveAt(all.IndexOf(x)); return new List<string> { x };
            };
            var o = new List<string>();
            o.AddRange(take(u => UP[u].Cls != null)); o.AddRange(take(u => UP[u].Cls == null)); o.AddRange(take(u => true));
            return o;
        }
    }
}
