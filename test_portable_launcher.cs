using System;
using System.IO;
using System.Reflection;

internal static class LauncherTests
{
    private static int Main()
    {
        Require(PortableLauncher.OfficialDownload(new Uri("https://aka.ms/vc14/vc_redist.x64.exe")));
        Require(PortableLauncher.OfficialDownload(new Uri("https://download.visualstudio.microsoft.com/file.exe")));
        Require(!PortableLauncher.OfficialDownload(new Uri("http://aka.ms/file.exe")));
        Require(!PortableLauncher.OfficialDownload(new Uri("https://aka.ms.example.org/file.exe")));
        Require(!PortableLauncher.OfficialDownload(new Uri("https://someone@aka.ms/file.exe")));
        Require(!PortableLauncher.OfficialDownload(new Uri("https://aka.ms:444/file.exe")));

        string directory = Path.Combine(Path.GetTempPath(), "InpulseLauncherTest-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        try { Require(!PortableLauncher.RuntimeReady(directory)); }
        finally { Directory.Delete(directory); }

        bool rejectedUnsigned = false;
        try { PortableLauncher.VerifyMicrosoftSignature(Assembly.GetExecutingAssembly().Location); }
        catch (IOException) { rejectedUnsigned = true; }
        Require(rejectedUnsigned);
        Console.WriteLine("Launcher checks passed (missing runtime, official HTTPS sources, unsigned installer rejection).");
        return 0;
    }

    private static void Require(bool result)
    {
        if (!result)
            throw new InvalidOperationException("Launcher regression check failed.");
    }
}
