@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "output=build\win32"
if not exist "%output%\units-x86" mkdir "%output%\units-x86" || exit /b 1

set "options=-dRELEASE -Mdelphi -Fudvtradutor/src/lianetts -Fudvtradutor/src/tradutor"
rem Recompile units left next to the sources by the old Win32 build.
fpc -B -Pi386 -Twin32 %options% "-FU%output%\units-x86" "-FE%output%" src/edivox.dpr || exit /b 1
