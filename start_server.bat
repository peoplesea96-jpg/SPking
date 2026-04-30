@echo off
cd /d C:\Users\ComHolic\Desktop\intel\0415

echo [프론트엔드 시작]
start "Frontend" cmd /c "cd project\frontend && npm start"

echo 프론트엔드 로딩 대기 중...
timeout /t 8 >nul
start http://localhost:3000

echo [백엔드 시작]
cd project\backend

:loop
echo [백엔드 서버 시작] %date% %time%
C:\Users\ComHolic\Desktop\intel\0415\.venv\Scripts\python.exe main.py
echo [서버 종료됨 - 3초 후 재시작]
timeout /t 3
goto loop