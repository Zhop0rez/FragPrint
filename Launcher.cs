using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
class FragPrint {
 [STAThread] static int Main(string[] args) {
  string dir=AppDomain.CurrentDomain.BaseDirectory;
  bool test=Array.IndexOf(args,"--test")>=0;
  try {
   Directory.CreateDirectory(Path.Combine(dir,"temp"));
   var info=new ProcessStartInfo(Path.Combine(dir,@"runtime\Scripts\pythonw.exe"),"-B -X utf8 start.pyw"+(test?" --test":""));
   info.UseShellExecute=false;
   info.WorkingDirectory=dir;
   info.CreateNoWindow=true;
   info.EnvironmentVariables["TEMP"]=info.EnvironmentVariables["TMP"]=Path.Combine(dir,"temp");
   using(var app=Process.Start(info)) {if(test){app.WaitForExit();return app.ExitCode;}}
   return 0;
  }catch(Exception e){MessageBox.Show(e.Message,"FragPrint");return 1;}
 }
}
