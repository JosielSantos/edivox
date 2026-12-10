@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "output=build\win64"
if not exist "%output%\units-x64" mkdir "%output%\units-x64" || exit /b 1

set "options=-dRELEASE -Mdelphi -Fudvtradutor/src/lianetts -Fudvtradutor/src/tradutor"
call dvtradutor\build-sapi32.bat "%CD%\%output%" || exit /b 1
fpc -Px86_64 -Twin64 %options% "-FU%output%\units-x64" "-FE%output%" src/edivox.dpr || exit /b 1
