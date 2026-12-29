from i18n import trf,local
from capture import *
import functools,math
from demoparser2 import DemoParser
NODE=next((ROOT/"tools/node").glob("node-*-win-x64/node.exe"),None) or shutil.which("node")
@functools.lru_cache(maxsize=60)
def decode(code):
 if not re.fullmatch(r'(?:CSGO(?:-[A-Za-z0-9]{5}){5}|CS[A-Za-z0-9]{44})',code):raise ValueError(trf('Неверный код прицела: ')+code)
 if not NODE:raise RuntimeError(local('Установи Node.js для прицелов','Install Node.js for crosshairs','Встанови Node.js для прицілів'))
 module='./tools/cross/package/dist/index.js' if (ROOT/'tools/cross/package/dist/index.js').is_file() else 'csgo-sharecode'
 js="import('"+module+"').then(m=>console.log(m.crosshairToConVars(m.decodeCrosshairShareCode(process.argv[1]))))"
 proc=sp.run([NODE,'-e',js,code],cwd=ROOT,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,text=True)
 if proc.returncode:raise ValueError(trf('Прицел не распознан: ')+code)
 cmds=[l for l in proc.stdout.splitlines() if re.fullmatch(r'cl_(?:crosshair\w*|fixedcrosshairgap|ironsight_\w+) "[-.0-9]+"',l)]
 vals={k:float(v.strip('"')) for k,v in (l.split() for l in cmds)}
 if 'cl_crosshairsize' in vals:
  # Legacy crosshairs used units relative to 480p. New CS2 stores integer pixels.
  length=round(1.5*vals['cl_crosshairsize'])
  thick=max(1,round(1.5*vals['cl_crosshairthickness']))
  gap=round(1.5*(vals['cl_crosshairgap']+4))
  gap=max(-20,min(50,gap))
  cmds+=['cl_crosshair_screen_height 720',f'cl_crosshair_length {length}',f'cl_crosshair_thickness {thick}',f'cl_crosshair_gap {gap}',f"cl_crosshaircolor_a {int(vals['cl_crosshairalpha'])}"]
  color=int(vals['cl_crosshaircolor'])
  if 0<=color<5:
   cmds += [f'cl_crosshaircolor_{c} {v}' for c,v in zip('rgb',[(255,0,0),(0,255,0),(255,255,0),(0,0,255),(0,255,255)][color])]
 return cmds
def settings(spans,opts):
 output={}
 for path in dict.fromkeys(r['kills'][0]['path'] for r in spans):
  items=[r['kills'][0] for r in spans if r['kills'][0]['path']==path]
  names=['CCSPlayerController.m_szCrosshairCodes']+['CCSPlayerPawn.m_'+n for n in ['bLeftHanded','flViewmodelFOV','flViewmodelOffsetX','flViewmodelOffsetY','flViewmodelOffsetZ']]
  ticks=[k['t'] for k in items]
  p=DemoParser(str(checked(path)))
  data=p.parse_ticks(names,players=[int(items[0]['id'])],ticks=ticks)
  for row in data.to_dict('records'):
   code,left,fov,x,y,z=[row[n] for n in names]
   code=opts.get('cross') or code
   cmds=['cl_trueview_show_status 0','cl_show_observer_crosshair 0',*decode(code)] if isinstance(code,str) and code else ['cl_show_observer_crosshair 2']
   if opts.get('vm'):x,y,z,fov=opts['vm']
   hand=opts.get('hand',0)
   if hand:left=hand==2
   if all(isinstance(v,(int,float)) and math.isfinite(v) for v in [x,y,z,fov]) and 50<=fov<=80:
    cmds+=['mirv_viewmodel enabled 1',f'mirv_viewmodel set {x:g} {y:g} {z:g} {fov:g} {int(bool(left))}']
   else:cmds+=['mirv_viewmodel enabled 0']
   output[path,row['tick']]=cmds
 return output
