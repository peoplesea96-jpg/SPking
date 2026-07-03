@echo off
REM zip_release.bat - Create ZIP archive of dist_release using PowerShell Compress-Archive
SET ROOT=%~dp0
cd /d "%ROOT%"
IF NOT EXIST "%ROOT%dist_release" (
  echo dist_release not found. Run prepare_release.bat first.
  pause
  EXIT /B 1
)
necho Creating ZIP archive PresentationCoach_Release.zip...
powershell -NoProfile -Command "Compress-Archive -Path '%ROOT%dist_release\\*' -DestinationPath '%ROOT%PresentationCoach_Release.zip' -Force"
necho ZIP created: %ROOT%PresentationCoach_Release.zip
pause
