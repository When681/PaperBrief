@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
where py.exe >nul 2>nul
if errorlevel 1 goto fallback
py -3 main.py
goto finish
:fallback
python main.py
:finish
if errorlevel 1 (
 echo PaperBrief requires Python 3.9+ with Tcl/Tk. Please see README.txt.
 pause
)
