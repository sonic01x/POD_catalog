@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
title PoD Catalog v2.0 — FINAL BUILD

echo.
echo ?????????????????????????????????????????????????????????????
echo ?
echo          PoD CATALOG — ФИНАЛЬНАЯ СБОРКА v2.0                 ?
echo ?????????????????????????????????????????????????????????????
echo.

set "NAME=PoD_Catalog"
set "ICON=book_icon.ico"
set "MAIN=main.pyw"
set "EXCEL=characters.xlsx"
set "FONT=Vinque Rg.ttf"
set "TRAIT_BONUSES=trait_bonuses.py"
set "TRAITS_DIR=traits"
set "PORTRAITS_DIR=portraits"
set "DNA_DIR=dna"
set "UPX_PATH=C:\Program Files\upx"
set "ZIP_PATH=C:\Program Files\7-Zip\7z.exe"

:: Очистка
echo [1/5] Очистка старых файлов...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
rmdir /s /q __pycache__ 2>nul
del /q "%NAME%.spec" 2>nul
rmdir /s /q "%NAME%_Portable" 2>nul
del /q "%NAME%_v2.0.zip" 2>nul

:: Сборка
echo.
echo [2/5] Запуск PyInstaller...
if exist "%UPX_PATH%\upx.exe" (
    echo     UPX найден — максимальное сжатие включено
    pyinstaller --noconfirm --clean --onefile --windowed ^
        --icon="%ICON%" ^
        --name="%NAME%" ^
        --add-data "%EXCEL%;." ^
        --add-data "%FONT%;." ^
        --add-data "%TRAIT_BONUSES%;." ^
        --add-data "%TRAITS_DIR%;traits" ^
        --add-data "%PORTRAITS_DIR%;portraits" ^
        --add-data "%DNA_DIR%;dna" ^
        --upx-dir="%UPX_PATH%" ^
        "%MAIN%" > build_log.txt 2>&1
) else (
    echo     UPX не найден — сборка без сжатия
    pyinstaller --noconfirm --clean --onefile --windowed ^
        --icon="%ICON%" ^
        --name="%NAME%" ^
        --add-data "%EXCEL%;." ^
        --add-data "%FONT%;." ^
        --add-data "%TRAIT_BONUSES%;." ^
        --add-data "%TRAITS_DIR%;traits" ^
        --add-data "%PORTRAITS_DIR%;portraits" ^
        --add-data "%DNA_DIR%;dna" ^
        "%MAIN%" > build_log.txt 2>&1
)

:: Проверка успеха
if not exist "dist\%NAME%.exe" (
    echo.
    echo ОШИБКА! PyInstaller не смог собрать exe
    echo Смотри build_log.txt
    powershell -c "[console]::beep(200,1000)"
    pause
    exit /b 1
)

:: Портативная папка
echo.
echo [3/5] Создание портативной версии...
mkdir "%NAME%_Portable" >nul 2>&1
copy /y "dist\%NAME%.exe" "%NAME%_Portable\" >nul
copy /y "%EXCEL%" "%NAME%_Portable\" >nul
copy /y "%FONT%" "%NAME%_Portable\" >nul
copy /y "%TRAIT_BONUSES%" "%NAME%_Portable\" >nul
xcopy /s /e /q /y "%TRAITS_DIR%"    "%NAME%_Portable\traits\"    >nul
xcopy /s /e /q /y "%PORTRAITS_DIR%" "%NAME%_Portable\portraits\" >nul
xcopy /s /e /q /y "%DNA_DIR%"       "%NAME%_Portable\dna\"       >nul

:: Архив
echo.
echo [4/5] Создание ZIP-архива...
if exist "%ZIP_PATH%" (
    "%ZIP_PATH%" a -tzip "%NAME%_v2.0.zip" "%NAME%_Portable\*" >nul
    echo     Готово: %NAME%_v2.0.zip (~50-70 МБ с портретами)
) else (
    echo     7-Zip не найден — архив не создан
)

:: Успех
echo.
echo [5/5] СБОРКА ЗАВЕРШЕНА УСПЕШНО!
powershell -c "[console]::beep(600,150);[console]::beep(800,150);[console]::beep(1000,150);[console]::beep(1200,600)"
powershell -Command "[System.Windows.Forms.MessageBox]::Show('PoD Catalog v2.0 собран!`n`nПортативка готова к выкладке!','ВИКТОРИЯ!',0,64)" >nul

echo.
echo   • exe:            dist\%NAME%.exe
echo   • Портативка:     %NAME%_Portable\
echo   • Архив:          %NAME%_v2.0.zip
echo.
pause