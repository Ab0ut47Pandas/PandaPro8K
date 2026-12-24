param(
    [string]$Python = "python",
    [string]$Name = "PandaPro8K-Studio-v0.5.1-preview-win-x64",
    [switch]$FolderOnly
)
$ErrorActionPreference = "Stop"
if ($Name -notmatch '^[A-Za-z0-9][A-Za-z0-9_.-]*$') { throw "Invalid output name" }
$base = Split-Path $PSScriptRoot -Parent
$root = Split-Path (Split-Path $base -Parent) -Parent
$dist = Join-Path $root "artifacts\$Name"
$temp = Join-Path $root "build\studio"
$tools = Join-Path $base "tools"
$zip = "$dist.zip"
$exe = "PandaPro8K-Studio"
if ((Test-Path -LiteralPath $dist) -or (Test-Path -LiteralPath $zip)) {
    throw "Build already exists. Use -Name to choose a new output folder."
}
& $Python -c "import sys, struct, PyInstaller, tkinter; sys.exit(0 if sys.platform == 'win32' and struct.calcsize('P') == 8 else 1)"
if ($LASTEXITCODE) { throw "Use Windows x64 Python with PyInstaller and Tk." }
& $Python -m unittest discover -s $PSScriptRoot -v
if ($LASTEXITCODE) { throw "Tests failed." }
$runtime = & $Python -c "import sys; print(sys.base_prefix)"
$copying = & $Python -c "import importlib.metadata as m; print(next(f.locate() for f in m.files('pyinstaller') if f.name == 'COPYING.txt'))"
New-Item -ItemType Directory -Path $dist | Out-Null
New-Item -ItemType Directory -Path $temp -Force | Out-Null
$buildArgs = @(
    '--onefile', '--windowed', '--noupx', '--noconfirm', '--log-level', 'WARN', '--name', $exe,
    '--paths', $tools, '--paths', $PSScriptRoot, '--specpath', $temp, '--workpath', "$temp\work",
    '--distpath', $dist, '--icon', "$PSScriptRoot\data\studio.ico",
    '--add-data', "$tools\flash_firmware.js:tools",
    '--add-data', "$base\patches\controller.json:patches",
    '--add-data', "$base\patches\receiver.json:patches",
    '--add-data', "$PSScriptRoot\data:data", "$PSScriptRoot\studio.py"
)
& $Python -m PyInstaller @buildArgs
if ($LASTEXITCODE) { throw "Executable build failed." }
Copy-Item -LiteralPath "$root\LICENSE","$base\NOTICE.md","$PSScriptRoot\README.md" -Destination $dist
Copy-Item -LiteralPath "$runtime\LICENSE.txt" -Destination "$dist\Python-license.txt"
Copy-Item -LiteralPath "$runtime\tcl\tk8.6\license.terms" -Destination "$dist\Tk-license.txt"
Copy-Item -LiteralPath $copying -Destination "$dist\PyInstaller-license.txt"
$hash = (Get-FileHash -LiteralPath "$dist\$exe.exe" -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $exe.exe" | Set-Content -LiteralPath "$dist\SHA256SUMS.txt" -Encoding ascii
if ($FolderOnly) {
    Get-FileHash -LiteralPath "$dist\$exe.exe"
} else {
    Compress-Archive -LiteralPath $dist -DestinationPath $zip -CompressionLevel Optimal
    Get-FileHash -LiteralPath $zip
}
