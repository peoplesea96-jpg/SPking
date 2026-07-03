@echo off
REM Create virtual environment and install Python dependencies
PUSHD %~dp0..\backend
IF NOT EXIST requirements.txt (
  echo requirements.txt not found in %CD%
  POPD
  EXIT /B 1
)
set LOGFILE=%~dp0setup_venv.log
echo ----- setup_venv started: %DATE% %TIME% ----- > "%LOGFILE%"

set PY_CMD=python
%PY_CMD% --version >nul 2>&1
if ERRORLEVEL 1 (
  set PY_CMD=py -3
)

%PY_CMD% -m venv .venv >> "%LOGFILE%" 2>&1
if ERRORLEVEL 1 (
  echo venv 생성 실패. 로그 확인: "%LOGFILE%"
  type "%LOGFILE%"
  POPD
  EXIT /B 1
)

.venv\Scripts\python -m pip install --upgrade pip >> "%LOGFILE%" 2>&1
if ERRORLEVEL 1 (
  echo pip 업그레이드 실패. 로그 확인: "%LOGFILE%"
  type "%LOGFILE%"
  POPD
  EXIT /B 1
)

.venv\Scripts\python -m pip install -r requirements.txt >> "%LOGFILE%" 2>&1
if ERRORLEVEL 1 (
  echo 의존성 설치 중 오류 발생. 로그 확인: "%LOGFILE%"
  type "%LOGFILE%"
  POPD
  EXIT /B 1
)

echo Virtual environment created and dependencies installed. >> "%LOGFILE%"
echo setup_venv completed successfully.
POPD
pause
