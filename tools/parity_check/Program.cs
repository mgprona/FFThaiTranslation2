using System.Text;
using System.Text.Json;

namespace FFThaiTranslation2.Tools;

public class Program
{
    // Reads a JSON array of strings, writes the same array after ThaiTextShaper.
    // ASCII-only console output (safe on redirected stdout in any encoding).
    public static void Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.Error.WriteLine("usage: ParityCheck <input.json> <output.json>");
            Environment.Exit(2);
        }

        string json = File.ReadAllText(args[0], Encoding.UTF8);
        var input = JsonSerializer.Deserialize<List<string>>(json) ?? new List<string>();
        var output = input.Select(FFThaiTranslation2.Typography.ThaiTextShaper.AdjustThaiText).ToList();

        // UTF8 without BOM — Python's json loader would choke on a BOM
        File.WriteAllText(args[1], JsonSerializer.Serialize(output), new UTF8Encoding(false));
        Console.WriteLine($"Processed {output.Count} strings to {args[1]}");
    }
}
