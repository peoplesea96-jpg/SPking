@echo off
REM create_dist_package.bat
REM Builds frontend, creates venv with dependencies, and copies backend + venv into dist_package for installer.

SET BASE_DIR=%~dp0..
PUSHD %~dp0

echo 1) Building frontend and copying to backend/static...
call ..\project\packaging\build_and_prepare.bat
IF ERRORLEVEL 1 (
  echo build_and_prepare.bat failed.
  POPD
  EXIT /B 1
)

echo 2) Creating virtual environment and installing Python deps...
call ..\project\packaging\setup_venv.bat
IF ERRORLEVEL 1 (
  echo setup_venv.bat failed.
  POPD
  EXIT /B 1
)

echo 3) Creating dist_package folder...
IF EXIST dist_package rmdir /s /q dist_package
mkdir dist_package

REM Copy backend folder (including .venv) to dist_package
echo Copying backend to dist_package...
xcopy ..\project\backend dist_package\backend /E /I /H /Y

echo 4) Cleaning pip cache inside venv to reduce size (best-effort)...
IF EXIST dist_package\backend\.venv (
  rd /s /q "%LOCALAPPDATA%\pip\Cache" 2>nul || echo no global pip cache
)
echo dist_package is ready. You can now open installer.iss with Inno Setup to build the installer.
POPD
pause
