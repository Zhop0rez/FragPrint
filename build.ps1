param([switch]$LauncherOnly)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TMP=$env:TEMP=Join-Path $PSScriptRoot 'temp'
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
if (!$LauncherOnly) {
    $env:PIP_CACHE_DIR=Join-Path $env:TEMP 'pip'
    py -3.14 -m venv runtime
    if ($LASTEXITCODE) {throw 'Python 3.14 x64 is required.'}
    & .\runtime\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE) {throw 'Dependency installation failed.'}
}
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $compiler /nologo /target:winexe /reference:System.Windows.Forms.dll /win32icon:tools\fragprint.ico /out:FragPrint.exe Launcher.cs
if ($LASTEXITCODE) {throw 'Could not build the launcher.'}
Write-Output 'FragPrint.exe is ready.'
