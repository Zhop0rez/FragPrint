from i18n import trf,local
from exporter import *
import dialogs,best,motion,storage
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
import traceback,sys
settings=ROOT/'settings.json'
class Worker(QThread):
 msg=Signal(str)
 result=Signal(object)
 def __init__(self,fn):
  super().__init__();self.fn=fn
 def run(self):
  try:self.result.emit(self.fn(self.msg.emit,self.isInterruptionRequested))
  except InterruptedError:self.msg.emit(trf('Остановлено. Готовые клипы остались в кэше.'))
  except BaseException as e:
   with (ROOT/'app.log').open('a',encoding='utf8') as f:traceback.print_exc(file=f)
   self.msg.emit(trf('Ошибка • ')+str(e)[:250])
from studio import Studio,style
class Window(Studio,QMainWindow):
 def __init__(self):
  super().__init__();self.setWindowTitle('FragPrint   /   CS2 POV');self.resize(1390,840);self.setAcceptDrops(True)
  self.worker=None;self.matches=[];self.rows=[];self.opts={};self.presets=read(settings) if settings.exists() else {}
  self.build()
 def options(self):
  data={k:(c.isChecked() if isinstance(c,QCheckBox) else c.currentIndex() if isinstance(c,QComboBox) else c.value()) for k,c in self.opts.items()}
  data.update(best=self.isbest,rules=self.rules,tags=[k for k,c in self.tags.items() if c.isChecked()],weapons=self.weapons.text().lower().replace(',',' ').split(),side=['all','CT','T'][self.opts['side'].currentIndex()])
  return data
 def applypreset(self,i):
  self.refreshing=True
  o={**self.defaults,**([dict(best=True),dict(best=False),dict(tags=['HS']),{'min':2},{'min':5},dict(tags=['Knife','HE','Fire']),dict(tags=['Clutch'])][i] if i<7 else self.presets[self.preset.currentText()])}
  self.isbest=(i==0 or (i>=7 and bool(o.get('best'))))
  self.rules=(o.get('rules') or best.DEFAULT.copy()) if i>=7 else (read(self.rulefile) if self.rulefile.exists() else best.DEFAULT.copy())
  for k,c in self.opts.items():
   if k=='side':c.setCurrentIndex({'CT':1,'T':2}.get(o[k],0))
   elif isinstance(c,QComboBox):c.setCurrentIndex(o[k])
   elif isinstance(c,QCheckBox):c.setChecked(o[k])
   else:c.setValue(o[k])
  for k,c in self.tags.items():c.setChecked(k in o['tags'])
  self.weapons.setText(', '.join(o['weapons']));self.refreshing=False;self.refresh()
  if 'profile' in o:self.setprofile(o['profile'])
 def profile(self):
  return dict(virtual=self.virtual.isChecked(),display=self.screen.currentData(),cleanup_all=True,previous_fps=self.previous_fps,previous_interp=self.previous_interp,cleanup=self.cleanup.isChecked(),rate=self.rate.value(),blur=self.blur.isChecked(),protect=self.protect.isChecked(),amount=self.amount.value(),interp=self.interp.currentIndex(),cross=self.cross.text().strip(),hand=self.hand.currentIndex(),custom=self.custom.isChecked(),coords=[n.value() for n in self.vm],export=[c.currentIndex() for c in [self.mode,self.size,self.fps,self.hud,self.codec,self.ext,self.screen]],silent=self.silent.isChecked(),gpu=self.gpu.isChecked())
 def setprofile(self,saved):
  self.gpu.setChecked(saved.get('gpu',True))
  self.cleanup.setChecked(saved.get('cleanup',False) and (saved.get('export',[6])[0]==6 or saved.get('cleanup_all',False)))
  self.rate.setValue(saved.get('rate',0));self.blur.setChecked(saved.get('blur',False));self.amount.setValue(saved.get('amount',.65));self.protect.setChecked(saved.get('protect',True));self.interp.setCurrentIndex(saved.get('interp',0))
  self.cross.setText(saved['cross']);self.hand.setCurrentIndex(saved['hand']);self.custom.setChecked(saved['custom'])
  for n,x in zip(self.vm,saved['coords']):n.setValue(x)
  for c,i in zip([self.mode,self.size,self.fps,self.hud,self.codec,self.ext,self.screen],saved['export']):
   if 0<=i<c.count():c.setCurrentIndex(i)
  self.previous_fps=saved.get('previous_fps',0);self.previous_interp=saved.get('previous_interp',0)
  self.virtual.setChecked(saved.get('virtual',False))
  if saved.get('display'):self.screen.setCurrentIndex(self.screen.findData(saved['display']))
  self.silent.setChecked(saved['silent']);self.sync()
 def savepreset(self):
  name,ok=QInputDialog.getText(self,trf('Пресет'),trf('Название'))
  if ok and name.strip() and self.preset.findText(name)<0:
   self.presets[name]=dict(self.options(),profile=self.profile());dump(settings,self.presets);self.preset.addItem(name);self.preset.setCurrentText(name)
 def work(self,fn,done):
  if self.worker and self.worker.isRunning():return
  self.activity(True);self.worker=Worker(fn);self.go.setEnabled(False);self.abort.setEnabled(True);self.status.setText(trf('Обработка…'))
  self.worker.msg.connect(self.message);self.worker.result.connect(done);self.worker.finished.connect(self.finished);self.worker.start()
 def finished(self):self.activity(False)
 def stop(self):
  if self.worker:
   self.abort.setEnabled(False);self.worker.requestInterruption();self.status.setText(trf('Останавливаю запись и завершаю текущую операцию…'))
 def closeEvent(self,e):
  if '--test' in sys.argv:return
  if self.worker and self.worker.isRunning():self.stop();e.ignore();return
  dump(ROOT/'session.json',dict(profile=self.profile(),player=self.player.currentData(),files=[m['source'] for m in self.matches]))
 def dragEnterEvent(self,e):
  if e.mimeData().hasUrls():e.acceptProposedAction()
 def dropEvent(self,e):self.add([Path(u.toLocalFile()) for u in e.mimeData().urls()])
 def pick(self):
  dialog=QFileDialog(self,trf('Выбрать демки'),str(storage.demo_dir()),trf('Демки (*.dem *.zst *.gz *.bz2)'))
  dialog.setOption(QFileDialog.DontUseNativeDialog);dialog.setFileMode(QFileDialog.ExistingFiles)
  if dialog.exec() and dialog.selectedFiles():
   storage.save(demos=str(Path(dialog.selectedFiles()[0]).parent));self.add(dialog.selectedFiles())
 def clear(self):
  if self.worker and self.worker.isRunning():return
  self.manual.clear();self.omitted.clear();self.matches=[];self.player.clear();self.refresh();self.status.setText('')
 def add(self,files):
  def task(msg,cancel):
   out=[]
   for file in files:
    if cancel():break
    path=checked(file)
    for p in (path.glob('*.dem*') if path.is_dir() else [path]):
     if p.suffix.lower() not in ['.dem','.bz2','.zst','.gz']:continue
     msg(trf('Читаю ')+p.name);out.append(analyze(p))
   return out
  self.work(task,self.loaded)
 def loaded(self,data):
  sid=self.player.currentData() or self.remember
  self.matches=list({m['key']:m for m in self.matches+data}.values())
  self.player.blockSignals(True);self.player.clear();names={};scores=Counter()
  for m in self.matches:names.update(m['players']);scores.update(x['id'] for x in m['frags'])
  for a,n in scores.most_common():self.player.addItem(f'{names[a]}    ·    {n} K',a)
  self.player.setCurrentIndex(max(0,self.player.findData(sid)));self.player.blockSignals(False);self.skinstate();self.refresh()
  self.status.setText(local('Двойной клик · просмотр','Double-click to preview','Подвійний клік · перегляд') if self.rows else '')
 def key(self,k):return k['key'],k['id'],k['t'],k['victim']
 def refresh(self,*_):
  if self.refreshing:return
  old=self.table.currentRow()
  previous=self.key(self.rows[old]) if 0<=old<len(self.rows) else None
  sid=self.player.currentData();opt=self.options()
  self.rows=[k for m in self.matches for k in plan(m,sid,opt)] if sid else []
  self.title.setText(self.matches[0]['map'].removeprefix('de_').title() if len(self.matches)==1 else trf('Моменты'))
  self.details.setText('   ·   '.join(Path(m['source']).name for m in self.matches))
  self.stats.setText(f"{len(self.rows)}{trf(' фрагов    ·    ')}{sum(('HS' in k['tags'] for k in self.rows))} HS" if self.matches else '')
  t=self.table;t.blockSignals(True);t.setUpdatesEnabled(False);t.setRowCount(len(self.rows));index=0
  for i,k in enumerate(self.rows):
   key=self.key(k)
   if key in self.manual:k['a'],k['b']=self.manual[key]
   if key==previous:index=i
   why=' · '.join(k.get('why') or k['tags']) or '—'
   for j,val in enumerate(['',f"{k['r']:02}",stamp(k['t']),k['t'],k['w'].upper(),k['victim'],str(k['count'])+'K',why,stamp(k['a'])+' – '+stamp(k['b'])]):
    item=QTableWidgetItem(str(val));item.setToolTip(f"{Path(k['path']).name}   ·   {k['victim']}{trf('   ·   тик ')}{k['t']}\n{why}   ·   {', '.join(k['tags'])}")
    if j==0:item.setCheckState(Qt.Unchecked if key in self.omitted else Qt.Checked)
    if j in [1,3,6]:item.setForeground(QColor('#a1b1c6'))
    if j==4:item.setForeground(QColor('#8be1c4'))
    if j==7:item.setForeground(QColor('#ebc48e' if val!='—' else '#627084'))
    t.setItem(i,j,item)
  if self.rows:t.setCurrentCell(index,1)
  t.blockSignals(False);t.setUpdatesEnabled(True)
  self.empty.setText(trf('Нет совпадений. Смени пресет или сбрось фильтры.') if self.matches else trf('Перетащи сюда демо или нажми «Добавить демо»'))
  self.content.setCurrentIndex(0 if self.matches else 1);self.library.setVisible(bool(self.matches));self.addbtn.setVisible(bool(self.matches))
  self.empty.setVisible(not self.rows);self.centerempty();self.count();self.sync();self.focusrow()
 def selected(self):return [k for i,k in enumerate(self.rows) if self.table.item(i,0).checkState()==Qt.Checked]
 def mark(self,b):
  if self.busy:return
  self.table.blockSignals(True)
  for i in range(len(self.rows)):self.table.item(i,0).setCheckState(Qt.Checked if b else Qt.Unchecked)
  self.table.blockSignals(False);self.count()
 def count(self,*_):
  rows=self.selected();sp=ranges(rows);seconds=sum(x['b']-x['a'] for x in sp)/64
  for i,k in enumerate(self.rows):
   (self.omitted.discard if self.table.item(i,0).checkState()==Qt.Checked else self.omitted.add)(self.key(k))
  full=bool(rows) and len(rows)==len(self.rows)
  self.selectall.setChecked(full);self.selectall.setText(trf('Снять все') if full else trf('Выбрать все'))
  self.selectall.setEnabled(bool(self.rows));self.go.setEnabled(bool(rows) and not self.busy)
  self.counter.setText(f"{trf('Выбрано ')}{len(rows)}{trf(' из ')}{len(self.rows)}{trf('    ·    Клипов ')}{len(sp)}    ·    {int(seconds) // 60:02}:{seconds % 60:04.1f}")
 def editrow(self,i,j):
  if not 0<=i<len(self.rows):return
  if j!=8:return self.preview()
  x=self.rows[i];limit=next(m['end'] for m in self.matches if m['key']==x['key'])
  d=QDialog(self);d.setWindowTitle(trf('Границы фрага'));l=QFormLayout(d)
  l.addRow(QLabel(f"{trf('Раунд ')}{x['r']}   ·   {stamp(x['t'])}{trf('   ·   тик ')}{x['t']}"))
  a=QSpinBox();b=QSpinBox();a.setRange(1,x['t']);b.setRange(x['t']+1,limit-1);a.setValue(x['a']);b.setValue(x['b'])
  l.addRow(trf('Первый тик'),a);l.addRow(trf('Последний тик'),b);duration=QLabel();l.addRow(duration)
  def show():duration.setText(f"{stamp(a.value())} – {stamp(b.value())}    ·    {(b.value() - a.value()) / 64:.2f}{trf(' с')}")
  a.valueChanged.connect(show);b.valueChanged.connect(show);show()
  btn=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel|QDialogButtonBox.Reset);l.addRow(btn)
  for role,title in [(QDialogButtonBox.Save,trf('Сохранить')),(QDialogButtonBox.Reset,trf('Сбросить')),(QDialogButtonBox.Cancel,trf('Отмена'))]:btn.button(role).setText(title)
  btn.accepted.connect(d.accept);btn.rejected.connect(d.reject);btn.button(QDialogButtonBox.Reset).clicked.connect(lambda:d.done(2))
  result=d.exec()
  if result==2:self.manual.pop(self.key(x),None)
  elif result:self.manual[self.key(x)]=(a.value(),b.value())
  self.refresh()
 def restore(self):
  if self.worker and self.worker.isRunning():return
  file,_=QFileDialog.getOpenFileName(self,trf('План FragPrint'),str(ROOT/'plans'),'JSON (*.json)',options=QFileDialog.DontUseNativeDialog)
  if not file:return
  try:
   rows=read(file)
   if not rows or not isinstance(rows,list) or not all('t' in x and 'id' in x for x in rows):raise ValueError(trf('Нужен список моментов'))
   self.clear();self.applypreset(1);self.preset.setCurrentIndex(1)
   self.loaded([analyze(f) for f in dict.fromkeys(x['path'] for x in rows)])
   self.player.setCurrentIndex(self.player.findData(rows[0]['id']))
   lookup={(str(checked(x['path'])),x['t'],x['victim']):x for x in rows}
   self.mark(False)
   for i,x in enumerate(self.rows):
    k=lookup.get((x['path'],x['t'],x['victim']))
    if k and 0<k['a']<=x['t']<k['b']:
     self.manual[self.key(x)]=(k['a'],k['b']);x.update(a=k['a'],b=k['b']);self.table.item(i,8).setText(stamp(x['a'])+' – '+stamp(x['b']));self.table.item(i,0).setCheckState(Qt.Checked)
   self.count();self.focusrow()
  except Exception as e:self.status.setText(trf('План не прочитан • ')+str(e))
 def showpov(self):
  if not self.rows:return
  k=self.rows[max(0,self.table.currentRow())]
  def fetch(msg,cancel):
   names=['CCSPlayerController.m_szCrosshairCodes']+['CCSPlayerPawn.m_'+n for n in ['bLeftHanded','flViewmodelFOV','flViewmodelOffsetX','flViewmodelOffsetY','flViewmodelOffsetZ']]
   p=DemoParser(k['path']);row=p.parse_ticks(names,players=[int(k['id'])],ticks=[k['t']]).to_dict('records')[0]
   code,left,fov,x,y,z=[row[n] for n in names]
   return f"{k['player']}    /    R{k['r']}    /    {stamp(k['t'])}{trf('\n\nПрицел   ')}{code}\nFOV   {fov}        X   {x}        Y   {y}        Z   {z}{trf('\nРука   ')}{('левая' if left else 'правая')}"
  def show(text):
   self.status.setText(trf('Настройки из демки'));box=QMessageBox(QMessageBox.Information,'POV',text,parent=self);box.setTextInteractionFlags(Qt.TextSelectableByMouse);box.exec()
  self.work(fetch,show)
 def preview(self):
  if self.table.currentRow()<0:return
  k=self.rows[self.table.currentRow()]
  clip=self.findclip(k)
  if clip:os.startfile(clip[0]);return
  self.status.setText(trf('Нет записи с этим HUD. Выбери момент и нажми «Экспортировать».'))
 def saveplan(self):
  file=ROOT/'plans'/('plan_'+time.strftime('%Y%m%d_%H%M%S')+'.json');dump(file,self.selected());self.status.setText(str(file))
 def separate(self):
  f,_=QFileDialog.getOpenFileName(self,trf('Выбери JSON рядом с видео'),str(storage.output()),'JSON (*.json)',options=QFileDialog.DontUseNativeDialog)
  if f:self.work(lambda msg,c:split(f,msg,c,gpu=self.gpu.isChecked()),self.done)
 def done(self,path):
  path=Path(path);self.lastdir=path if path.is_dir() else path.parent;self.resultbtn.show();self.status.setText(trf('Готово   •   ')+str(path))
 def configure(self):
  settings=dialogs.rules(self,self.rules)
  if settings is not None:
   dump(self.rulefile,settings);self.preset.setCurrentIndex(0);self.applypreset(0)
 def skinstate(self,*_):
  count=len(self.outfits.get(self.player.currentData(),[]))
  self.useSkin.setText(f"{trf('Скины POV (')}{count})")
  self.useSkin.setChecked(False)
 def toggle_skins(self,on):
  if on and not self.outfits.get(self.player.currentData()):
   self.useSkin.setChecked(False);self.outfit()
 def outfit(self):
  sid=self.player.currentData()
  if not sid:self.status.setText(trf('Сначала выбери POV'));return
  if not (ROOT/'tools/DemoTools2/items.json').exists():self.status.setText(trf('Для скинов установи DemoTools2 и каталог items.json.'));return
  d=dialogs.Loadout(self,self.player.currentText()+'   '+sid,self.outfits.get(sid,[]))
  if d.exec():
   self.outfits[sid]=d.items;dump(ROOT/'loadouts.json',self.outfits);self.skinstate();self.useSkin.setChecked(bool(d.items))
   self.status.setText(f"POV  {sid}{trf('   •   Предметов в наборе: ')}{len(d.items)}")
 def ensure_output(self):
  try:
   storage.select_output(storage.output());return True
  except (OSError,ValueError) as err:
   QMessageBox.warning(self,trf('Папка экспорта'),str(err));return False
 def smooth_capture(self,on):
  if on:
   self.previous_fps=self.fps.currentIndex();self.previous_interp=self.interp.currentIndex()
   self.fps.setCurrentText('600 FPS');self.interp.setCurrentText('600 fps')
  else:
   self.fps.setCurrentIndex(self.previous_fps if self.previous_fps in range(5) else 0)
   self.interp.setCurrentIndex(self.previous_interp)
   if int(self.interp.currentText().split()[0])<=int(self.fps.currentText().split()[0]):self.interp.setCurrentIndex(3)
  self.blur.setChecked(True);self.sync()
 def high(self):
  self.size.setCurrentIndex(2);self.rate.setValue(80);self.codec.setCurrentIndex(0);self.ext.setCurrentIndex(0);self.fps.setCurrentIndex(1)
  self.status.setText(trf('Запись 1440×1080 при 120 FPS   →   1920×1080   •   H.264   •   80 Мбит/с'))
 def processfile(self):
  f,_=QFileDialog.getOpenFileName(self,trf('Готовое видео'),str(storage.output()),trf('Видео (*.mp4 *.mkv *.mov *.avi)'),options=QFileDialog.DontUseNativeDialog)
  if not f:return
  if not self.ensure_output():return
  out=storage.output()/(safe(Path(f).stem)+'_blur_'+uuid.uuid4().hex[:6]+'.mp4')
  args=(self.amount.value(),self.protect.isChecked(),int(self.interp.currentText().split()[0]),self.rate.value() or 45)
  gpu=self.gpu.isChecked();self.work(lambda msg,c:motion.blend(f,out,*args,c,gpu=gpu),self.done)
 def export(self):
  rows=self.selected()
  if not rows:self.status.setText(trf('Выбери хотя бы один момент'));return
  if not self.ensure_output():return
  if self.blur.isChecked() and not (motion.LIB/'vapoursynth/VSPipe.exe').exists():
   self.status.setText(local('Установи f0e/blur в tools/blur','Install f0e/blur in tools/blur','Встанови f0e/blur у tools/blur'));return
  name=self.screen.currentData()
  from virtual_display import monitors
  displays=monitors()
  if not self.virtual.isChecked() and (not name or name.upper() not in displays):
   self.status.setText(local('Выбери доступный экран во вкладке «Камера»','Choose an available screen under Camera','Вибери доступний екран у вкладці «Камера»'));return
  pos=displays.get((name or '').upper(),(0,0))
  opt=dict(mode=['all','kill','clip','round','match','total','final'][self.mode.currentIndex()],cleanup=self.cleanup.isChecked(),fps=int(self.fps.currentText().split()[0]),size=list(map(int,self.size.currentText().split()[0].split('×'))),hud=self.hud.currentIndex(),stretch=self.size.currentIndex()==2,black=self.size.currentIndex()==3,codec=self.codec.currentText(),format=self.ext.currentText(),silent=self.silent.isChecked(),virtual=self.virtual.isChecked(),pos=list(pos[:2]))
  items=self.outfits.get(rows[0]['id'],[]) if self.useSkin.isChecked() else []
  if self.useSkin.isChecked() and not items:self.status.setText(trf('Сначала задай скины для выбранного POV'));return
  opt.update(skins=items,mbps=self.rate.value(),blur=self.blur.isChecked(),amount=self.amount.value(),interpolation=int(self.interp.currentText().split()[0]),protect=self.protect.isChecked(),gpu=self.gpu.isChecked())
  opt.update(cross=self.cross.text().strip(),hand=self.hand.currentIndex(),vm=[n.value() for n in self.vm] if self.custom.isChecked() else None)
  def task(msg,cancel):
   def log(s):
    with (ROOT/'render.log').open('a',encoding='utf8') as f:print(s,file=f)
    if re.match(r'\d+/|PID ',s):msg(s)
   msg(trf('Проверяю кодировщик ')+opt['codec']+'…')
   from readiness import check_space
   check_space(rows,opt)
   ready=prepare_export(opt)
   log(trf('Кодировщик: ')+str(ready.get('encoder') or encode(ready)[1])+(' · GPU' if ready.get('gpu') else ''))
   created={} if ready['cleanup'] else None
   return publish(record(rows,ready,log,cancel,created=created),ready,notify=msg,cancel=cancel,created=created)
  self.work(task,self.done)

def launch():
 app=QApplication(sys.argv);app.setStyle('Fusion');app.setWindowIcon(QIcon(str(ROOT/'tools/fragprint.ico')))
 import i18n
 QLocale.setDefault(QLocale(i18n.language))
 translator=QTranslator(app)
 if translator.load('qtbase_'+i18n.language,QLibraryInfo.path(QLibraryInfo.TranslationsPath)):app.installTranslator(translator)
 app.setStyleSheet(style())
 days=storage.preferences().get('days',0)
 if days in (1,7,30) and '--test' not in sys.argv and not game_process():storage.purge(days)
 if '--test' not in sys.argv:
  import guard
  guard.recover()
 window=Window()
 if '--test' not in sys.argv and not storage.preferences().get('configured') and not (ROOT/'session.json').exists():
  from readiness import welcome
  welcome(window)
 if '--test' in sys.argv:window.setAttribute(Qt.WA_DontShowOnScreen)
 window.show()
 if '--test' in sys.argv:
  def check():
   window.grab().save(str(ROOT/'temp/ui.png'));print(len(window.rows));window.applypreset(1);print(len(window.rows));window.applypreset(2);print(len(window.rows));app.quit()
  QTimer.singleShot(1600,check)
 return app.exec()
if __name__=='__main__':sys.exit(launch())
