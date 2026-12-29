from i18n import trf,local
from render import *
def safe(s):return re.sub(r'[^\w-]','_',str(s))[:42]
AV1_CHOICES={'av1_nvenc':['av1_nvenc','-preset','p4','-rc','vbr','-cq','20','-b:v','0'],
 'libsvtav1':['libsvtav1','-preset','9','-crf','20'],
 'libaom-av1':['libaom-av1','-cpu-used','8','-row-mt','1','-crf','20','-b:v','0']}
def prepare_export(opt):
 codec=opt.get('codec','H.264')
 w,h=opt.get('size',[1920,1080])
 if opt.get('stretch') or opt.get('black'):w=int(h*16/9)//2*2
 fps=60 if opt.get('blur') else opt.get('fps',60)
 ext='mov' if codec=='DNxHR' else opt.get('format','mp4')
 probe=ROOT/'temp'/('encoder_'+uuid.uuid4().hex+'.'+ext)
 errors=[]
 choices=list(AV1_CHOICES) if codec=='AV1' else [None]
 if codec=='AV1' and opt.get('gpu') is False:choices.remove('av1_nvenc')
 for choice in choices:
  test=dict(opt,encoder=choice)
  try:
   ff('-f','lavfi','-i',f'color=black:size={w}x{h}:rate={fps}','-frames:v',2,*encode(test),probe)
   if not probe.is_file() or probe.stat().st_size==0:raise RuntimeError(trf('Пустой тестовый файл'))
   return test
  except RuntimeError as err:errors.append(str(err))
  finally:probe.unlink(missing_ok=True)
 raise RuntimeError(f"{trf('Нет рабочего кодировщика ')}{codec}{trf(' для ')}{w}×{h}{trf(' при ')}{fps}{trf(' FPS. Проверь настройки или выбери H.264. ')}"+errors[-1][:150])
def encode(opt):
 codec=opt.get('codec','H.264');hw=bool(opt.get('gpu')) and hw_ok()
 if codec=='AV1':quality=AV1_CHOICES[opt.get('encoder') or 'av1_nvenc']
 elif codec=='NVENC':quality=['h264_nvenc','-cq','16']
 elif codec=='DNxHR':quality=['dnxhd','-profile:v','dnxhr_hq','-pix_fmt','yuv422p']
 elif codec=='H.265':quality=['hevc_nvenc','-preset','p4','-rc','vbr','-cq','21','-b:v','0'] if hw else ['libx265','-preset','fast','-crf','18']
 else:quality=['h264_nvenc','-preset','p4','-rc','vbr','-cq','19','-b:v','0'] if hw else ['libx264','-preset','veryfast','-crf','16']
 enc=quality[0]
 if opt.get('mbps') and codec!='DNxHR':
  rate=str(int(opt['mbps']))+'M';buf=str(2*int(opt['mbps']))+'M'
  if enc=='libx264':quality=['libx264','-preset','veryfast','-b:v',rate,'-maxrate',rate,'-bufsize',buf,'-minrate',rate,'-x264-params','nal-hrd=cbr']
  elif enc in ('h264_nvenc','hevc_nvenc','av1_nvenc'):quality=[enc,'-preset','p4','-rc','cbr','-b:v',rate,'-maxrate',rate,'-bufsize',buf]
  elif enc=='libx265':quality=['libx265','-preset','fast','-b:v',rate,'-maxrate',rate,'-bufsize',buf]
  else:
   keep=[];i=1
   while i<len(quality):
    if quality[i] in ('-crf','-b:v'):i+=2;continue
    keep.append(quality[i]);i+=1
   quality=[enc,*keep,'-b:v',rate,'-maxrate',rate,'-bufsize',buf]
 return ['-c:v',*quality,'-c:a','pcm_s16le' if codec=='DNxHR' else 'aac',*([] if codec=='DNxHR' else ['-b:a','256k'])]
def frame_count(path):
 # Read the first (video) track's sample count in our FFmpeg MP4/MOV files.
 if path.suffix not in ('.mp4','.mov'):return None
 with path.open('rb') as f:
  while header:=f.read(8):
   if len(header)!=8:return None
   size,tag=struct.unpack('>I4s',header)
   if size<8:return None
   if tag==b'moov':
    data=f.read(size-8)
    i=data.find(b'stsz')
    if i>=0:return int.from_bytes(data[i+12:i+16],'big')
    return None
   f.seek(size-8,1)
 return None
def verify_final(file,frames,silent,cancel,gpu=False):
 args=[str(FF),'-nostdin','-v','error','-xerror','-progress','pipe:1',*(['-hwaccel','auto'] if gpu else []),'-i',str(file),'-map','0:v:0']
 if not silent:args+=['-map','0:a:0']
 with sp.Popen(args+['-f','null','-'],stdout=sp.PIPE,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW) as proc:
  while True:
   if cancel():
    proc.terminate();proc.communicate();raise InterruptedError(trf('Остановлено'))
   try:
    info,err=proc.communicate(timeout=.4);break
   except sp.TimeoutExpired:pass
 actual=re.findall(rb'(?m)^frame=\s*(\d+)',info)
 if proc.returncode or not actual or abs(int(actual[-1])-frames)>2:
  raise RuntimeError(trf('Проверка ролика не пройдена. Кэш сохранён. ')+err.decode(errors='replace')[-160:])

def remove_new_cache(created):
 for path,identity in created.items():
  try:
   if not path.resolve().is_relative_to(ROOT/'cache') or path.is_symlink() or path.suffix!='.mp4':continue
   st=path.stat()
   if (st.st_ino,st.st_size,st.st_mtime_ns)==identity:path.unlink()
  except FileNotFoundError:pass
  except OSError as exc:raise RuntimeError(trf('Ролик сохранён, но файл кэша занят: ')+str(path)) from exc

def publish(spans,opt,root=None,notify=print,cancel=lambda:False,*,created=None):
 if 'encoder' not in opt:opt=prepare_export(opt)
 root=checked(root or storage.output()/(time.strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:4]))
 root.mkdir(parents=True,exist_ok=True)
 final=opt.get('mode')=='final'
 if not spans:raise ValueError(trf('Нет клипов для экспорта'))
 if not final:dump(root/'project.json',dict(options=opt,spans=spans))
 if opt.get('blur'):
  from motion import blend
  processed=[]
  for n,s in enumerate(spans,1):
   if cancel():raise InterruptedError(trf('Остановлено'))
   source=checked(s['file'])
   rate=max(opt.get('interpolation',240),opt.get('fps',60))
   key=hashlib.sha256(str(("adaptive-v1",source,source.stat().st_mtime_ns,opt.get('amount'),opt.get('protect'),rate,opt.get('mbps'))).encode()).hexdigest()[:20]
   dst=ROOT/'cache'/('blur_'+key+'.mp4')
   notify(f'f0e/blur   {n}/{len(spans)}')
   if not dst.exists():
    blend(source,dst,opt.get('amount',.65),opt.get('protect',True),rate,max(50,opt.get('mbps') or 0),cancel,gpu=bool(opt.get('gpu')))
    track_cache(created,dst)
   processed.append(dict(s,file=str(dst)))
  spans=processed;opt=dict(opt,fps=60)
 fps=opt.get('fps',60);kind=opt.get('mode','all')
 ext='mov' if opt.get('codec')=='DNxHR' else opt.get('format','mp4')
 groups=defaultdict(list)
 for i,r in enumerate(spans,1):
  k=r['kills'][0];match=safe(k['player'])+'_'+safe(k['map'])+'_'+k['key'][:5]
  name=f"R{r['r']:02}";title=f"{i:03}_{name}_{len(r['kills'])}K_{safe(k['w'])}"
  if kind in ('all','clip'):groups[f'{match}/Clips/{title}'].append(r)
  if kind in ('all','round'):groups[f'{match}/Rounds/{name}'].append(r)
  if kind in ('all','match'):groups[f'{match}/Highlights'].append(r)
  if final:groups['Highlights'].append(r)
  if kind=='total' or kind=='all' and len(set(z['key'] for z in spans))>1:groups['All_matches'].append(r)
  if kind in ('all','kill'):
   for j,x in enumerate(r['kills'],1):
    groups[f"{match}/Kills/{i:03}_{j:02}_{name}_{x['t']}_{safe(x['w'])}"].append(dict(r,a=x['a'],b=x['b'],offset=x['a']-r['a'],kills=[x]))
 for idx,(title,group) in enumerate(groups.items(),1):
  if cancel():raise InterruptedError(trf('Экспорт остановлен'))
  notify(f"{trf('Экспорт ')}{idx}/{len(groups)} • {title}")
  dest=root/(title+'.'+ext);dest.parent.mkdir(exist_ok=True,parents=True)
  frames=0;marks=[];chapters=[];fflist=[];files=[]
  for seg in group:
   file=checked(seg['file']);files.append(file)
   ticks=seg['b']-seg['a'];length=round(ticks*fps/64)
   chapters.append(dict(start=frames,frames=length,round=seg['r'],demo=seg['key'],tick=seg['a']))
   for x in seg['kills']:
    marks.append(dict(frame=frames+round((x['t']-seg['a'])*fps/64),tick=x['t'],round=x['r'],weapon=x['w'],victim=x['victim'],tags=', '.join(x['tags'])))
   frames+=length
   fflist.extend([f"file '{file.as_posix().replace(chr(39),chr(39)+chr(92)+chr(39)*2)}'",f'duration {length/fps:.9f}'])
  filters=[f'fps={fps}:start_time=0,tpad=stop_mode=clone:stop_duration=0.1']
  if opt.get('stretch'):filters+=['scale=trunc(ih*16/9/2)*2:ih','setsar=1']
  if opt.get('black'):filters+=['pad=trunc(ih*16/9/2)*2:ih:(ow-iw)/2:0:black','setsar=1']
  direct=not opt.get('mbps') and opt.get('codec','H.264')=='H.264' and len(filters)==1 and ext=='mp4' and not opt.get('silent')
  key=(str(files[0]),group[0].get('offset',0),frames)
  tmp=dest.with_suffix('.tmp.'+ext)
  if len(group)==1 and direct and 'offset' not in group[0]:shutil.copyfile(files[0],tmp)
  else:
   hw=['-hwaccel','auto'] if opt.get('gpu') else []
   if len(group)==1:inputs=['-ss',group[0].get('offset',0)/64,*hw,'-i',files[0]]
   else:
    txt=root/'join.txt';txt.write_text('\n'.join(fflist),encoding='utf8')
    inputs=['-f','concat','-safe','0',*hw,'-i',txt]
   audio=['-an'] if opt.get('silent') else ['-af','aresample=async=1:first_pts=0,apad']
   ff(*inputs,'-t',frames/fps,'-vf',','.join(filters),*audio,*encode(opt),tmp)
  if final or created is not None:
   notify(trf('Проверяю итоговый ролик…'))
   verify_final(tmp,frames,opt.get('silent'),cancel,gpu=bool(opt.get('gpu')))
   if cancel():raise InterruptedError(trf('Остановлено'))
   tmp.replace(dest)
   if final:continue
  else:tmp.replace(dest)
  actual=frame_count(dest)
  if actual and abs(actual-frames)<=2:chapters[-1]['frames']+=actual-frames
  dump(dest.with_suffix('.json'),dict(video=dest.name,fps=fps,chapters=chapters,markers=marks))
  with dest.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=marks[0].keys());writer.writeheader()
   for mark in marks:
    if str(mark['victim']).startswith(('=','+','-','@')):mark=dict(mark,victim="'"+mark['victim'])
    writer.writerow(mark)
 (root/'join.txt').unlink(missing_ok=True)
 if created and opt.get('cleanup') and not cancel():remove_new_cache(created)
 return root

def split(meta,notify=print,cancel=lambda:False,gpu=False):
 meta=checked(meta);d=read(meta);src=checked(meta.parent/d['video'])
 out=meta.parent/('Split_'+uuid.uuid4().hex[:6]);out.mkdir()
 for i,c in enumerate(d['chapters'],1):
  if cancel():raise InterruptedError(trf('Остановлено'))
  notify(f"{trf('Разделение ')}{i}/{len(d['chapters'])}")
  ff(*(['-hwaccel','auto'] if gpu else []),'-ss',int(c['start'])/int(d['fps']),'-i',src,'-t',int(c['frames'])/int(d['fps']),*encode(dict(gpu=gpu)),out/f"{i:03}_R{int(c['round']):02}.mp4")
 return out
