from i18n import trf,local
from capture import *
import hashlib,json
DT=ROOT/'tools/DemoTools2'
HASH='c7b95adfade232f57e6b9f817a2711c791f965edf8a5c7131c05db90dca8919e'
def catalog():
 return json.loads((DT/'items.json').read_text(encoding='utf8'))
def build():
 raw=(ROOT/'temp/dt/catalog.gen.h').read_text(encoding='utf8')
 extras=(ROOT/'temp/dt/extras.gen.h').read_text(encoding='utf8')
 weapons={a:[b,int(c),[]] for a,b,c in re.findall(r'^\s*\{(\d+), "[^"]+", "(.+)", (\d)\},',raw,re.M)}
 for a,b,n,lo,hi in re.findall(r'^\s*\{(\d+), (\d+), "(.+)", \d+, ([\d.]+)f, ([\d.]+)f, \d+\},',raw,re.M):
  weapons[a][2].append([n,int(b),float(lo),float(hi)])
 st,ch=extras.split('inline constexpr CatCharm kCharms[]')
 def ids(s):return {a:b for a,b in re.findall(r'^\s*\{(\d+), "(.+)", \d+\},',s,re.M)}
 agents={a:[b,int(t)] for a,b,t in re.findall(r'^\s*\{"(agents/models/[^"]+)", "(.+)", (\d), \d\},',ch,re.M)}
 items=dict(weapons=weapons,stickers=ids(st),charms=ids(ch),agents=agents)
 print([len(x) for x in items.values()],sum(len(w[2]) for w in weapons.values()))
 (DT/'items.json').write_text(json.dumps(items,ensure_ascii=False),encoding='utf8')
def config(sid,items):
 if not re.fullmatch(r'7656\d{13}',sid):raise ValueError('SteamID64')
 cat=catalog();lines=['knife_models=1','gloves=1','agents=1',f'player {sid} FragPrint']
 for x in items:
  side={'T':'t.','CT':'ct.','*':''}[x['side']]
  if x.get('agent'):
   model=x['agent'];team=cat['agents'][model][1]
   lines.append(('t.' if team==2 else 'ct.')+'agent '+model);continue
  wid=str(int(x['id']));name,group,paints=cat['weapons'][wid];kind={5:'knife',6:'gloves'}.get(group,'gun')
  paint=int(x['paint']);match=next(p for p in paints if p[1]==paint)
  wear=max(match[2],min(match[3],float(x.get('wear',.07))))
  stickers=','.join(str(int(v)) for v in x.get('stickers',[0]*5)[:5])
  title=re.sub(r'[\r\n\x00]',' ',x.get('title',''))[:40]
  lines.append(f"{side}{kind} {wid} paint={paint} wear={wear:.6f} seed={int(x.get('seed',0))} stattrak={int(x.get('st',-1))} stickers={stickers} charm={int(x.get('charm',0))} name={title}")
 return '\n'.join(lines)+'\n'
def hlae_only(folder):
 # DemoTools2 2.3 reads this version-specific list once at startup.
 # Keep any other disabled components, including crash recovery entries.
 marker=folder/'DemoTools2-2.3-20261204.step'
 with marker.open('a+b') as f:
  f.seek(0);data=f.read()
  if b'capture-install' not in data.splitlines():
   if data and not data.endswith(b'\n'):f.write(b'\r\n')
   f.write(b'capture-install\r\n')
def activate(session,sid,items):
 dll=checked(DT/'DemoTools2.dll')
 if not getattr(session,'skin_session',False) or session.loaded is not None or '-insecure' not in session.proc.cmdline() or session.proc.exe().lower()!=str(session.exe).lower():raise RuntimeError(trf('Скины доступны только во время локального повтора -insecure'))
 if hashlib.sha256(dll.read_bytes()).hexdigest()!=HASH:raise ValueError(trf('Версия DemoTools2 не подтверждена'))
 cfg=DT/'DemoTools2.cfg'
 if cfg.exists():shutil.copyfile(cfg,ROOT/'temp'/('dt_'+uuid.uuid4().hex+'.cfg'))
 cfg.write_text(config(sid,items),encoding='utf8')
 report=DT/'DemoTools2.log'
 before=report.stat().st_mtime_ns if report.exists() else None
 hlae_only(DT)
 session.log('FragPrint: HLAE capture only, DTRecord disabled via session marker')
 session.send(f'mirv_loadlibrary "{dll.as_posix()}"')
 try:
  session.wait(r'LoadLibraryA OK',15);session.delay(3)
 except ConnectionResetError as exc:
  with contextlib.suppress(OSError):
   if report.stat().st_mtime_ns!=before and re.search(r'CRASH .*gameoverlayrenderer64[.]dll',report.read_text(encoding='utf8',errors='replace'),re.I):
    raise RuntimeError(trf('Сбой в gameoverlayrenderer64.dll при запуске скинов. Проверь tools/DemoTools2/DemoTools2.log.')) from exc
  raise RuntimeError(trf('CS2 потеряла связь при запуске DemoTools2. Проверь журнал скинов в tools/DemoTools2/DemoTools2.log.')) from exc
 session.log('DemoTools2 2.3 • '+sid)
if __name__=='__main__':build()
