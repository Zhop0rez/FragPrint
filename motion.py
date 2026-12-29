from i18n import trf,local
from capture import *
import json
LIB=ROOT/'tools/blur/app/lib'
def blend(src,dest,amount=.65,hud=True,rate=240,mbps=45,cancel=lambda:False,progress=print,gpu=False):
 src=checked(src);dest=checked(dest)
 if src==dest or dest.exists():raise ValueError(trf('Выбери новое имя для экспорта'))
 cfg=dict(rate=int(rate),amount=float(amount),protect=bool(hud),gpu=bool(gpu))
 token=uuid.uuid4().hex[:8]
 log=ROOT/'temp'/('blur_'+token+'.log')
 env=dict(os.environ,APPDATA=str(ROOT),LOCALAPPDATA=str(ROOT),USERPROFILE=str(ROOT),HOME=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
 args=[str(LIB/'vapoursynth/VSPipe.exe'),'-r','4','-c','y4m','-a','video_path='+str(src),'-a','settings='+json.dumps(cfg,separators=(',',':')),str(LIB/'fragprint.vpy'),'-']
 temp=dest.with_name('temp_'+token+'.mp4')
 cmd=[str(FF),'-nostdin','-v','error','-f','yuv4mpegpipe','-i','pipe:0','-i',str(src),'-map','0:v']
 if gpu and hw_ok():
  cmd+=['-map','1:a?','-c:v','h264_nvenc','-preset','p4','-rc','vbr','-b:v',f'{mbps}M','-maxrate',f'{mbps}M','-bufsize',f'{int(mbps)*2}M','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k',str(temp)]
 else:
  cmd+=['-map','1:a?','-c:v','libx264','-preset','veryfast','-b:v',f'{mbps}M','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k',str(temp)]
 with log.open('wb') as err:
  with sp.Popen(args,cwd=LIB/'vapoursynth',env=env,stdout=sp.PIPE,stderr=err,creationflags=sp.CREATE_NO_WINDOW) as a:
   with sp.Popen(cmd,stdin=a.stdout,stderr=err,creationflags=sp.CREATE_NO_WINDOW) as b:
    a.stdout.close()
    while b.poll() is None:
     if cancel():
      b.terminate();a.terminate();raise InterruptedError(trf('Остановлено'))
     time.sleep(.2)
    if b.returncode and a.poll() is None:a.terminate()
 if a.returncode or b.returncode or not temp.exists() or temp.stat().st_size<1000:raise RuntimeError(str(log)+' '+log.read_text(errors='replace')[-900:])
 temp.replace(dest);return dest

