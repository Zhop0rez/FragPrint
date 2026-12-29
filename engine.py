from i18n import trf,local
from capture import ROOT,checked
from pathlib import Path
import bz2,gzip,zstandard,shutil,json,hashlib,struct,bisect,itertools
from collections import defaultdict, Counter
from demoparser2 import DemoParser
def dump(file,data):
 file=checked(file)
 tmp=file.with_suffix('.partial')
 tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 tmp.replace(file)
def read(file):return json.loads(checked(file).read_text(encoding='utf-8-sig'))
def stamp(t):
 ms=round(t*1000/64)
 return f'{ms//60000:02}:{ms//1000%60:02}.{ms%1000:03}'
def analyze(source):
 source=checked(source)
 key=hashlib.sha256((str(source)+str(source.stat().st_mtime_ns)+str(source.stat().st_size)+'v3').encode()).hexdigest()[:16]
 cache=ROOT/'cache'/(key+'.json')
 if cache.exists():return read(cache)
 path=source
 if source.suffix.lower()!='.dem':
  op={'.bz2':bz2.open,'.gz':gzip.open,'.zst':zstandard.open}[source.suffix.lower()]
  path=cache.with_suffix('.dem')
  with op(source,'rb') as r,path.open('wb') as w:
   while chunk:=r.read(1048576):
    if w.tell()>4*1024**3:raise ValueError(trf('Демка больше 4 ГБ'))
    w.write(chunk)
 with path.open('rb') as f:
  if f.read(8)!=b'PBDEMS2\0':raise ValueError(trf('Ожидается демка CS2'))
  off=int.from_bytes(f.read(4),'little')
  if off<=16 or off>=path.stat().st_size:raise ValueError(trf('Не найден конец демки'))
  f.seek(off);data=f.read(32)
  i=1;end=0
  while i<6:
   v=data[i];end|=(v&127)<<((i-1)*7);i+=1
   if v<128:break
 p=DemoParser(str(path));h=p.parse_header()
 def events(name,props=[],other=[]):
  d=p.parse_event(name,player=props,other=other)
  return d.astype(object).where(d.notna(),None).to_dict('records')
 rounds=events('round_start');starts=[r['tick'] for r in rounds]
 def rnd(t):return max(1,bisect.bisect_right(starts,t))
 wins={r['round']:r['winner'] for r in events('round_end')}
 live=defaultdict(dict);players={};frags=[];shots=defaultdict(list);hits=defaultdict(list);clutch={};flash=[]
 for r in events('player_spawn',['team_num']):
  if r.get('user_team_num') in [2,3]:live[rnd(r['tick'])][r['user_steamid']]=r['user_team_num']
 for r in events('weapon_fire'):
  shots[r['user_steamid']].append([r['tick'],r['weapon'].removeprefix('weapon_')])
 for r in events('player_hurt'):
  for role in ['user','attacker']:hits[r.get(role+'_steamid')].append(r['tick'])
 for r in events('player_death',['team_num','is_airborne'],['is_warmup_period']):
  if r.get('is_warmup_period'):continue
  t=r['tick'];rn=rnd(t);a=r['attacker_steamid'];v=r['user_steamid'];team=r['attacker_team_num'];side=r['user_team_num']
  alive=live[rn];alive.pop(v,None)
  for s in [2,3]:
   ids=[i for i in alive if alive[i]==s]
   if len(ids)==1 and len(alive)>1:clutch.setdefault((rn,ids[0]),(t,len(alive)-1))
  if not a or team not in [2,3] or side not in [2,3] or team==side or a==v:continue
  players[a]=r['attacker_name'];w=r['weapon'];tags=[]
  if r.get('assistedflash') and r.get('assister_steamid'):flash.append([r['assister_steamid'],t,rn])
  for k,label in zip('headshot noscope penetrated thrusmoke attackerblind attackerinair user_is_airborne'.split(),['HS','No scope','Wallbang','Smoke','Blind','Jump','Airshot']):
   if r.get(k):tags.append(label)
  if 'knife' in w or 'bayonet' in w:tags.append('Knife')
  if w=='hegrenade':tags.append('HE')
  if w in ['molotov','incgrenade','inferno']:tags.append('Fire')
  if w=='taser':tags.append('Zeus')
  gun=[i for i,j in shots[a] if t-32<=i<=t+1 and j==w]
  if len(gun)==1 and 'HS' in tags and not set(tags)&{'Knife','HE','Fire','Zeus'}:tags.append('One tap')
  if (rn,a) in clutch:tags.append('Clutch')
  throws=[i for i,j in shots[a] if t-800<=i<=t and (j==w or ('Fire' in tags and j in ['molotov','incgrenade']))]
  frags.append(dict(t=t,r=rn,id=a,victim=r['user_name'],w=w,tags=tags,dist=round(r.get('distance') or 0,1),side='CT' if team==3 else 'T',won=wins.get(rn)==('CT' if team==3 else 'T'),throw=throws[-1] if throws and set(tags)&{'HE','Fire'} else t))
 for k in frags:
  others=[j for j in frags if j is not k and j['id']==k['id'] and j['r']==k['r'] and j['w']==k['w']]
  if any(j['t']==k['t'] for j in others) and not set(k['tags'])&{'HE','Fire'}:k['tags'].append('Collateral')
  if any(0<abs(j['t']-k['t'])<=38 for j in others) and sum(1 for t,w in shots[k['id']] if abs(t-k['t'])<=38 and w==k['w'])>=4:k['tags'].append('Transfer')
  if 'Clutch' in k['tags']:k['clutch']=clutch[k['r'],k['id']]
 result=dict(key=key,path=str(path),source=str(source),map=h['map_name'],version=h['patch_version'],end=end,starts=starts,players=players,frags=frags,shots={a:b for a,b in shots.items() if a},hits={a:b for a,b in hits.items() if a},flash=flash)
 dump(cache,result);return result

def plan(m,sid,o):
 from best import annotate
 adjusted=annotate(m,sid,dict(o,best=False),[k for k in m['frags'] if k['id']==sid])
 groups=defaultdict(list)
 for k in adjusted:
  if k['id']==sid:groups[k['r']].append(k)
 rows=[];action=sorted(set(m['hits'].get(sid,[])+[t for t,w in m['shots'].get(sid,[]) if 'knife' not in w and w!='bayonet']))
 pre=round(64*o.get('pre',3));post=round(64*o.get('post',2))
 for rn,ks in groups.items():
  series=[]
  for k in ks:
   gap=o.get('gap',0)*64
   if not series or (gap and k['t']-series[-1][-1]['t']>gap):series.append([])
   series[-1].append(k)
  for group in series:
   n=len(group)
   if o.get('span',0) and group[-1]['t']-group[0]['t']>64*o['span']:continue
   if not o.get('min',1)<=n<=o.get('max',10) or sum('HS' in k['tags'] for k in group)*100/n<o.get('hs',0):continue
   sel=[]
   for k in group:
    if o.get('win') and not k['won'] or o.get('side') in ('T','CT') and o['side']!=k['side'] or k['dist']<o.get('distance',0):continue
    if o.get('pistol') and rn not in (1,13):continue
    tags=set(o.get('tags',[]));weapons=o.get('weapons',[])
    if weapons and k['w'] not in weapons:continue
    if tags and not (tags<=set(k['tags']) if o.get('all') else tags.intersection(k['tags'])):continue
    if o.get('clutch',0) and k.get('clutch',[0,0])[1]<o['clutch']:continue
    sel.append(k)
   for k in sel:
    t=k['t'];a=k['throw']-pre;b=t+post
    lo=m['starts'][rn-1] if rn<=len(m['starts']) else 1
    hi=m['starts'][rn]-1 if rn<len(m['starts']) else m['end']-1
    if o.get('smart',True):
     if 'Clutch' in o.get('tags',[]) and 'clutch' in k:a=min(a,k['clutch'][0]-pre)
     cursor=t
     for u in reversed(action[:bisect.bisect_left(action,t)]):
      if cursor-u>86 or t-u>512:break
      a=min(a,u-64);cursor=u
     cursor=t
     for u in action[bisect.bisect_right(action,t):]:
      if u-cursor>76 or u-t>256:break
      b=max(b,u+48);cursor=u
    rows.append(dict(**k,a=max(lo,a),b=min(hi,b),count=n,key=m['key'],map=m['map'],path=m['path'],player=m['players'][sid]))
 return annotate(m,sid,o,rows)
def ranges(rows,mode='smart'):
 out=[]
 order={v:i for i,v in enumerate(dict.fromkeys(k['key'] for k in rows))}
 for k in sorted(rows,key=lambda k:(order[k['key']],k['t'])):
  if out and mode!='kill' and (out[-1]['key'],out[-1]['r'])==(k['key'],k['r']) and (mode=='round' or k['a']<=out[-1]['b']):
   prev=out[-1];prev['a']=min(prev['a'],k['a']);prev['b']=max(prev['b'],k['b']);prev['kills'].append(k)
  else:out.append(dict(key=k['key'],r=k['r'],a=k['a'],b=k['b'],kills=[k]))
 return out
