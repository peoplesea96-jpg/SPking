; Inno Setup script - installer template
; Usage: replace 'dist_package' with the prepared folder (output of build_and_prepare + setup_venv)

[Setup]
AppName=PresentationCoach
AppVersion=1.0
DefaultDirName={pf}\PresentationCoach
DefaultGroupName=PresentationCoach
OutputBaseFilename=PresentationCoach_Installer
Compression=lzma
SolidCompression=yes

[Files]
; The installer expects a folder named "dist_package" in the same folder as this script.
; It will copy all files under dist_package into the application folder.
Source: "dist_package\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\PresentationCoach"; Filename: "{app}\run_app.bat"
Name: "{group}\Setup Virtualenv"; Filename: "{app}\setup_venv.bat"

[Run]
; Run virtualenv setup after installation and capture output to setup_venv.log in the app folder.
; Uses cmd to run the batch file so output redirection is supported.
Name: "{cmd}"; Parameters: "/C ""{app}\setup_venv.bat"""; WorkingDir: "{app}"; Flags: runminimized

; Optionally offer to start the app after install (uncomment to enable)
; Name: "{app}\run_app.bat"; Flags: shellexec postinstall skipifsilent
