<#
.SYNOPSIS
Rebuilds Arctic-Image-Builder-Combined.exe from source.

.DESCRIPTION
Requires Python 3.12, PyInstaller 6.13, zstandard 0.25 and the base image
Arctic-Builder-Base.img.zst next to the bundled executable (see -Bundle).
pyfatfs is installed locally into build\deps by this script when missing.
#>
param(
    [string]$Bundle = (Join-Path $env:USERPROFILE 'Downloads\Arctic-Image-Builder')
)

$ErrorActionPreference = 'Stop'

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $here
$source = Join-Path $repo 'src\arctic-builder.py'
$presets = Join-Path $repo 'presets'
$dist = Join-Path $repo 'build\dist'
$work = Join-Path $repo 'build\work'
$deps = Join-Path $repo 'build\deps'
$template = Join-Path $Bundle 'Arctic-Builder-Base.img.zst'

foreach ($file in @($source,
        (Join-Path $presets 'Minecraft-26.3-Fabric-Clean.zip'),
        (Join-Path $presets 'Arctic-FPS-26.3-Fabric.zip'),
        $template)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Required file is missing: $file"
    }
}

New-Item -ItemType Directory -Force -Path $dist, $work | Out-Null
if (-not (Test-Path -LiteralPath (Join-Path $deps 'pyfatfs\PyFatFS.py') -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $deps 'pkg_resources\__init__.py') -PathType Leaf)) {
    New-Item -ItemType Directory -Force -Path $deps | Out-Null
    & python -m pip install --disable-pip-version-check --upgrade --target $deps pyfatfs==1.1.0 'setuptools<81'
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the pyfatfs build dependency.' }
}

& python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name Arctic-Image-Builder-Combined `
    --paths $deps `
    --add-data "$presets;presets" `
    --distpath $dist --workpath $work --specpath $work $source
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

$built = Join-Path $dist 'Arctic-Image-Builder-Combined.exe'
$delivery = Join-Path $Bundle 'Arctic-Image-Builder-Combined.exe'
try {
    Copy-Item -LiteralPath $built -Destination $delivery -Force
} catch [System.IO.IOException] {
    # Windows locks a running .exe. Keep the new build under a different name.
    $delivery = Join-Path $Bundle 'Arctic-Image-Builder-Combined-arch.exe'
    Copy-Item -LiteralPath $built -Destination $delivery -Force
    Write-Warning "The old executable is running; new build saved as $delivery"
}

$hash = (Get-FileHash -LiteralPath $built -Algorithm SHA256).Hash.ToLower()
Set-Content -LiteralPath "$delivery.sha256" -Value "$hash  $(Split-Path -Leaf $delivery)" -Encoding ascii
Write-Host "Built: $delivery"
Write-Host "SHA256: $hash"
