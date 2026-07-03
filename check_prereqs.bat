@echo off
REM check_prereqs.bat - Verify basic prerequisites for building and running the app on Windows
SET LOG=%~dp0prereq_check.log
echo Prerequisite check started at %DATE% %TIME% > "%LOG%"

necho Checking for python... | tee -a "%LOG%"
where python >nul 2>&1
if ERRORLEVEL 1 (
  echo [MISSING] python not found >> "%LOG%"
  echo Python not found. Please install Python 3.11+ and ensure 'python' is in PATH. >> "%LOG%"
) else (
  for /f "delims=" %%v in ('python -V 2^>^&1') do set PYVER=%%v
  echo Found: %PYVER% >> "%LOG%"
)

necho Checking for pip... >> "%LOG%"
where pip >nul 2>&1
if ERRORLEVEL 1 (
  echo [MISSING] pip not found >> "%LOG%"
  echo pip not found. If you installed Python, ensure pip is available (python -m ensurepip). >> "%LOG%"
) else (
  for /f "delims=" %%v in ('pip -V 2^>^&1') do echo %%v >> "%LOG%"
)

necho Checking for node and npm... >> "%LOG%"
where node >nul 2>&1
if ERRORLEVEL 1 (
  echo [MISSING] node not found >> "%LOG%"
  echo Node.js not found. Install Node.js (16+) and add to PATH. >> "%LOG%"
) else (
  for /f "delims=" %%v in ('node -v 2^>^&1') do echo Node: %%v >> "%LOG%"
)
where npm >nul 2>&1
if ERRORLEVEL 1 (
  echo [MISSING] npm not found >> "%LOG%"
) else (
  for /f "delims=" %%v in ('npm -v 2^>^&1') do echo npm: %%v >> "%LOG%"
)

necho Checking for MSVC build tools (cl.exe)... >> "%LOG%"
where cl >nul 2>&1
if ERRORLEVEL 1 (
  echo cl.exe not found. Checking for vswhere... >> "%LOG%"
  where vswhere >nul 2>&1
n  if ERRORLEVEL 1 (
    echo [WARNING] Visual C++ Build Tools not found. Some Python packages require Build Tools. >> "%LOG%"
  ) else (
    echo vswhere found; detecting Visual Studio installations... >> "%LOG%"
    vswhere -latest -products * -requires Microsoft.VisualCpp.Tools.Package -property installationPath >> "%LOG%" 2>&1 || echo No MSVC found >> "%LOG%"
  )
) else (
  echo cl.exe found >> "%LOG%"
)

necho Prerequisite check complete. See %LOG% for details.
echo Done. Log: %LOG%
pause
