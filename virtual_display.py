"""Temporary extended desktop via the optional nomi-san/parsec-vdd CLI."""
import ctypes as ct
from ctypes import wintypes as wt
import re,subprocess,time
from pathlib import Path
from i18n import local
import storage

class Monitor(ct.Structure):
 _fields_=[('size',wt.DWORD),('rect',wt.RECT),('work',wt.RECT),('flags',wt.DWORD),('device',wt.WCHAR*32)]

def monitors():
 user=ct.windll.user32
 callback=ct.WINFUNCTYPE(wt.BOOL,wt.HANDLE,wt.HDC,ct.POINTER(wt.RECT),wt.LPARAM)
 result={}
 @callback
 def add(handle,dc,rect,param):
  m=Monitor();m.size=ct.sizeof(m)
  if user.GetMonitorInfoW(wt.HANDLE(handle),ct.byref(m)):
   r=m.rect
   result[m.device.upper()]=(r.left,r.top,r.right-r.left,r.bottom-r.top,bool(m.flags&1))
  return True
 if not user.EnumDisplayMonitors(None,None,add,0) or not result:raise ct.WinError()
 return result

def listed(text):
 result={}
 for idx,body in re.findall(r'(?ims)^\s*Index:\s*(\d+)\s*\n(.*?)(?=^\s*Index:|\Z)',text):
  m=re.search(r'(?i)Device:\s*(\\\\\.\\DISPLAY\d+)\b',body)
  if not m:raise RuntimeError('VDD: invalid device name')
  result[int(idx)]=m[1].upper()
 return result

def cli(exe,*args):
 p=subprocess.run([str(exe),*map(str,args)],cwd=exe.parent,creationflags=subprocess.CREATE_NO_WINDOW,
                  capture_output=True,timeout=15,text=True,errors='replace')
 return p.returncode,p.stdout

class VirtualDisplay:
 def __init__(self,log,cancel):
  self.exe=Path(storage.preferences().get('vdd',''))
  self.log=log;self.cancel=cancel;self.idx=None;self.device=None
  self.native=None
 def listing(self):
  code,text=cli(self.exe,'list')
  devices=listed(text)
  if code!=len(devices) or (text.strip() and not devices and 'error' in text.lower()):
   raise RuntimeError(local('Не удалось получить список Parsec VDD','Cannot list Parsec VDD displays','Не вдалося отримати список Parsec VDD'))
  return devices
 def connect(self,w,h):
  if not self.exe.is_file():
   from native_display import NativeDisplay
   self.native=NativeDisplay(self.log,self.cancel)
   return self.native.connect(w,h)
  if self.exe.name.lower()!='vdd.exe' or not self.exe.is_absolute() or not self.exe.is_file():
   raise RuntimeError(local('Выбери vdd.exe во вкладке «Камера».','Select vdd.exe in Camera.','Вибери vdd.exe на вкладці «Камера».'))
  self.before=monitors();old=self.listing()
  if self.cancel():raise InterruptedError
  idx,text=cli(self.exe,'add')
  if not 0<=idx<=15 or idx in old or not re.search(rf'(?i)added a virtual display with index {idx}\b',text):
   raise RuntimeError(local('Не удалось создать виртуальный дисплей. Проверь Parsec VDD.','Could not create the virtual display. Check Parsec VDD.','Не вдалося створити віртуальний екран. Перевір Parsec VDD.'))
  self.idx=idx
  changed=False
  for i in range(40):
   if self.cancel():raise InterruptedError
   current=self.listing()
   name=current.get(idx)
   if name and name not in self.before:
    if self.device and self.device!=name:break
    self.device=name
    active=monitors()
    if name in active:
     x,y,width,height,primary=active[name]
     if primary or any(x<px+pw and x+w>px and y<py+ph and y+h>py for key,(px,py,pw,ph,_) in active.items() if key!=name):break
     if width>=w and height>=h:
      self.log(f'VDD {idx} {name} {width}x{height}')
      return [x,y]
     if not changed:
      changed=True
      size=next((v for v in [(1920,1080),(2560,1440),(3840,2160)] if v[0]>=w and v[1]>=h),(w,h))
      if cli(self.exe,'set',idx,'%dx%d'%size)[0]!=0:break
   time.sleep(.25)
  raise RuntimeError(local('Нужен отдельный расширенный дисплей подходящего размера.','An extended display of sufficient size is required.','Потрібен окремий розширений екран відповідного розміру.'))
 def close(self):
  if self.native is not None:
   self.native.close()
   return
  if self.idx is None:return
  current=self.listing()
  if self.idx not in current:return
  name=current[self.idx]
  if name in self.before or (self.device and name!=self.device) or monitors().get(name,(False,))[-1]:
   raise RuntimeError(local('Проверь дисплеи в Parsec VDD. Состав экранов изменился.','Check Parsec VDD. The display configuration changed.','Перевір Parsec VDD. Склад екранів змінився.'))
  if cli(self.exe,'remove',self.idx)[0]!=0:
   raise RuntimeError(local('Отключи виртуальный экран в Parsec VDD.','Disconnect the display in Parsec VDD.','Вимкни віртуальний екран у Parsec VDD.'))
  self.idx=None
