@echo off
rem Atidaro "Knygele" kompiuterio lange. H - puse ekrano arba visas, R - perkrauti vaizda.
cd /d "%~dp0programa"
set "PY=%~dp0..\kuras_app\.venv\Scripts\pythonw.exe"
if not exist "%PY%" goto truksta
if not exist "build\host\booksvc.exe" goto truksta
start "" "%PY%" tools\preview.py %*
exit /b 0
:truksta
echo Truksta failu: reikia PySide6 aplinkoje kuras_app\.venv ir komandos "python build.py host" (zr. programa\README.md).
pause
exit /b 1
