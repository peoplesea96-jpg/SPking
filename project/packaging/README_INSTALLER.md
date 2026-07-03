Installer preparation and usage

Overview
- This folder contains helper scripts to build the frontend, prepare the backend `static` folder, create a virtual environment, and run the app on Windows.
- It also includes an Inno Setup template (`installer.iss`) to create a Windows installer once the app is prepared.

Steps to create an installer (Windows)

1. Build frontend and copy files:

```bat
cd project\packaging
build_and_prepare.bat
```

This runs `npm install` and `npm run build` in `project/frontend` and copies the build output into `project/backend/static`.

2. Prepare Python virtual environment (internet required):

```bat
cd project\packaging
setup_venv.bat
```

3. Test locally:

```bat
cd project\packaging
run_app.bat
```

Open http://localhost:8000 in your browser; the frontend should be served from the backend's `static` folder.

4. Create `dist_package` folder for installer:
- Create a new folder next to `installer.iss` called `dist_package`.
- Copy the entire `project\backend` folder into `dist_package` (including `.venv` if you prefer bundling the venv, or leave venv out and let users run `setup_venv.bat`).

5. Compile the installer:
- Install Inno Setup (https://jrsoftware.org/isinfo.php).
- Open `installer.iss` with Inno Setup and compile to produce `PresentationCoach_Installer.exe`.

Notes
- Bundling heavy Python packages into an installer can make the installer very large. Consider letting the installer run `setup_venv.bat` after installation to download dependencies.
- If you want a fully offline installer, create the `.venv` locally and include it inside `dist_package` before compiling the installer.

If you want, I can also:
- Run the build steps here (if npm/python available) or
- Create a packaged `dist_package` without venv to simplify the installer creation.
