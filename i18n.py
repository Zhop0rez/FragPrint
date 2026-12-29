from pathlib import Path
import json
from PySide6.QtCore import QLocale,QTranslator
BASE=Path(__file__).resolve().parent
LANGS=['auto','en','ru','uk']
def choose(pref,system):
 if pref in LANGS[1:]:return pref
 code=system.replace('_','-').split('-')[0].lower()
 return code if code in LANGS[1:] else 'en'
try:pref=json.loads((BASE/'locations.json').read_text(encoding='utf-8-sig')).get('language','auto')
except (OSError,ValueError):pref='auto'
if pref not in LANGS:pref='auto'
system=(QLocale.system().uiLanguages() or [QLocale.system().name()])[0]
language=choose(pref,system)
messages=json.loads((BASE/'translations.json').read_text(encoding='utf8'))
def trf(key):
 if language=='ru':return key
 return messages.get(key,{}).get(language,key)
def local(ru,en,uk):
 return {'ru':ru,'en':en,'uk':uk}[language]

