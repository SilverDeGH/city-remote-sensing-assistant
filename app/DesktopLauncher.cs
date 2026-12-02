using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class DesktopLauncher {
    [STAThread]
    private static void Main(string[] args) {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, @"runtime\venv\Scripts\pythonw.exe");
        string entry = Path.Combine(root, @"app\desktop_bootstrap.py");
        try {
            if (!File.Exists(python) || !File.Exists(entry))
                throw new FileNotFoundException("本地运行环境不完整，请保留整个应用目录。");
            string arguments = "\"" + entry + "\"";
            if (Array.IndexOf(args, "--capture-on-ready") >= 0) arguments += " --capture-on-ready";
            var start = new ProcessStartInfo(python, arguments);
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.WindowStyle = ProcessWindowStyle.Hidden;
            start.WorkingDirectory = Path.Combine(root, "app");
            string temporary = Path.Combine(root, "temp");
            Directory.CreateDirectory(temporary);
            start.EnvironmentVariables["TEMP"] = temporary;
            start.EnvironmentVariables["TMP"] = temporary;
            start.EnvironmentVariables["PYTHONUTF8"] = "1";
            start.EnvironmentVariables["PYTHONPYCACHEPREFIX"] = Path.Combine(root, @"cache\pycache");
            Process.Start(start);
        } catch (Exception error) {
            MessageBox.Show(error.Message, "城市遥感助手", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
