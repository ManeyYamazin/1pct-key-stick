@echo off
setlocal enabledelayedexpansion
title 1%% Key Stick (CH552G) Batch Flasher [FW v1.1]

pushd "%~dp0" >nul
set "HEX_FILE=keystick_fw_v1.1.hex"

if not exist "%HEX_FILE%" (
    echo [ERROR] Firmware HEX not found: %HEX_FILE%
    popd >nul
    pause
    exit /b 1
)

set "FLASH_TOOL="
for /d %%D in ("%LOCALAPPDATA%\Arduino15\packages\CH55xDuino\tools\MCS51Tools\*") do (
    if exist "%%~fD\win\vnproch55x.exe" (
        set "FLASH_TOOL=%%~fD\win\vnproch55x.exe"
    )
)

if "!FLASH_TOOL!"=="" (
    echo [ERROR] vnproch55x.exe not found. Please install ch55xduino in Arduino IDE.
    popd >nul
    pause
    exit /b 1
)

echo ============================================================
echo   1%% Key Stick (CH552G) Batch Flasher [FW v1.1]
echo ============================================================
echo   HEX  : %HEX_FILE%
echo   TOOL : !FLASH_TOOL!
echo.
echo   * Blank board   : Plug into USB (auto-flashes immediately)
echo   * Flashed board : Hold SW1 while plugging into USB
echo   * Exit          : Close window or press Ctrl+C
echo ============================================================
echo.

if /i "%~1"=="--check" (
    echo [CHECK OK] Ready to flash!
    popd >nul
    exit /b 0
)

set /a COUNT=0

:LOOP
set /a NEXT=COUNT+1
echo [Board #!NEXT!] Waiting for CH552G Bootloader (4348:55E0)...
"!FLASH_TOOL!" -r 60 -t CH552 -c 3 "%HEX_FILE%"

if !errorlevel! equ 0 (
    set /a COUNT+=1
    echo.
    echo ------------------------------------------------------------
    echo   [OK] Board #!COUNT! FLASH ^& VERIFY COMPLETE!
    echo        Unplug and insert the next board...
    echo ------------------------------------------------------------
    echo.
    powershell -NoProfile -Command "[console]::beep(1200,150); [console]::beep(1600,200)" >nul 2>&1
    timeout /t 2 /nobreak >nul
) else (
    echo [Waiting] Timeout - continuing to wait for next board...
)

goto LOOP