using System;
using System.IO;
using CodeWalker.GameFiles;

// Kullanim: Xml2Bin <tip: yft|ydr|ytd> <girdi.xml> <cikti>
class Program
{
    static int Main(string[] args)
    {
        if (args.Length >= 3 && args[0] == "pack") return Pack(args[1], args[2]);
        if (args.Length < 3) { Console.WriteLine("kullanim: Xml2Bin yft|ydr|ytd girdi.xml cikti"); return 2; }
        try
        {
            string tip = args[0].ToLowerInvariant();
            string xmlPath = args[1];
            string outPath = args[2];
            string full = Path.GetFullPath(xmlPath);
            // CodeWalker ile ayni: "out/ceyocar.yft.xml" -> doku klasoru ve ad "out/ceyocar"
            string noXml = full.EndsWith(".xml", StringComparison.OrdinalIgnoreCase) ? full.Substring(0, full.Length - 4) : full;
            string folder = Path.Combine(Path.GetDirectoryName(noXml), Path.GetFileNameWithoutExtension(noXml));
            Console.WriteLine("doku klasoru: " + folder + " | var: " + Directory.Exists(folder) + (Directory.Exists(folder) ? " | dds: " + Directory.GetFiles(folder, "*.dds").Length : ""));
            string xml = File.ReadAllText(xmlPath);
            byte[] data = null;
            if (tip == "yft") data = XmlYft.GetYft(xml, folder).Save();
            else if (tip == "ydr") data = XmlYdr.GetYdr(xml, folder).Save();
            else if (tip == "ytd") data = XmlYtd.GetYtd(xml, folder).Save();
            else { Console.WriteLine("bilinmeyen tip: " + tip); return 2; }
            if (data == null) { Console.WriteLine("HATA: bos cikti"); return 1; }
            File.WriteAllBytes(outPath, data);
            Console.WriteLine($"OK {outPath} ({data.Length} bayt)");
            return 0;
        }
        catch (Exception e)
        {
            Console.WriteLine("HATA: " + e);
            return 1;
        }
    }

    static int Pack(string inputDir, string outPath)
    {
        try
        {
            outPath = Path.GetFullPath(outPath);
            if (File.Exists(outPath)) File.Delete(outPath);
            string dir = Path.GetDirectoryName(outPath);
            Directory.CreateDirectory(dir);
            var rpf = RpfFile.CreateNew(dir, Path.GetFileName(outPath), RpfEncryption.OPEN);
            AddTree(rpf.Root, Path.GetFullPath(inputDir));
            Console.WriteLine($"OK {outPath} ({new FileInfo(outPath).Length} bayt)");
            return 0;
        }
        catch (Exception e)
        {
            Console.WriteLine("PACK HATA: " + e);
            return 1;
        }
    }

    static void AddTree(RpfDirectoryEntry dir, string path)
    {
        foreach (var sub in Directory.GetDirectories(path))
        {
            string name = Path.GetFileName(sub);
            if (name.EndsWith(".rpf", StringComparison.OrdinalIgnoreCase))
            {
                var nrpf = RpfFile.CreateNew(dir, name, RpfEncryption.OPEN);
                AddTree(nrpf.Root, sub);
            }
            else
            {
                var nd = RpfFile.CreateDirectory(dir, name);
                AddTree(nd, sub);
            }
            Console.WriteLine("  dizin: " + name);
        }
        foreach (var f in Directory.GetFiles(path))
        {
            RpfFile.CreateFile(dir, Path.GetFileName(f), File.ReadAllBytes(f));
            Console.WriteLine("  dosya: " + Path.GetFileName(f));
        }
    }
}
