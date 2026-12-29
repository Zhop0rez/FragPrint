using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Drawing;
using System.Diagnostics;
using System.Reflection;
using System.Threading.Tasks;
using System.Globalization;

class Setup : Form {
    readonly TextBox folder = new TextBox();
    readonly Button install = new Button();
    readonly Button browse = new Button();
    readonly Label state = new Label();
    readonly ProgressBar progress = new ProgressBar();
    readonly string lang = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
    string T(string ru,string en,string uk) {return lang=="ru" ? ru : lang=="uk" ? uk : en;}
    Setup() {
        Text="FragPrint Setup";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        ClientSize=new Size(540,250);
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;
        BackColor=Color.FromArgb(19,25,34);
        ForeColor=Color.White;
        Font=new Font("Segoe UI",10);
        var title=new Label {Text="FRAGPRINT",Font=new Font("Segoe UI",18,FontStyle.Bold),ForeColor=Color.Aquamarine};
        title.SetBounds(24,16,480,40);
        folder.Text=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"FragPrint");
        if(Directory.Exists(folder.Text)) folder.Text+="-Desktop";
        folder.SetBounds(24,70,440,30);
        browse.SetBounds(471,68,45,30);
        browse.Text="…";
        browse.Click+=delegate {
            using(var picker=new FolderBrowserDialog()){
                if(picker.ShowDialog()==DialogResult.OK) folder.Text=Path.Combine(picker.SelectedPath,"FragPrint");
            }
        };
        state.SetBounds(24,106,490,42);
        state.Text=T("Нужны интернет и 4 ГБ свободного места.","Internet access and 4 GB of free space required.","Потрібні інтернет і 4 ГБ вільного місця.");
        progress.SetBounds(24,152,492,6);
        install.SetBounds(316,183,200,42);
        install.Text=T("Установить","Install","Встановити");
        install.BackColor=Color.Aquamarine;
        install.ForeColor=BackColor;
        install.FlatStyle=FlatStyle.Flat;
        var shortcut=new CheckBox {Text=T("Ярлык на рабочем столе","Desktop shortcut","Ярлик на робочому столі"),Checked=true};
        shortcut.SetBounds(24,183,265,42);
        Controls.AddRange(new Control[]{title,folder,browse,state,progress,install,shortcut});
        install.Click+=async delegate {
            install.Enabled=browse.Enabled=folder.Enabled=false;
            progress.Value=0;
            state.Text=T("Загрузка компонентов…","Downloading components…","Завантаження компонентів…");
            try {
                string dest=Path.GetFullPath(folder.Text);
                await Task.Run(()=>Deploy(dest, name=>BeginInvoke(new Action(()=>{
                    progress.Value=Math.Min(99,progress.Value+3);
                    state.Text=name;
                }))));
                progress.Value=100;
                string program=Path.Combine(dest,"FragPrint.exe");
                if(shortcut.Checked) {
                    try {
                        string desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                        string path=Path.Combine(desktop,"FragPrint.lnk");
                        if(!File.Exists(path)) {
                            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                            dynamic link=shell.CreateShortcut(path);
                            link.TargetPath=program;
                            link.WorkingDirectory=dest;
                            link.Save();
                        }
                    } catch(Exception error) {MessageBox.Show(this,error.Message,Text);}
                }
                Process.Start(new ProcessStartInfo(program){WorkingDirectory=dest});
                install.Enabled=true;
                Close();
            } catch(Exception e) {
                state.Text=e.Message;
                MessageBox.Show(this,e.Message,Text);
                install.Enabled=browse.Enabled=folder.Enabled=true;
                progress.Style=ProgressBarStyle.Blocks;
            }
        };
        FormClosing+=(sender,e)=>{if(!install.Enabled)e.Cancel=true;};
    }

    static void Deploy(string dest, Action<string> status) {
        if(!Environment.Is64BitOperatingSystem) throw new Exception("Windows x64 required");
        if(Directory.Exists(dest) || File.Exists(dest)) throw new IOException("Choose a new folder / Выберите новую папку");
        if(new DriveInfo(Path.GetPathRoot(dest)).AvailableFreeSpace<4L*1024*1024*1024) throw new IOException("4 GB required");
        string stage=dest+".setup-"+Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(stage);
        try {
            using(var data=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
            using(var zip=new ZipArchive(data)) zip.ExtractToDirectory(stage);
            var info=new ProcessStartInfo(Path.Combine(stage,@"runtime\Scripts\python.exe"),"-B -X utf8 install.py");
            info.WorkingDirectory=stage;
            info.UseShellExecute=false;
            info.CreateNoWindow=true;
            info.RedirectStandardOutput=true;
            info.RedirectStandardError=true;
            info.StandardErrorEncoding=System.Text.Encoding.UTF8;
            info.EnvironmentVariables["TMP"]=info.EnvironmentVariables["TEMP"]=stage;
            using(var child=Process.Start(info)){
                var errors=child.StandardError.ReadToEndAsync();
                string line;
                while((line=child.StandardOutput.ReadLine())!=null) status(line);
                child.WaitForExit();
                if(child.ExitCode!=0) throw new Exception(errors.Result);
            }
            File.Delete(Path.Combine(stage,"install.py"));
            Directory.Move(stage,dest);
        } finally {
            if(Directory.Exists(stage)) Directory.Delete(stage,true);
        }
    }

    [STAThread] static int Main(string[] args) {
        if(args.Length==2 && args[0]=="--install-only") {
            try { Deploy(Path.GetFullPath(args[1]), Console.WriteLine); return 0; }
            catch(Exception e){Console.Error.WriteLine(e);return 1;}
        }
        Application.EnableVisualStyles();
        Application.Run(new Setup());
        return 0;
    }
}
