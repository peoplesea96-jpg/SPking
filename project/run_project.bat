@echo off
REM 프로젝트 전체 실행 배치 파일
REM 사용 방법: 프로젝트 루트에서 run_project.bat 실행
SET ROOT=%~dp0
cd /d "%ROOT%"

IF NOT EXIST "backend\.env" (
  IF EXIST "backend\.env.example" (
    copy "backend\.env.example" "backend\.env"
    echo [INFO] backend\.env 파일을 생성했습니다. API 키를 설정해주세요.
  ) ELSE (
    echo [WARN] backend\.env.example 파일을 찾을 수 없습니다. .env 파일을 수동으로 생성하세요.
  )
)

IF NOT EXIST "frontend\node_modules" (
  echo [INFO] frontend\node_modules가 없습니다. npm install을 실행합니다...
  cd "frontend"
  npm install
  cd ..
)

IF NOT EXIST "backend\venv" (
  echo [ERROR] backend\venv가 없습니다. 먼저 가상환경을 생성하세요:
  echo cd backend ^&^& py -3.11 -m venv venv ^&^& .\venv\Scripts\activate ^&^& pip install -r requirements.txt
) ELSE (
  start "Backend" powershell -NoExit -Command "Set-Location '%ROOT%backend'; & .\venv\Scripts\Activate.ps1; python main.py"
)
start "Frontend" powershell -NoExit -Command "Set-Location '%ROOT%frontend'; npm start"
echo [INFO] 백엔드 및 프론트엔드 실행을 시작했습니다.
echo [INFO] 백엔드: http://localhost:8000
echo [INFO] 프론트엔드: http://localhost:3000