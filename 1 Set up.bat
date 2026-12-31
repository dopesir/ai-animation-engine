@echo off
cd /d "%~dp0"
if exist "tools\python\python.exe" ("tools\python\python.exe" setup.py & goto end)
where py >nul 2>nul && (py -3 setup.py & goto end)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul && (python setup.py & goto end)
echo.
echo   This computer has no Python yet. The engine needs it (free, python.org, about 30 MB).
echo.
choice /M "  May I install Python 3.13 now"
if errorlevel 2 goto end
winget install --id Python.Python.3.13 -e --source winget --accept-package-agreements --accept-source-agreements
echo.
echo   Now close this window and double-click "1 Set up.bat" once more.
:end
pause
