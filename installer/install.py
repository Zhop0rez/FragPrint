"""Install pinned upstream packages into a private, staged Windows directory."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'downloads'
TOOLS = ROOT / 'tools'
RUNTIME = ROOT / 'runtime/Scripts'


def fetch(entry):
    name, url, expected = entry
    file = CACHE / name
    for attempt in range(3):
        try:
            if not file.exists():
                with urllib.request.urlopen(url, timeout=90) as response, file.open('wb') as stream:
                    shutil.copyfileobj(response, stream)
            with file.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                    raise ValueError(f'{name}: SHA-256 mismatch')
            print(name, flush=True)
            return name, file
        except (ValueError, OSError):
            file.unlink(missing_ok=True)
            if attempt == 2:
                raise


def extract(file, folder):
    with zipfile.ZipFile(file) as archive:
        archive.extractall(folder)


def install():
    CACHE.mkdir(exist_ok=True)
    os.environ.update(TEMP=str(CACHE), TMP=str(CACHE), PYTHONUTF8='1')
    entries = json.loads((ROOT / 'sources.json').read_text('utf8'))[1:]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        files = dict(pool.map(fetch, entries))
    print('Python + FFmpeg', flush=True)
    for name, url, _ in entries:
        if url.endswith('.whl'):
            extract(files[name], RUNTIME / 'packages')
    extract(files['hlae'], TOOLS / 'hlae')
    extract(files['node'], TOOLS / 'node')
    with tarfile.open(files['cross']) as archive:
        archive.extractall(TOOLS / 'cross', filter='data')
    dt = TOOLS / 'DemoTools2'
    dt.mkdir(exist_ok=True)
    shutil.copyfile(files['skins'], dt / 'DemoTools2.dll')
    headers = ROOT / 'temp/dt'
    headers.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(files['catalog']) as archive:
        for name in ['catalog.gen.h', 'extras.gen.h']:
            (headers / name).write_bytes(archive.read('DemoTools2-2.3/src/' + name))
        (dt / 'LICENSE').write_bytes(archive.read('DemoTools2-2.3/LICENSE'))
    print('VapourSynth + f0e/blur', flush=True)
    extract(files['extract'], CACHE / 'unpack')
    setup = CACHE / 'blur.exe'
    shutil.copyfile(files['blur'], setup)
    subprocess.run([CACHE / 'unpack/innounp.exe', '-x', '-y', '-dblur-lib',
                    setup, r'{app}\lib\*'], cwd=CACHE, stdout=subprocess.DEVNULL, check=True)
    shutil.copytree(CACHE / 'blur-lib/{app}/lib', TOOLS / 'blur/app/lib', dirs_exist_ok=True)
    print('FragPrint', flush=True)
    subprocess.run([sys.executable, '-B', '-X', 'utf8', __file__, '--verify'], check=True)
    shutil.rmtree(headers)
    shutil.rmtree(CACHE)


def verify():
    import skins
    import app
    import capture
    import pov
    import guard
    import readiness
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        skins.build()
    for path in [capture.FF, capture.HL / 'HLAE.exe', capture.HL / 'x64/AfxHookSource2.dll',
                 TOOLS / 'blur/app/lib/vapoursynth/VSPipe.exe']:
        if not path.is_file():
            raise FileNotFoundError(path)
    subprocess.run([capture.FF, '-version'], stdout=subprocess.DEVNULL, check=True)
    subprocess.run([pov.NODE, '-e', "import('./tools/cross/package/dist/index.js')"], cwd=ROOT, check=True)


if __name__ == '__main__':
    if '--verify' in sys.argv:
        verify()
    else:
        install()
