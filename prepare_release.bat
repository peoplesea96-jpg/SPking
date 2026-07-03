@echo off
REM prepare_release.bat - Build frontend, create venv, and assemble dist_release for distribution
SET ROOT=%~dp0
cd /d "%ROOT%"

echo Running create_dist_package.bat...
call set_up\create_dist_package.bat
if ERRORLEVEL 1 (
  echo create_dist_package failed. See above output.
  pause
  EXIT /B 1
)

echo Preparing dist_release folder at %ROOT%dist_release ...
IF EXIST "%ROOT%dist_release" (
  rmdir /s /q "%ROOT%dist_release"
)
mkdir "%ROOT%dist_release"
xcopy "%ROOT%project\packaging\dist_package" "%ROOT%dist_release" /E /I /H /Y

necho Release assembled at %ROOT%dist_release
echo You can now copy dist_release to another computer or create an installer with Inno Setup.
pause
