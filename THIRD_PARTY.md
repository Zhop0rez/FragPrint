# FragPrint for Windows x64

The setup executable contains the FragPrint source, launcher, artwork and the Python 3.14.4 embedded distribution. Python's license and notices are in runtime/Scripts/LICENSE.txt. [Python source and license](https://www.python.org/downloads/release/python-3144/).

Setup retrieves the following upstream packages directly. sources.json records the URLs, versions and SHA-256 hashes. Preserve upstream licenses when copying an installation.

| Component | Terms and source |
| --- | --- |
| HLAE 2.194.0 | [MIT and bundled third-party notices](https://github.com/advancedfx/advancedfx/tree/v2.194.0), see tools/hlae/readme.txt and LICENSES |
| DemoTools2 2.3 | [MIT](https://github.com/janglijoshi/DemoTools2/tree/V2.3), see tools/DemoTools2/LICENSE |
| Node.js 22.22.0 and csgo-sharecode 7.0.1 | [Node.js, MIT and bundled notices](https://github.com/nodejs/node/tree/v22.22.0), [sharecode, MIT](https://www.npmjs.com/package/csgo-sharecode) |
| f0e/blur 2.45 | [GPL v3](https://github.com/f0e/blur/tree/v2.45). The VapourSynth script imports blur. The FragPrint adapter uses GPL-3.0-only. SVP, VapourSynth and other bundled libraries have separate terms. |
| InnoUnpacker | [GPL v3](https://github.com/jrathlev/InnoUnpacker-Windows-GUI), used temporarily for extraction |
| FFmpeg | [Build-dependent licenses](https://ffmpeg.org/legal.html). The pinned Windows x64 binary reports GPL v3 or later via ffmpeg -L. |
| PySide6 Essentials and Shiboken | [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html), LGPL v3 or GPL. These remain replaceable in runtime/Scripts/packages. |
| Parsec VDD | [Proprietary driver](https://parsec.app/terms). Optional separate installation through Camera. |
| CS2 and Steam | Installed separately by the user. Valve assets and demos are excluded. |

Python wheel metadata and notices are under runtime/Scripts/packages/*.dist-info. MIT packages include demoparser2, Polars, comtypes and pycaw. BSD-family packages include colorama, NumPy, pandas, psutil, python-dateutil, imageio-ffmpeg and zstandard. PyArrow and tzdata use Apache 2.0. tqdm includes MPL 2.0 and MIT material.

Distribute the setup executable separately from installed third-party components. Review downstream codec, SVP and Qt obligations before distributing a repacked offline edition. Original FragPrint code is released under [GPL-3.0-only](LICENSE).

## Parsec display interface

The Windows adapter in native_display.py references the [parsec-vdd interface header](https://github.com/nomi-san/parsec-vdd/blob/main/core/parsec-vdd.h). Its file-specific notice follows.

```text
/*
 * Copyright (c) 2023, Nguyen Duy <wuuyi123@gmail.com> All rights reserved.
 * GitHub repo: https://github.com/nomi-san/parsec-vdd/
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 *   * Redistributions of source code must retain the above copyright notice,
 *     this list of conditions and the following disclaimer.
 *   * Redistributions in binary form must reproduce the above copyright
 *     notice, this list of conditions and the following disclaimer in the
 *     documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
 * AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE
 * LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
 * CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 * ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 *
 */
```
