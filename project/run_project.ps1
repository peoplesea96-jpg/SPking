# 프로젝트 전체 실행 스크립트 (PowerShell)
# 사용 방법: 프로젝트 루트에서 .\run_project.ps1 실행

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

Write-Host "[INFO] 프로젝트 루트: $projectRoot"

# .env 파일이 없으면 예시 파일 복사
$envPath = Join-Path $projectRoot "backend\.env"
$envExamplePath = Join-Path $projectRoot "backend\.env.example"
if (-Not (Test-Path $envPath)) {
    if (Test-Path $envExamplePath) {
        Copy-Item $envExamplePath $envPath
        Write-Host "[INFO] backend/.env 파일을 생성했습니다. API 키를 설정해주세요."
    } else {
        Write-Host "[WARN] backend/.env.example 파일을 찾을 수 없습니다. .env 파일을 수동으로 생성하세요."
    }
}

# 백엔드 의존성 설치 안내
if (-Not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Python이 설치되어 있지 않습니다. 백엔드를 실행하려면 Python이 필요합니다." -ForegroundColor Red
} else {
    Write-Host "[INFO] 백엔드 실행 준비 완료"
}

# 프론트엔드 의존성 설치 여부 확인
$frontendNodeModules = Join-Path $projectRoot "frontend\node_modules"
if (-Not (Test-Path $frontendNodeModules)) {
    Write-Host "[INFO] frontend/node_modules가 없습니다. npm install을 실행합니다..."
    Push-Location (Join-Path $projectRoot "frontend")
    cmd.exe /c "npm install"
    Pop-Location
}

# 백엔드 실행
$venvPath = Join-Path $projectRoot "backend\venv"
if (-Not (Test-Path $venvPath)) {
    Write-Host "[ERROR] backend\venv가 없습니다. 먼저 가상환경을 생성하세요:`ncd backend && py -3.11 -m venv venv && .\venv\Scripts\activate && pip install -r requirements.txt" -ForegroundColor Red
} else {
    $backendCommand = "cd /d '$projectRoot\\backend' && call venv\Scripts\activate.bat && python main.py"
    Start-Process cmd.exe -ArgumentList "/k", $backendCommand
    Write-Host "[INFO] 백엔드 서버를 새 CMD 창에서 실행합니다."
}

# 프론트엔드 실행
$frontendCommand = "cd /d '$projectRoot\\frontend' && npm start"
Start-Process cmd.exe -ArgumentList "/k", $frontendCommand
Write-Host "[INFO] 프론트엔드 서버를 새 CMD 창에서 실행합니다."
