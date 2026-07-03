@echo off
REM Build frontend and copy build output into backend/static
SET ROOT_DIR=%~dp0..\
PUSHD %~dp0..\frontend
IF NOT EXIST package.json (
  echo Frontend folder not found at %CD%
  POPD
  EXIT /B 1
)
npm install
npm run build
POPD

REM Prepare backend static folder
PUSHD %~dp0..\
IF EXIST backend\static rmdir /s /q backend\static
mkdir backend\static
xcopy frontend\dist backend\static /E /I /Y
echo Frontend build copied to backend\static
POPD
pause
