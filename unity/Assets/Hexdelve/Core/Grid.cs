// Seeded dice, the hex grid (odd-r offset, pointy top), sight and the procedural floors
using System;
using System.Collections.Generic;
using System.Linq;

namespace Hexdelve.Core
{
    public class Room
    {
        public int X, Y, R;
        public List<(int x, int y)> Cells;
    }

    public class Map
    {
        public byte[] T;
        public List<Room> Rooms;
        public int End;
        internal byte[][] Lc;
        internal Dictionary<long, int[]> Vc;
    }

    // Not thread-safe: maps, sight and neighbour lists are cached in statics, as in index.html. Call the rules from one thread
    public static partial class Rules
    {
        public const int W = 26, H = 18, FLOORS = 3, SIGHT = 6;

        // mulberry32, as rng() in index.html
        public static Func<double> Rng(double seed)
        {
            uint a = Js.ToUint32(seed);
            return () =>
            {
                unchecked
                {
                    a += 0x6D2B79F5u;
                    uint t = (a ^ (a >> 15)) * (1u | a);
                    t = (t + ((t ^ (t >> 7)) * (61u | t))) ^ t;
                    return (t ^ (t >> 14)) / 4294967296.0;
                }
            };
        }

        public static int Ri(Func<double> R, int a, int b) { return a + (int)Math.Floor(R() * (b - a + 1)); }
        public static T Pk<T>(Func<double> R, IReadOnlyList<T> a) { return a[(int)Math.Floor(R() * a.Count)]; }

        public static int I(int x, int y) { return y * W + x; }
        public static bool Inb(int x, int y) { return x >= 0 && y >= 0 && x < W && y < H; }
        static int[] Cube(int x, int y) { int q = x - ((y - (y & 1)) >> 1); return new[] { q, y, -q - y }; }

        public static int Hd(int x1, int y1, int x2, int y2)
        {
            int q = x1 - ((y1 - (y1 & 1)) >> 1) - x2 + ((y2 - (y2 & 1)) >> 1), r = y1 - y2;
            return Math.Max(Math.Abs(q), Math.Max(Math.Abs(r), Math.Abs(q + r)));
        }

        static readonly int[][] DE = { new[] { 1, 0 }, new[] { 0, -1 }, new[] { -1, -1 }, new[] { -1, 0 }, new[] { -1, 1 }, new[] { 0, 1 } };
        static readonly int[][] DO = { new[] { 1, 0 }, new[] { 1, -1 }, new[] { 0, -1 }, new[] { -1, 0 }, new[] { 0, 1 }, new[] { 1, 1 } };
        static readonly List<(int x, int y)>[] NB = new List<(int x, int y)>[W * H];
        static readonly Dictionary<int, List<(int x, int y)>> CW = new Dictionary<int, List<(int x, int y)>>();

        // Neighbours and areas are shared, so never change one in place
        public static IReadOnlyList<(int x, int y)> Nb(int x, int y)
        {
            int i = I(x, y);
            if (i >= 0 && i < NB.Length && NB[i] != null) return NB[i];
            var o = new List<(int x, int y)>();
            foreach (var d in ((y & 1) != 0 ? DO : DE)) { int a = x + d[0], b = y + d[1]; if (Inb(a, b)) o.Add((a, b)); }
            if (i >= 0 && i < NB.Length) NB[i] = o;
            return o;
        }

        static int[] Cround(double q, double r, double s)
        {
            double a = Js.Round(q), b = Js.Round(r), c = Js.Round(s);
            double dq = Math.Abs(a - q), dr = Math.Abs(b - r), ds = Math.Abs(c - s);
            if (dq > dr && dq > ds) a = -b - c; else if (dr > ds) b = -a - c;
            return new[] { (int)a, (int)b };
        }

        static (int x, int y) Off(int q, int r) { return (q + ((r - (r & 1)) >> 1), r); }

        public static List<(int x, int y)> Hline(int x1, int y1, int x2, int y2)
        {
            var a = Cube(x1, y1); var b = Cube(x2, y2); int n = Hd(x1, y1, x2, y2); var o = new List<(int x, int y)>();
            for (int i = 0; i <= n; i++)
            {
                double t = n != 0 ? (double)i / n : 0;
                var c = Cround(a[0] + (b[0] - a[0]) * t + 1e-6, a[1] + (b[1] - a[1]) * t + 2e-6, a[2] + (b[2] - a[2]) * t - 3e-6);
                o.Add(Off(c[0], c[1]));
            }
            return o;
        }

        static bool Los(Map m, int x1, int y1, int x2, int y2)
        {
            var L = Hline(x1, y1, x2, y2);
            for (int i = 1; i < L.Count - 1; i++) if (m.T[I(L[i].x, L[i].y)] == 0) return false;
            return true;
        }

        // Sight never changes on a finished map, so both lookups are kept on the map
        public static bool Sees(Map m, int x1, int y1, int x2, int y2)
        {
            int a = I(x1, y1), b = I(x2, y2);
            if (m.Lc == null) m.Lc = new byte[W * H][];
            var r = m.Lc[a] ?? (m.Lc[a] = new byte[W * H]);
            if (r[b] == 0) r[b] = (byte)(Los(m, x1, y1, x2, y2) ? 1 : 2);
            return r[b] == 1;
        }

        public static int[] SeenFrom(Map m, int x, int y, int r)
        {
            if (m.Vc == null) m.Vc = new Dictionary<long, int[]>();
            long k = (long)r * 100000 + I(x, y);
            int[] v;
            if (m.Vc.TryGetValue(k, out v)) return v;
            v = CellsWithin(x, y, r).Where(c => Sees(m, x, y, c.x, c.y)).Select(c => I(c.x, c.y)).ToArray();
            m.Vc[k] = v;
            return v;
        }

        // Hexes within r (eq: at exactly r), row by row. The key mirrors index.html's, collisions and all
        public static IReadOnlyList<(int x, int y)> CellsWithin(int x, int y, int r, bool eq = false)
        {
            int key = I(x, y) * 64 + r * 2 + (eq ? 1 : 0);
            List<(int x, int y)> o;
            if (CW.TryGetValue(key, out o)) return o;
            o = new List<(int x, int y)>();
            for (int yy = Math.Max(0, y - r); yy <= Math.Min(H - 1, y + r); yy++)
                for (int xx = Math.Max(0, x - r - 1); xx <= Math.Min(W - 1, x + r + 1); xx++)
                {
                    int d = Hd(xx, yy, x, y);
                    if (eq ? d == r : d <= r) o.Add((xx, yy));
                }
            CW[key] = o;
            return o;
        }

        static int[] Fill(int v) { var d = new int[W * H]; for (int i = 0; i < d.Length; i++) d[i] = v; return d; }

        public static int[] BfsAll(byte[] t, int sx, int sy)
        {
            var d = Fill(-1); var q = new List<int> { I(sx, sy) }; d[q[0]] = 0;
            for (int i = 0; i < q.Count; i++)
            {
                int c = q[i];
                foreach (var p in Nb(c % W, c / W)) { int k = I(p.x, p.y); if (t[k] != 0 && d[k] < 0) { d[k] = d[c] + 1; q.Add(k); } }
            }
            return d;
        }

        // ===== procedural floors. The last few maps, least recently used first. A map that drops out is made again the same
        const int MAPN = 8;
        static readonly LinkedList<KeyValuePair<string, Map>> MAPS = new LinkedList<KeyValuePair<string, Map>>();

        public static Map GetMap(long seed, int floor)
        {
            string k = Js.Num(seed) + ":" + Js.Num(floor);
            for (var n = MAPS.First; n != null; n = n.Next)
                if (n.Value.Key == k) { if (n != MAPS.Last) { MAPS.Remove(n); MAPS.AddLast(n); } return n.Value.Value; }
            Map m = null;
            for (int i = 0; m == null && i < 30; i++) m = Gen((double)seed + i * 977, floor);
            MAPS.AddLast(new KeyValuePair<string, Map>(k, m));
            if (MAPS.Count > MAPN) MAPS.RemoveFirst();
            return m;
        }

        public static Map Gen(double seed, int floor)
        {
            var R = Rng(seed * 31 + floor * 7919); var t = new byte[W * H]; var rooms = new List<Room>();
            for (int k = 0; k < 300 && rooms.Count < 9; k++)
            {
                int r = Ri(R, 2, 3), x = Ri(R, r + 1, W - r - 2), y = Ri(R, r + 1, H - r - 2);
                if (rooms.Any(o => Hd(o.X, o.Y, x, y) < o.R + r + 3)) continue;
                rooms.Add(new Room { X = x, Y = y, R = r });
            }
            if (rooms.Count < 5) return null;
            rooms = rooms.OrderBy(a => a.X).ThenBy(a => a.Y).ToList();
            foreach (var o in rooms) foreach (var c in CellsWithin(o.X, o.Y, o.R)) t[I(c.x, c.y)] = 1;
            Action<Room, Room> carve = (a, b) =>
            {
                foreach (var p in Hline(a.X, a.Y, b.X, b.Y))
                {
                    t[I(p.x, p.y)] = 1;
                    if (R() < .3) { var n = Pk(R, Nb(p.x, p.y)); if (n.x > 0 && n.y > 0 && n.x < W - 1 && n.y < H - 1) t[I(n.x, n.y)] = 1; }
                }
            };
            for (int i = 0; i < rooms.Count - 1; i++) carve(rooms[i], rooms[i + 1]);
            for (int k = 0; k < 2; k++) { var a = Pk(R, rooms); var b = Pk(R, rooms); if (a != b) carve(a, b); }
            var pil = new List<(int x, int y)>();
            for (int i = 0; i < rooms.Count; i++)
            {
                var o = rooms[i];
                if (i != 0 && o.R == 3 && R() < .7)
                    for (int k = 0; k < 2; k++) { var c = Pk(R, CellsWithin(o.X, o.Y, 2, true)); if (t[I(c.x, c.y)] != 0) { t[I(c.x, c.y)] = 0; pil.Add(c); } }
            }
            var d = BfsAll(t, rooms[0].X, rooms[0].Y);
            if (rooms.Any(o => d[I(o.X, o.Y)] < 0)) { foreach (var c in pil) t[I(c.x, c.y)] = 1; d = BfsAll(t, rooms[0].X, rooms[0].Y); }
            int end = 1;
            for (int i = 0; i < rooms.Count; i++) if (d[I(rooms[i].X, rooms[i].Y)] > d[I(rooms[end].X, rooms[end].Y)]) end = i;
            foreach (var o in rooms)
                o.Cells = CellsWithin(o.X, o.Y, o.R).Where(c => t[I(c.x, c.y)] != 0).OrderBy(c => Hd(c.x, c.y, o.X, o.Y)).ToList();
            return new Map { T = t, Rooms = rooms, End = end };
        }

        // Steps to the nearest source over open floor. block: hexes nobody can cross
        public static int[] Field(State S, IEnumerable<int> src, ICollection<int> block = null)
        {
            var m = MapOf(S); var d = Fill(-1); var q = new List<int>();
            foreach (int k in src) if (d[k] < 0) { d[k] = 0; q.Add(k); }
            for (int i = 0; i < q.Count; i++)
            {
                int c = q[i];
                foreach (var p in Nb(c % W, c / W)) { int k = I(p.x, p.y); if (m.T[k] != 0 && d[k] < 0 && !(block != null && block.Contains(k))) { d[k] = d[c] + 1; q.Add(k); } }
            }
            return d;
        }

        internal static int[] FillInt(int v) { return Fill(v); }
    }
}
