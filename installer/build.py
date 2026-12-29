from pathlib import Path
import hashlib
import json
import os
import subprocess
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[1]
os.chdir(root)
build = root / 'temp/setup'
build.mkdir(parents=True, exist_ok=True)
os.environ['TMP'] = os.environ['TEMP'] = str(build)
compiler = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
flags = [compiler, '/nologo','/codepage:65001', '/target:winexe', '/win32icon:tools/fragprint.ico', '/reference:System.Windows.Forms.dll']
subprocess.run([*flags, '/out:temp/setup/FragPrint.exe', 'Launcher.cs'], check=True)
_, url, sha = json.loads(Path('installer/sources.json').read_text())[0]
python = build / 'python.zip'
if not python.exists():
    urllib.request.urlretrieve(url, python)
if hashlib.sha256(python.read_bytes()).hexdigest() != sha:
    raise ValueError('Embedded Python SHA-256 mismatch')
with zipfile.ZipFile(build / 'payload.zip', 'w', zipfile.ZIP_DEFLATED) as payload:
    with zipfile.ZipFile(python) as runtime:
        for name in runtime.namelist():
            data = runtime.read(name)
            if name.endswith('._pth'):
                data = b'python314.zip\n.\npackages\n../../.\nimport site\n'
            payload.writestr('runtime/Scripts/' + name, data)
    payload.write(build / 'FragPrint.exe', 'FragPrint.exe')
    for name in 'install.py sources.json'.split():
        payload.write('installer/' + name, name)
    modules = ('app best capture dialogs engine exporter i18n motion pov render skins storage studio '
               'virtual_display native_display display_setup readiness guard').split()
    files = [name + '.py' for name in modules] + [
        'translations.json', 'start.pyw', 'tools/fragprint.ico', 'tools/blur/app/lib/fragprint.vpy',
        'THIRD_PARTY.md', 'LICENSE', 'README.md', 'docs/start.png',
    ]
    source = root / 'FragPrint-public-source.zip'
    with zipfile.ZipFile(source, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            payload.write(name)
            archive.write(name)
        for name in ['.gitignore', 'Launcher.cs', 'README.txt', 'build.ps1', 'requirements.txt',
                     'tests.py', 'installer/Setup.cs', 'installer/build.py', 'installer/install.py',
                     'installer/sources.json']:
            archive.write(name)
    payload.write(source, source.name)
subprocess.run([*flags,'/reference:Microsoft.CSharp.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll',
                '/reference:System.IO.Compression.FileSystem.dll','/resource:temp/setup/payload.zip,payload',
                '/out:FragPrint-Setup.exe',r'installer\Setup.cs'],check=True)

