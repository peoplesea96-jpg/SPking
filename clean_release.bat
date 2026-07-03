@echo off
REM clean_release.bat - Remove dist_release and zip file if present
SET ROOT=%~dp0
cd /d "%ROOT%"
IF EXIST "%ROOT%dist_release" (
  rmdir /s /q "%ROOT%dist_release"
  echo Removed dist_release folder.
) ELSE (
  echo No dist_release folder found.
)
IF EXIST "%ROOT%PresentationCoach_Release.zip" (
  del /f /q "%ROOT%PresentationCoach_Release.zip"
  echo Removed PresentationCoach_Release.zip.
) ELSE (
  echo No zip file found.
)
pause
