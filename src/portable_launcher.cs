using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography.X509Certificates;
using System.Windows.Forms;

[assembly: AssemblyTitle("Inpulse Extended")]
[assembly: AssemblyProduct("Inpulse Extended – Local MIDI Library Expansion")]
[assembly: AssemblyDescription("Independent community project")]
[assembly: AssemblyVersion("1.5.2.0")]
[assembly: AssemblyFileVersion("1.5.2.0")]
[assembly: AssemblyInformationalVersion("1.5.2")]

internal static class PortableLauncher
{
    private const string Title = "Inpulse Extended";
    private const string RuntimeUrl = "https://aka.ms/vc14/vc_redist.x64.exe";
    private const string RuntimeHelp = "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist";
    private static readonly Version MinimumRuntime = new Version(14, 39, 33520, 0);
    private static readonly string[] RuntimeLibraries = {
        "vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll"
    };

    [STAThread]
    private static int Main()
    {
        try
        {
            SetCurrentProcessExplicitAppUserModelID("InpulseExtended.Desktop");
            if (!SupportedWindows())
                return Error("Windows 10 version 1809 or later, or Windows 11, is required on an x64 PC.");

            string package = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "_app");
            string executable = Path.Combine(package, "Inpulse Extended Runtime.exe");
            string[] required = { executable, Path.Combine(package, "_internal", "base_library.zip"),
                Path.Combine(package, "_internal", "python310.dll"),
                Path.Combine(package, "_internal", "PySide6", "plugins", "platforms", "qwindows.dll"),
                Path.Combine(package, "_internal", "modes.js"), Path.Combine(package, "_internal", "hooks.js"),
                Path.Combine(package, "_internal", "farben.json"),
                Path.Combine(package, "_internal", "SERATO_FUNCTION_CATALOG.json"),
                Path.Combine(package, "_internal", "assets", "inpulse.ico") };
            foreach (string file in required)
                if (!File.Exists(file))
                    return Error("Could not find " + Path.GetFileName(file) +
                        ". Extract the complete portable ZIP to a local folder and open Inpulse Extended.exe there.");

            string system = Environment.SystemDirectory;
            if (!File.Exists(Path.Combine(system, "ucrtbase.dll")))
                return Error("Windows is missing the Universal C Runtime. Run Windows Update or ask your administrator to repair Windows.");

            if (!RuntimeReady(system) && !OfferRuntimeRepair(system))
                return 1;

            using (Process app = Process.Start(new ProcessStartInfo(executable) {
                WorkingDirectory = package, UseShellExecute = false }))
            {
                app.WaitForExit();
                if (app.ExitCode != 0 && app.ExitCode != 1)
                    return Error(String.Format("The application stopped (0x{0:X8}). Extract a fresh copy of the complete ZIP and try again. " +
                        "If it still fails, check inpulse.log in the Inpulse Extended folder under Local AppData.", app.ExitCode));
                return app.ExitCode;
            }
        }
        catch (Exception error)
        {
            return Error("Could not start the portable package. " + error.Message);
        }
    }

    private static bool SupportedWindows()
    {
        var version = new OsVersion { Size = Marshal.SizeOf(typeof(OsVersion)) };
        ushort process, native;
        return RtlGetVersion(ref version) == 0 && version.Major == 10 && version.Build >= 17763 &&
            IsWow64Process2(GetCurrentProcess(), out process, out native) && native == 0x8664;
    }

    internal static bool RuntimeReady(string system)
    {
        foreach (string name in RuntimeLibraries)
        {
            string path = Path.Combine(system, name);
            if (!File.Exists(path))
                return false;
            FileVersionInfo info = FileVersionInfo.GetVersionInfo(path);
            var version = new Version(info.FileMajorPart, info.FileMinorPart, info.FileBuildPart, info.FilePrivatePart);
            if (version < MinimumRuntime)
                return false;
        }
        return true;
    }

    private static bool OfferRuntimeRepair(string system)
    {
        var choice = MessageBox.Show("The Microsoft Visual C++ v14 x64 Runtime is missing or too old. " +
            "Download and open Microsoft's signed installer now? Windows may ask for administrator permission.\n\n" +
            "Choose No to open Microsoft's instructions, or Cancel to exit.", Title,
            MessageBoxButtons.YesNoCancel, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button3);
        if (choice == DialogResult.No)
        {
            Process.Start(new ProcessStartInfo(RuntimeHelp) { UseShellExecute = true });
            return false;
        }
        if (choice != DialogResult.Yes)
            return false;

        string directory = Path.Combine(Path.GetTempPath(), "InpulseExtended-" + Guid.NewGuid().ToString("N"));
        try
        {
            // Another application or setup may have installed the runtime while the dialog was open.
            if (RuntimeReady(system))
                return true;
            Directory.CreateDirectory(directory);
            string file = Path.Combine(directory, "vc_redist.x64.exe");
            DownloadRuntime(file);
            using (var locked = File.Open(file, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                VerifyMicrosoftSignature(file);
                if (RuntimeReady(system))
                    return true;
                using (Process installer = Process.Start(new ProcessStartInfo(file, "/install /norestart") {
                    WorkingDirectory = directory, UseShellExecute = true, Verb = "runas" }))
                {
                    installer.WaitForExit();
                    if (RuntimeReady(system))
                        return true;
                    if (installer.ExitCode == 3010 || installer.ExitCode == 1641)
                        return ShowRepairHelp("Restart Windows to complete the runtime installation, then open Inpulse Extended again.");
                    return ShowRepairHelp(String.Format("The runtime is still unavailable (installer code {0}).", installer.ExitCode));
                }
            }
        }
        catch (Exception error)
        {
            return ShowRepairHelp("Could not complete the Microsoft runtime setup. " + error.Message);
        }
        finally
        {
            try { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }

    internal static bool OfficialDownload(Uri uri)
    {
        return uri.Scheme == Uri.UriSchemeHttps && uri.IsDefaultPort && uri.UserInfo.Length == 0 &&
            (uri.Host == "aka.ms" || uri.Host == "download.visualstudio.microsoft.com" ||
             uri.Host == "download.microsoft.com");
    }

    private static void DownloadRuntime(string file)
    {
        const long limit = 64 * 1024 * 1024;
        var timer = Stopwatch.StartNew();
        var url = new Uri(RuntimeUrl);
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        for (int redirects = 0; redirects < 5; redirects++)
        {
            if (!OfficialDownload(url))
                throw new IOException("Microsoft's download redirected to an unexpected address.");
            var request = (HttpWebRequest)WebRequest.Create(url);
            request.AllowAutoRedirect = false;
            request.Timeout = request.ReadWriteTimeout = 15000;
            using (var response = (HttpWebResponse)request.GetResponse())
            {
                int status = (int)response.StatusCode;
                if (status == 301 || status == 302 || status == 303 || status == 307 || status == 308)
                {
                    url = new Uri(url, response.Headers[HttpResponseHeader.Location]);
                    continue;
                }
                if (status != 200 || response.ContentLength > limit)
                    throw new IOException("Unexpected response from the Microsoft download server.");
                using (Stream input = response.GetResponseStream())
                using (var output = new FileStream(file, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    byte[] buffer = new byte[65536];
                    int count;
                    while ((count = input.Read(buffer, 0, buffer.Length)) != 0)
                    {
                        if (output.Length + count > limit || timer.Elapsed.TotalMinutes >= 2)
                            throw new IOException("The Microsoft download exceeded its time or size limit.");
                        output.Write(buffer, 0, count);
                    }
                }
                return;
            }
        }
        throw new IOException("Too many redirects from the Microsoft download server.");
    }

    internal static void VerifyMicrosoftSignature(string path)
    {
        var file = new TrustFile { Size = Marshal.SizeOf(typeof(TrustFile)), Path = path };
        IntPtr reference = Marshal.AllocHGlobal(file.Size);
        try
        {
            Marshal.StructureToPtr(file, reference, false);
            var data = new TrustData { Size = Marshal.SizeOf(typeof(TrustData)), UI = 2,
                Revocation = 1, Choice = 1, File = reference, Flags = 0x80 };
            Guid action = new Guid("00AAC56B-CD44-11D0-8CC2-00C04FC295EE");
            if (WinVerifyTrust(new IntPtr(-1), ref action, ref data) != 0)
                throw new IOException("Windows could not verify the installer's Authenticode signature.");
            using (var certificate = X509Certificate.CreateFromSignedFile(path))
            using (var signer = new X509Certificate2(certificate))
                if (signer.GetNameInfo(X509NameType.SimpleName, false) != "Microsoft Corporation")
                    throw new IOException("The runtime installer was signed by an unexpected publisher.");
        }
        finally
        {
            Marshal.DestroyStructure(reference, typeof(TrustFile));
            Marshal.FreeHGlobal(reference);
        }
    }

    private static bool ShowRepairHelp(string message)
    {
        if (MessageBox.Show(message + "\n\nOpen Microsoft's runtime instructions?", Title, MessageBoxButtons.YesNo,
            MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
            Process.Start(new ProcessStartInfo(RuntimeHelp) { UseShellExecute = true });
        return false;
    }

    private static int Error(string message)
    {
        MessageBox.Show(message, Title, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        return 1;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct OsVersion
    {
        public int Size, Major, Minor, Build, Platform;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string ServicePack;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct TrustFile
    {
        public int Size;
        [MarshalAs(UnmanagedType.LPWStr)] public string Path;
        public IntPtr Handle, Subject;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct TrustData
    {
        public int Size;
        public IntPtr Policy, Client;
        public uint UI, Revocation, Choice;
        public IntPtr File;
        public uint StateAction;
        public IntPtr State, Url;
        public uint Flags, Context;
        public IntPtr SignatureSettings;
    }

    [DllImport("ntdll.dll")]
    private static extern int RtlGetVersion(ref OsVersion version);
    [DllImport("shell32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern int SetCurrentProcessExplicitAppUserModelID(string appId);
    [DllImport("kernel32.dll")]
    private static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool IsWow64Process2(IntPtr process, out ushort machine, out ushort nativeMachine);
    [DllImport("wintrust.dll", ExactSpelling = true)]
    private static extern int WinVerifyTrust(IntPtr window, ref Guid action, ref TrustData data);
}
