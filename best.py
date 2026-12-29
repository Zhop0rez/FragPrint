from i18n import trf,local
from collections import defaultdict
DEFAULT=dict(double=True,seconds=5.0,multi=True,minimum=3,clutch=True,versus=2,win=True,one=True,pause=.32,transfer=True,transfer_s=.65,head=False,normal=False,extra=['No scope','Wallbang','Smoke','Knife','HE','Fire','Zeus'])
def select(m,sid,rules):
 o={**DEFAULT,**rules}
 groups=defaultdict(list);found={}
 for k in m['frags']:
  if k['id']==sid:groups[k['r']].append(k)
 shots=m['shots'].get(sid,[])
 for ks in groups.values():
  for k in ks:
   t=k['t'];tags=set(k['tags']);tags.discard('One tap');tags.discard('Transfer')
   near=[j for j in ks if j is not k]
   reasons=[]
   if o['normal'] and 'HS' not in tags:reasons.append(trf('В тело'))
   if o['head'] and 'HS' in tags:reasons.append('HS')
   if o['multi'] and len(ks)>=o['minimum']:reasons.append(f"{len(ks)}{trf('K за раунд')}")
   if o['double'] and any(abs(j['t']-t)<=64*o['seconds'] for j in near):reasons.append(f"2K ≤ {o['seconds']:g}{trf(' с')}")
   if o['clutch'] and k.get('clutch',[0,0])[1]>=o['versus'] and (not o['win'] or k['won']):reasons.append('1v'+str(k['clutch'][1]))
   if 'HS' in tags and k['w'] not in ('mag7','nova','sawedoff','xm1014','awp','ssg08','g3sg1','scar20','taser') and not tags.intersection({'Knife','Fire','HE'}):
    nearby=[u for u,w in shots if w==k['w'] and abs(u-t)<=o['pause']*64]
    if len(nearby)==1 and abs(nearby[0]-t)<=2:
     tags.add('One tap')
     if o['one']:reasons.append('One tap')
   for j in near:
    if j['w']!=k['w'] or not 0<abs(j['t']-t)<=64*o['transfer_s']:continue
    a,b=sorted((t,j['t']))
    burst=[u for u,w in shots if w==k['w'] and a-12<=u<=b+1]
    if len(burst)>=4 and max(y-x for x,y in zip(burst,burst[1:]))<=13:
     tags.add('Transfer')
     if o['transfer']:reasons.append('Transfer')
     break
   reasons.extend(sorted(tags.intersection(o['extra'])))
   found[t,k['victim']]=(reasons,sorted(tags))
 return found
def annotate(m,sid,opts,rows):
 choices=select(m,sid,opts.get('rules') or {})
 out=[]
 for x in rows:
  reasons,tags=choices[x['t'],x['victim']]
  if opts.get('best') and not reasons:continue
  out.append(dict(x,tags=tags,why=reasons if opts.get('best') else []))
 return out
