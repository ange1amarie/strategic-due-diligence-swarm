@echo off
setlocal
title Due Diligence Swarm
cd /d "%~dp0"

if not exist "main.py" goto notunzipped
if not exist "requirements.txt" goto notunzipped

set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 goto havepython
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 goto havepython
goto nopython

:havepython
if exist ".venv\ready.txt" goto askkey
echo Setting up. This happens once and can take a few minutes.
echo.
%PY% -m venv .venv
if errorlevel 1 goto setupfailed
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto setupfailed
echo ready> ".venv\ready.txt"

:askkey
cls
echo Paste your Anthropic API key, then press Enter.
echo To paste: right-click in this window, or press Ctrl+V.
echo The key is used for this run only. It is not saved.
echo.
set "ANTHROPIC_API_KEY="
set /p "ANTHROPIC_API_KEY=Key: "
cls
if not defined ANTHROPIC_API_KEY goto nokey

echo Running the team on WD-40. This can take a few minutes.
echo Please leave this window open.
echo.
".venv\Scripts\python.exe" main.py WDFC --offline
echo.
if not exist "runs" goto runfailed
echo Finished. The runs folder will now open.
echo Open the newest folder inside it to find your three files.
start "" explorer "%~dp0runs"
goto end

:notunzipped
echo The project is still zipped.
echo.
echo Close this window. Right-click the zip file, choose Extract All, and
echo choose Extract. Then open the new folder and double-click START_HERE again.
goto end

:nopython
echo Python 3.10 or later was not found.
echo.
echo Install it from https://www.python.org/downloads/
echo Then double-click START_HERE again.
goto end

:setupfailed
echo.
echo Setup did not finish. Copy the messages above into the chat.
goto end

:nokey
echo No key was entered. Double-click START_HERE to try again.
goto end

:runfailed
echo The run did not finish. Copy the messages above into the chat.

:end
echo.
pause
