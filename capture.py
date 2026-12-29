from i18n import trf,local
from pathlib import Path
import os, time, subprocess as sp, socket, struct, re, ctypes, shutil, uuid, contextlib, threading
import psutil
ROOT=Path(__file__).resolve().parent
import storage,guard
HL=ROOT/'tools/hlae'
for d in ['temp','profile','profile/cfg','output','cache','plans']:
 (ROOT/d).mkdir(exist_ok=True,parents=True)
os.environ.update(TEMP=str(ROOT/'temp'),TMP=str(ROOT/'temp'),TMPDIR=str(ROOT/'temp'),USRLOCALCSGO=str(ROOT/'profile'))
import imageio_ffmpeg
FF=Path(imageio_ffmpeg.get_ffmpeg_exe())
_HW={}
def hw_ok():
 if 'nvenc' not in _HW:
  try:
   r=sp.run([str(FF),'-nostdin','-v','error','-f','lavfi','-i','color=black:size=256x144:rate=30','-frames:v','2','-c:v','h264_nvenc','-preset','p4','-f','null','-'],capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
   _HW['nvenc']=r.returncode==0
  except OSError:_HW['nvenc']=False
 return _HW['nvenc']
def h264_mode(hq=False,gpu=False):
 if gpu and hw_ok():return ['-c:v','h264_nvenc','-preset','p4','-rc','vbr','-cq',str(14 if hq else 17),'-b:v','0','-pix_fmt','yuv420p']
 return ['-c:v','libx264','-preset','veryfast','-crf',str(12 if hq else 15),'-pix_fmt','yuv420p']
def checked(p):
 p=Path(p).resolve()
 if not p.drive or p.drive.startswith(chr(92)):raise ValueError(trf('Неверный путь'))
 return p

def game_process():
 return [p for p in psutil.process_iter(['name']) if p.info['name'].lower()=='cs2.exe']
def background(pid,stop,x,y,log):
 u=ctypes.windll.user32
 callback=ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
 @callback
 def place(h,_):
  owner=ctypes.c_ulong()
  u.GetWindowThreadProcessId(ctypes.c_void_p(h),ctypes.byref(owner))
  if owner.value==pid and u.IsWindowVisible(ctypes.c_void_p(h)):
   u.SetWindowPos(ctypes.c_void_p(h),1,x,y,0,0,0x11)
  return True
 def position():
  while not stop.is_set():
   u.EnumWindows(place,0)
   stop.wait(.25)
 threading.Thread(target=position,daemon=True).start()
 muted=None
 initialized=False
 try:
  import comtypes
  comtypes.CoInitialize()
  initialized=True
  from pycaw.pycaw import AudioUtilities
  while not stop.is_set():
   try:
    for s in AudioUtilities.GetAllSessions():
     if s.ProcessId==pid:
      v=s.SimpleAudioVolume
      if not v.GetMute():v.SetMute(1,None);muted=v;log('CS2 muted '+str(pid))
   except Exception as error:log(str(error))
   stop.wait(.05)
 except Exception as e:log(str(e))
 finally:
  if muted is not None:
   with contextlib.suppress(Exception):
    if psutil.pid_exists(pid):
     psutil.Process(pid).wait(timeout=20)
    muted.SetMute(0,None)
  if initialized:comtypes.CoUninitialize()

def hud_cache_tag(mode):
 return '3_v6' if mode==3 else f'{mode}_v3'

def hud_commands(mode):
 visibility=-1 if mode==3 else 0
 return (f'cl_drawhud {int(mode!=2)}',f'cl_draw_only_deathnotices {int(mode==1)}',
         f'cl_drawhud_force_radar {visibility}',f'cl_drawhud_force_teamid_overhead {visibility}',
         f'hidehud {128 if mode==3 else 0}')

class Session:
 def __init__(self,log=print,cancel=lambda:False):
  self.job=None;self.journal=guard.Journal()
  self.log=log;self.cancel=cancel;self.sock=None;self.buf=b'';self.stop=threading.Event();self.files=[];self.loaded=None
 def send(self,*commands):
  for c in commands:
   self.log('> '+c)
   b=c.encode()+b'\0'
   self.sock.sendall(struct.pack('>4sIHH',b'CMND',0xd40000,len(b)+12,0)+b)
 def read(self):
  try:b=self.sock.recv(65536)
  except socket.timeout:return ''
  if not b:raise RuntimeError(trf('CS2 закрылась'))
  self.buf+=b
  lines=[]
  while True:
   j=self.buf.find(b'PRNT')
   if j<0:self.buf=self.buf[-3:];break
   self.buf=self.buf[j:]
   if len(self.buf)<12:break
   n=int.from_bytes(self.buf[8:10],'big')
   if n<12:self.buf=self.buf[4:];continue
   if len(self.buf)<n:break
   lines.append(self.buf[40:n].split(b'\0')[0].decode(errors='replace').strip())
   self.buf=self.buf[n:]
  for l in lines:
   if re.search('mirv|advancedfx|demofile|demo |insecure|playdemo|ffmpeg|fragprint',l,re.I):self.log(l[:360])
  return '\n'.join(lines)
 def wait(self,pattern,timeout=60):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   if self.cancel():raise InterruptedError(trf('Остановлено'))
   s=self.read()
   if re.search('unknown command .?mirv_|incompatible demo|demo file .*invalid|failed to read demo',s,re.I):raise RuntimeError(s[-400:])
   m=re.search(pattern,s,re.I)
   if m:return m
  raise TimeoutError(trf('Нет ответа CS2: ')+pattern)
 def delay(self,sec):
  until=time.monotonic()+sec
  while time.monotonic()<until:self.read()
 def start(self,w=1280,h=720,pos=(0,0)):
  if game_process():raise RuntimeError(trf('Закрой CS2 перед рендером. Текущая сессия не используется.'))
  if not any(p.info['name'].lower()=='steam.exe' for p in psutil.process_iter(['name'])):raise RuntimeError(trf('Запусти Steam'))
  self.game=storage.game()
  if not self.game or not (self.game/'bin/win64/cs2.exe').is_file():raise RuntimeError(trf('Укажи cs2.exe в разделе «Файлы».'))
  CS=self.exe=(self.game/'bin/win64/cs2.exe').resolve()
  if not (HL/'HLAE.exe').is_file() or not (HL/'x64/AfxHookSource2.dll').is_file():raise RuntimeError(trf('Установи HLAE в tools/hlae для записи.'))
  (HL/'ffmpeg').mkdir(exist_ok=True)
  (HL/'ffmpeg/ffmpeg.ini').write_text(f'[Ffmpeg]\nPath={FF}\n',encoding='utf-16')
  with socket.socket() as sock:
   for port in range(29000,29100):
    try:
     sock.bind(('127.0.0.1',port))
     break
    except OSError:
     if port==29099:raise
  x,y=map(int,pos)
  args=f'-insecure -steam -afxDisableSteamStorage -novid -sw -noborder -width {int(w)} -height {int(h)} -x {x} -y {y} -netconport {port} -console +sv_lan 1'
  self.log(args)
  launch=[str(HL/'HLAE.exe'),'-noGui','-noConfig','-autoStart','-afxDisableSteamStorage','-customLoader','-hookDllPath',str(HL/'x64/AfxHookSource2.dll'),'-programPath',str(CS),'-cmdLine',args]
  if '-insecure' not in args.split() or game_process():raise RuntimeError(trf('Защита запуска'))
  child_env=dict(os.environ,LOCALAPPDATA=str(ROOT),APPDATA=str(ROOT),USERPROFILE=str(ROOT),HOME=str(ROOT))
  if getattr(self,'skin_session',False):child_env.update(SteamNoOverlayUI='1',SteamNoOverlayUIDrawing='1')
  sp.Popen(launch,cwd=HL,creationflags=sp.CREATE_NO_WINDOW,env=child_env)
  end=time.monotonic()+90
  self.proc=None
  while time.monotonic()<end:
   time.sleep(.3)
   if self.proc is None:
    procs=game_process()
    if not procs:continue
    if len(procs)!=1:raise RuntimeError(trf('Несколько процессов CS2'))
    p=procs[0];cmd=p.cmdline()
    if p.exe().lower()!=str(CS).lower() or '-insecure' not in cmd or str(port) not in cmd or '-afxDisableSteamStorage' not in cmd:raise RuntimeError(trf('Не подтверждён запуск с -insecure'))
    self.proc=p;self.port=port
    self.job=guard.bind(p,CS,port)
    self.log(f"PID {p.pid}{trf(' • -insecure подтверждён')}")
    threading.Thread(target=background,args=(p.pid,self.stop,x,y,self.log),daemon=True).start()
   if not self.proc.is_running():raise RuntimeError(trf('CS2 завершилась при старте'))
   if not any(c.laddr.port==port and c.status=='LISTEN' for c in self.proc.net_connections(kind='tcp')):continue
   try:self.sock=socket.create_connection(('127.0.0.1',port),1)
   except OSError:continue
   self.sock.settimeout(.18)
   self.delay(12)
   for attempt in range(6):
    self.send('echo FRAGPRINT_READY')
    try:self.wait('FRAGPRINT_READY',7);break
    except TimeoutError:
     if attempt==5:raise
   if not any(Path(m.path)==HL/'x64/AfxHookSource2.dll' for m in p.memory_maps()):raise RuntimeError(trf('HLAE не подтверждён'))
   return
  raise TimeoutError(trf('Не удалось запустить HLAE'))
 def load(self,path,sid):
  path=checked(path)
  if self.loaded==(path,sid):return
  if not re.fullmatch(r'7656\d{13}',sid):raise ValueError('SteamID64')
  if self.loaded:self.send('disconnect');self.delay(2)
  dst=checked(self.game/'csgo/replays'/('ff_'+uuid.uuid4().hex+'.dem'))
  dst.parent.mkdir(exist_ok=True)
  self.journal.track(dst.name)
  try:os.link(path,dst)
  except OSError:shutil.copyfile(path,dst)
  self.files.append(dst)
  self.send('mirv_pov x'+sid,'cl_show_observer_crosshair 2','voice_modenable 1','playdemo replays/'+dst.stem)
  self.wait('received full update|Demo Skipping finished',100)
  self.delay(3)
  self.send('demoui','cl_trueview_show_status 0','sv_cheats 1','spec_show_xray 0','r_show_build_info 0','snd_mute_losefocus 0','snd_roundend_volume 0','snd_mvp_volume 0','snd_roundstart_volume 0','snd_tensecondwarning_volume 0','demo_pause')
  self.loaded=(path,sid)
 def take(self,a,b,fps=60,hud=0,commands=()):
  guard.verify(self.proc,self.exe,self.port)
  start=max(1,int(a)-64)
  for attempt in range(3):
   self.send('demo_resume');self.delay(.2);self.send('demo_pause');self.delay(.4)
   self.send(f'demo_gototick {start}')
   try:self.wait(fr'Demo Skipping finished at tick {start}\b',6);break
   except TimeoutError:
    if attempt==2:raise
  self.send(*commands,*hud_commands(hud))
  self.delay(.25)
  tag='ff'+uuid.uuid4().hex[:10];folder=ROOT/'temp'/tag;folder.mkdir()
  self.journal.track(tag)
  video=folder/'raw.mp4'
  enc=' '.join(h264_mode(getattr(self,'hq',False),getattr(self,'gpu',False)))
  self.send(f'host_framerate {int(fps)}',f'mirv_streams record name "{folder.as_posix()}"',f'mirv_streams settings add ffmpeg {tag} "{enc} {{QUOTE}}{video.as_posix()}{{QUOTE}}"','mirv_streams record screen enabled 1','mirv_streams record screen settings '+tag,'mirv_streams record startMovieWav 1','mirv_streams record start')
  try:
   self.send(f'demo_step_tick {int(b)-start}')
   m=self.wait(r'Demo paused at engine time [\d.]+, demo tick (\d+)',60+(b-start)/64*max(10,fps/8))
   if abs(int(m[1])-b)>6:raise RuntimeError(trf('Неверный конечный тик'))
  finally:self.send('mirv_streams record end','host_framerate 0')
  self.delay(.75)
  for _ in range(35):
   if video.exists() and video.stat().st_size>10000 and next(folder.rglob('*.wav'),None):
    try:
     with video.open('ab'):pass
     break
    except OSError:pass
   self.delay(.25)
  wav=next(folder.rglob('*.wav'),None)
  if not wav or not video.exists():raise RuntimeError(trf('Нет видео или WAV в ')+str(folder))
  import wave
  with wave.open(str(wav),'rb') as audio:duration=audio.getnframes()/audio.getframerate()
  # CS2 can encode a variable number of paused frames before demo_step_tick.
  tail=max(0,(int(m[1])-b)/64)+2/fps
  skip=max(0,duration-(b-a)/64-tail)
  self.log(f'lead={skip:.4f}s, duration={duration:.4f}s')
  return video,wav,skip
 def close(self):
  try:self.shutdown()
  finally:
   if self.job:
    guard.kernel.CloseHandle(self.job)
    self.job=None
   with contextlib.suppress(OSError):self.journal.close()
 def shutdown(self):
  self.stop.set()
  if self.sock:time.sleep(.4)
  if self.sock:
   with contextlib.suppress(Exception):self.send('disconnect','quit');self.delay(3)
  if getattr(self,'proc',None):
   with contextlib.suppress(psutil.NoSuchProcess):
    try:self.proc.wait(timeout=12)
    except psutil.TimeoutExpired:
     if self.proc.is_running() and '-insecure' in self.proc.cmdline():
      self.log(trf('Окно CS2 ещё открыто. Закрой тестовую игру перед обычным запуском.'))
      user=ctypes.windll.user32
      @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
      def request_close(handle,_):
       h=ctypes.c_void_p(handle);owner=ctypes.c_ulong()
       user.GetWindowThreadProcessId(h,ctypes.byref(owner))
       if owner.value==self.proc.pid and user.IsWindowVisible(h):
        title=ctypes.create_unicode_buffer(256);user.GetWindowTextW(h,title,256)
        if 'Counter-Strike 2' in title.value:user.PostMessageW(h,16,0,0)
       return True
      user.EnumWindows(request_close,0)
  self.stop.set()
  if self.sock:self.sock.close()
  for f in self.files:
   with contextlib.suppress(OSError):f.unlink()
