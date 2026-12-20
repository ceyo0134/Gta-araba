using System;
using System.IO;
using CodeWalker.GameFiles;

// Kullanim: Xml2Bin <tip: yft|ydr|ytd> <girdi.xml> <cikti>
class Program
{
    static int Main(string[] args)
    {
        if (args.Length < 3) { Console.WriteLine("kullanim: Xml2Bin yft|ydr|ytd girdi.xml cikti"); return 2; }
        try
        {
            string tip = args[0].ToLowerInvariant();
            string xmlPath = args[1];
            string outPath = args[2];
            string folder = Path.GetDirectoryName(Path.GetFullPath(xmlPath));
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
}
