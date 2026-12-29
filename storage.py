from i18n import trf,local
"""Portable preferences and conservative cleanup of FragPrint-generated files."""
from pathlib import Path
import json,os,re,time,uuid

ROOT=Path(__file__).resolve().parent
PREFS=ROOT/'locations.json'

def preferences():
 try:return json.loads(PREFS.read_text(encoding='utf-8-sig'))
 except (OSError,ValueError):return {}

def save(**changes):
 data=preferences();data.update(changes)
 tmp=PREFS.with_suffix('.'+uuid.uuid4().hex+'.tmp')
 tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 tmp.replace(PREFS)

def output():
 return Path(preferences().get('output') or ROOT/'output').resolve()

def select_output(path):
 path=Path(path).resolve()
 if any(path.is_relative_to((ROOT/d).resolve()) for d in ('cache','temp')):
  raise ValueError(trf('Выбери папку вне кэша и временных файлов FragPrint.'))
 path.mkdir(parents=True,exist_ok=True)
 probe=path/('.fragprint-'+uuid.uuid4().hex)
 with probe.open('xb'):pass
 probe.unlink()
 save(output=str(path))

def game():
 saved=preferences().get('game')
 if saved:return Path(saved)
 libraries=[Path(ROOT.anchor)/'Steam',Path(ROOT.anchor)/'SteamLibrary']
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
   steam=Path(winreg.QueryValueEx(key,'SteamPath')[0])
  libraries.append(steam)
  data=(steam/'steamapps/libraryfolders.vdf').read_text(encoding='utf-8-sig')
  libraries.extend(Path(x.replace('\\\\','\\')) for x in re.findall(r'"path"\s+"([^"]+)"',data))
 except (ImportError,OSError,UnicodeError):pass
 for lib in libraries:
  folder=lib/'steamapps/common/Counter-Strike Global Offensive/game'
  if (folder/'bin/win64/cs2.exe').is_file():return folder.resolve()
 return None

def demo_dir():
 saved=preferences().get('demos')
 if saved and Path(saved).is_dir():return Path(saved)
 folder=game()
 return folder/'csgo' if folder else ROOT

def candidates(base=ROOT):
 # Never traverse junctions, exports, user demos, arbitrary project files or installers.
 patterns={'cache':r'(?:POV_\d+x\d+_\d+_\d+_v\d+_[\da-f_]+/[\da-f]{16}/\d{17}/\d+_\d+(?:\.part)?\.mp4|blur_[\da-f]{20}\.mp4|temp_[\da-f]{8}\.mp4)',
 'temp':r'(?:ff[\da-f]{10}/(?:raw\.mp4|take\d+/(?:audio|movie)\.wav)|encoder_[\da-f]{32}\.(?:mp4|mov|mkv)|blur_[\da-f]{8}\.log)'}
 for sub,pattern in patterns.items():
  root=base/sub
  if root.resolve()!=root:continue
  for parent,dirs,names in os.walk(root):
   folder=Path(parent)
   dirs[:]=[d for d in dirs if (folder/d).resolve()==folder/d and
            (folder!=root or re.fullmatch(r'ff[\da-f]{10}|POV_[\w]+',d))]
   for name in names:
    p=folder/name
    if re.fullmatch(pattern,p.relative_to(root).as_posix()) and not p.is_symlink():
     try:yield p,p.stat()
     except OSError:pass

def purge(days,base=ROOT):
 cutoff=time.time()-days*86400
 freed=0
 for p,st in candidates(base):
  if st.st_mtime>=cutoff:continue
  try:
   if p.resolve()!=p or p.stat()!=st:continue
   p.unlink();freed+=st.st_size
   parent=p.parent
   while parent not in (base/'temp',base/'cache'):
    parent.rmdir();parent=parent.parent
  except OSError:pass
 return freed
