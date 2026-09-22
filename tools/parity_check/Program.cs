using System.Text;
using System.Text.Json;

namespace FFThaiTranslation2.Tools;

public class Program
{
    // ParityCheck <map.json> <input.json> <output.json>
    // Encodes a JSON string array with ThaiClusterEncoder. ASCII-only console output.
    public static void Main(string[] args)
    {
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
