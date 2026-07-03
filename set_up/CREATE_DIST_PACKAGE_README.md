CREATE_DIST_PACKAGE README

Purpose
- Describe prerequisites and step-by-step usage of `create_dist_package.bat` to produce a `dist_package` folder ready for building a Windows installer (Inno Setup).

Prerequisites
- Windows machine
- Node.js (16+ recommended) and `npm` in PATH
- Python 3.11+ and `python` in PATH
- Optional: Inno Setup (to compile the installer)

Quick steps

1) Open Command Prompt as Administrator (recommended for installer file operations).
2) Run the packaging script:

```bat
cd project\packaging
create_dist_package.bat
```

What the script does
- Runs `build_and_prepare.bat`:
  - `npm install` and `npm run build` in `project/frontend`
  - copies `frontend/dist` into `project/backend/static`
- Runs `setup_venv.bat`:
  - Creates a Python virtual environment at `project/backend/.venv`
  - Installs packages from `project/backend/requirements.txt`
- Copies the entire `project/backend` folder (including `.venv`) into `project/packaging/dist_package/backend`

Result
- `project/packaging/dist_package` will contain a `backend` folder ready to be bundled into an installer.

Creating the installer (Inno Setup)
1. Install Inno Setup: https://jrsoftware.org/isinfo.php
2. Place `installer.iss` (already provided) next to the `dist_package` folder.
3. Open `installer.iss` in Inno Setup and press `Compile`.
4. The compiled installer (`PresentationCoach_Installer.exe`) will be produced by Inno Setup.

Notes & recommendations
- Installer size: including `.venv` and heavy Python packages will make the installer large (hundreds of MBs to multiple GBs). If you prefer a smaller installer, omit the `.venv` copy step and let the installer run `setup_venv.bat` after install to download dependencies.
- Offline installer: To make a truly offline installer, keep `.venv` included (this is what `create_dist_package.bat` does).
- Test locally before packaging: run `run_app.bat` inside `project/packaging` to verify the app starts and frontend is served at `http://localhost:8000`.

Troubleshooting
- If `npm` or `python` not found: ensure they are installed and added to PATH.
- Build failures: check `project/frontend` output logs; missing packages or compile errors will be shown by `npm run build`.
- Python dependency failures: check pip output in `setup_venv.bat` run; some packages (e.g., `opencv-python`, `mediapipe`) may require build tools—install Visual C++ Build Tools on Windows.

If you want, I can:
- Run `create_dist_package.bat` here (if runtime tools are available), or
- Produce a smaller `dist_package` variant that omits `.venv` and instead prepares `setup_venv.bat` to run post-install.
