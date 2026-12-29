from i18n import trf,local
from capture import *
from engine import *
import pov
import csv,math
def ff(*args):
 r=sp.run([str(FF),'-nostdin','-v','error','-y',*map(str,args)],capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
 if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace')[-600:])
def cachebase(opts):
 w,h=opts.get('size',[1920,1080]);fps=opts.get('fps',60);hud=opts.get('hud',0)
 style=hashlib.sha256(str((opts.get('cross',''),opts.get('vm'),opts.get('hand',0))).encode()).hexdigest()[:10]
 if opts.get('skins') or opts.get('mbps'):
  style+='_'+hashlib.sha256(json.dumps([opts.get('skins'),opts.get('mbps')],sort_keys=True).encode()).hexdigest()[:10]
 return ROOT/'cache'/f'POV_{w}x{h}_{fps}_{hud_cache_tag(hud)}_{style}'

def track_cache(created,file):
 if created is not None:
  st=file.stat()
  created[file]=(st.st_ino,st.st_size,st.st_mtime_ns)

def record(rows,opts,notify=print,cancel=lambda:False,*,created=None):
 s=Session(notify,cancel);active=False;display=None
 fps=opts.get('fps',60);w,h=opts.get('size',[1920,1080]);hud=opts.get('hud',0)
 base=cachebase(opts)
 spans=ranges(rows);result=[];commands=None;dt_sid=None;s.skin_session=bool(opts.get('skins'));s.hq=bool(opts.get('mbps'));s.gpu=bool(opts.get('gpu'))
 try:
  for i,r in enumerate(spans,1):
   if cancel():raise InterruptedError(trf('Остановлено'))
   k=r['kills'][0];a,b=r['a'],r['b']
   folder=base/k['key']/k['id'];folder.mkdir(exist_ok=True,parents=True)
   file=folder/f'{a}_{b}.mp4'
   notify(f'{i}/{len(spans)} • R{r["r"]:02} • {stamp(a)}')
   if not file.exists():
    # A previous export may already contain the whole requested interval.
    for source in folder.glob('*.mp4'):
     if not re.fullmatch(r'\d+_\d+',source.stem):continue
     first,last=map(int,source.stem.split('_'))
     if first<=a and b<=last and source.stat().st_size:
      tmp=file.with_suffix('.part.mp4')
      ff('-ss',(a-first)/64,'-i',source,'-t',(b-a)/64,*h264_mode(s.hq,opts.get('gpu')),'-c:a','aac','-b:a','256k',tmp)
      tmp.replace(file);track_cache(created,file);break
   if not file.exists():
    if commands is None:commands=pov.settings(spans,opts)
    if not active:
     pos=opts.get('pos',[0,0])
     if opts.get('virtual'):
      from virtual_display import VirtualDisplay
      if game_process():raise RuntimeError(trf('Закрой CS2 перед рендером. Текущая сессия не используется.'))
      display=VirtualDisplay(notify,cancel);pos=display.connect(w,h)
     if cancel():raise InterruptedError
     s.start(w,h,pos);active=True
    if opts.get('skins') and dt_sid is None:
     import skins
     skins.activate(s,k['id'],opts['skins']);dt_sid=k['id']
    if dt_sid and dt_sid!=k['id']:raise ValueError(trf('Одна очередь скинов — один POV'))
    s.load(k['path'],k['id'])
    video,wav,skip=s.take(a,b,fps,hud,commands[k['path'],k['t']])
    duration=(b-a)/64
    tmp=file.with_suffix('.part.mp4')
    ff('-ss',skip,'-i',video,'-ss',skip,'-i',wav,'-t',duration,'-vf',f'fps={fps}:start_time=0,tpad=stop_mode=clone:stop_duration=0.1','-af','aresample=48000,apad',*h264_mode(s.hq,opts.get('gpu')),'-c:a','aac','-b:a','256k',tmp)
    tmp.replace(file);track_cache(created,file)
    video.unlink();wav.unlink()
    with contextlib.suppress(OSError):
     if wav.parent!=video.parent:wav.parent.rmdir()
     video.parent.rmdir()
   result.append(dict(r,file=str(file)))
 finally:
  try:s.close()
  finally:
   if display is not None:display.close()
 return result
