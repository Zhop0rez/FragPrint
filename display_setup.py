"""Prepare and open the interactive Parsec driver installer."""
import hashlib
import os
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import time
import urllib.request
from zipfile import ZipFile

from native_display import device_path

NAME = 'parsec-vdd-0.45.0.0.exe'
SHA256 = 'e23332448fdaf5aa017cb308db5ef6855fac526a7ded05d80c039404126d5362'
URL = 'https://github.com/nomi-san/parsec-vdd/releases/download/v0.45.1/ParsecVDisplay-v0.45-portable.zip'


def prepare():
    folder = Path(__file__).resolve().parent / 'temp' / 'display-driver'
    folder.mkdir(exist_ok=True, parents=True)
    setup = folder / NAME
    if setup.is_file() and hashlib.sha256(setup.read_bytes()).hexdigest() == SHA256:
        return setup
    with urllib.request.urlopen(URL, timeout=45) as response:
        with ZipFile(BytesIO(response.read())) as archive:
            data = archive.read(NAME)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Parsec installer checksum mismatch')
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as output:
        output.write(data)
    Path(output.name).replace(setup)
    return setup


if __name__ == '__main__':
    try:
        os.startfile(prepare())
        for _ in range(300):
            if device_path():
                break
            time.sleep(1)
        else:
            raise RuntimeError('Parsec VDD: installation incomplete.')
    except Exception as error:
        sys.stderr.buffer.write(str(error).encode('utf8','replace'))
        sys.exit(1)
