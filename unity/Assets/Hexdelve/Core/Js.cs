// JavaScript number semantics the rules depend on, so the C# port rolls, rounds and wraps exactly as index.html does.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Hexdelve.Core
{
    public static class Js
    {
        const double Two32 = 4294967296.0;

        // ToUint32 / x>>>0 on a double that holds an integer (or not)
        public static uint ToUint32(double x)
        {
            if (double.IsNaN(x) || double.IsInfinity(x)) return 0;
            double m = Math.Truncate(x) % Two32;
            if (m < 0) m += Two32;
            return (uint)m;
        }

        public static int ToInt32(double x) { return unchecked((int)ToUint32(x)); }

        // Math.imul
        public static int Imul(int a, int b) { return unchecked(a * b); }

        // Math.round: nearest, ties towards +infinity
        public static double Round(double x)
        {
            double f = Math.Floor(x);
            return x - f >= 0.5 ? f + 1 : f;
        }

        public static int RoundI(double x) { return (int)Round(x); }
        public static int CeilI(double x) { return (int)Math.Ceiling(x); }
        public static int FloorI(double x) { return (int)Math.Floor(x); }

        public static int Clamp(int v, int a, int b) { return Math.Max(a, Math.Min(b, v)); }

        // Number::toString: the shortest digits that read back the same, placed as JavaScript places them
        public static string Num(double v)
        {
            if (double.IsNaN(v)) return "NaN";
            if (double.IsInfinity(v)) return v > 0 ? "Infinity" : "-Infinity";
            if (v == 0) return "0";
            if (Math.Abs(v) < 9007199254740992 && v == Math.Floor(v)) return ((long)v).ToString(CultureInfo.InvariantCulture);
            string r = Math.Abs(v).ToString("R", CultureInfo.InvariantCulture), m = r; int e = 0;
            int ei = r.IndexOfAny(new[] { 'E', 'e' });
            if (ei >= 0) { m = r.Substring(0, ei); e = int.Parse(r.Substring(ei + 1), NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture); }
            int dot = m.IndexOf('.'); string digits = m.Replace(".", ""); int n = (dot >= 0 ? dot : m.Length) + e;
            int lead = 0; while (lead < digits.Length - 1 && digits[lead] == '0') { lead++; n--; }
            digits = digits.Substring(lead).TrimEnd('0'); if (digits.Length == 0) digits = "0";
            int k = digits.Length; string o;
            if (k <= n && n <= 21) o = digits + new string('0', n - k);
            else if (0 < n && n <= 21) o = digits.Substring(0, n) + "." + digits.Substring(n);
            else if (-6 < n && n <= 0) o = "0." + new string('0', -n) + digits;
            else { int x = n - 1; o = digits.Substring(0, 1) + (k > 1 ? "." + digits.Substring(1) : "") + "e" + (x >= 0 ? "+" : "-") + Math.Abs(x).ToString(CultureInfo.InvariantCulture); }
            return v < 0 ? "-" + o : o;
        }

        public static string Num(int v) { return v.ToString(CultureInfo.InvariantCulture); }
        public static string Num(long v) { return v.ToString(CultureInfo.InvariantCulture); }

        static bool IsJsSpace(char c)
        {
            switch (c)
            {
                case '\t': case '\n': case '\v': case '\f': case '\r': case ' ':
                case '\u00A0': case '\u1680': case '\u2028': case '\u2029': case '\u202F':
                case '\u205F': case '\u3000': case '\uFEFF':
                    return true;
            }
            return c >= '\u2000' && c <= '\u200A';
        }

        // String.prototype.trim
        public static string Trim(string s)
        {
            int a = 0, b = s.Length;
            while (a < b && IsJsSpace(s[a])) a++;
            while (b > a && IsJsSpace(s[b - 1])) b--;
            return s.Substring(a, b - a);
        }

        // Characters that turn the text after them around (TURN in index.html)
        static bool IsTurn(char c)
        {
            return c == '\u200e' || c == '\u200f' || (c >= '\u202a' && c <= '\u202e') || (c >= '\u2066' && c <= '\u2069');
        }

        // tidy(x, n): a text another page may have written, n UTF-16 units at most, not cut through an emoji
        public static string Tidy(string x, int n)
        {
            if (x == null) return "";
            var sb = new StringBuilder(x.Length);
            foreach (char c in x) if (!IsTurn(c)) sb.Append(c);
            string s = Trim(sb.ToString());
            if (s.Length <= n) return s;
            s = s.Substring(0, n);
            // .replace(/\u200d?[\ud800-\udbff]?$/,'')
            int end = s.Length;
            if (end > 0 && s[end - 1] >= '\ud800' && s[end - 1] <= '\udbff') end--;
            if (end > 0 && s[end - 1] == '\u200d') end--;
            return Trim(s.Substring(0, end));
        }

        public static string Join<T>(IEnumerable<T> xs, string sep, Func<T, string> f)
        {
            var sb = new StringBuilder();
            bool first = true;
            foreach (var x in xs) { if (!first) sb.Append(sep); sb.Append(f(x)); first = false; }
            return sb.ToString();
        }
    }
}
