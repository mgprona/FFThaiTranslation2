using System.Text;
using System.Text.Json;
using FFThaiTranslation2.Typography;

namespace FFThaiTranslation2.Tools;

public class Program
{
    // ParityCheck <map.json> <input.json> <output.json>  |  --self-test
    // Encodes a JSON string array with ThaiClusterEncoder. ASCII-only console output.
    public static void Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--self-test")
            Environment.Exit(GuardSelfTest() ? 0 : 1);

        if (args.Length < 3)
        {
            Console.Error.WriteLine("usage: ParityCheck <map.json> <input.json> <output.json>");
            Environment.Exit(2);
        }

        var map = LoadMap(args[0], out int maxKeyLength);
        string json = File.ReadAllText(args[1], Encoding.UTF8);
        var input = JsonSerializer.Deserialize<List<string>>(json) ?? new List<string>();
        var output = new List<string>(input.Count);
        foreach (var s in input)
            output.Add(FFThaiTranslation2.Typography.ThaiClusterEncoder.Encode(s, map, maxKeyLength));

        // UTF8 without BOM — Python's json loader would choke on a BOM
        File.WriteAllText(args[2], JsonSerializer.Serialize(output), new UTF8Encoding(false));
        Console.WriteLine($"Encoded {output.Count} strings ({map.Count} clusters, max {maxKeyLength})");
    }

    // IsEncoded/HasThai semantics: PUA guard covers the full BMP private-use
    // range E000-F8FF; Thai range is 0E00-0E7F; literal "E000" text is not PUA.
    private static bool GuardSelfTest()
    {
        var cases = new (string Label, bool Ok)[]
        {
            ("IsEncoded(\"\\uE000\")", ThaiClusterEncoder.IsEncoded("\uE000")),
            ("IsEncoded(\"\\uF8FF\")", ThaiClusterEncoder.IsEncoded("\uF8FF")),
            ("!IsEncoded(\"\\u0E01\")", !ThaiClusterEncoder.IsEncoded("\u0E01")),
            ("!IsEncoded(\"E000\")", !ThaiClusterEncoder.IsEncoded("E000")),
            ("HasThai(\"\\u0E01\")", ThaiClusterEncoder.HasThai("\u0E01")),
            ("HasThai(\"\\u0E7F\")", ThaiClusterEncoder.HasThai("\u0E7F")),
            ("!HasThai(\"\\uE000\")", !ThaiClusterEncoder.HasThai("\uE000")),
            ("!HasThai(\"E000\")", !ThaiClusterEncoder.HasThai("E000")),
            ("!IsEncoded(null)", !ThaiClusterEncoder.IsEncoded(null!)),
            ("!HasThai(null)", !ThaiClusterEncoder.HasThai(null!)),
            // TMP_FontAssetUtilities.GetCharacterFromFontAsset_Internal (TMP 3.0.6)
            // maps CSS weight -> m_FontWeightTable slot via switch: Thin=1 .. Black=9.
            ("TableIndex(100) == 1", TmpFontWeights.TableIndex(100) == 1),
            ("TableIndex(200) == 2", TmpFontWeights.TableIndex(200) == 2),
            ("TableIndex(300) == 3", TmpFontWeights.TableIndex(300) == 3),
            ("TableIndex(400) == 4", TmpFontWeights.TableIndex(400) == 4),
            ("TableIndex(500) == 5", TmpFontWeights.TableIndex(500) == 5),
            ("TableIndex(600) == 6", TmpFontWeights.TableIndex(600) == 6),
            ("TableIndex(700) == 7", TmpFontWeights.TableIndex(700) == 7),
            ("TableIndex(800) == 8", TmpFontWeights.TableIndex(800) == 8),
            ("TableIndex(900) == 9", TmpFontWeights.TableIndex(900) == 9),
            ("FallbackStyleFor(NotoSerif-Regular SDF, Regular)", TmpFontWeights.FallbackStyleFor("NotoSerif-Regular SDF", "Regular") == "Regular"),
            ("FallbackStyleFor(NotoSerif-Bold SDF, Bold)", TmpFontWeights.FallbackStyleFor("NotoSerif-Bold SDF", "Bold") == "SemiBold"),
            ("FallbackStyleFor(Roboto-Bold SDF, Regular)", TmpFontWeights.FallbackStyleFor("Roboto-Bold SDF", "Regular") == "SemiBold"),
            ("FallbackStyleFor(Oswald Bold SDF, empty)", TmpFontWeights.FallbackStyleFor("Oswald Bold SDF", "") == "SemiBold"),
            ("FallbackStyleFor(LiberationSans SDF, Regular)", TmpFontWeights.FallbackStyleFor("LiberationSans SDF", "Regular") == "Regular"),
            ("FallbackStyleFor(Custom-ExtraBold, empty)", TmpFontWeights.FallbackStyleFor("Custom-ExtraBold", "") == "Bold"),
            ("FallbackStyleFor(Custom-Medium, empty)", TmpFontWeights.FallbackStyleFor("Custom-Medium", "") == "Medium"),
            ("FallbackStyleFor(Custom-Italic, empty)", TmpFontWeights.FallbackStyleFor("Custom-Italic", "") == "Italic"),
            ("FallbackStyleFor(Custom-BoldItalic, empty)", TmpFontWeights.FallbackStyleFor("Custom-BoldItalic", "") == "BoldItalic"),
            ("FallbackStyleFor(null, null)", TmpFontWeights.FallbackStyleFor(null!, null!) == "Regular"),
        };
        int failures = 0;
        foreach (var (label, ok) in cases)
        {
            if (!ok) { failures++; Console.WriteLine($"[FAIL] guard {label}"); }
        }
        if (failures > 0)
        {
            Console.WriteLine($"[FAIL] guard self-test: {failures}/{cases.Length} failed");
            return false;
        }
        Console.WriteLine($"[OK] guard self-test: {cases.Length} cases PASS");
        return true;
    }

    // cluster_map.json: "E000" hex values -> PUA chars (what Encode appends verbatim)
    private static Dictionary<string, string> LoadMap(string path, out int maxKeyLength)
    {
        using var doc = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8));
        var root = doc.RootElement;
        maxKeyLength = root.GetProperty("max_len").GetInt32();
        var map = new Dictionary<string, string>();
        foreach (var prop in root.GetProperty("entries").EnumerateObject())
            map[prop.Name] = ((char)Convert.ToInt32(prop.Value.GetString(), 16)).ToString();
        return map;
    }
}
