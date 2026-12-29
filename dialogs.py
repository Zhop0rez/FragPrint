from i18n import trf,local
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from best import DEFAULT
from skins import catalog
import copy
def buttons(d,layout):
 b=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
 b.button(QDialogButtonBox.Ok).setText(trf('Сохранить'));b.button(QDialogButtonBox.Ok).setObjectName('accent');b.button(QDialogButtonBox.Cancel).setText(trf('Отмена'))
 b.accepted.connect(d.accept);b.rejected.connect(d.reject);layout.addWidget(b)
def rules(parent,values):
 d=QDialog(parent);d.setWindowTitle(trf('Лучшие моменты   /   правила'));d.resize(520,510)
 layout=QVBoxLayout(d);layout.addWidget(QLabel(trf('Включать эпизод, если выполнено хотя бы одно условие')))
 fields={};tags={}
 for key,title,n,unit,low,high in [
 ('double',trf('Два фрага за'),'seconds',trf(' с'),.25,45),('multi',trf('За раунд от'),'minimum',' K',2,10),
 ('clutch',trf('Клатч от 1 против'),'versus','',1,5),('one',trf('Вантап • тишина до и после'),'pause',trf(' с'),.1,2),('transfer',trf('Перенос спрея за'),'transfer_s',trf(' с'),.1,3)]:
  row=QHBoxLayout();layout.addLayout(row);c=QCheckBox(title);fields[key]=c;row.addWidget(c);row.addStretch()
  spin=QSpinBox() if isinstance(low,int) else QDoubleSpinBox();spin.setRange(low,high);spin.setSuffix(unit);spin.setMinimumWidth(118)
  if isinstance(low,float):spin.setSingleStep(.05)
  fields[n]=spin;row.addWidget(spin);c.toggled.connect(spin.setEnabled)
  if key=='clutch':
   fields['win']=QCheckBox(trf('Только выигранные клатчи'));layout.addWidget(fields['win']);c.toggled.connect(fields['win'].setEnabled)
 grid=QGridLayout();layout.addLayout(grid)
 for i,(tag,label) in enumerate([('No scope',trf('Без зума')),('Wallbang',trf('Прострел')),('Smoke',trf('Сквозь дым')),('Knife',trf('Нож')),('HE','HE'),('Fire',trf('Огонь')),('Zeus','Zeus'),('Jump',trf('В прыжке')),('Blind',trf('Ослеплён')),('Airshot',trf('В воздухе')),('Collateral',trf('Коллатерал'))]):
  tags[tag]=QCheckBox(label);grid.addWidget(tags[tag],i//3,i%3)
 for k,t in [('head',trf('Любой хедшот')),('normal',trf('Любое убийство без хедшота'))]:
  fields[k]=QCheckBox(t);layout.addWidget(fields[k])
 def load(o):
  for key,c in fields.items():
   if isinstance(c,QCheckBox):c.setChecked(o[key]);c.toggled.emit(o[key])
   else:c.setValue(o[key])
  for tag,c in tags.items():c.setChecked(tag in o['extra'])
 reset=QPushButton(trf('Вернуть исходные правила'));reset.clicked.connect(lambda:load(DEFAULT));layout.addWidget(reset)
 load({**DEFAULT,**values});buttons(d,layout)
 if d.exec():return dict({key:c.isChecked() if isinstance(c,QCheckBox) else c.value() for key,c in fields.items()},extra=[tag for tag,c in tags.items() if c.isChecked()])
class Loadout(QDialog):
 def __init__(self,parent,owner,items):
  super().__init__(parent);self.setWindowTitle(trf('Скины POV'));self.resize(790,600)
  self.items=copy.deepcopy(items);self.data=catalog();v=QVBoxLayout(self)
  v.setContentsMargins(22,18,22,18);v.setSpacing(10)
  head=QHBoxLayout();v.addLayout(head);title=QLabel(trf('Набор   /   ')+owner);title.setObjectName('sub');head.addWidget(title);head.addStretch();head.addWidget(QLabel(trf('Локальная демка   ·   -insecure')))
  note=QLabel(trf('Скины применяются к оружию выбранного игрока. Поднятое чужое оружие может сохранить исходный скин.'));note.setWordWrap(True);v.addWidget(note)
  note.setObjectName('muted')
  self.list=QListWidget();v.addWidget(self.list,1)
  self.empty=QLabel(trf('Набор пуст. Выбери предмет и окраску ниже.'));self.empty.setObjectName('muted');self.empty.setAlignment(Qt.AlignCenter);v.addWidget(self.empty,1)
  def line():
   h=QHBoxLayout();v.addLayout(h);return h
  def pick(h,values):
   c=QComboBox();c.setMinimumWidth(110);c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);h.addWidget(c,1)
   for label,id in values:c.addItem(label,id)
   return c
  def spin(h,label,a,b,initial):
   h.addWidget(QLabel(label));c=QSpinBox() if isinstance(a,int) else QDoubleSpinBox()
   if isinstance(a,float):c.setDecimals(5);c.setSingleStep(.01)
   c.setRange(a,b);c.setValue(initial);h.addWidget(c);return c
  def labels(*names):
   h=line()
   for name in names:
    c=QLabel(name);c.setObjectName('muted');h.addWidget(c,1)
  labels(trf('Сторона'),trf('Категория'),trf('Предмет'),trf('Окраска'))
  h=line();self.side=pick(h,[(trf('Обе стороны'),'*'),('T','T'),('CT','CT')]);self.cat=pick(h,[(s,i) for i,s in enumerate([trf('Пистолеты'),trf('Винтовки'),trf('Снайперские'),trf('ПП'),trf('Тяжёлое'),trf('Ножи'),trf('Перчатки'),trf('Агенты')])])
  self.weapon=pick(h,[]);self.finish=pick(h,[])
  h=line();self.wear=spin(h,trf('Износ'),0.,1.,.07);self.seed=spin(h,'Seed',0,1000,0);self.st=spin(h,'StatTrak',-1,999999,-1);self.st.setSpecialValueText(trf('Выкл.'))
  self.name=QLineEdit();self.name.setPlaceholderText(trf('Имя предмета'));h.addWidget(self.name)
  labels(trf('Слот наклейки'),trf('Наклейка или поиск'),trf('Брелок'))
  h=line();self.slot=pick(h,[(f"{trf('Слот ')}{i + 1}",i) for i in range(5)]);self.slots=[0]*5
  self.sticker=pick(h,[(trf('Без наклейки'),0)]+[(s,int(k)) for k,s in self.data['stickers'].items()]);self.sticker.setEditable(True)
  self.sticker.completer().setFilterMode(Qt.MatchContains)
  self.charm=pick(h,[(trf('Без брелока'),0)]+[(s,int(k)) for k,s in self.data['charms'].items()])
  self.slot.currentIndexChanged.connect(lambda i:self.sticker.setCurrentIndex(self.sticker.findData(self.slots[i])))
  self.sticker.currentIndexChanged.connect(lambda i:self.slots.__setitem__(self.slot.currentIndex(),self.sticker.currentData() or 0))
  h=line()
  for name,fn in [(trf('Добавить / заменить'),self.add),(trf('Удалить выбранное'),self.remove),(trf('Очистить'),self.clear)]:
   b=QPushButton(name);b.setAutoDefault(False);h.addWidget(b);b.clicked.connect(fn)
   if name.startswith(trf('Удалить')):self.removeBtn=b
   if name==trf('Очистить'):self.clearBtn=b
  self.cat.currentIndexChanged.connect(self.change);self.weapon.currentIndexChanged.connect(self.finishes);self.finish.currentIndexChanged.connect(self.limit);self.cat.setCurrentIndex(1)
  self.pending=False;self.cleared=False
  self.hint=QLabel();self.hint.setObjectName('hint');self.hint.setWordWrap(True);v.addWidget(self.hint)
  self.list.currentRowChanged.connect(lambda i:self.removeBtn.setEnabled(i>=0))
  for c in (self.side,self.cat,self.weapon,self.finish,self.charm,self.sticker):
   c.currentIndexChanged.connect(self.changed)
  for c in (self.wear,self.seed,self.st):c.valueChanged.connect(self.changed)
  self.name.textChanged.connect(self.changed)
  self.redraw();buttons(self,v)
 def changed(self,*_):
  self.pending=True;self.summary()
 def summary(self):
  label=self.weapon.currentText()
  if self.finish.currentText():label+=' | '+self.finish.currentText()
  self.hint.setText(f"{trf('В наборе: ')}{len(self.items)}   •   "+(trf('При сохранении добавится ')+label if self.pending else trf('Для нескольких предметов нажимай «Добавить / заменить»')))
 def accept(self):
  if self.pending:self.add()
  if self.pending:
   self.hint.setText(trf('Выбери предмет и окраску'));return
  if not self.items and self.list.count()==0 and not self.cleared:
   self.hint.setText(trf('Набор пуст. Выбери скин или нажми «Добавить / заменить».'));return
  super().accept()
 def change(self,*a):
  self.weapon.clear();cat=self.cat.currentIndex()
  if cat==7:
   for model,(name,t) in self.data['agents'].items():self.weapon.addItem(('T  ' if t==2 else 'CT  ')+name,model)
  else:
   for id,(name,group,paints) in self.data['weapons'].items():
    if group==cat and paints:self.weapon.addItem(name,id)
  self.finishes()
 def finishes(self,*a):
  self.finish.clear();id=self.weapon.currentData()
  if id in self.data['weapons']:
   for p in sorted(self.data['weapons'][id][2]):self.finish.addItem(p[0],p)
 def limit(self,*a):
  p=self.finish.currentData()
  if p:self.wear.setRange(p[2],p[3])
 def add(self):
  id=self.weapon.currentData();p=self.finish.currentData();side=self.side.currentData();group=self.cat.currentIndex()
  if group==7:
   side='T' if self.data['agents'][id][1]==2 else 'CT';item=dict(agent=id,side=side,label=self.weapon.currentText());key='agent'
  elif p:
   item=dict(id=int(id),paint=p[1],side=side,wear=self.wear.value(),seed=self.seed.value(),st=self.st.value(),stickers=self.slots[:],charm=self.charm.currentData(),title=self.name.text(),label=self.weapon.currentText()+' | '+p[0]);key=str(id) if group<5 else 'type'+str(group)
  else:return
  item['key']=key
  self.items=[x for x in self.items if (x['key'],x['side'])!=(key,side)]+[item];self.redraw()
 def redraw(self):
  self.pending=False;self.summary();self.list.clear();self.list.setVisible(bool(self.items));self.empty.setVisible(not self.items);self.clearBtn.setEnabled(bool(self.items));self.removeBtn.setEnabled(False)
  for x in self.items:self.list.addItem((trf('Обе стороны') if x['side']=='*' else x['side'])+'    '+x['label']+(f"    •    {x['wear']:.5f}   /   {x['seed']}" if 'wear' in x else ''))
 def remove(self):
  i=self.list.currentRow()
  if i>=0:self.items.pop(i);self.cleared=True;self.redraw()
 def clear(self):self.items=[];self.cleared=True;self.redraw()
