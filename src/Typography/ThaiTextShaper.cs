using System.Text;

namespace FFThaiTranslation2.Typography
{
    // Pure SaladLab-style PUA shaper (BEHAVIOR_SPEC B-59..B-70).
    // Portable by contract: this file must NOT reference Unity/MelonLoader/Harmony —
    // it is compiled into both the mod (net472) and the net10 parity harness.
    public static class ThaiTextShaper
    {
        public static bool ContainsThai(string s)
        {
            for (int i = 0; i < s.Length; i++)
                if (s[i] >= '\x0E00' && s[i] <= '\x0E7F') return true;
            return false;
        }

        public static bool AlreadyAdjusted(string s)
        {
            for (int i = 0; i < s.Length; i++)
                if (s[i] >= '\xF700' && s[i] <= '\xF71A') return true;
            return false;
        }

        public static string AdjustThaiText(string s)
        {
            if (!ContainsThai(s)) return s;

            var len = s.Length;
            var sb = new StringBuilder(len);
            for (var i = 0; i < len; i++)
            {
                var c = s[i];
                if (IsTop(c) && i > 0)
                {
                    // Base lookup steps back over one lower vowel (B-68)
                    var b = s[i - 1];
                    if (IsLower(b) && i > 1) b = s[i - 2];

                    if (IsBase(b))
                    {
                        // fn = tone directly followed by SARA AM / NIKHAHIT (B-62/B-63)
                        var fn = i < len - 1 && (s[i + 1] == '\x0E33' || s[i + 1] == '\x0E4D');
                        if (IsBaseAsc(b))
                        {
                            if (fn)
                            {
                                c = (char)(c + ('\xF713' - '\x0E48'));
                                sb.Append('\xF711');
                                sb.Append(c);
                                if (s[i + 1] == '\x0E33') sb.Append('\x0E32');
                                i += 1; // consume SARA AM/NIKHAHIT — the for-loop skips one more (B-63)
                                continue;
                            }
                            c = (char)(c + ('\xF705' - '\x0E48'));
                        }
                        else if (!fn)
                        {
                            c = (char)(c + ('\xF70A' - '\x0E48'));
                        } // regular base + tone + ำ/ํ keeps the default raised glyph so น้ำ does not sink (B-62)
                    }

                    if (i > 1 && IsUpper(s[i - 1]) && IsBaseAsc(s[i - 2]))
                        c = (char)(c + ('\xF713' - '\x0E48')); // tone after upper vowel on ascender base (B-64)
                }
                else if (IsUpper(c) && i > 0 && IsBaseAsc(s[i - 1]))
                {
                    switch (c) // upper vowel on ascender base (B-65)
                    {
                        case '\x0E31': c = '\xF710'; break;
                        case '\x0E34': c = '\xF701'; break;
                        case '\x0E35': c = '\xF702'; break;
                        case '\x0E36': c = '\xF703'; break;
                        case '\x0E37': c = '\xF704'; break;
                        case '\x0E4D': c = '\xF711'; break;
                        case '\x0E47': c = '\xF712'; break;
                    }
                }
                else if (IsLower(c) && i > 0 && IsBaseDesc(s[i - 1]))
                    c = (char)(c + ('\xF718' - '\x0E38')); // lower vowel after descender base (B-66)
                else if (c == '\x0E0D' && i < len - 1 && IsLower(s[i + 1]))
                    c = '\xF70F'; // Yo Ying + lower vowel (B-67)
                else if (c == '\x0E10' && i < len - 1 && IsLower(s[i + 1]))
                    c = '\xF700'; // Tho Than + lower vowel (B-67)

                sb.Append(c);
            }
            return sb.ToString();
        }

        private static bool IsBase(char c) =>
            (c >= '\x0E01' && c <= '\x0E2F') || c == '\x0E30' || c == '\x0E40' || c == '\x0E41';

        private static bool IsBaseDesc(char c) =>
            c == '\x0E0E' || c == '\x0E0F' || c == '\x0E0D' || c == '\x0E10';

        private static bool IsBaseAsc(char c) =>
            c == '\x0E1B' || c == '\x0E1D' || c == '\x0E1F' || c == '\x0E2C';

        private static bool IsTop(char c) => c >= '\x0E48' && c <= '\x0E4C';
        private static bool IsLower(char c) => c >= '\x0E38' && c <= '\x0E3A';

        private static bool IsUpper(char c) =>
            c == '\x0E31' || c == '\x0E34' || c == '\x0E35' || c == '\x0E36' ||
            c == '\x0E37' || c == '\x0E47' || c == '\x0E4D';
    }
}
