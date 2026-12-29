from pathlib import Path
import sys,os,traceback,ctypes
home=Path(__file__).resolve().parent
os.chdir(home)
(home/'temp').mkdir(exist_ok=True)
sys.dont_write_bytecode=True
os.environ.update(TEMP=str(home/'temp'),TMP=str(home/'temp'),TMPDIR=str(home/'temp'),PYTHONPYCACHEPREFIX=str(home/'temp/pycache'),XDG_CACHE_HOME=str(home/'cache'))
log=(home/'app.log').open('a',encoding='utf8')
sys.stdout=sys.stderr=log
try:
 from app import launch
 launch()
except Exception as error:
 traceback.print_exc(file=log);log.flush()
 ctypes.windll.user32.MessageBoxW(0,str(error),'FragPrint',16)
