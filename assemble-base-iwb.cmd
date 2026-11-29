@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "image=Arctic-Builder-Base-IWB.img.zst"
if exist "%image%" (
    echo Output already exists: %image%
    exit /b 1
)

for %%P in (01 02 03) do (
    if not exist "%image%.part%%P" (
        echo Missing file: %image%.part%%P
        exit /b 1
    )
)

copy /-y /b "%image%.part01"+"%image%.part02"+"%image%.part03" "%image%" || exit /b 1
certutil -hashfile "%image%" SHA256
