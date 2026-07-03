@echo off
REM Activate venv and run the backend (uvicorn)
PUSHD %~dp0..\project\backend
IF NOT EXIST .venv\Scripts\activate.bat (
  echo Virtual environment not found. Run setup_venv.bat first.
  POPD
  EXIT /B 1
)
call .venv\Scripts\activate.bat
.venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000
POPD
