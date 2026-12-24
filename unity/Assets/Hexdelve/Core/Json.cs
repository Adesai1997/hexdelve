// A small JSON reader and writer with no engine or package behind it, and the state in the same JSON shape index.html saves.
// Trees: Dictionary<string, object> (keys in order), List<object>, double, string, bool, null.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace Hexdelve.Core
{
    public static class Json
    {
        public static object Parse(string s) { int i = 0; var v = Value(s, ref i); Ws(s, ref i); if (i != s.Length) throw new FormatException("JSON: text after the value at " + i); return v; }

        static void Ws(string s, ref int i) { while (i < s.Length && (s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r')) i++; }

        static object Value(string s, ref int i)
        {
            Ws(s, ref i); if (i >= s.Length) throw new FormatException("JSON: unexpected end");
            char c = s[i];
            if (c == '{')
            {
                var o = new Dictionary<string, object>(); i++; Ws(s, ref i);
                if (s[i] == '}') { i++; return o; }
                while (true)
                {
                    Ws(s, ref i); string k = Str(s, ref i); Ws(s, ref i); if (s[i++] != ':') throw new FormatException("JSON: : expected at " + i);
                    o[k] = Value(s, ref i); Ws(s, ref i);
                    if (s[i] == ',') { i++; continue; }
                    if (s[i] == '}') { i++; return o; }
                    throw new FormatException("JSON: , or } expected at " + i);
                }
            }
            if (c == '[')
            {
                var a = new List<object>(); i++; Ws(s, ref i);
                if (s[i] == ']') { i++; return a; }
                while (true)
                {
                    a.Add(Value(s, ref i)); Ws(s, ref i);
                    if (s[i] == ',') { i++; continue; }
                    if (s[i] == ']') { i++; return a; }
                    throw new FormatException("JSON: , or ] expected at " + i);
                }
            }
            if (c == '"') return Str(s, ref i);
            if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (s.Length - i >= 5 && string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
            int a0 = i; while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            if (i == a0) throw new FormatException("JSON: unexpected " + c + " at " + i);
            return double.Parse(s.Substring(a0, i - a0), NumberStyles.Float, CultureInfo.InvariantCulture);
        }

        static string Str(string s, ref int i)
        {
            if (s[i] != '"') throw new FormatException("JSON: string expected at " + i);
            i++; var sb = new StringBuilder();
            while (true)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                char e = s[i++];
                switch (e)
                {
                    case '"': sb.Append('"'); break; case '\\': sb.Append('\\'); break; case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break; case 'f': sb.Append('\f'); break; case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break; case 't': sb.Append('\t'); break;
                    case 'u': sb.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture)); i += 4; break;
                    default: throw new FormatException("JSON: bad escape at " + i);
                }
            }
        }

        // JSON.stringify. sorted: keys in code-unit order, for comparing states written by both versions
        public static string Write(object v, bool sorted = false) { var sb = new StringBuilder(); W(sb, v, sorted); return sb.ToString(); }

        static void W(StringBuilder sb, object v, bool sorted)
        {
            if (v == null) { sb.Append("null"); return; }
            if (v is bool) { sb.Append((bool)v ? "true" : "false"); return; }
            if (v is string) { Quote(sb, (string)v); return; }
            if (v is double || v is int || v is long)
            {
                double d = Convert.ToDouble(v, CultureInfo.InvariantCulture);
                sb.Append(double.IsNaN(d) || double.IsInfinity(d) ? "null" : Js.Num(d)); return;
            }
            var o = v as Dictionary<string, object>;
            if (o != null)
            {
                sb.Append('{'); bool first = true;
                IEnumerable<string> keys = sorted ? o.Keys.OrderBy(k => k, StringComparer.Ordinal) : (IEnumerable<string>)o.Keys;
                foreach (var k in keys) { if (!first) sb.Append(','); first = false; Quote(sb, k); sb.Append(':'); W(sb, o[k], sorted); }
                sb.Append('}'); return;
            }
            var a = v as System.Collections.IEnumerable;
            if (a != null)
            {
                sb.Append('['); bool first = true;
                foreach (var x in a) { if (!first) sb.Append(','); first = false; W(sb, x, sorted); }
                sb.Append(']'); return;
            }
            throw new ArgumentException("JSON: can't write " + v.GetType());
        }

        static void Quote(StringBuilder sb, string s)
        {
            sb.Append('"');
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                switch (c)
                {
                    case '"': sb.Append("\\\""); continue; case '\\': sb.Append("\\\\"); continue;
                    case '\b': sb.Append("\\b"); continue; case '\f': sb.Append("\\f"); continue; case '\n': sb.Append("\\n"); continue;
                    case '\r': sb.Append("\\r"); continue; case '\t': sb.Append("\\t"); continue;
                }
                bool lone = char.IsHighSurrogate(c) ? !(i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) : char.IsLowSurrogate(c) && !(i > 0 && char.IsHighSurrogate(s[i - 1]));
                if (c < 0x20 || lone) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else sb.Append(c);
            }
            sb.Append('"');
        }
    }

    // The state as index.html saves it, field for field (SHAPE in tests/saves.js)
    public static class StateJson
    {
        public static string Write(State S, bool sorted = false) { return Json.Write(ToTree(S), sorted); }
        public static State Read(string json) { return FromTree((Dictionary<string, object>)Json.Parse(json)); }

        static Dictionary<string, object> D() { return new Dictionary<string, object>(); }
        static Dictionary<string, object> Ints(Dictionary<string, int> d) { var o = D(); foreach (var p in d) o[p.Key] = (double)p.Value; return o; }
        static Dictionary<string, object> Bools(Dictionary<string, bool> d) { var o = D(); foreach (var p in d) o[p.Key] = p.Value; return o; }

        public static Dictionary<string, object> ToTree(State S)
        {
            var o = D();
            o["v"] = S.V; o["code"] = S.Code; o["by"] = S.By; o["phase"] = S.Phase; o["created"] = S.Created; o["seed"] = (double)S.Seed; o["floor"] = (double)S.Floor;
            o["mode"] = S.Mode; o["round"] = (double)S.Round; o["heroes"] = S.Heroes.Select(Hero).ToList(); o["foes"] = S.Foes.Select(Foe).ToList();
            o["loot"] = S.Loot.Select(Loot).ToList(); o["seen"] = S.Seen; o["ready"] = Bools(S.Ready);
            o["log"] = S.Log.Select(l => (object)new Dictionary<string, object> { { "t", l.T }, { "k", l.K } }).ToList();
            o["fx"] = S.Fx.Select(f => (object)new Dictionary<string, object> { { "x", (double)f.X }, { "y", (double)f.Y }, { "s", f.S }, { "c", f.C } }).ToList();
            o["rev"] = (double)S.Rev; o["bag"] = S.Bag.Select(ItemTree).ToList(); o["rc"] = (double)S.Rc;
            o["found"] = S.Found == null ? null : new Dictionary<string, object> { { "n", S.Found.N }, { "h", S.Found.H }, { "items", S.Found.Items.Select(ItemTree).ToList() }, { "eq", S.Found.Eq.Cast<object>().ToList() }, { "lost", S.Found.Lost.Cast<object>().ToList() } };
            o["traps"] = S.Traps.Select(t => (object)(double)t).ToList(); o["vault"] = (double)S.Vault; o["haven"] = (double)S.Haven; o["tf"] = S.Tf;
            o["lseed"] = S.Lseed == null ? null : (object)(double)S.Lseed.Value; o["useed"] = S.Useed == null ? null : (object)(double)S.Useed.Value;
            o["at"] = S.At; o["f"] = S.F; o["did"] = S.Did.Cast<object>().ToList(); o["away"] = Bools(S.Away); o["fc"] = (double)S.Fc;
            if (S.Solo) o["solo"] = true; // last, where the page puts it on
            return o;
        }

        static object Hero(Hero h)
        {
            var eq = D(); foreach (var s in Rules.SLOTS) eq[s] = h.EqAt(s) == null ? null : ItemTree(h.EqAt(s));
            return new Dictionary<string, object>
            {
                { "id", h.Id }, { "owner", h.Owner }, { "name", h.Name }, { "cls", h.Cls }, { "lvl", (double)h.Lvl }, { "hp", (double)h.Hp }, { "mhp", (double)h.Mhp },
                { "pow", (double)h.Pow }, { "arm", (double)h.Arm }, { "mv", (double)h.Mv }, { "x", (double)h.X }, { "y", (double)h.Y }, { "ap", (double)h.Ap }, { "mp", (double)h.Mp },
                { "cd", Ints(h.Cd) }, { "st", Ints(h.St) }, { "down", h.Down }, { "up", h.Up.Cast<object>().ToList() }, { "pick", h.Pick.Cast<object>().ToList() },
                { "due", (double)h.Due }, { "items", h.Items.Cast<object>().ToList() }, { "eq", eq },
            };
        }

        static object Foe(Foe f)
        {
            var o = new Dictionary<string, object>
            {
                { "id", f.Id }, { "kind", f.Kind }, { "x", (double)f.X }, { "y", (double)f.Y }, { "hp", (double)f.Hp }, { "mhp", (double)f.Mhp }, { "dmg", (double)f.Dmg },
                { "arm", (double)f.Arm }, { "awake", f.Awake }, { "g", (double)f.G }, { "st", Ints(f.St) },
            };
            if (f.El != null) o["el"] = f.El;
            return o;
        }

        static object Loot(Loot l)
        {
            var o = new Dictionary<string, object> { { "k", l.K }, { "x", (double)l.X }, { "y", (double)l.Y } };
            if (l.Used) o["used"] = true;
            return o;
        }

        public static object ItemTree(Item it)
        {
            var o = new Dictionary<string, object> { { "id", it.Id }, { "slot", it.Slot }, { "base", it.Base }, { "rar", (double)it.Rar }, { "ilvl", (double)it.Ilvl }, { "n", it.N }, { "af", it.Af.Cast<object>().ToList() }, { "st", Ints(it.St) } };
            if (it.W != null) o["w"] = it.W;
            return o;
        }

        // ===== reading. Missing fields get the defaults of a new state; nothing here checks a state another page may have written
        static object G(Dictionary<string, object> o, string k) { object v; return o != null && o.TryGetValue(k, out v) ? v : null; }
        static int I(Dictionary<string, object> o, string k, int d = 0) { var v = G(o, k); return v is double ? (int)(double)v : d; }
        static double Dbl(Dictionary<string, object> o, string k) { var v = G(o, k); return v is double ? (double)v : 0; }
        static string Sx(Dictionary<string, object> o, string k) { return G(o, k) as string; }
        static bool B(Dictionary<string, object> o, string k) { var v = G(o, k); return v is bool && (bool)v; }
        static List<object> L(Dictionary<string, object> o, string k) { return G(o, k) as List<object> ?? new List<object>(); }
        static Dictionary<string, object> O(object v) { return v as Dictionary<string, object>; }
        static List<string> Strs(Dictionary<string, object> o, string k) { return L(o, k).OfType<string>().ToList(); }
        static Dictionary<string, int> IntMap(object v) { var d = new Dictionary<string, int>(); var o = O(v); if (o != null) foreach (var p in o) if (p.Value is double) d[p.Key] = (int)(double)p.Value; return d; }
        static Dictionary<string, bool> BoolMap(object v) { var d = new Dictionary<string, bool>(); var o = O(v); if (o != null) foreach (var p in o) if (p.Value is bool) d[p.Key] = (bool)p.Value; return d; }

        // solo is dropped, as migrate() in index.html drops it: from a party it would let any member send everyone back to the lobby
        public static State FromTree(Dictionary<string, object> o) { return FromTree(o, false); }

        // keepSolo: for a state this page holds itself, as for clone() in index.html, never for one read from a save or another page
        public static State FromTree(Dictionary<string, object> o, bool keepSolo)
        {
            var S = new State
            {
                Solo = keepSolo && B(o, "solo"), V = G(o, "v") is double ? (double)G(o, "v") : Rules.SAVEV, Code = Sx(o, "code"), By = Sx(o, "by"), Phase = Sx(o, "phase") ?? "lobby",
                Created = Dbl(o, "created"), Seed = G(o, "seed") is double ? (long)(double)G(o, "seed") : 1, Floor = I(o, "floor", 1), Mode = Sx(o, "mode") ?? "explore", Round = I(o, "round"),
                Heroes = L(o, "heroes").Select(x => ReadHero(O(x))).ToList(), Foes = L(o, "foes").Select(x => ReadFoe(O(x))).ToList(),
                Loot = L(o, "loot").Select(x => { var l = O(x); return new Loot { K = Sx(l, "k"), X = I(l, "x"), Y = I(l, "y"), Used = B(l, "used") }; }).ToList(),
                Seen = Sx(o, "seen") ?? "", Ready = BoolMap(G(o, "ready")),
                Log = L(o, "log").Select(x => new LogLine { T = Sx(O(x), "t"), K = Sx(O(x), "k") }).ToList(),
                Fx = L(o, "fx").Select(x => new Fx { X = I(O(x), "x"), Y = I(O(x), "y"), S = Sx(O(x), "s"), C = Sx(O(x), "c") }).ToList(),
                Rev = I(o, "rev"), Bag = L(o, "bag").Select(x => ReadItem(O(x))).ToList(), Rc = I(o, "rc"),
                Traps = L(o, "traps").OfType<double>().Select(x => (int)x).ToList(), Vault = I(o, "vault", -1), Haven = I(o, "haven", -1), Tf = Sx(o, "tf") ?? "",
                Lseed = G(o, "lseed") is double ? (long?)(long)(double)G(o, "lseed") : null, Useed = G(o, "useed") is double ? (long?)(long)(double)G(o, "useed") : null,
                At = Dbl(o, "at"), F = Dbl(o, "f"), Did = Strs(o, "did"), Away = BoolMap(G(o, "away")), Fc = I(o, "fc"),
            };
            var fo = O(G(o, "found"));
            if (fo != null) S.Found = new Found { N = Dbl(fo, "n"), H = Sx(fo, "h"), Items = L(fo, "items").Select(x => ReadItem(O(x))).ToList(), Eq = Strs(fo, "eq"), Lost = Strs(fo, "lost") };
            return S;
        }

        static Hero ReadHero(Dictionary<string, object> o)
        {
            var h = new Hero
            {
                Id = Sx(o, "id"), Owner = Sx(o, "owner"), Name = Sx(o, "name"), Cls = Sx(o, "cls"), Lvl = I(o, "lvl", 1), Hp = I(o, "hp"), Mhp = I(o, "mhp"), Pow = I(o, "pow"),
                Arm = I(o, "arm"), Mv = I(o, "mv"), X = I(o, "x"), Y = I(o, "y"), Ap = I(o, "ap"), Mp = I(o, "mp"), Cd = IntMap(G(o, "cd")), St = IntMap(G(o, "st")), Down = B(o, "down"),
                Up = Strs(o, "up"), Pick = Strs(o, "pick"), Due = I(o, "due"), Items = Strs(o, "items"),
            };
            var eq = O(G(o, "eq"));
            foreach (var s in Rules.SLOTS) h.Eq[s] = O(G(eq, s)) == null ? null : ReadItem(O(G(eq, s)));
            return h;
        }

        static Foe ReadFoe(Dictionary<string, object> o)
        {
            return new Foe
            {
                Id = Sx(o, "id"), Kind = Sx(o, "kind"), X = I(o, "x"), Y = I(o, "y"), Hp = I(o, "hp"), Mhp = I(o, "mhp"), Dmg = I(o, "dmg"), Arm = I(o, "arm"),
                Awake = B(o, "awake"), G = I(o, "g"), St = IntMap(G(o, "st")), El = Sx(o, "el"),
            };
        }

        static Item ReadItem(Dictionary<string, object> o)
        {
            return new Item { Id = Sx(o, "id"), Slot = Sx(o, "slot"), Base = Sx(o, "base"), Rar = I(o, "rar"), Ilvl = I(o, "ilvl"), N = Sx(o, "n"), Af = Strs(o, "af"), St = IntMap(G(o, "st")), W = Sx(o, "w") };
        }
    }

    public static class ActionJson
    {
        // A field that is there with the wrong type: JavaScript compares it, and it never matches. Null would mean "not sent", which is let through
        public const string Invalid = "\u0000invalid";

        static string Str(Dictionary<string, object> a, string k) { object v; if (!a.TryGetValue(k, out v) || v == null) return null; return v as string ?? Invalid; }

        // Strings where JavaScript only reads a string and treats anything else as missing (a name that is not text becomes the class name)
        static string Text(Dictionary<string, object> a, string k) { object v; return a.TryGetValue(k, out v) ? v as string : null; }

        static double? Number(Dictionary<string, object> a, string k) { object v; if (!a.TryGetValue(k, out v) || v == null) return null; return v is double ? (double)v : double.NaN; }

        // A hex: a whole number, or off the board (JavaScript's Number.isInteger and inb refuse both the same way)
        static int? Hex(Dictionary<string, object> a, string k)
        {
            object v; if (!a.TryGetValue(k, out v) || !(v is double)) return null;
            double d = (double)v; if (d != Math.Floor(d) || double.IsInfinity(d)) return null;
            return d < -1 || d > 1000 ? -1 : (int)d;
        }

        public static GameAction FromTree(object tree)
        {
            var a = tree as Dictionary<string, object>; if (a == null) return null;
            return new GameAction
            {
                T = Text(a, "t"), Cls = Text(a, "cls"), Name = Text(a, "name"), Id = Str(a, "id"), O = Str(a, "o"), H = Str(a, "h"), S = Str(a, "s"), Slot = Str(a, "slot"),
                Of = Str(a, "of"), K = Str(a, "k"), X = Hex(a, "x"), Y = Hex(a, "y"), R = Number(a, "r"), Fc = Number(a, "fc"), Rev = Number(a, "rev"), Now = Number(a, "now"),
            };
        }

        public static GameAction Read(string json) { return FromTree(Json.Parse(json)); }
    }

    public static partial class Rules
    {
        // clone() in index.html is a JSON round trip, and so is this
        public static State Clone(State S) { return StateJson.FromTree((Dictionary<string, object>)Json.Parse(StateJson.Write(S)), true); }
    }
}
