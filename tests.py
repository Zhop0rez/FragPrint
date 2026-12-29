from exporter import *
from unittest.mock import patch
import unittest
class Checks(unittest.TestCase):
 rows=[dict(key='a'*16,id='1'*17,t=43397,a=43365,b=43429,r=1,w='ak47',player='Test',map='de_test',tags=[],victim='test')]
 def test_virtual_display(self):
  import virtual_display as vd
  normal={r'\\.\DISPLAY1':(0,0,1920,1080,True),r'\\.\DISPLAY7':(-1920,0,1920,1080,False)}
  expanded={**normal,r'\\.\DISPLAY8':(1920,0,1920,1080,False)}
  original='Index: 0\n  - Device: '+r'\\.\DISPLAY7'
  both=original+'\nIndex: 1\n  - Device: '+r'\\.\DISPLAY8'
  def operation(*args):
   if args[1]=='add':return 1,'Added a virtual display with index 1.'
   if args[1]=='remove':return 0,'Removed display at index 1.'
   return (1,original) if current.idx is None else (2,both)
  current=vd.VirtualDisplay(lambda x:None,lambda:False)
  current.exe=ROOT/'vdd.exe'
  with patch.object(Path,'is_file',return_value=True),patch.object(vd,'cli',side_effect=operation) as cli,patch.object(vd,'monitors',side_effect=[normal,expanded,expanded]):
   self.assertEqual(current.connect(1440,1080),[1920,0])
   current.close()
   cli.assert_called_with(current.exe,'remove',1)
  self.assertIsNone(current.idx)
  current.idx=1;current.device=r'\\.\DISPLAY9'
  with patch.object(vd,'cli',side_effect=operation) as cli:
   with self.assertRaises(RuntimeError):current.close()
   self.assertEqual(cli.call_count,1)
 def test_vdd_failure_blocks_game(self):
  with patch('render.cachebase',return_value=ROOT/'temp'/('mock_'+uuid.uuid4().hex)),patch('render.game_process',return_value=[]),patch('render.pov.settings',return_value={}),patch('capture.Session.start') as launch,patch('virtual_display.VirtualDisplay.connect',side_effect=RuntimeError('missing')),patch('virtual_display.VirtualDisplay.close') as close:
   with self.assertRaisesRegex(RuntimeError,'missing'):record(self.rows,dict(virtual=True),lambda s:None)
   launch.assert_not_called();close.assert_called_once()
 def test_languages(self):
  import i18n
  for pref,syslang,expected in [('auto','uk-UA','uk'),('auto','ru_RU','ru'),('auto','fr-FR','en'),('en','ru','en')]:
   self.assertEqual(i18n.choose(pref,syslang),expected)
 def test_cleanup_scope(self):
  import tempfile
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp:
   root=Path(tmp).resolve()
   paths=[root/'cache'/('blur_'+'f'*20+'.mp4'),root/'temp/ff1234567890/raw.mp4',root/'output/Highlights.mp4',root/'cache/other.mp4',root/'temp/demo.dem',root/'cache'/('blur_'+'a'*20+'.mp4')]
   for f in paths:
    f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'123')
    if f!=paths[-1]:os.utime(f,(1,1))
   self.assertEqual(storage.purge(7,root),6)
   self.assertEqual([p.exists() for p in paths],[False,False,True,True,True,True])
 def test_export_other_folder(self):
  import tempfile
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp:
   root=Path(tmp);src=root/"Test's clip.mp4"
   ff('-f','lavfi','-i','color=blue:size=160x90:rate=60','-t',1,'-c:v','libx264',src)
   seg=dict(ranges(self.rows)[0],file=str(src))
   folder=root/'Нові записи'
   with patch('storage.output',return_value=folder):
    out=publish([seg,seg],dict(encoder=None,mode='final',silent=True))
   self.assertEqual(out.parent,folder.resolve())
   self.assertEqual(frame_count(out/'Highlights.mp4'),120)
   self.assertTrue(src.exists())
 def test_destination(self):
  import tempfile
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp,patch.object(storage,'PREFS',Path(tmp)/'locations.json'),patch.object(storage,'ROOT',Path(tmp)):
   dest=Path(tmp)/'My videos'
   storage.select_output(dest)
   self.assertEqual(storage.output(),dest.resolve())
   with self.assertRaises(ValueError):storage.select_output(Path(tmp)/'cache')
 def test_av1_probe(self):
  opt=dict(codec='AV1',size=[1440,1080],fps=60,format='mp4')
  choices=[]
  def simulate(*args):
   enc=args[args.index('-c:v')+1];choices.append(enc)
   if enc!='libaom-av1':raise RuntimeError('unavailable')
   args[-1].write_bytes(b'test')
  with patch('exporter.ff',side_effect=simulate):
   self.assertEqual(prepare_export(opt)['encoder'],'libaom-av1')
  self.assertEqual(choices,['av1_nvenc','libsvtav1','libaom-av1'])
  with patch('exporter.ff',side_effect=RuntimeError('unavailable')):
   with self.assertRaisesRegex(RuntimeError,'AV1'):prepare_export(opt)
 def test_guard_and_disk_checks(self):
  import guard,readiness
  from unittest.mock import Mock
  proc=Mock()
  proc.exe.return_value=str(ROOT/'cs2.exe')
  proc.cmdline.return_value=['-afxDisableSteamStorage','-netconport','29000']
  with self.assertRaises(RuntimeError):guard.verify(proc,ROOT/'cs2.exe',29000)
  proc.cmdline.return_value.append('-insecure')
  guard.verify(proc,ROOT/'cs2.exe',29000)
  with self.assertRaises(RuntimeError):guard.verify(proc,ROOT/'cs2.exe',29001)
  with patch('readiness.shutil.disk_usage',return_value=Mock(free=1)), patch('storage.output',return_value=ROOT):
   with self.assertRaises(OSError):
    readiness.check_space(self.rows,dict(mode='final',size=[1920,1080],fps=600,codec='H.264'))
 def test_crash_recovery(self):
  import tempfile,guard
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp,patch.object(storage,'ROOT',Path(tmp)),patch('storage.game',return_value=None):
   folder=Path(tmp)/'temp'/'ff1234567890'
   folder.mkdir(parents=True)
   video=folder/'raw.mp4'
   video.touch()
   other=folder/'keep.mp4'
   other.touch()
   journal=guard.Journal()
   journal.track(folder.name)
   guard.recover()
   self.assertTrue(video.exists())
   journal.path.write_text(json.dumps([os.getpid(),1,[folder.name,'..']]))
   guard.recover()
   self.assertFalse(video.exists())
   self.assertTrue(other.exists())
 def test_safety(self):
  with patch('capture.game_process',return_value=[1]),patch('capture.sp.Popen') as popen:
   with self.assertRaises(RuntimeError):Session().start()
   popen.assert_not_called()
  self.assertEqual(checked(ROOT),ROOT)
 def test_selective_hud(self):
  self.assertEqual(hud_commands(3),('cl_drawhud 1','cl_draw_only_deathnotices 0','cl_drawhud_force_radar -1','cl_drawhud_force_teamid_overhead -1','hidehud 128'))
  for i in range(3):
   self.assertEqual(hud_commands(i)[2:4],('cl_drawhud_force_radar 0','cl_drawhud_force_teamid_overhead 0'))
  self.assertEqual(len({cachebase(dict(hud=i)) for i in range(4)}),4)
 def test_hlae_only(self):
  import tempfile,skins
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp:
   folder=Path(tmp);marker=folder/'DemoTools2-2.3-20261204.step'
   skins.hlae_only(folder)
   self.assertEqual(marker.read_bytes(),b'capture-install\r\n')
   marker.write_bytes(b'aspect')
   skins.hlae_only(folder);skins.hlae_only(folder)
   self.assertEqual(marker.read_bytes().splitlines(),[b'aspect',b'capture-install'])
 def test_final_only(self):
  import tempfile
  with tempfile.TemporaryDirectory(dir=ROOT/'cache') as tmp:
   folder=Path(tmp);src=folder/'test.mp4'
   ff('-f','lavfi','-i','color=black:size=160x90:rate=60','-t',1,'-c:v','libx264',src)
   entries={};track_cache(entries,src)
   seg=ranges(self.rows[:1])[0]
   seg.update(file=str(src),b=seg['a']+64)
   opt=dict(encoder=None,mode='final',cleanup=True,silent=True)
   with self.assertRaises(InterruptedError):publish([seg],opt,folder/'cancel',cancel=lambda:True,created=entries)
   with patch('exporter.verify_final',side_effect=RuntimeError('bad video')):
    with self.assertRaises(RuntimeError):publish([seg],opt,folder/'bad',created=entries)
   self.assertTrue(src.exists())
   publish([seg],dict(opt,cleanup=False),folder/'keep',created=entries)
   self.assertTrue(src.exists())
   out=publish([seg,seg],opt,folder/'final',created=entries)
   self.assertEqual(list(out.iterdir()),[out/'Highlights.mp4'])
   self.assertFalse(src.exists())
 def test_cache(self):
  opts={'size':[1280,720]}
  import tempfile
  rows=[k for k in self.rows if k['t']==43397]
  span=ranges(rows)[0]
  with tempfile.TemporaryDirectory(dir=ROOT/'temp') as tmp, patch('render.cachebase',return_value=Path(tmp)), patch('capture.Session.start',side_effect=AssertionError('unexpected CS2 launch')):
   folder=Path(tmp)/rows[0]['key']/rows[0]['id']
   folder.mkdir(parents=True)
   (folder/f"{span['a']}_{span['b']}.mp4").write_bytes(b'cached')
   result=record(rows,opts,lambda s:None)
   self.assertEqual(len(result),1)
   self.assertTrue(Path(result[0]['file']).is_file())
if __name__=='__main__':unittest.main()
