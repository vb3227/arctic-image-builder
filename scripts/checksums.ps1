<#
.SYNOPSIS
Writes .sha256 sidecar files for release assets in the bundle folder.
#>
param(
    [string]$Bundle = (Join-Path $env:USERPROFILE 'Downloads\Arctic-Image-Builder')
)

$ErrorActionPreference = 'Stop'
Get-ChildItem -LiteralPath $Bundle -File |
    Where-Object { $_.Extension -ne '.sha256' } |
    ForEach-Object {
        $hash = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()
        $line = "$hash  $($_.Name)"
        Set-Content -LiteralPath "$($_.FullName).sha256" -Value $line -Encoding ascii
        Write-Host $line
    }
