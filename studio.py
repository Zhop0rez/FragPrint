from i18n import trf,local
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from pathlib import Path
import storage,i18n
from capture import ROOT,FF,hud_cache_tag
from engine import read,ranges,stamp
import os,re,best
ASSETS=ROOT/'tools/ui'
paths={
 'globe':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M3 12h18M12 3q8 9 0 18M12 3q-8 9 0 18',
 'down':'M6 9l6 6 6-6','next':'M9 5l7 7-7 7','up':'M6 15l6-6 6 6',
 'plus':'M5 12h14M12 5v14','check':'M5 12l5 5L20 6',
 'folder':'M2 6q0-2 2-2h6l3 3h7q2 0 2 2v9q0 2-2 2H4q-2 0-2-2Z',
 'filters':'M3 7h5m5 0h8M3 17h9m5 0h4M8 5h5v4H8zM12 15h5v4h-5z',
 'movie':'M3 5h18v14H3zM3 10h18M8 5l-3 5m9-5-3 5m9-5-3 5',
 'pov':'M12 2v6m0 8v6M2 12h6m8 0h6M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
 'skin':'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10',
 'blur':'M3 6h12M6 12h15M3 18h12',
 'export':'M12 16V3M7 8l5-5 5 5M3 14v6h18v-6',
 'edit':'M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4',
 'play':'M6 4l14 8-14 8z','stop':'M5 5h14v14H5z',
 'clock':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l4 2',
 'menu':'M4 6h16M4 12h16M4 18h16'}
def asset(key,color='#abb8ca'):
 ASSETS.mkdir(parents=True,exist_ok=True)
 f=ASSETS/(key+color[1:]+'.svg')
 if not f.exists():
  f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24"><path d="{paths[key]}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
 return f.as_posix()
def icon(key,color='#abb8ca'):return QIcon(asset(key,color))
def style():
 return '''
 QWidget{color:#e1e6ed;font:13px "Segoe UI";background:transparent}
 QMainWindow,QDialog,QMessageBox,QInputDialog,QMenu,QComboBox QAbstractItemView{background:#10141b}
 #top,#foot{background:#161c25;border-bottom:1px solid #29313e}
 #foot{border-top:1px solid #29313e}
 #rail{background:#161c25;border-left:1px solid #29313e}
 #drop{background:#151e27;border:1px dashed #3e665e;border-radius:20px}
 #hero{font:700 29px "Segoe UI";color:#f1f7fc}
 #stats{background:#1b3334;color:#92e7cd;padding:6px 12px;border-radius:12px;font-weight:600}
 #option QLabel{background:transparent}
 #logo{font:900 19px "Segoe UI";letter-spacing:1px}
 #title{font:700 25px "Segoe UI";color:#f3f6fa}
 #sub{font:600 16px "Segoe UI"}
 #muted{color:#98a7bc;font-size:12px}
 #hint{color:#8edfc9;font-weight:600}
 QPushButton,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#202834;border:1px solid #333e4f;padding:6px 10px;border-radius:6px;min-height:20px}
 QPushButton{font-weight:600}QPushButton:hover,QComboBox:hover{background:#2c3747;border-color:#48586c}
 QPushButton:pressed{background:#364359}QPushButton:focus,QComboBox:focus,QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus{border-color:#68cbb3}
 QPushButton#flat{background:transparent;border:none;color:#b6c3d6;padding:6px}
 QPushButton#flat:hover{background:#27313e;color:#fff}
 QPushButton#accent{background:#79e3bc;color:#0b241e;padding:10px 22px;border:none;font-size:14px}
 QPushButton#accent:hover{background:#9df2d1}QPushButton#stop{background:#612f3c;color:#ffdce1;border-color:#a04a5a;padding:9px 24px}
 QPushButton:disabled,QPushButton#accent:disabled,QWidget:disabled{color:#647185}
 QPushButton#accent:disabled{background:#26363a}
 QComboBox{padding-right:26px}QComboBox::drop-down{border:none;width:24px}
 QComboBox::down-arrow,QSpinBox::down-arrow,QDoubleSpinBox::down-arrow{image:url(DOWN);width:14px;height:14px}
 QSpinBox::up-arrow,QDoubleSpinBox::up-arrow{image:url(UP);width:14px;height:14px}
 QSpinBox::up-button,QDoubleSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::down-button{width:20px;border:none}
 QComboBox QAbstractItemView,QMenu{background:#202834;border:1px solid #384354;padding:4px;selection-background-color:#29494b}
 QComboBox QAbstractItemView::item,QMenu::item{padding:7px 12px;min-height:19px}
 QMenu::item:selected{background:#29494b}QMenu::separator{height:1px;background:#374153;margin:4px}
 QPushButton::menu-indicator{width:0}
 QTableWidget,QListWidget{background:#141a23;border:1px solid #283241;border-radius:8px;outline:none;selection-background-color:#233e41;selection-color:#fff}
 QTableWidget::item{padding:0 6px;border-bottom:1px solid #202936}
 QTableWidget::item:hover,QListWidget::item:hover{background:#202c39}
 QHeaderView{background:#1b222e}QHeaderView::section{background:#1b222e;color:#aab8cb;border:0;padding:10px 6px;font-size:12px;font-weight:600}
 QListWidget::item{padding:9px;border-radius:5px}
 QCheckBox{spacing:7px}QCheckBox::indicator,QTableView::indicator{height:15px;width:15px;border:1px solid #59697e;border-radius:4px;background:#171e28}
 QCheckBox::indicator:checked,QTableView::indicator:checked{background:#70dcb6;border:1px solid #70dcb6;image:url(TICK)}
 QScrollBar:vertical{background:transparent;width:8px}QScrollBar::handle:vertical{background:#3a4659;min-height:30px;border-radius:4px}
 QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
 QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent}
 QScrollArea{border:0}QToolTip{color:white;background:#202b3b;border:1px solid #48586c;padding:5px}
 #option{min-height:48px;background:#1b2430;border:1px solid #253140;border-radius:9px;text-align:left;padding:0}
 #option:hover{background:#202b39;border-radius:6px}
 #poster{background:#0c1016;border:1px solid #2a3544;border-radius:8px}
 QProgressBar{border:0;background:#293240}QProgressBar::chunk{background:#70dcb6}
 QTabWidget::pane{border:0;border-top:1px solid #303948}
 QTabBar::tab{padding:9px 12px;color:#a1aec4;border-bottom:2px solid transparent}
 QTabBar::tab:selected{color:#82e6c6;border-color:#82e6c6}
 '''.replace('DOWN',asset('down')).replace('UP',asset('up')).replace('TICK',asset('check','#0c3025'))
def lab(text='',role='',parent=None):
 c=QLabel(text,parent);c.setObjectName(role);c.setTextFormat(Qt.PlainText);return c
def row(p,space=8):
 l=QHBoxLayout();l.setSpacing(space);p.addLayout(l);return l
def button(l,title,fn=None,symbol=None,role=''):
 c=QPushButton(title);c.setObjectName(role);c.setCursor(Qt.PointingHandCursor)
 if l is not None:l.addWidget(c)
 if fn:c.clicked.connect(fn)
 if symbol:c.setIcon(icon(symbol,'#102b26' if role=='accent' else '#b2c2d5'))
 return c
class Combo(QComboBox):
 def wheelEvent(self,e):e.ignore()
def combo(l,values):
 c=Combo();c.addItems(values);c.setMinimumContentsLength(4);c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
 c.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
 if l is not None:l.addWidget(c,1)
 return c
def spin(lo,hi,val,step=1,unit=''):
 n=QSpinBox() if step==1 else QDoubleSpinBox()
 n.setRange(lo,hi);n.setSingleStep(step);n.setValue(val);n.setSuffix(unit);n.setMinimumWidth(103);n.setFocusPolicy(Qt.StrongFocus)
 n.wheelEvent=lambda e:e.ignore()
 return n
def menu(l,title,symbol,items):
 b=button(l,title,None,symbol,'flat');m=QMenu(b);b.setMenu(m)
 for label,fn in items:
  if fn:m.addAction(label,fn)
  else:m.addSeparator()
 return b
class Entry(QPushButton):
 def __init__(self,l,title,symbol,fn):
  super().__init__();self.setObjectName('option');self.setFixedHeight(50);self.setCursor(Qt.PointingHandCursor);self.setAccessibleName(title)
  l.addWidget(self);self.clicked.connect(fn);box=QHBoxLayout(self);box.setContentsMargins(9,3,9,3);box.setSpacing(12)
  for key in [symbol,'next']:
   image=lab();image.setPixmap(icon(key,'#82dac0' if key==symbol else '#8798b0').pixmap(18,18));box.addWidget(image)
   if key==symbol:
    col=QVBoxLayout();col.setSpacing(0);box.addLayout(col,1);col.addWidget(lab(title));self.note=lab('','muted');self.note.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);col.addWidget(self.note)
 def info(self,text):
  self.setToolTip(text);self.note.setText(self.note.fontMetrics().elidedText(text,Qt.ElideRight,max(180,self.width()-80)))
class Preferences(QDialog):
 def __init__(self,w):
  super().__init__(w);self.setWindowTitle(trf('Настройки FragPrint'));self.resize(600,588)
  v=QVBoxLayout(self);v.setContentsMargins(20,18,20,16);v.setSpacing(14);self.tabs=QTabWidget();v.addWidget(self.tabs)
  def page(name):
   p=QWidget();self.tabs.addTab(p,name);col=QVBoxLayout(p);col.setContentsMargins(6,16,6,6);col.setSpacing(11);return col
  def field(name,c):
   h=row(box);label=lab(name);label.setFixedWidth(179);h.addWidget(label);h.addWidget(c,1);return c
  def hint(t):
   x=lab(t,'muted');x.setWordWrap(True);box.addWidget(x)
  def check(s,default=False):
   c=QCheckBox(s);c.setChecked(default);box.addWidget(c);return c
  box=page(trf('Видео'))
  w.mode=field(trf('Что сохранить'),combo(None,[trf('Все варианты'),trf('Каждый фраг отдельно'),trf('По хайлайтам'),trf('По раундам'),trf('По матчам'),trf('Один общий ролик с метками'),trf('Только итоговый ролик')]))
  w.cleanup=QCheckBox(trf('Удалять промежуточные записи после успешного экспорта'));w.cleanup.setChecked(True)
  w.cleanup.setToolTip(trf('Старые записи сохранятся. Для новых моментов повторный экспорт и предпросмотр могут потребовать записи заново.'))
  w.size=field(trf('Разрешение'),combo(None,['1280×720','1920×1080','1440×1080 → 16:9',trf('1440×1080 + поля'),'2560×1440','3840×2160','1440×1080']))
  w.size.setItemText(2,trf('1440×1080 → 1920×1080  (растянуть)'));w.size.setItemText(6,trf('1440×1080  (4:3 без растяжения)'))
  w.fps=field(trf('Частота записи'),combo(None,[f'{n} FPS' for n in (60,120,144,240,300,600)]))
  w.codec=field(trf('Кодек'),combo(None,['H.264','H.265','NVENC','AV1','DNxHR']))
  w.gpu=check(trf('Ускорение NVIDIA · NVENC и SVP'),True)
  w.gpu.setToolTip(trf('H.264 и H.265 кодируются через NVENC, захват и блюр тоже идут через видеокарту, интерполяция SVP считается на GPU. Если NVENC недоступен, автоматически используется CPU.'))
  w.ext=field(trf('Контейнер'),combo(None,['mp4','mkv','mov']))
  w.rate=field(trf('Битрейт'),spin(0,350,0,1,trf(' Мбит/с')));w.rate.setSingleStep(5);w.rate.setSpecialValueText(trf('Авто · CRF'))
  w.silent=check(trf('Без звука'));button(box,trf('Растянуть 4:3   ·   120 FPS   ·   80 Мбит/с'),w.high,'movie')
  hint(trf('DNxHR сохраняется в MOV. При включённом размытии готовый файл всегда будет 60 FPS.\nСними галочку GPU-ускорения, чтобы всё кодировалось на CPU (x264/x265).'))
  box.addStretch()
  box=page(trf('Камера'))
  w.hud=field(trf('Интерфейс игры'),combo(None,[trf('Полный HUD'),trf('Прицел и киллфид'),trf('Без HUD'),trf('Без радара, чата и подписей')]))
  w.hud.setToolTip(trf('В режиме без радара, чата и подписей над игроками остаются здоровье, броня, оружие, прицел, счёт и киллфид.'))
  w.screen=field(trf('Монитор записи'),combo(None,[]))
  def refresh_screens(*args):
   name=w.screen.currentData();w.screen.clear()
   for i,screen in enumerate(QApplication.screens()):
    w.screen.addItem(f'{i+1}   ·   {screen.model() or screen.name()}   ·   {screen.size().width()}×{screen.size().height()}',screen.name())
   w.screen.setCurrentIndex(w.screen.findData(name) if name else min(1,w.screen.count()-1))
  refresh_screens()
  QApplication.instance().screenAdded.connect(refresh_screens)
  QApplication.instance().screenRemoved.connect(refresh_screens)
  h=row(box);w.virtual=QCheckBox(local('Временный экран Parsec VDD','Temporary Parsec VDD display','Тимчасовий екран Parsec VDD'));h.addWidget(w.virtual);h.addStretch()
  w.virtual.toggled.connect(w.screen.setDisabled)
  from native_display import device_path
  import sys
  self.driver_job=QProcess(self)
  def install_driver():
   self.vdd.setEnabled(False)
   self.vdd.setText(local('Подготовка…','Preparing…','Підготовка…'))
   self.driver_job.start(sys.executable,['-B',str(ROOT/'display_setup.py')])
  def driver_finished(code,*args):
   ready=bool(device_path())
   self.vdd.setText(local('Драйвер установлен','Driver installed','Драйвер встановлено') if ready else install_title)
   self.vdd.setEnabled(not ready)
   if ready and args:w.virtual.setChecked(True)
   elif code:
    QMessageBox.warning(self,'Parsec VDD',bytes(self.driver_job.readAllStandardError()).decode('utf8','replace')[-600:])
  install_title=local('Установить драйвер','Install driver','Встановити драйвер')
  self.vdd=button(h,install_title,install_driver)
  driver_finished(0)
  self.driver_job.finished.connect(driver_finished)
  w.virtual.setToolTip(local('На время записи FragPrint создаст дополнительный монитор.','FragPrint creates an extra monitor for recording.','На час запису FragPrint створить додатковий монітор.'))
  w.cross=field(trf('Код прицела'),QLineEdit());w.cross.setPlaceholderText(trf('Из демки, если пусто'))
  w.hand=field(trf('Оружие в руке'),combo(None,[trf('Как у игрока'),trf('Справа'),trf('Слева')]))
  w.custom=check(trf('Настроить положение оружия'));w.vm=[]
  h=row(box)
  for k,val,lo,hi in [('X',1,-2.5,2.5),('Y',1,-2,2),('Z',-1,-2,2),('FOV',60,54,68)]:
   col=QVBoxLayout();h.addLayout(col);col.addWidget(lab(k,'muted'));n=spin(lo,hi,val,.5);col.addWidget(n);n.setEnabled(False);w.custom.toggled.connect(n.setEnabled);w.vm.append(n)
  button(box,trf('Параметры игрока в выбранном моменте'),lambda:(self.accept(),w.showpov()),'pov')
  hint(trf('Для записи используется отдельная сессия CS2 с -insecure. Перед началом закрой обычное окно игры.'));box.addStretch()
  box=page(trf('Размытие'))
  w.blur=check(trf('Добавить размытие движения через f0e/blur'))
  w.amount=field(trf('Сила эффекта'),spin(.25,2,.65,.05));w.interp=field(trf('Интерполяция'),combo(None,['240 fps','360 fps','480 fps','600 fps']))
  w.protect=check(trf('Защищать прицел и детали HUD при интерполяции'),True)
  self.native=QCheckBox(trf('Записывать в 600 FPS без интерполяции'))
  self.native.clicked.connect(w.smooth_capture);box.addWidget(self.native)
  self.method=lab('','hint');box.addWidget(self.method)
  def method(*_):
   fps=int(w.fps.currentText().split()[0]);target=int(w.interp.currentText().split()[0])
   self.native.setChecked(fps==600);w.interp.setEnabled(fps!=600)
   self.method.setText(f"{trf('Запись ')}{fps} → SVP {target} → 60 FPS" if fps<target else f"{trf('Запись ')}{fps}{trf(' → 60 FPS   ·   Без интерполяции')}")
  w.fps.currentIndexChanged.connect(method);w.interp.currentIndexChanged.connect(method);method()
  hint(trf('Сними галочку 600 FPS, чтобы вернуть предыдущую частоту записи и SVP. Для готового файла используется его исходная частота.'))
  box.addSpacing(15);button(box,trf('Обработать готовый файл…'),lambda:(self.accept(),w.processfile()),'blur');hint(trf('Создаёт отдельный MP4 в папке экспорта. Запускать CS2 для этого не нужно.'));box.addStretch()
  box=page(trf('Границы'))
  w.opts['pre']=field(trf('До события'),spin(0,60,3,.25,trf(' с')));w.opts['post']=field(trf('После события'),spin(.25,60,2,.25,trf(' с')))
  w.opts['smart']=check(trf('Захватывать начало перестрелки'),True)
  hint(trf('Пересекающиеся отрезки одного раунда объединяются. Границы отдельного фрага можно изменить под кадром предпросмотра.'))
  box.addStretch()
  box=page(trf('Файлы'))
  box.addWidget(lab(trf('Папка экспорта'),'sub'))
  h=row(box);self.dest=Message();h.addWidget(self.dest,1);button(h,trf('Изменить…'),self.pick_output,'folder')
  box.addWidget(lab('Counter-Strike 2','sub'))
  h=row(box);self.gamepath=Message();h.addWidget(self.gamepath,1);button(h,trf('Выбрать cs2.exe…'),self.pick_game)
  box.addSpacing(5);box.addWidget(lab(trf('Хранение записей'),'sub'))
  self.only=QCheckBox(trf('Только итоговый ролик'));box.addWidget(self.only)
  box.addWidget(w.cleanup)
  hint(trf('После проверки видео удаляются только новые записи и версии с размытием. Для повторного экспорта может потребоваться новая запись.'))
  self.retention=field(trf('Очистка при запуске'),combo(None,[trf('Не удалять'),trf('Старше 1 дня'),trf('Старше 7 дней'),trf('Старше 30 дней')]))
  self.days=[0,1,7,30];days=storage.preferences().get('days',0)
  self.retention.setCurrentIndex(self.days.index(days) if days in self.days else 0)
  self.retention.activated.connect(lambda i:storage.save(days=self.days[i]))
  self.usage=lab('','muted');box.addWidget(self.usage)
  hint(trf('По сроку очищаются старые записи кэша и временные файлы захвата. Демо, планы и готовые ролики сохраняются.'))
  box.addStretch()
  self.tabs.currentChanged.connect(self.locations)
  self.lastmode=4
  def setmode(i):
   if i!=6:self.lastmode=i
   self.only.setChecked(i==6);w.only.setChecked(i==6)
  self.only.clicked.connect(lambda on:w.mode.setCurrentIndex(6 if on else self.lastmode))
  w.mode.currentIndexChanged.connect(setmode)
  h=row(v);button(h,trf('Сохранить как пресет…'),w.savepreset,'plus','flat');h.addStretch();button(h,trf('Готово'),self.accept,None,'accent')
 def locations(self,i):
  if i!=4:return
  self.dest.setText(str(storage.output()))
  game=storage.game()
  self.gamepath.setText(str(game) if game else trf('Укажи путь к игре для записи'))
  amount=sum(st.st_size for _,st in storage.candidates())/1024**3
  self.usage.setText(f"{trf('Кэш видео и временные записи   ·   ')}{amount:.2f}{trf(' ГБ')}")
 def pick_output(self):
  folder=QFileDialog.getExistingDirectory(self,trf('Куда сохранять видео'),str(storage.output()),QFileDialog.ShowDirsOnly|QFileDialog.DontUseNativeDialog)
  if folder:
   try:storage.select_output(folder);self.locations(4)
   except (ValueError,OSError) as exc:QMessageBox.warning(self,trf('Папка недоступна'),str(exc))
 def pick_game(self):
  file,_=QFileDialog.getOpenFileName(self,trf('Выбери cs2.exe'),str(storage.game() or ROOT),'CS2 (cs2.exe)',options=QFileDialog.DontUseNativeDialog)
  if file:
   path=Path(file).resolve()
   if path.as_posix().lower().endswith('/bin/win64/cs2.exe') and (path.parents[2]/'csgo').is_dir():
    storage.save(game=str(path.parents[2]));self.locations(4)
   else:QMessageBox.warning(self,trf('Путь к игре'),trf('Выбери game/bin/win64/cs2.exe из установленной игры.'))
 def openpage(self,i):
  if self.tabs.currentIndex()==i:self.locations(i)
  self.tabs.setCurrentIndex(i);self.exec();self.parent().sync()
class Filters(QDialog):
 def __init__(self,w):
  super().__init__(w);self.resize(610,570);self.setWindowTitle(trf('Фильтры моментов'))
  l=QVBoxLayout(self);l.setContentsMargins(22,18,22,18);l.setSpacing(12)
  h=row(l);h.addWidget(lab(trf('Условия отбора'),'sub'));h.addStretch();self.total=lab('','hint');h.addWidget(self.total)
  w.opts['all']=combo(None,[trf('Хотя бы одна отметка'),trf('Все отметки одновременно')]);l.addWidget(w.opts['all'])
  g=QGridLayout();g.setVerticalSpacing(9);l.addLayout(g)
  for i,t in enumerate(['HS','Knife','HE','Fire','Zeus','No scope','Smoke','Wallbang','Blind','Jump','Airshot','Clutch','One tap','Transfer','Collateral']):
   c=QCheckBox([trf('Хедшот'),trf('Нож'),'HE',trf('Огонь'),'Zeus',trf('Без зума'),trf('Через дым'),trf('Прострел'),trf('Ослеплён'),trf('В прыжке'),trf('Цель в воздухе'),trf('Клатч'),trf('Вантап'),trf('Перенос спрея'),trf('Коллатерал')][i]);w.tags[t]=c;g.addWidget(c,i//3,i%3)
  h=row(l);w.weapons=QLineEdit();w.weapons.setPlaceholderText(trf('Оружие, например ak47, awp'));h.addWidget(w.weapons,2)
  w.opts['side']=combo(h,[trf('Все'),'CT','T'])
  l.addWidget(lab(trf('Серия и дистанция'),'sub'))
  g=QGridLayout();l.addLayout(g);g.setHorizontalSpacing(14)
  for i,(key,title,lo,hi,n,step,unit,zero) in enumerate([
    ('min',trf('Фрагов от'),1,10,1,1,'',''),('max',trf('До'),1,10,10,1,'',''),
    ('gap',trf('Пауза до'),0,90,0,.5,trf(' с'),trf('Весь раунд')),('span',trf('Длина до'),0,180,0,.5,trf(' с'),trf('Любая')),
    ('hs',trf('Хедшотов от'),0,100,0,1,' %',trf('Любой %')),('distance',trf('Дистанция от'),0,250,0,1,trf(' м'),trf('Любая')),('clutch',trf('Клатч 1 против'),0,5,0,1,'',trf('Любой'))]):
   c=spin(lo,hi,n,step,unit);c.setSpecialValueText(zero);w.opts[key]=c;g.addWidget(lab(title),i//2,i%2*2);g.addWidget(c,i//2,i%2*2+1)
  h=row(l)
  for key,title in [('win',trf('Только выигранные раунды')),('pistol',trf('Пистолетные раунды'))]:
   w.opts[key]=QCheckBox(title);h.addWidget(w.opts[key])
  h=row(l);button(h,trf('Сбросить фильтры'),w.resetfilters,None,'flat');h.addStretch();button(h,trf('Сохранить как пресет…'),w.savepreset);button(h,trf('Готово'),self.accept,None,'accent')

class Message(QLabel):
 def __init__(self):
  super().__init__();self.setObjectName('muted');self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed);self.setTextFormat(Qt.PlainText);self.full=''
 def setText(self,text):
  self.full=text;self.setToolTip(text);self.crop()
 def crop(self):super().setText(self.fontMetrics().elidedText(self.full.replace('\n',' '),Qt.ElideMiddle,max(10,self.width())))
 def resizeEvent(self,e):self.crop()
 def mousePressEvent(self,e):
  if self.full:QMessageBox.information(self,trf('Состояние задания'),self.full)
class Poster(QPushButton):
 def __init__(self):
  super().__init__();self.setObjectName('poster');self.setFixedHeight(157);self.pic=None;self.setCursor(Qt.PointingHandCursor)
 def paintEvent(self,e):
  p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
  path=QPainterPath();path.addRoundedRect(QRectF(self.rect()),9,9);p.setClipPath(path);p.fillRect(self.rect(),QColor('#0d1117'))
  if self.pic:
   sz=self.pic.size().scaled(self.size(),Qt.KeepAspectRatio);r=QRect(QPoint(),sz);r.moveCenter(self.rect().center());p.drawPixmap(r,self.pic)
   p.setPen(Qt.NoPen);p.setBrush(QColor(7,15,20,195));p.drawEllipse(self.rect().center(),20,20)
   icon('play','#ffffff').paint(p,self.width()//2-10,self.height()//2-11,22,22)
  else:
   p.setPen(QColor('#99a9c2'));p.drawText(self.rect(),Qt.AlignCenter,trf('Нет записи в кэше') if self.isEnabled() else trf('Выбери момент'))
  p.end()
class Studio:
 def build(self):
  self.setWindowTitle('FragPrint   /   CS2 POV');self.setAcceptDrops(True)
  area=QApplication.primaryScreen().availableGeometry()
  width,height=area.width()-32,area.height()-48
  self.setMinimumSize(min(980,width),min(650,height))
  self.resize(min(1250,width),min(805,height))
  self.opts={};self.tags={};self.outfits={};self.isbest=True;self.rulefile=ROOT/'best.json';self.rules=read(self.rulefile) if self.rulefile.exists() else best.DEFAULT.copy()
  self.omitted=set();self.manual={};self.refreshing=False;self.busy=False;self.previous_fps=0;self.previous_interp=0;self.lastdir=storage.output();self.posterJob=None
  root=QWidget();self.setCentralWidget(root);v=QVBoxLayout(root);v.setContentsMargins(0,0,0,0);v.setSpacing(0)
  top=QWidget();top.setObjectName('top');bar=QHBoxLayout(top);bar.setContentsMargins(23,12,23,12);v.addWidget(top)
  logo=lab();logo.setPixmap(QIcon(str(ROOT/'tools/fragprint.ico')).pixmap(35,35));bar.addWidget(logo)
  word=lab('FRAGPRINT','logo');bar.addWidget(word);bar.addSpacing(20)
  self.addbtn=button(bar,trf('Добавить демо'),self.pick,'plus')
  self.library=button(bar,trf('Демки'),self.manage,'movie','flat')
  bar.addStretch()
  self.tools=menu(bar,trf('Инструменты'),'menu',[(trf('Открыть план…'),self.restore),(trf('Сохранить план'),self.saveplan),(trf('Сохранить пресет…'),self.savepreset),('',None),(trf('Разделить ролик по JSON…'),self.separate),(trf('Размыть готовое видео…'),self.processfile),(trf('Открыть инструкцию'),lambda:os.startfile(ROOT/'README.txt'))])
  self.filesbtn=button(bar,trf('Файлы'),lambda:self.tab.openpage(4),'folder','flat')
  button(bar,trf('Открыть экспорт'),lambda:self.ensure_output() and os.startfile(storage.output()),'next','flat')
  self.lang=button(bar,i18n.language.upper(),None,'globe','flat')
  languages=QMenu(self.lang);self.lang.setMenu(languages)
  for code,name in zip(i18n.LANGS,[local('Системный','System default','Мова системи'),'English','Русский','Українська']):
   act=languages.addAction(name);act.setCheckable(True);act.setChecked(code==i18n.pref)
   act.triggered.connect(lambda _,code=code:self.change_language(code))
  self.lang.setToolTip(local('Язык','Language','Мова'))
  body=row(v,0);v.setStretch(1,1)
  self.space=QWidget();self.rail=QWidget();self.rail.setObjectName('rail');self.rail.setFixedWidth(318)
  body.addWidget(self.space,1);body.addWidget(self.rail)
  self.content=QStackedLayout(self.space);home=QWidget();self.content.addWidget(home)
  blank=QWidget();self.content.addWidget(blank);outer=QVBoxLayout(blank);outer.setContentsMargins(28,32,28,32)
  card=QWidget();card.setObjectName('drop');outer.addWidget(card)
  welcome=QVBoxLayout(card);welcome.setSpacing(12);welcome.addStretch()
  badge=lab();badge.setPixmap(icon('movie','#79e3bc').pixmap(46,46));welcome.addWidget(badge,0,Qt.AlignCenter)
  welcome.addWidget(lab(local('Перетащи демо сюда','Drop a demo here','Перетягни демо сюди'),'hero'),0,Qt.AlignCenter)
  welcome.addWidget(lab(local('Выбери игрока и собери лучшие моменты матча','Choose a player and build a highlight reel','Вибери гравця та збери найкращі моменти матчу'),'muted'),0,Qt.AlignCenter)
  welcome.addSpacing(9);welcome.addWidget(button(None,trf('Добавить демо'),self.pick,'plus','accent'),0,Qt.AlignCenter)
  welcome.addWidget(lab('.dem    ·    .bz2    ·    .gz    ·    .zst','muted'),0,Qt.AlignCenter);welcome.addStretch()
  self.content.setCurrentIndex(1)
  main=QVBoxLayout(home);main.setContentsMargins(24,18,24,14);main.setSpacing(13)
  h=row(main);self.title=lab(trf('Моменты'),'title');h.addWidget(self.title)
  self.details=Message();h.addWidget(self.details,1);self.stats=lab('','stats');self.stats.setSizePolicy(QSizePolicy.Maximum,QSizePolicy.Fixed);h.addWidget(self.stats)
  h=row(main,10)
  h.addWidget(lab('POV','hint'));self.player=combo(h,[]);self.player.setAccessibleName(trf('Игрок для записи'))
  self.preset=combo(h,[trf('Лучшие моменты'),trf('Все убийства'),trf('Хедшоты'),trf('Мультикиллы'),trf('Эйсы'),trf('Нож или граната'),trf('Клатчи'),*self.presets]);self.preset.setAccessibleName(trf('Пресет отбора'))
  self.tune=button(h,trf('Правила'),self.configure,'edit');self.tune.setToolTip(trf('Настроить критерии «Лучших моментов»'))
  self.filt=button(h,trf('Фильтры'),lambda:self.filters.exec(),'filters')
  self.table=t=QTableWidget(0,9);main.addWidget(t,1)
  t.setSelectionMode(QAbstractItemView.SingleSelection);t.setSelectionBehavior(QAbstractItemView.SelectRows);t.setEditTriggers(QAbstractItemView.NoEditTriggers)
  t.setShowGrid(False);t.verticalHeader().hide();t.verticalHeader().setDefaultSectionSize(39);t.setWordWrap(False)
  t.setHorizontalHeaderLabels(['',trf('Раунд'),trf('Время'),trf('Тик'),trf('Оружие'),trf('Цель'),trf('Серия'),trf('Почему выбран'),trf('Границы')])
  header=t.horizontalHeader();header.setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter);header.setMinimumSectionSize(32);header.setSectionResizeMode(7,QHeaderView.Stretch)
  for i,width in enumerate([41,65,96,79,115,130,64,200,192]):t.setColumnWidth(i,width)
  for i in [3,8]:t.hideColumn(i)
  t.setContextMenuPolicy(Qt.CustomContextMenu);t.customContextMenuRequested.connect(self.context)
  t.cellDoubleClicked.connect(self.editrow);t.itemChanged.connect(self.count);t.currentCellChanged.connect(self.focusrow)
  self.empty=lab('','muted',t.viewport());self.empty.setAlignment(Qt.AlignCenter);self.empty.setAttribute(Qt.WA_TransparentForMouseEvents)
  h=row(main);self.selectall=QCheckBox(trf('Выбрать все'));self.selectall.clicked.connect(self.mark);h.addWidget(self.selectall)
  h.addStretch();self.counter=lab('','hint');h.addWidget(self.counter)
  side=QVBoxLayout(self.rail);side.setContentsMargins(18,19,18,12);side.setSpacing(7)
  h=row(side);h.addWidget(lab(trf('Предпросмотр'),'sub'));h.addStretch();self.tick=lab('','muted');h.addWidget(self.tick)
  self.poster=Poster();self.poster.clicked.connect(self.preview);side.addWidget(self.poster)
  h=row(side);self.bounds=lab('','muted');h.addWidget(self.bounds);h.addStretch();self.trim=button(h,trf('Границы'),lambda:self.editrow(self.table.currentRow(),8),'edit','flat')
  self.loadshot=QTimer(self);self.loadshot.setSingleShot(True);self.loadshot.timeout.connect(self.thumbnail)
  self.only=QCheckBox(trf('Только итоговый ролик'));self.only.setToolTip(trf('Один файл без папок Clips, Kills, Rounds и меток. Очистка кэша настраивается в разделе «Файлы».'))
  self.tab=Preferences(self);self.filters=Filters(self)
  side.addSpacing(6);side.addWidget(lab(trf('Настройки'),'sub'))
  self.entries=[]
  for i,(name,sym) in enumerate([(trf('Видео и звук'),'movie'),(trf('Камера и HUD'),'pov'),(trf('Размытие'),'blur'),(trf('Длина клипа'),'clock')]):
   self.entries.append(Entry(side,name,sym,lambda _,i=i:self.tab.openpage(i)))
  h=row(side);self.useSkin=QCheckBox(trf('Скины POV'));h.addWidget(self.useSkin);h.addStretch();self.skinbtn=button(h,trf('Настроить'),self.outfit,'skin','flat')
  side.addStretch()
  self.progress=QProgressBar();self.progress.setFixedHeight(3);self.progress.setTextVisible(False);self.progress.hide();v.addWidget(self.progress)
  footer=QWidget();footer.setObjectName('foot');v.addWidget(footer);h=QHBoxLayout(footer);h.setContentsMargins(23,12,22,12)
  self.status=Message();h.addWidget(self.status,1);self.resultbtn=button(h,trf('Открыть результат'),lambda:os.startfile(self.lastdir),'folder');self.resultbtn.hide()
  self.only.clicked.connect(lambda on:self.mode.setCurrentIndex(6 if on else self.tab.lastmode));h.addWidget(self.only);h.addSpacing(10)
  self.summary=lab('');h.addWidget(self.summary);h.addSpacing(8)
  self.abort=button(h,trf('Остановить'),self.stop,'stop','stop');self.abort.hide()
  self.go=button(h,trf('Экспортировать'),self.export,'export','accent')
  self.hud.currentIndexChanged.connect(self.focusrow);self.gpu.toggled.connect(self.sync)
  self.size.setCurrentIndex(1);self.mode.setCurrentIndex(6);self.defaults=self.options()
  self.preset.activated.connect(self.applypreset);self.player.currentIndexChanged.connect(self.refresh)
  for c in [*self.opts.values(),*self.tags.values(),self.weapons]:
   (c.toggled if isinstance(c,QCheckBox) else c.currentIndexChanged if isinstance(c,QComboBox) else c.textChanged if isinstance(c,QLineEdit) else c.valueChanged).connect(self.refresh)
  for seq,fn in [('Ctrl+O',self.pick),('Ctrl+S',self.saveplan),('Ctrl+A',lambda:self.mark(True)),('Ctrl+Shift+A',lambda:self.mark(False)),('Ctrl+F',self.filters.exec)]:
   QShortcut(QKeySequence(seq),self,activated=fn)
  saved=read(ROOT/'session.json') if (ROOT/'session.json').exists() else {}
  if saved.get('profile'):self.setprofile(saved['profile'])
  self.remember=saved.get('player')
  files=[p for p in saved.get('files',[]) if Path(p).is_file()]
  self.outfits=read(ROOT/'loadouts.json') if (ROOT/'loadouts.json').exists() else {}
  self.player.currentIndexChanged.connect(self.skinstate);self.useSkin.clicked.connect(self.toggle_skins)
  self.sync()
  if files:self.add(files)
  else:self.loaded([])
 def change_language(self,code):
  storage.save(language=code)
  for idx,act in enumerate(self.lang.menu().actions()):act.setChecked(i18n.LANGS[idx]==code)
  self.lang.setText(i18n.choose(code,i18n.system).upper())
  QMessageBox.information(self,'FragPrint',local('Язык изменится при следующем запуске.','Language will change on the next launch.','Мова зміниться після перезапуску.'))
 def resizeEvent(self,e):
  super().resizeEvent(e)
  if not hasattr(self,'summary'):return
  self.rail.setFixedWidth(max(318,min(402,self.width()//4)));small=self.width()<1120;self.table.setColumnHidden(6,small);self.table.setColumnWidth(5,100 if small else max(132,self.width()//8));self.table.setColumnWidth(4,92 if small else max(112,self.width()//11))
  self.poster.setFixedHeight(max(84,min((self.rail.width()-36)*9//16,self.height()-566)))
  self.details.setVisible(True);self.summary.setVisible(not small);self.sync();QTimer.singleShot(0,self.centerempty)
 def centerempty(self):self.empty.setGeometry(self.table.viewport().rect())
 def sync(self):
  fps='60 FPS' if self.blur.isChecked() else self.fps.currentText()
  sz=['720p','1080p','4:3 → 16:9',trf('4:3 с полями'),'1440p','4K','4:3'][self.size.currentIndex()]
  self.summary.setText(f'{sz}   ·   {fps}   ·   {self.codec.currentText()}'+('   ·   GPU' if self.gpu.isChecked() else '   ·   CPU'))
  self.entries[0].info(f'{self.mode.currentText()}   ·   {self.rate.text()}')
  self.entries[1].info((local('Чистый HUD','Clean HUD','Чистий HUD') if self.hud.currentIndex()==3 else self.hud.currentText())+'   ·   '+self.hand.currentText())
  samples=max(int(c.currentText().split()[0]) for c in (self.fps,self.interp))
  source=trf('Запись') if samples==int(self.fps.currentText().split()[0]) else 'SVP'
  self.entries[2].info(f'{source} {samples} → 60   ·   {self.amount.text()}' if self.blur.isChecked() else trf('Выключено'))
  self.entries[3].info(f"{self.opts['pre'].value():g}{trf(' с до   ·   ')}{self.opts['post'].value():g}{trf(' с после')}"+(trf('   ·   Авто') if self.opts['smart'].isChecked() else ''))
  self.tune.setVisible(self.isbest);self.skinbtn.setEnabled(bool(self.player.currentData()))
  self.library.setText(f"{trf('Демки (')}{len(self.matches)})")
  self.player.setToolTip(str(self.player.currentData() or trf('Выбери игрока')))
  self.filters.total.setText(f"{trf('Найдено: ')}{len(self.rows)}")
  o=self.options();n=sum(o[k]!=self.defaults[k] for k in ['min','max','gap','span','clutch','hs','distance','win','pistol','side','weapons'])+len(o['tags'])
  self.filt.setText(trf('Фильтры')+(f' ({n})' if n else ''))
 def resetfilters(self):
  self.refreshing=True
  for k,c in self.opts.items():
   if k in ['pre','post','smart']:continue
   if isinstance(c,QComboBox):c.setCurrentIndex(0)
   elif isinstance(c,QCheckBox):c.setChecked(False)
   else:c.setValue(self.defaults[k])
  for c in self.tags.values():c.setChecked(False)
  self.weapons.clear();self.refreshing=False;self.refresh()
 def manage(self):
  if not self.matches:self.pick();return
  d=QDialog(self);d.setWindowTitle(trf('Загруженные демки'));d.resize(610,340);l=QVBoxLayout(d);lst=QListWidget();l.addWidget(lst)
  for m in self.matches:
   item=QListWidgetItem(m['map']+'     '+Path(m['source']).name);item.setToolTip(m['source']);lst.addItem(item)
  lst.setCurrentRow(0)
  def remove():
   if lst.currentRow()<0:return
   self.matches.pop(lst.currentRow());self.loaded([]);d.accept()
  h=row(l);button(h,trf('Добавить…'),lambda:(d.accept(),self.pick()),'plus');button(h,trf('Убрать из списка'),remove);button(h,trf('Очистить список'),lambda:(self.clear(),d.accept()));h.addStretch();button(h,trf('Готово'),d.accept,None,'accent')
  d.exec()
 def context(self,pos):
  i=self.table.rowAt(pos.y())
  if i<0:return
  self.table.selectRow(i);m=QMenu(self)
  m.addAction(trf('Открыть запись'),self.preview);m.addAction(trf('Изменить границы…'),lambda:self.editrow(i,8));m.addAction(trf('Настройки игрока'),self.showpov)
  m.addSeparator()
  for j,title in [(3,trf('Показать тики')),(6,trf('Показать серию')),(8,trf('Показать границы'))]:
   a=m.addAction(title);a.setCheckable(True);a.setChecked(not self.table.isColumnHidden(j));a.toggled.connect(lambda on,j=j:self.table.setColumnHidden(j,not on))
  m.exec(self.table.viewport().mapToGlobal(pos))
 def focusrow(self,*_):
  i=self.table.currentRow();ok=0<=i<len(self.rows);self.trim.setEnabled(ok);self.poster.setEnabled(ok);self.poster.pic=None;self.poster.update()
  self.loadshot.stop();self.previewpath=None
  self.poster.setToolTip('')
  if not ok:self.tick.clear();self.bounds.clear();return
  k=self.rows[i];self.tick.setText(f"{trf('Тик ')}{k['t']}");self.bounds.setText(stamp(k['a'])+' – '+stamp(k['b']));self.loadshot.start(140)
 def findclip(self,k):
  for p in sorted((ROOT/'cache').glob(f"POV_*_{hud_cache_tag(self.hud.currentIndex())}_*/{k['key']}/{k['id']}/*.mp4"),key=lambda f:f.stat().st_mtime,reverse=True):
   if re.fullmatch(r'\d+_\d+',p.stem):
    a,b=map(int,p.stem.split('_'))
    if a<=k['t']<=b:return p,max(0,(k['t']-a)/64-.08)
 def thumbnail(self):
  i=self.table.currentRow()
  if not 0<=i<len(self.rows):return
  found=self.findclip(self.rows[i])
  if not found:self.poster.setToolTip(trf('Для этого фрага пока нет записи с выбранным HUD'));return
  f,at=found;self.previewpath=f;self.poster.setToolTip(trf('Открыть последнюю запись из кэша\n')+str(f))
  proc=QProcess(self);self.posterJob=proc
  def ready(*_):
   if self.posterJob is proc and self.previewpath==f:
    pix=QPixmap()
    if pix.loadFromData(bytes(proc.readAllStandardOutput())):self.poster.pic=pix;self.poster.update()
   proc.deleteLater()
  proc.finished.connect(ready)
  proc.start(str(FF),['-v','error','-ss',str(at),'-i',str(f),'-vf','scale=560:-2','-frames:v','1','-f','image2pipe','-c:v','mjpeg','-'])
 def activity(self,on):
  self.only.setEnabled(not on);self.busy=on;self.abort.setVisible(on);self.abort.setEnabled(on);self.go.setVisible(not on);self.progress.setVisible(on);self.progress.setRange(0,0)
  if on:self.resultbtn.hide()
  for x in [self.space,self.rail,self.library,self.tools,self.filesbtn,self.addbtn]:x.setEnabled(not on)
  if not on:self.count();self.focusrow()
 def message(self,s):
  self.status.setText(s)
  m=re.search(r'(\d+)/(\d+)',s)
  if m:self.progress.setRange(0,int(m[2]));self.progress.setValue(int(m[1]))

